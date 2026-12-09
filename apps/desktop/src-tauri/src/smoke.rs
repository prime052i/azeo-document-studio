//! Commands compiled only into the opt-in native UI test executable.
use super::Lifecycle;
use std::sync::atomic::Ordering;
use tauri::{AppHandle, Manager, WebviewWindow};

#[tauri::command]
pub fn smoke_layout(window: WebviewWindow, compact: bool) -> Result<(), String> {
    let (width, height, zoom) = if compact {
        (820, 620, 2.0)
    } else {
        (1120, 760, 1.0)
    };
    window
        .set_size(tauri::LogicalSize::new(width, height))
        .map_err(|e| e.to_string())?;
    window.set_zoom(zoom).map_err(|e| e.to_string())
}

#[tauri::command]
pub fn smoke_result(app: AppHandle, passed: bool, detail: String) {
    let folder = std::env::var_os("AZEO_SMOKE_FOLDER").expect("run with tests/run_native.py");
    let report = serde_json::json!({"passed": passed, "detail": detail});
    std::fs::write(
        std::path::Path::new(&folder).join("result.json"),
        report.to_string(),
    )
    .expect("save test result");
    println!(
        "NATIVE_SMOKE {} {}",
        if passed { "PASS" } else { "FAIL" },
        detail
    );
    app.state::<Lifecycle>()
        .leaving
        .store(true, Ordering::Release);
    app.exit(if passed { 0 } else { 1 });
}

#[cfg(target_os = "macos")]
#[tauri::command]
pub fn smoke_dismiss_sheet(window: WebviewWindow, discard: bool) -> Result<bool, String> {
    use objc2_app_kit::{NSAlertFirstButtonReturn, NSAlertSecondButtonReturn, NSWindow};
    let handle = window.ns_window().map_err(|e| e.to_string())?;
    if objc2::MainThreadMarker::new().is_none() {
        return Err("Sheet test requires the AppKit thread".into());
    }
    // Tauri owns this NSWindow for the lifetime of the synchronous command.
    let parent = unsafe { &*handle.cast::<NSWindow>() };
    let Some(sheet) = parent.attachedSheet() else {
        return Ok(false);
    };
    if let Some(panel) = sheet.downcast_ref::<objc2_app_kit::NSSavePanel>() {
        unsafe {
            panel.cancel(None);
        }
    } else {
        parent.endSheet_returnCode(
            &sheet,
            if discard {
                NSAlertFirstButtonReturn
            } else {
                NSAlertSecondButtonReturn
            },
        );
    }
    Ok(true)
}

#[tauri::command]
pub fn smoke_check_cancelled_export() -> Result<(), String> {
    let root = std::env::var_os("AZEO_SMOKE_FOLDER").ok_or("Missing smoke folder")?;
    if std::path::Path::new(&root)
        .join("Calibration.zip")
        .try_exists()
        .map_err(|e| e.to_string())?
    {
        Err("Cancelled export created an output".into())
    } else {
        Ok(())
    }
}

#[derive(Default)]
pub struct ExportSelection(std::sync::atomic::AtomicBool);

#[tauri::command]
pub fn smoke_select_export(selection: tauri::State<'_, ExportSelection>) {
    selection.0.store(true, Ordering::Release);
}

pub fn take_export_selection(
    window: &WebviewWindow,
    name: &'static str,
) -> Option<std::path::PathBuf> {
    if window
        .state::<ExportSelection>()
        .0
        .swap(false, Ordering::AcqRel)
        && std::env::var_os("AZEO_SMOKE_INTERACTIVE").is_none()
    {
        let folder = std::env::var_os("AZEO_SMOKE_FOLDER").expect("test folder");
        return Some(std::path::PathBuf::from(folder).join(name));
    }
    None
}

#[cfg(target_os = "macos")]
#[tauri::command]
pub fn smoke_menu_command(id: String, perform: bool) -> Result<bool, String> {
    use objc2_app_kit::NSApplication;
    use objc2_foundation::NSString;
    let action = crate::menus::ACTIONS
        .iter()
        .find(|action| action.id == id)
        .ok_or("Unknown command")?;
    let thread = objc2::MainThreadMarker::new().ok_or("AppKit thread required")?;
    let root = NSApplication::sharedApplication(thread)
        .mainMenu()
        .ok_or("Missing menu")?;
    let menu = root
        .itemWithTitle(&NSString::from_str(action.group))
        .and_then(|item| item.submenu())
        .ok_or("Missing group")?;
    let menu = if let Some(title) = action.submenu {
        menu.itemWithTitle(&NSString::from_str(title))
            .and_then(|item| item.submenu())
            .ok_or("Missing submenu")?
    } else {
        menu
    };
    let index = menu.indexOfItemWithTitle(&NSString::from_str(action.label));
    if index < 0 {
        return Err("Missing menu command".into());
    }
    let enabled = menu.itemAtIndex(index).ok_or("Missing item")?.isEnabled();
    if enabled && perform {
        menu.performActionForItemAtIndex(index);
    }
    Ok(enabled)
}

#[cfg(target_os = "macos")]
#[tauri::command]
pub fn smoke_open_shortcut() -> Result<bool, String> {
    use objc2_app_kit::{NSApplication, NSEvent, NSEventModifierFlags, NSEventType};
    use objc2_foundation::{NSPoint, NSString};
    let mtm = objc2::MainThreadMarker::new().ok_or("AppKit thread required")?;
    let menu = NSApplication::sharedApplication(mtm)
        .mainMenu()
        .ok_or("Missing app menu")?;
    let key = NSString::from_str("o");
    let event = NSEvent::keyEventWithType_location_modifierFlags_timestamp_windowNumber_context_characters_charactersIgnoringModifiers_isARepeat_keyCode(
        NSEventType::KeyDown, NSPoint::new(0.0, 0.0), NSEventModifierFlags::Command, 0.0, 0, None, &key, &key, false, 31
    ).ok_or("Cannot construct shortcut event")?;
    Ok(menu.performKeyEquivalent(&event))
}

#[cfg(target_os = "macos")]
#[tauri::command]
pub fn smoke_capture_editor(window: WebviewWindow) -> Result<(), String> {
    if std::env::var_os("AZEO_SMOKE_CAPTURE_EDITOR").is_none() {
        return Ok(());
    }
    use objc2_app_kit::NSWindow;
    objc2::MainThreadMarker::new().ok_or("Window capture needs the AppKit thread")?;
    let handle = window.ns_window().map_err(|e| e.to_string())?;
    // The test shell owns this window throughout the synchronous capture.
    let number = unsafe { &*handle.cast::<NSWindow>() }.windowNumber();
    let folder = std::env::var_os("AZEO_SMOKE_FOLDER").ok_or("Missing capture folder")?;
    let status = std::process::Command::new("/usr/sbin/screencapture")
        .args(["-x", "-l", &number.to_string()])
        .arg(std::path::PathBuf::from(folder).join("editor.png"))
        .status()
        .map_err(|_| "Window capture failed")?;
    if status.success() {
        Ok(())
    } else {
        Err("Window capture failed".into())
    }
}
