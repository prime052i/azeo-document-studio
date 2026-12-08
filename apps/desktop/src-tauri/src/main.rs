#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
mod certificates;
mod documents;
mod jobs;
mod markdown_assets;
mod menus;
mod pdf_commands;
mod pdf_history;
mod printing;
#[cfg(feature = "native-smoke")]
mod smoke;
mod viewer;
mod worker;
#[cfg(target_os = "macos")]
mod worker_limits;

use documents::{Document, Documents, ExportProfile, Kind, Opened, Sessions};
use jobs::{Job, Jobs};
use rfd::{AsyncFileDialog, AsyncMessageDialog, MessageButtons, MessageDialogResult};
use std::{
    path::{Path, PathBuf},
    sync::{
        atomic::{AtomicBool, Ordering},
        Arc, Mutex,
    },
};
use tauri::ipc::JavaScriptChannelId;
use tauri::{AppHandle, Emitter, Manager, State, WebviewWindow};

#[derive(Default)]
struct Lifecycle {
    ready: AtomicBool,
    leaving: AtomicBool,
    pending: Mutex<Vec<PathBuf>>,
}

fn session(sessions: &Sessions, id: &str) -> Result<Arc<Document>, String> {
    sessions.lock().map_err(|_| "Session unavailable.")?.get(id)
}

async fn open_path(sessions: &Sessions, path: PathBuf, mut job: Job) -> Result<Opened, String> {
    let (job, doc, text) = tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let (doc, text) = documents::snapshot(&path, &job)?;
        Ok::<_, String>((job, doc, text))
    })
    .await
    .map_err(|_| "Open operation interrupted.")??;
    job.publish()?;
    sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .insert(doc, text)
}

#[tauri::command]
async fn open_document(
    window: WebviewWindow,
    sessions: State<'_, Sessions>,
    jobs: State<'_, Jobs>,
    on_job: Option<JavaScriptChannelId>,
) -> Result<Option<Opened>, String> {
    let Some(selected) = AsyncFileDialog::new()
        .set_parent(&window)
        .set_title("Open document")
        .add_filter(
            "Documents",
            &["pdf", "md", "markdown", "docx", "xlsx", "pptx"],
        )
        .pick_file()
        .await
    else {
        return Ok(None);
    };
    open_path(
        &sessions,
        selected.path().to_owned(),
        jobs.submit_window(&window, on_job)?,
    )
    .await
    .map(Some)
}

#[tauri::command]
async fn open_pending(
    window: WebviewWindow,
    life: State<'_, Lifecycle>,
    sessions: State<'_, Sessions>,
    jobs: State<'_, Jobs>,
    on_job: Option<JavaScriptChannelId>,
) -> Result<Option<Opened>, String> {
    let path = life
        .pending
        .lock()
        .map_err(|_| "Open queue unavailable.")?
        .pop();
    match path {
        Some(path) => open_path(&sessions, path, jobs.submit_window(&window, on_job)?)
            .await
            .map(Some),
        None => Ok(None),
    }
}

#[tauri::command]
async fn render_page(
    sessions: State<'_, Sessions>,
    id: String,
    index: usize,
    jobs: State<'_, Jobs>,
) -> Result<tauri::ipc::Response, String> {
    let doc = session(&sessions, &id)?;
    let mut job = jobs.submit(None)?;
    let data = tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let data = doc.render(index, &job)?;
        job.publish()?;
        Ok::<_, String>(data)
    })
    .await
    .map_err(|_| "Rendering interrupted.")??;
    Ok(tauri::ipc::Response::new(data))
}

#[derive(serde::Deserialize)]
#[serde(rename_all = "lowercase")]
enum CatalogSection {
    Fields,
    Layers,
}

#[tauri::command]
async fn inspect_catalog(
    sessions: State<'_, Sessions>,
    jobs: State<'_, Jobs>,
    id: String,
    revision: u64,
    section: CatalogSection,
) -> Result<tauri::ipc::Response, String> {
    let doc = sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .pdf(&id, revision)?;
    let mut job = jobs.submit(None)?;
    let bytes = tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let result = doc.engine_args(
            match section {
                CatalogSection::Fields => "fields",
                CatalogSection::Layers => "catalog",
            },
            &["0".into()],
            2 * 1024 * 1024,
            &job,
        )?;
        job.publish()?;
        Ok::<_, String>(result)
    })
    .await
    .map_err(|_| "PDF catalog inspection interrupted.")??;
    Ok(tauri::ipc::Response::new(bytes))
}

#[tauri::command]
async fn form_fields(
    sessions: State<'_, Sessions>,
    jobs: State<'_, Jobs>,
    id: String,
    revision: u64,
) -> Result<tauri::ipc::Response, String> {
    inspect_catalog(sessions, jobs, id, revision, CatalogSection::Fields).await
}

#[tauri::command]
async fn editable_objects(
    sessions: State<'_, Sessions>,
    jobs: State<'_, Jobs>,
    id: String,
    revision: u64,
    index: usize,
) -> Result<tauri::ipc::Response, String> {
    let doc = sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .pdf(&id, revision)?;
    let mut job = jobs.submit(None)?;
    let bytes = tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let result = doc.objects(index, &job)?;
        job.publish()?;
        Ok::<_, String>(result)
    })
    .await
    .map_err(|_| "Object inspection interrupted.")??;
    Ok(tauri::ipc::Response::new(bytes))
}

#[tauri::command]
async fn viewer_query(
    sessions: State<'_, Sessions>,
    id: String,
    index: usize,
    query: viewer::ViewerQuery,
) -> Result<tauri::ipc::Response, String> {
    let doc = session(&sessions, &id)?;
    let data = tauri::async_runtime::spawn_blocking(move || doc.view(index, query))
        .await
        .map_err(|_| "Viewer request interrupted.")??;
    Ok(tauri::ipc::Response::new(data))
}

#[tauri::command]
async fn markdown_image(
    sessions: State<'_, Sessions>,
    id: String,
    relative: String,
) -> Result<tauri::ipc::Response, String> {
    let doc = session(&sessions, &id)?;
    let root = doc
        .asset_root
        .clone()
        .ok_or("The document has no available image folder.")?;
    let bytes =
        tauri::async_runtime::spawn_blocking(move || markdown_assets::read(&root, &relative))
            .await
            .map_err(|_| "Image preview interrupted.")??;
    Ok(tauri::ipc::Response::new(bytes))
}

async fn select_output(
    panel: AsyncFileDialog,
    _window: &WebviewWindow,
    _suggested: &'static str,
) -> Option<PathBuf> {
    #[cfg(feature = "native-smoke")]
    if let Some(path) = smoke::take_export_selection(_window, _suggested) {
        return Some(path);
    }
    panel.save_file().await.map(|file| file.path().to_owned())
}

#[tauri::command]
async fn save_document(
    window: WebviewWindow,
    sessions: State<'_, Sessions>,
    id: String,
    text: Option<String>,
    layout: Option<bool>,
    profile: Option<ExportProfile>,
    on_job: Option<JavaScriptChannelId>,
) -> Result<Option<String>, String> {
    let doc = session(&sessions, &id)?;
    let layout = layout.unwrap_or(false);
    let profile = profile.unwrap_or_default();
    if profile != ExportProfile::Markdown && !doc.export_profiles.contains(&profile) {
        return Err("This export profile is unavailable for the open document.".into());
    }
    if layout && (doc.kind != Kind::Pdf || !doc.layout || profile != ExportProfile::Markdown) {
        return Err("Docling layout export is unavailable for this document.".into());
    }
    let stem = Path::new(&doc.name)
        .file_stem()
        .unwrap_or_default()
        .to_string_lossy();
    let panel = AsyncFileDialog::new()
        .set_parent(&window)
        .set_directory(doc.origin.parent().ok_or("Missing source folder.")?);
    let (label, extension) = profile.format();
    let publishing = matches!(profile, ExportProfile::Html | ExportProfile::Epub);
    let panel = match doc.kind {
        Kind::Pdf if text.is_none() => panel
            .set_title(format!("Export {label}"))
            .add_filter(label, &[extension])
            .set_file_name(if layout {
                format!("{stem}-layout.zip")
            } else {
                format!("{stem}.{extension}")
            }),
        Kind::Markdown
            if text
                .as_ref()
                .is_some_and(|s| s.len() <= documents::MAX_MARKDOWN) =>
        {
            if publishing {
                panel
                    .set_title(format!("Export {label}"))
                    .add_filter(label, &[extension])
                    .set_file_name(format!("{stem}.{extension}"))
            } else {
                panel
                    .set_title("Save Markdown as")
                    .add_filter("Markdown", &["md", "markdown"])
                    .set_file_name(format!("{stem}-copy.md"))
            }
        }
        _ => return Err("Invalid output or Markdown exceeds 2 MiB.".into()),
    };
    let Some(path) = select_output(
        panel,
        &window,
        match (doc.kind, profile) {
            (_, ExportProfile::Html) => "Review.html",
            (_, ExportProfile::Epub) => "Review.epub",
            (Kind::Markdown, _) => "Review-copy.md",
            (_, ExportProfile::Markdown) => "Calibration.zip",
            (_, ExportProfile::ExcelUs | ExportProfile::ExcelDe) => "Calibration.xlsx",
            (_, ExportProfile::Powerpoint) => "Calibration.pptx",
            _ => "Calibration.docx",
        },
    )
    .await
    else {
        return Ok(None);
    };
    let valid = match doc.kind {
        Kind::Pdf => path
            .extension()
            .is_some_and(|ext| ext.eq_ignore_ascii_case(extension)),
        Kind::Markdown if publishing => path
            .extension()
            .is_some_and(|ext| ext.eq_ignore_ascii_case(extension)),
        Kind::Markdown => documents::markdown_path(&path),
    };
    if !valid {
        return Err("Use the file extension shown in the save dialog.".into());
    }
    let confirmed = documents::OutputState::inspect(&path)?;
    let name = documents::display_name(&path)?;
    let app = window.app_handle().clone();
    let mut job = window.state::<Jobs>().submit_window(&window, on_job)?;
    tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let bytes = match text {
            Some(value) if publishing => doc.publish(&value, profile, &job)?,
            Some(value) => value.into_bytes(),
            None => doc.export(&job, profile, layout)?,
        };
        let store = app.state::<Sessions>();
        let mut docs = store.lock().map_err(|_| "Session unavailable.")?;
        if doc.kind == Kind::Pdf {
            docs.pdf(&id, doc.revision)?;
        } else {
            docs.get(&id)?;
        }
        docs.check_destination(&path)?;
        job.publish()?;
        documents::save_atomic(&path, &bytes, &confirmed)?;
        if !publishing {
            docs.rebind_saved_markdown(&id, path);
        }
        Ok::<(), String>(())
    })
    .await
    .map_err(|_| "Saving interrupted.")??;
    Ok(Some(name))
}

#[tauri::command]
fn cancel_job(jobs: State<'_, Jobs>, id: u32) -> Result<bool, String> {
    jobs.cancel(id)
}

#[tauri::command]
fn close_document(sessions: State<'_, Sessions>, id: String) -> Result<(), String> {
    sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .close(&id);
    Ok(())
}

#[tauri::command]
async fn confirm_discard(window: WebviewWindow) -> bool {
    AsyncMessageDialog::new()
        .set_parent(&window)
        .set_title("Discard unsaved changes?")
        .set_description("Closing will discard the unsaved edits in the tabs being closed.")
        .set_buttons(MessageButtons::OkCancelCustom(
            "Discard changes".into(),
            "Keep editing".into(),
        ))
        .show()
        .await
        == MessageDialogResult::Custom("Discard changes".into())
}

#[tauri::command]
fn workspace_ready(life: State<'_, Lifecycle>) -> &'static [menus::Action] {
    life.ready.store(true, Ordering::Release);
    menus::ACTIONS.as_slice()
}

#[tauri::command]
fn enable_actions(app: AppHandle, enabled: Vec<String>) -> Result<(), String> {
    if let Some(menu) = app.menu() {
        for root in menu.items().map_err(|_| "Cannot read menu.")? {
            if let Some(submenu) = root.as_submenu() {
                for entry in submenu.items().map_err(|_| "Cannot read menu commands.")? {
                    if let Some(item) = entry.as_menuitem() {
                        let should_enable = enabled.iter().any(|id| id == item.id().as_ref());
                        if item
                            .is_enabled()
                            .map_err(|_| "Cannot read command state.")?
                            != should_enable
                        {
                            item.set_enabled(should_enable)
                                .map_err(|_| "Cannot update menu.")?;
                        }
                    }
                }
            }
        }
    }
    Ok(())
}

#[tauri::command]
fn leave_workspace(app: AppHandle, life: State<'_, Lifecycle>) {
    life.leaving.store(true, Ordering::Release);
    app.exit(0);
}

fn request_close(app: &AppHandle) -> bool {
    let life = app.state::<Lifecycle>();
    life.ready.load(Ordering::Acquire)
        && !life.leaving.load(Ordering::Acquire)
        && app.emit_to("main", "workspace-action", "quit").is_ok()
}

fn main() {
    let life = Lifecycle::default();
    life.pending.lock().expect("open queue").extend(
        std::env::args_os()
            .skip(1)
            .map(PathBuf::from)
            .filter(|p| p.is_file())
            .take(8)
            .collect::<Vec<_>>()
            .into_iter()
            .rev(),
    );
    let builder = tauri::Builder::default();
    #[cfg(feature = "native-smoke")]
    let builder = builder
        .manage(smoke::ExportSelection::default())
        .on_page_load(|webview, load| {
            if matches!(load.event(), tauri::webview::PageLoadEvent::Finished) {
                webview
                    .eval(include_str!("../../tests/native-smoke.js"))
                    .expect("run native smoke");
            }
        });
    builder
        .manage(Mutex::new(Documents::default()))
        .manage(Jobs::default())
        .manage(life)
        .plugin(
            tauri::plugin::Builder::<tauri::Wry>::new("local-navigation")
                .on_navigation(|_, url| {
                    matches!(
                        (url.scheme(), url.host_str()),
                        ("tauri", Some("localhost")) | ("http" | "https", Some("tauri.localhost"))
                    )
                })
                .build(),
        )
        .menu(menus::build)
        .on_menu_event(|app, event| {
            if menus::ACTIONS
                .iter()
                .any(|action| action.id == event.id().as_ref())
            {
                let _ = app.emit_to("main", "workspace-action", event.id().as_ref());
            }
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                if request_close(window.app_handle()) {
                    api.prevent_close()
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            open_document,
            open_pending,
            render_page,
            printing::print_document,
            viewer_query,
            editable_objects,
            form_fields,
            inspect_catalog,
            pdf_commands::edit_pdf,
            pdf_commands::privacy_copy,
            pdf_commands::compare_pdf,
            certificates::verify_signatures,
            pdf_commands::pdf_history,
            pdf_commands::save_pdf_copy,
            markdown_image,
            save_document,
            close_document,
            cancel_job,
            confirm_discard,
            workspace_ready,
            enable_actions,
            leave_workspace,
            #[cfg(feature = "native-smoke")]
            smoke::smoke_layout,
            #[cfg(feature = "native-smoke")]
            smoke::smoke_result,
            #[cfg(all(feature = "native-smoke", target_os = "macos"))]
            smoke::smoke_dismiss_sheet,
            #[cfg(all(feature = "native-smoke", target_os = "macos"))]
            smoke::smoke_capture_editor,
            #[cfg(feature = "native-smoke")]
            smoke::smoke_select_export,
            #[cfg(feature = "native-smoke")]
            smoke::smoke_check_cancelled_export,
            #[cfg(all(feature = "native-smoke", target_os = "macos"))]
            smoke::smoke_menu_command,
            #[cfg(all(feature = "native-smoke", target_os = "macos"))]
            smoke::smoke_open_shortcut
        ])
        .build(tauri::generate_context!())
        .expect("initialize desktop workspace")
        .run(|app, event| match event {
            tauri::RunEvent::ExitRequested { api, .. } if request_close(app) => api.prevent_exit(),
            #[cfg(target_os = "macos")]
            tauri::RunEvent::Opened { urls } => {
                if let Ok(mut queue) = app.state::<Lifecycle>().pending.lock() {
                    let remaining = 8usize.saturating_sub(queue.len());
                    queue.extend(
                        urls.iter()
                            .filter_map(|url| url.to_file_path().ok())
                            .take(remaining)
                            .collect::<Vec<_>>()
                            .into_iter()
                            .rev(),
                    );
                }
                let _ = app.emit_to("main", "pending-documents", ());
            }
            tauri::RunEvent::Exit => {
                app.state::<Jobs>().shutdown();
                if let Ok(mut docs) = app.state::<Sessions>().lock() {
                    *docs = Documents::default();
                }
            }
            _ => {}
        });
}
