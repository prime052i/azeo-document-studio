use crate::{documents::Sessions, jobs::Jobs};
use rfd::AsyncFileDialog;
use serde::{Deserialize, Serialize};
use std::{ffi::OsString, path::PathBuf};
use tauri::{Manager, State, WebviewWindow};

pub(crate) async fn pick(
    window: &WebviewWindow,
    title: &str,
    extensions: &[&str],
    _fixture: &str,
) -> Result<Option<PathBuf>, String> {
    #[cfg(feature = "native-smoke")]
    let fixture = std::env::var_os("AZEO_SMOKE_FOLDER").map(|p| PathBuf::from(p).join(_fixture));
    #[cfg(not(feature = "native-smoke"))]
    let fixture: Option<PathBuf> = None;

    let path = if let Some(path) = fixture {
        path
    } else {
        let Some(file) = AsyncFileDialog::new()
            .set_parent(window)
            .set_title(title)
            .add_filter(title, extensions)
            .pick_file()
            .await
        else {
            return Ok(None);
        };
        file.path().to_owned()
    };
    let path = path
        .canonicalize()
        .map_err(|_| "Cannot resolve selected credential.")?;
    let info = path
        .metadata()
        .map_err(|_| "Cannot inspect selected credential.")?;
    if !info.is_file() || !(1..=2 * 1024 * 1024).contains(&info.len()) {
        return Err("Choose a credential file of at most 2 MiB.".into());
    }
    Ok(Some(path))
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Report {
    field: String,
    fingerprint: String,
    intact: bool,
    signature_valid: bool,
    coverage: String,
    modification: String,
    trust: String,
    revocation: String,
}

#[tauri::command]
pub async fn verify_signatures(
    window: WebviewWindow,
    sessions: State<'_, Sessions>,
    id: String,
    revision: u64,
    root: bool,
    crl: bool,
    on_job: Option<tauri::ipc::JavaScriptChannelId>,
) -> Result<Option<Vec<Report>>, String> {
    let doc = sessions
        .lock()
        .map_err(|_| "Session unavailable.")?
        .pdf(&id, revision)?;
    if !doc.signing {
        return Err("The signing adapter is unavailable.".into());
    }
    let mut args = Vec::new();
    for (requested, title, extensions, fixture) in [
        (
            root,
            "Choose trust root",
            &["crt", "der", "cer", "pem"][..],
            "root.der",
        ),
        (
            crl,
            "Choose certificate revocation list",
            &["crl", "der", "pem"][..],
            "evidence.crl",
        ),
    ] {
        args.push(if requested {
            let Some(path) = pick(&window, title, extensions, fixture).await? else {
                return Ok(None);
            };
            path.into_os_string()
        } else {
            OsString::from("-")
        });
    }
    let mut job = window.state::<Jobs>().submit_window(&window, on_job)?;
    tauri::async_runtime::spawn_blocking(move || {
        job.start()?;
        let bytes = doc.engine_args("verify-signatures", &args, 1024 * 1024, &job)?;
        let reports = serde_json::from_slice(&bytes).map_err(|_| "Invalid signature report.")?;
        job.publish()?;
        Ok(Some(reports))
    })
    .await
    .map_err(|_| "Verification interrupted.")?
}
