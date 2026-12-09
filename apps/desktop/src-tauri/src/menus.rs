use serde::{Deserialize, Serialize};
use std::sync::LazyLock;
use tauri::{
    menu::{Menu, MenuItem, PredefinedMenuItem as SystemItem, Submenu},
    AppHandle,
};

#[derive(Deserialize, Serialize)]
pub struct Action {
    pub group: &'static str,
    pub id: &'static str,
    pub label: &'static str,
    pub shortcut: Option<&'static str>,
    #[serde(default, skip_serializing)]
    macos_only: bool,
}

pub static ACTIONS: LazyLock<Vec<Action>> = LazyLock::new(|| {
    let mut actions: Vec<Action> = serde_json::from_str(include_str!("../../shared/menu.json"))
        .expect("valid bundled menu catalog");
    actions.retain(|action| !action.macos_only || cfg!(target_os = "macos"));
    actions
});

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
            &SystemItem::services(app, None)?,
            &SystemItem::separator(app)?,
            &SystemItem::hide(app, None)?,
            &SystemItem::hide_others(app, None)?,
            &SystemItem::show_all(app, None)?,
            &SystemItem::separator(app)?,
            &SystemItem::quit(app, None)?,
        ],
    )?)?;
    for actions in ACTIONS.chunk_by(|a, b| a.group == b.group) {
        let group = actions[0].group;
        let submenu = Submenu::new(app, group, true)?;
        if group == "Edit" {
            for item in [
                SystemItem::undo(app, None)?,
                SystemItem::redo(app, None)?,
                SystemItem::separator(app)?,
                SystemItem::cut(app, None)?,
                SystemItem::copy(app, None)?,
                SystemItem::paste(app, None)?,
                SystemItem::select_all(app, None)?,
                SystemItem::separator(app)?,
            ] {
                submenu.append(&item)?;
            }
        }
        if group == "Window" {
            submenu.append(&SystemItem::minimize(app, None)?)?;
            submenu.append(&SystemItem::maximize(app, None)?)?;
            submenu.append(&SystemItem::separator(app)?)?;
        }
        for action in actions {
            if matches!(
                action.id,
                "fit" | "firstPage" | "source" | "html" | "compare" | "sign" | "objects" | "close"
            ) {
                submenu.append(&SystemItem::separator(app)?)?;
            }
            submenu.append(&MenuItem::with_id(
                app,
                action.id,
                action.label,
                false,
                action.shortcut,
            )?)?;
        }
        #[cfg(not(target_os = "macos"))]
        if group == "File" {
            submenu.append(&SystemItem::quit(app, None)?)?;
        }
        #[cfg(target_os = "macos")]
        if group == "View" {
            submenu.append(&SystemItem::separator(app)?)?;
            submenu.append(&SystemItem::fullscreen(app, None)?)?;
        }
        menu.append(&submenu)?;
        #[cfg(target_os = "macos")]
        match group {
            "Window" => {
                submenu.append(&SystemItem::separator(app)?)?;
                submenu.append(&SystemItem::bring_all_to_front(app, None)?)?;
                submenu.set_as_windows_menu_for_nsapp()?;
            }
            "Help" => submenu.set_as_help_menu_for_nsapp()?,
            _ => {}
        }
    }
    Ok(menu)
}
