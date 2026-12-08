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

#[derive(serde::Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct RedactionRegion {
    page: usize,
    rect: [f64; 4],
}

#[derive(serde::Deserialize, Serialize)]
#[serde(tag = "kind", rename_all = "lowercase", deny_unknown_fields)]
pub enum PrivacyAction {
    Sign {
        passphrase: String,
    },
    Encrypt {
        user_password: String,
        owner_password: String,
        allow_print: bool,
        allow_copy: bool,
    },
    Redact {
        regions: Vec<RedactionRegion>,
    },
}

#[tauri::command]
pub async fn privacy_copy(
    window: WebviewWindow,
    sessions: State<'_, Sessions>,
    id: String,
    revision: u64,
    action: PrivacyAction,
    on_job: Option<tauri::ipc::JavaScriptChannelId>,
) -> Result<Option<String>, String> {
    let doc = sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .pdf(&id, revision)?;
    let mut identity = None;
    let suffix = match &action {
        PrivacyAction::Sign { passphrase } => {
            if !doc.signing || passphrase.chars().count() > 256 {
                return Err("Signing unavailable or passphrase exceeds its limit.".into());
            }
            identity = crate::certificates::pick(
                &window,
                "Choose PKCS#12 identity",
                &["p12", "pfx"],
                "identity.p12",
            )
            .await?;
            if identity.is_none() {
                return Ok(None);
            }
            "signed"
        }
        PrivacyAction::Encrypt {
            user_password,
            owner_password,
            ..
        } => {
            if user_password == owner_password
                || [user_password, owner_password].iter().any(|p| {
                    p.is_empty() || p.len() > 127 || !p.bytes().all(|v| (32..=126).contains(&v))
                })
            {
                return Err(
                    "Choose distinct passwords of 1–127 printable ASCII characters.".into(),
                );
            }
            "protected"
        }
        PrivacyAction::Redact { regions } if !regions.is_empty() && regions.len() <= 256 => {
            "redacted"
        }
        _ => return Err("Choose 1–256 regions.".into()),
    };
    let name = Path::new(&doc.name)
        .file_stem()
        .unwrap_or_default()
        .to_string_lossy();
    let panel = AsyncFileDialog::new()
        .set_parent(&window)
        .set_title("Save separate PDF copy")
        .set_directory(doc.origin.parent().ok_or("Missing source folder.")?)
        .add_filter("PDF", &["pdf"])
        .set_file_name(format!("{name}-{suffix}.pdf"));
    let Some(path) = select_output(
        panel,
        &window,
        match suffix {
            "redacted" => "Redacted-copy.pdf",
            "signed" => "Signed-copy.pdf",
            _ => "Privacy-copy.pdf",
        },
    )
    .await
    else {
        return Ok(None);
    };
    if !path
        .extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("pdf"))
    {
        return Err("Choose a .pdf filename.".into());
    }
    let confirmed = OutputState::inspect(&path)?;
    let saved = display_name(&path)?;
    let app = window.app_handle().clone();
    let mut job = window.state::<Jobs>().submit_window(&window, on_job)?;
    tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let bytes = match action {
            PrivacyAction::Sign { passphrase } => {
                let source = identity.as_deref().ok_or("Missing signing identity.")?;
                if path
                    .canonicalize()
                    .is_ok_and(|destination| destination == source)
                {
                    return Err("Choose a destination separate from the identity.".into());
                }
                doc.sign_copy(source, &passphrase, &job)?
            }
            action => {
                let request = serde_json::to_vec(&action).map_err(|_| "Invalid privacy action.")?;
                doc.privacy_copy(&request, &job)?
            }
        };
        let store = app.state::<Sessions>();
        let docs = store.lock().map_err(|_| "Session unavailable.")?;
        docs.pdf(&id, revision)?;
        docs.check_destination(&path)?;
        job.publish()?;
        crate::documents::save_atomic(&path, &bytes, &confirmed)
    })
    .await
    .map_err(|_| "Privacy export interrupted.")??;
    Ok(Some(saved))
}

#[tauri::command]
pub async fn compare_pdf(
    window: WebviewWindow,
    sessions: State<'_, Sessions>,
    id: String,
    revision: u64,
    other: String,
    other_revision: u64,
    on_job: Option<tauri::ipc::JavaScriptChannelId>,
) -> Result<tauri::ipc::Response, String> {
    if id == other {
        return Err("Choose a different open PDF.".into());
    }
    let (before, after) = {
        let store = sessions.lock().map_err(|_| "Session unavailable.")?;
        (
            store.pdf(&id, revision)?,
            store.pdf(&other, other_revision)?,
        )
    };
    let mut job = window.state::<Jobs>().submit_window(&window, on_job)?;
    tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let bytes = before.compare(&after, &job)?;
        job.publish()?;
        Ok(tauri::ipc::Response::new(bytes))
    })
    .await
    .map_err(|_| "Comparison interrupted.")?
}
