use crate::{
    documents::{display_name, OutputState, Sessions},
    jobs::Jobs,
    pdf_history::{Edit, PdfState},
    select_output, session,
};
use rfd::AsyncFileDialog;
use serde::Serialize;
use std::path::Path;
use tauri::{Manager, State, WebviewWindow};

#[tauri::command]
pub async fn edit_pdf(
    sessions: State<'_, Sessions>,
    id: String,
    revision: u64,
    edit: Edit,
    additional: Option<String>,
    window: WebviewWindow,
    on_job: Option<tauri::ipc::JavaScriptChannelId>,
) -> Result<PdfState, String> {
    let current = sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .pdf(&id, revision)?;
    let other = additional.map(|key| session(&sessions, &key)).transpose()?;
    let mut job = window.state::<Jobs>().submit_window(&window, on_job)?;
    let (next, job) = tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let next = current.edited(edit, other.as_deref(), &job)?;
        Ok::<_, String>((next, job))
    })
    .await
    .map_err(|_| "PDF edit interrupted.")??;
    job.publish()?;
    sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .set_edit(&id, revision, next)
}

#[tauri::command]
pub fn pdf_history(
    sessions: State<'_, Sessions>,
    id: String,
    revision: u64,
    redo: bool,
) -> Result<PdfState, String> {
    sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .travel(&id, revision, redo)
}

#[derive(Serialize)]
pub struct Saved {
    name: String,
    state: PdfState,
}

#[tauri::command]
pub async fn save_pdf_copy(
    window: WebviewWindow,
    sessions: State<'_, Sessions>,
    id: String,
    revision: u64,
) -> Result<Option<Saved>, String> {
    let doc = sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .pdf(&id, revision)?;
    let stem = Path::new(&doc.name)
        .file_stem()
        .unwrap_or_default()
        .to_string_lossy();
    let picker = AsyncFileDialog::new()
        .set_parent(&window)
        .set_title("Save edited PDF as")
        .set_directory(doc.origin.parent().ok_or("Missing source folder.")?)
        .set_file_name(format!("{stem}-edited.pdf"))
        .add_filter("PDF", &["pdf"]);
    let Some(path) = select_output(picker, &window, "Calibration-edited.pdf").await else {
        return Ok(None);
    };
    if !path
        .extension()
        .is_some_and(|e| e.eq_ignore_ascii_case("pdf"))
    {
        return Err("Choose a .pdf filename.".into());
    }
    let confirmed = OutputState::inspect(&path)?;
    let name = display_name(&path)?;
    let app = window.app_handle().clone();
    let state = tauri::async_runtime::spawn_blocking(move || {
        let store = app.state::<Sessions>();
        let mut docs = store.lock().map_err(|_| "Session unavailable.")?;
        docs.save_pdf(&id, revision, &path, &confirmed)
    })
    .await
    .map_err(|_| "PDF save interrupted.")??;
    Ok(Some(Saved { name, state }))
}
