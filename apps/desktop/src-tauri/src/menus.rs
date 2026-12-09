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
    #[serde(skip)]
    pub submenu: Option<&'static str>,
    #[serde(skip)]
    section: usize,
}

#[cfg(target_os = "macos")]
fn macos_actions(actions: Vec<Action>) -> Vec<Action> {
    #[derive(Deserialize)]
    struct Group {
        group: &'static str,
        sections: Vec<Section>,
    }
    #[derive(Deserialize)]
    struct Section {
        submenu: Option<&'static str>,
        items: Vec<Item>,
    }
    #[derive(Deserialize)]
    struct Item {
        id: &'static str,
        label: &'static str,
        shortcut: Option<&'static str>,
    }
    let groups: Vec<Group> = serde_json::from_str(include_str!("../../shared/menu-macos.json"))
        .expect("valid bundled Mac menu layout");
    let mut catalog: std::collections::HashMap<_, _> = actions
        .into_iter()
        .map(|action| (action.id, action))
        .collect();
    let mut ordered = Vec::with_capacity(catalog.len());
    for group in groups {
        for (index, section) in group.sections.into_iter().enumerate() {
            for item in section.items {
                let mut action = catalog
                    .remove(item.id)
                    .expect("unique known Mac menu command");
                action.group = group.group;
                action.section = index;
                action.submenu = section.submenu;
                action.label = item.label;
                action.shortcut = item.shortcut.or(action.shortcut);
                ordered.push(action);
            }
        }
    }
    assert!(catalog.is_empty(), "unplaced Mac menu command");
    ordered
}

pub static ACTIONS: LazyLock<Vec<Action>> = LazyLock::new(|| {
    let mut actions: Vec<Action> = serde_json::from_str(include_str!("../../shared/menu.json"))
        .expect("valid bundled menu catalog");
    actions.retain(|action| !action.macos_only || cfg!(target_os = "macos"));
    #[cfg(target_os = "macos")]
    let actions = macos_actions(actions);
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
        for section in actions.chunk_by(|a, b| a.section == b.section) {
            if section[0].section > 0 {
                submenu.append(&SystemItem::separator(app)?)?;
            }
            let nested = section[0]
                .submenu
                .map(|title| Submenu::new(app, title, true))
                .transpose()?;
            let parent = nested.as_ref().unwrap_or(&submenu);
            for action in section {
                #[cfg(not(target_os = "macos"))]
                if matches!(
                    action.id,
                    "fit"
                        | "firstPage"
                        | "source"
                        | "html"
                        | "compare"
                        | "sign"
                        | "objects"
                        | "close"
                ) {
                    parent.append(&SystemItem::separator(app)?)?;
                }
                parent.append(&MenuItem::with_id(
                    app,
                    action.id,
                    action.label,
                    false,
                    action.shortcut,
                )?)?;
            }
            if let Some(nested) = nested {
                submenu.append(&nested)?;
            }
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
