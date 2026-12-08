//! Resolve inline PNGs relative to the directory handle of the opened Markdown file.
use cap_std::fs::{Dir, OpenOptions};
use std::{
    ffi::OsStr,
    io::{Cursor, Read},
    path::{Component, Path},
    sync::Arc,
};

const MAX_BYTES: u64 = 8 * 1024 * 1024;
const MAX_PIXELS: u64 = 4_000_000;

pub fn root(path: &Path) -> Option<Arc<Dir>> {
    Dir::open_ambient_dir(path.parent()?, cap_std::ambient_authority())
        .ok()
        .map(Arc::new)
}

fn portable_name(name: &OsStr) -> bool {
    let Some(name) = name.to_str() else {
        return false;
    };
    let stem = name
        .split('.')
        .next()
        .unwrap_or("")
        .trim_end()
        .to_ascii_uppercase();
    let reserved = matches!(
        stem.as_str(),
        "CON" | "PRN" | "AUX" | "NUL" | "CONIN$" | "CONOUT$"
    ) || stem
        .strip_prefix("COM")
        .or_else(|| stem.strip_prefix("LPT"))
        .is_some_and(|n| {
            matches!(
                n,
                "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9" | "¹" | "²" | "³"
            )
        });
    !reserved && !name.ends_with([' ', '.'])
}

fn local_png(value: &str) -> bool {
    let path = Path::new(value);
    !value.is_empty()
        && value.len() <= 2048
        && !value.chars().any(|c| c.is_control() || ":\\?#".contains(c))
        && path.components().all(|c| match c {
            Component::CurDir => true,
            Component::Normal(n) => portable_name(n),
            _ => false,
        })
        && path
            .extension()
            .and_then(OsStr::to_str)
            .is_some_and(|ext| ext.eq_ignore_ascii_case("png"))
}

pub fn read(root: &Dir, value: &str) -> Result<Vec<u8>, String> {
    if !local_png(value) {
        return Err("Preview supports relative PNG files inside the document folder.".into());
    }
    let mut options = OpenOptions::new();
    options.read(true);
    #[cfg(unix)]
    {
        use cap_std::fs::OpenOptionsExt;
        options.custom_flags(libc::O_NONBLOCK);
    }
    let file = root
        .open_with(value, &options)
        .map_err(|_| "Image is missing or outside the document folder.")?;
    let metadata = file.metadata().map_err(|_| "Cannot inspect the image.")?;
    if !metadata.is_file() || metadata.len() > MAX_BYTES {
        return Err("Choose a PNG file of at most 8 MiB.".into());
    }
    let mut bytes = Vec::new();
    file.take(MAX_BYTES + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "Cannot read the image.")?;
    if bytes.len() as u64 > MAX_BYTES {
        return Err("Image exceeds 8 MiB.".into());
    }

    // Return only verified image pixels. Ancillary chunks and embedded metadata stay local.
    let mut decoder = png::Decoder::new(Cursor::new(bytes));
    decoder.set_limits(png::Limits {
        bytes: 32 * 1024 * 1024,
    });
    decoder.set_transformations(png::Transformations::normalize_to_color8());
    let mut reader = decoder.read_info().map_err(|_| "Invalid PNG image.")?;
    let info = reader.info();
    if u64::from(info.width) * u64::from(info.height) > MAX_PIXELS
        || info.animation_control.is_some()
    {
        return Err("Preview supports static PNG images up to four megapixels.".into());
    }
    let size = reader
        .output_buffer_size()
        .filter(|n| *n <= (MAX_PIXELS * 4) as usize)
        .ok_or("Image exceeds decode limits.")?;
    let mut pixels = vec![0; size];
    let frame = reader
        .next_frame(&mut pixels)
        .map_err(|_| "Invalid PNG pixels.")?;
    let mut output = Vec::new();
    let mut encoder = png::Encoder::new(&mut output, frame.width, frame.height);
    encoder.set_color(frame.color_type);
    encoder.set_depth(frame.bit_depth);
    let mut writer = encoder
        .write_header()
        .map_err(|_| "Cannot create the image preview.")?;
    writer
        .write_image_data(&pixels[..frame.buffer_size()])
        .map_err(|_| "Cannot encode the image preview.")?;
    writer
        .finish()
        .map_err(|_| "Cannot finish the image preview.")?;
    Ok(output)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;
    #[test]
    fn only_decoded_images_beneath_document_are_read() {
        let dir = tempfile::tempdir().unwrap();
        let base = dir.path().join("project");
        fs::create_dir(&base).unwrap();
        let root = root(&base.join("notes.md")).unwrap();
        let content = include_bytes!("../icons/icon.png");
        fs::write(base.join("plot.png"), content).unwrap();
        fs::write(dir.path().join("outside.png"), content).unwrap();
        fs::write(base.join("invalid.png"), b"not an image").unwrap();
        assert!(read(&root, "./plot.png").unwrap().starts_with(b"\x89PNG"));
        assert!(!local_png("COM1.png"));
        assert!(!local_png("NUL/example.png"));
        for invalid in [
            "../outside.png",
            "/tmp/pic.png",
            "https://example.invalid/a.png",
            "file:///a.png",
            "C:\\a.png",
            "invalid.png",
            "absent.png",
            "a.svg",
        ] {
            assert!(read(&root, invalid).is_err());
        }
        #[cfg(unix)]
        {
            std::os::unix::fs::symlink(dir.path().join("outside.png"), base.join("link.png"))
                .unwrap();
            assert!(read(&root, "link.png").is_err());
        }
    }
}
