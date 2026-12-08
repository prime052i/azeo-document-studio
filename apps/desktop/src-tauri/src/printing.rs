use super::{documents, select_output, session, Jobs, Sessions};
use documents::{Kind, MAX_MARKDOWN};
use rfd::AsyncFileDialog;
use serde::{Deserialize, Serialize};
use std::ffi::OsString;
use std::io::Write;
use tauri::ipc::JavaScriptChannelId;
use tauri::{Manager, State, WebviewWindow};

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Settings {
    paper: String,
    layout: String,
    pages: String,
}

#[derive(Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum Destination {
    File,
    Printer,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    settings: Settings,
    destination: Destination,
    draft: Option<String>,
    revision: u64,
}

#[cfg(target_os = "macos")]
async fn system_print(window: &WebviewWindow, bytes: Vec<u8>) -> Result<Option<String>, String> {
    extern "C" {
        fn azeo_print_sheets(data: *const u8, size: usize) -> i32;
    }
    let (tx, rx) = std::sync::mpsc::channel();
    window
        .run_on_main_thread(move || {
            // AppKit runs synchronously on its main thread. The Vec owns the full buffer
            // until the system dialog returns, and the bridge copies it into NSData.
            let status = unsafe { azeo_print_sheets(bytes.as_ptr(), bytes.len()) };
            let _ = tx.send(status);
        })
        .map_err(|_| "Cannot open the system print panel.")?;
    match tauri::async_runtime::spawn_blocking(move || rx.recv()).await {
        Ok(Ok(1)) => Ok(Some("System print operation completed".into())),
        Ok(Ok(0)) => Ok(Some("System print operation ended without printing".into())),
        _ => Err("The print panel could not complete the operation.".into()),
    }
}

#[cfg(not(target_os = "macos"))]
async fn system_print(_: &WebviewWindow, _: Vec<u8>) -> Result<Option<String>, String> {
    Err("Save the print PDF and print it from a system PDF viewer.".into())
}

#[tauri::command]
pub async fn print_document(
    window: WebviewWindow,
    sessions: State<'_, Sessions>,
    jobs: State<'_, Jobs>,
    id: String,
    request: Request,
    on_job: Option<JavaScriptChannelId>,
) -> Result<Option<String>, String> {
    let doc = session(&sessions, &id)?;
    let Request {
        settings,
        destination,
        draft,
        revision,
    } = request;
    if settings.pages.len() > 400
        || (doc.kind == Kind::Markdown) != draft.is_some()
        || draft.as_ref().is_some_and(|s| s.len() > MAX_MARKDOWN)
    {
        return Err("Invalid print input.".into());
    }
    if doc.revision != revision {
        return Err("The document changed. Retry the print operation.".into());
    }
    let args = [OsString::from(
        serde_json::to_string(&settings).map_err(|_| "Invalid print settings.")?,
    )];
    let output = if destination == Destination::File {
        let name = std::path::Path::new(&doc.name)
            .file_stem()
            .unwrap_or_default()
            .to_string_lossy();
        let dialog = AsyncFileDialog::new()
            .set_parent(&window)
            .set_title("Save print sheets")
            .set_directory(doc.origin.parent().ok_or("Missing source folder.")?)
            .add_filter("PDF", &["pdf"])
            .set_file_name(format!("{name}-print.pdf"));
        let Some(path) = select_output(dialog, &window, "Review-print.pdf").await else {
            return Ok(None);
        };
        if !path
            .extension()
            .is_some_and(|v| v.eq_ignore_ascii_case("pdf"))
        {
            return Err("Choose a .pdf destination.".into());
        }
        let state = documents::OutputState::inspect(&path)?;
        Some((path, state))
    } else {
        None
    };
    let app = window.app_handle().clone();
    let mut job = jobs.submit_window(&window, on_job)?;
    let result = tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let limit = 96 * 1024 * 1024;
        let sheets = if let Some(text) = draft {
            let mut source =
                tempfile::NamedTempFile::new().map_err(|_| "Cannot allocate print draft.")?;
            source
                .write_all(text.as_bytes())
                .map_err(|_| "Cannot store print draft.")?;
            doc.process_source(source.path(), "print-markdown", &args, limit, &job)?
        } else {
            doc.engine_args("print-pdf", &args, limit, &job)?
        };
        let store = app.state::<Sessions>();
        let docs = store.lock().map_err(|_| "Session unavailable.")?;
        if docs.get(&id)?.revision != revision {
            return Err("The document changed during print preparation.".into());
        }
        if let Some((path, state)) = output {
            docs.check_destination(&path)?;
            job.publish()?;
            documents::save_atomic(&path, &sheets, &state)?;
            Ok::<_, String>((
                Some("Saved ".to_owned() + &documents::display_name(&path)?),
                None,
            ))
        } else {
            job.publish()?;
            Ok((None, Some(sheets)))
        }
    })
    .await
    .map_err(|_| "Print preparation interrupted.")??;
    match result {
        (message, None) => Ok(message),
        (_, Some(sheets)) => system_print(&window, sheets).await,
    }
}
