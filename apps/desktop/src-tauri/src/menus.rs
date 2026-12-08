use serde::Serialize;
use tauri::{
    menu::{Menu, MenuItem, PredefinedMenuItem as SystemItem, Submenu},
    AppHandle,
};

#[derive(Serialize)]
pub struct Action {
    pub id: &'static str,
    pub label: &'static str,
    pub shortcut: &'static str,
}

pub const ACTIONS: &[Action] = &[
    Action {
        id: "open",
        label: "Open document…",
        shortcut: "CmdOrCtrl+O",
    },
    Action {
        id: "save",
        label: "Save Markdown as…",
        shortcut: "CmdOrCtrl+S",
    },
    Action {
        id: "export",
        label: "Export Markdown package…",
        shortcut: "CmdOrCtrl+Shift+E",
    },
    Action {
        id: "close",
        label: "Close tab",
        shortcut: "CmdOrCtrl+W",
    },
    Action {
        id: "previousTab",
        label: "Previous tab",
        shortcut: "Ctrl+Shift+Tab",
    },
    Action {
        id: "nextTab",
        label: "Next tab",
        shortcut: "Ctrl+Tab",
    },
];

pub fn build(app: &AppHandle) -> tauri::Result<Menu<tauri::Wry>> {
    let menu = Menu::new(app)?;
    #[cfg(target_os = "macos")]
    menu.append(&Submenu::with_items(
        app,
        "Azeo Document Studio",
        true,
        &[
            &SystemItem::about(app, None, None)?,
            &SystemItem::separator(app)?,
            &SystemItem::hide(app, None)?,
            &SystemItem::quit(app, None)?,
        ],
    )?)?;
    let file = Submenu::new(app, "File", true)?;
    let view = Submenu::new(app, "View", true)?;
    for action in ACTIONS {
        let item = MenuItem::with_id(
            app,
            action.id,
            action.label,
            action.id == "open",
            Some(action.shortcut),
        )?;
        if matches!(action.id, "previousTab" | "nextTab") {
            view.append(&item)?;
        } else {
            file.append(&item)?;
        }
    }
    #[cfg(not(target_os = "macos"))]
    file.append(&SystemItem::quit(app, None)?)?;
    menu.append(&file)?;
    menu.append(&Submenu::with_items(
        app,
        "Edit",
        true,
        &[
            &SystemItem::undo(app, None)?,
            &SystemItem::redo(app, None)?,
            &SystemItem::separator(app)?,
            &SystemItem::cut(app, None)?,
            &SystemItem::copy(app, None)?,
            &SystemItem::paste(app, None)?,
            &SystemItem::select_all(app, None)?,
        ],
    )?)?;
    menu.append(&view)?;
    Ok(menu)
}
