fn main() {
    // Match the workspace capability explicitly on volumes with AppleDouble sidecars.
    let attributes =
        tauri_build::Attributes::new().capabilities_path_pattern("capabilities/main.json");
    tauri_build::try_build(attributes).expect("generate desktop context");
}
