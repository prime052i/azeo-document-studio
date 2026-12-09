fn main() {
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("macos") {
        println!("cargo:rerun-if-changed=src/print_macos.m");
        cc::Build::new()
            .file("src/print_macos.m")
            .flag("-fobjc-arc")
            .compile("azeo_print");
        println!("cargo:rustc-link-lib=framework=PDFKit");
        println!("cargo:rustc-link-lib=framework=AppKit");
    }
    // Load named capabilities and exclude AppleDouble sidecars on external volumes.
    let attributes =
        tauri_build::Attributes::new().capabilities_path_pattern("capabilities/[a-z]*.json");
    tauri_build::try_build(attributes).expect("generate desktop context");
}
