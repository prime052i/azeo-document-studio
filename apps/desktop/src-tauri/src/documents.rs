use crate::jobs::Job;
use crate::pdf_history::{Edit, History, PdfState};
use crate::viewer::{Viewer, ViewerQuery};
use crate::worker::{private_dir, Grants, Worker};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeSet, HashMap},
    ffi::{OsStr, OsString},
    fs::File,
    io::{self, Read, Write},
    path::{Path, PathBuf},
    sync::{Arc, Mutex},
};
use tempfile::{NamedTempFile, TempDir};

const MAX_PDF: u64 = 50 * 1024 * 1024;
const MAX_VIEW_BYTES: u64 = 2 * 1024 * 1024 * 1024;
const MAX_VIEW_PAGES: usize = 5000;
pub const MAX_MARKDOWN: usize = 2 * 1024 * 1024;
const MAX_TABS: usize = 8;

#[derive(Clone, Copy, Serialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum Kind {
    Pdf,
    Markdown,
}

#[derive(Clone, Copy, Default, PartialEq, Deserialize, Serialize)]
#[serde(rename_all = "kebab-case")]
pub enum ExportProfile {
    #[default]
    Markdown,
    WordSemantic,
    WordFixed,
    ExcelUs,
    ExcelDe,
    Powerpoint,
    Html,
    Epub,
}

impl ExportProfile {
    pub fn format(self) -> (&'static str, &'static str) {
        match self {
            Self::Markdown => ("Markdown package", "zip"),
            Self::Html => ("HTML document", "html"),
            Self::Epub => ("EPUB book", "epub"),
            Self::Powerpoint => ("PowerPoint presentation", "pptx"),
            Self::ExcelUs | Self::ExcelDe => ("Excel workbook", "xlsx"),
            Self::WordSemantic | Self::WordFixed => ("Word document", "docx"),
        }
    }
}

#[derive(Serialize)]
pub struct Opened {
    pub viewer_only: bool,
    pub id: String,
    pub name: String,
    pub kind: Kind,
    pub pages: usize,
    pub layout: bool,
    pub signing: bool,
    pub ocr_languages: Vec<String>,
    pub export_profiles: Vec<ExportProfile>,
    pub text: Option<String>,
}

#[derive(Clone)]
pub struct Document {
    pub name: String,
    pub kind: Kind,
    pub pages: usize,
    pub layout: bool,
    pub signing: bool,
    pub ocr_languages: Vec<String>,
    pub export_profiles: Vec<ExportProfile>,
    pub origin: PathBuf,
    protected_inputs: Arc<BTreeSet<PathBuf>>,
    pub revision: u64,
    pub bytes: u64,
    // Dropping the last handle removes the private snapshot.
    folder: Arc<TempDir>,
    viewer: Arc<Viewer>,
    pub asset_root: Option<Arc<cap_std::fs::Dir>>,
}

#[derive(Default)]
pub struct Documents {
    entries: HashMap<String, Arc<Document>>,
    next: u64,
    next_revision: u64,
    history: HashMap<String, History>,
}

pub type Sessions = Mutex<Documents>;

fn extension(path: &Path) -> String {
    path.extension()
        .and_then(|s| s.to_str())
        .unwrap_or("")
        .to_ascii_lowercase()
}

pub fn markdown_path(path: &Path) -> bool {
    matches!(extension(path).as_str(), "md" | "markdown")
}

pub fn display_name(path: &Path) -> Result<String, String> {
    path.file_name()
        .map(|s| s.to_string_lossy().into_owned())
        .ok_or("Invalid filename".into())
}

impl Documents {
    pub fn insert(&mut self, document: Document, text: Option<String>) -> Result<Opened, String> {
        if self.entries.len() >= MAX_TABS {
            return Err("Close a tab before opening another document (8 maximum).".into());
        }
        self.next += 1;
        let id = self.next.to_string();
        let opened = Opened {
            viewer_only: document.viewer_only(),
            id: id.clone(),
            name: document.name.clone(),
            kind: document.kind,
            pages: document.pages,
            layout: document.layout,
            signing: document.signing,
            ocr_languages: document.ocr_languages.clone(),
            export_profiles: document.export_profiles.clone(),
            text,
        };
        self.entries.insert(id, Arc::new(document));
        Ok(opened)
    }
    pub fn get(&self, id: &str) -> Result<Arc<Document>, String> {
        self.entries
            .get(id)
            .cloned()
            .ok_or("This tab is closed.".into())
    }
    pub fn close(&mut self, id: &str) {
        self.entries.remove(id);
        self.history.remove(id);
    }

    pub fn pdf(&self, id: &str, revision: u64) -> Result<Arc<Document>, String> {
        let doc = self.get(id)?;
        if doc.kind != Kind::Pdf || doc.revision != revision {
            return Err("The PDF changed. Retry with the current view.".into());
        }
        doc.check_processing()?;
        Ok(doc)
    }

    pub fn set_edit(
        &mut self,
        id: &str,
        revision: u64,
        mut next: Document,
    ) -> Result<PdfState, String> {
        let current = self.pdf(id, revision)?;
        let history = self.history.entry(id.to_owned()).or_default();
        self.next_revision += 1;
        next.revision = self.next_revision;
        history.push(&current);
        let state = history.state(&next);
        self.entries.insert(id.to_owned(), Arc::new(next));
        Ok(state)
    }

    pub fn travel(&mut self, id: &str, revision: u64, redo: bool) -> Result<PdfState, String> {
        let current = self.pdf(id, revision)?;
        let history = self.history.get_mut(id).ok_or("No PDF edit history.")?;
        let next = history.travel(&current, redo)?;
        let state = history.state(&next);
        self.entries.insert(id.to_owned(), next);
        Ok(state)
    }

    pub fn save_pdf(
        &mut self,
        id: &str,
        revision: u64,
        path: &Path,
        confirmed: &OutputState,
    ) -> Result<PdfState, String> {
        let current = self.pdf(id, revision)?;
        self.check_destination(path)?;
        let bytes = std::fs::read(current.source()).map_err(|_| "Cannot read edited snapshot.")?;
        save_atomic(path, &bytes, confirmed)?;
        let history = self.history.entry(id.to_owned()).or_default();
        history.saved(revision);
        Ok(history.state(&current))
    }
    pub fn rebind_saved_markdown(&mut self, id: &str, path: PathBuf) {
        if let Some(doc) = self.entries.get_mut(id) {
            if doc.kind == Kind::Markdown {
                let doc = Arc::make_mut(doc);
                doc.name = path
                    .file_name()
                    .unwrap_or_default()
                    .to_string_lossy()
                    .into_owned();
                doc.origin = path.canonicalize().unwrap_or(path);
                doc.asset_root = crate::markdown_assets::root(&doc.origin);
            }
        }
    }

    pub fn check_destination(&self, destination: &Path) -> Result<(), String> {
        if destination.exists() {
            let path = destination
                .canonicalize()
                .map_err(|_| "Cannot resolve the destination.")?;
            if self
                .entries
                .values()
                .any(|d| d.origin == path || d.protected_inputs.contains(&path))
            {
                return Err("Choose a separate file to preserve the open original.".into());
            }
        }
        Ok(())
    }
}

pub fn snapshot(path: &Path, job: &Job) -> Result<(Document, Option<String>), String> {
    let name = display_name(path)?;
    let ext = extension(path);
    let office = matches!(ext.as_str(), "docx" | "xlsx" | "pptx");
    let kind = match ext.as_str() {
        "pdf" => Kind::Pdf,
        "md" | "markdown" | "docx" | "xlsx" | "pptx" => Kind::Markdown,
        _ => return Err("Choose a PDF, Markdown, DOCX, XLSX or PPTX document.".into()),
    };
    let origin = path
        .canonicalize()
        .map_err(|_| "The selected file is unavailable.")?;
    let info = origin
        .metadata()
        .map_err(|_| "Cannot inspect the selected file.")?;
    let limit = if office {
        32 * 1024 * 1024
    } else if kind == Kind::Pdf {
        MAX_VIEW_BYTES
    } else {
        MAX_MARKDOWN as u64
    };
    if !info.is_file() || info.len() > limit {
        return Err(
            "Choose a regular file within the size limit (2 GiB PDF, 32 MiB Office, 2 MiB Markdown).".into(),
        );
    }
    let folder = private_dir("azeo-tab-").map_err(|_| "Cannot create a local session.")?;
    let mut doc = Document {
        name,
        protected_inputs: if kind == Kind::Pdf || office {
            Arc::new(BTreeSet::from([origin.clone()]))
        } else {
            Arc::default()
        },
        origin,
        kind,
        folder: Arc::new(folder),
        viewer: Arc::default(),
        asset_root: None,
        pages: 0,
        layout: false,
        signing: false,
        ocr_languages: Vec::new(),
        export_profiles: Vec::new(),
        revision: 0,
        bytes: info.len(),
    };
    let file = File::open(&doc.origin).map_err(|_| "Cannot open the selected file.")?;
    let mut bounded = file.take(limit + 1);
    let text = if office {
        let mut source = NamedTempFile::new_in(doc.folder.path())
            .map_err(|_| "Cannot allocate Office snapshot.")?;
        let copied = io::copy(&mut bounded, source.as_file_mut())
            .map_err(|_| "Cannot copy Office input.")?;
        if copied > limit {
            return Err("Office input exceeds 32 MiB.".into());
        }
        let bytes = doc.process_source(
            source.path(),
            &format!("import-{ext}"),
            &[OsString::from("0")],
            MAX_MARKDOWN as u64,
            job,
        )?;
        Some(String::from_utf8(bytes).map_err(|_| "Invalid imported Markdown.")?)
    } else if kind == Kind::Markdown {
        doc.asset_root = crate::markdown_assets::root(&doc.origin);
        let mut bytes = Vec::new();
        bounded
            .read_to_end(&mut bytes)
            .map_err(|_| "Cannot read Markdown.")?;
        if bytes.len() > MAX_MARKDOWN {
            return Err("Markdown exceeds 2 MiB.".into());
        }
        Some(String::from_utf8(bytes).map_err(|_| "Markdown must be UTF-8.")?)
    } else {
        {
            let mut copy = File::create(doc.folder.path().join("source.pdf"))
                .map_err(|_| "Cannot store a local snapshot.")?;
            let mut buffer = vec![0; 1024 * 1024];
            doc.bytes = 0;
            loop {
                job.check()?;
                let count = bounded
                    .read(&mut buffer)
                    .map_err(|_| "Cannot read the selected PDF.")?;
                if count == 0 {
                    break;
                }
                doc.bytes += count as u64;
                if doc.bytes > limit {
                    return Err("PDF viewing supports files up to 2 GiB.".into());
                }
                copy.write_all(&buffer[..count])
                    .map_err(|_| "Cannot store the PDF snapshot.")?;
            }
        }
        #[derive(Deserialize)]
        #[serde(deny_unknown_fields)]
        struct Info {
            pages: usize,
            layout: bool,
            #[serde(default)]
            signing: bool,
            #[serde(default)]
            ocr_languages: Vec<String>,
            #[serde(default)]
            export_profiles: Vec<ExportProfile>,
        }
        let bytes = doc.engine("inspect-info", 0, 512, job)?;
        let info: Info =
            serde_json::from_slice(&bytes).map_err(|_| "Invalid PDF adapter capabilities.")?;
        if !(1..=MAX_VIEW_PAGES).contains(&info.pages) {
            return Err("PDF adapter returned an invalid page count.".into());
        }
        doc.pages = info.pages;
        doc.layout = info.layout;
        doc.signing = info.signing;
        doc.ocr_languages = info.ocr_languages;
        doc.export_profiles = info.export_profiles;
        None
    };
    if kind == Kind::Markdown {
        doc.export_profiles = vec![ExportProfile::Html, ExportProfile::Epub];
    }
    Ok((doc, text))
}

impl Document {
    fn viewer_only(&self) -> bool {
        self.kind == Kind::Pdf && (self.pages > 100 || self.bytes > MAX_PDF)
    }

    fn check_processing(&self) -> Result<(), String> {
        if self.viewer_only() {
            return Err(
                "This PDF opens in reading mode. Processing supports up to 100 pages and 50 MiB."
                    .into(),
            );
        }
        Ok(())
    }

    fn engine(
        &self,
        operation: &str,
        index: usize,
        limit: u64,
        job: &Job,
    ) -> Result<Vec<u8>, String> {
        self.engine_args(operation, &[OsString::from(index.to_string())], limit, job)
    }

    pub(crate) fn engine_args(
        &self,
        operation: &str,
        args: &[OsString],
        limit: u64,
        job: &Job,
    ) -> Result<Vec<u8>, String> {
        if self.kind != Kind::Pdf {
            return Err("This command needs a PDF.".into());
        }
        self.process_source(&self.source(), operation, args, limit, job)
    }

    pub(crate) fn process_source(
        &self,
        source: &Path,
        operation: &str,
        args: &[OsString],
        limit: u64,
        job: &Job,
    ) -> Result<Vec<u8>, String> {
        self.process_input(source, operation, args, limit, job, None)
    }

    pub(crate) fn privacy_copy(&self, payload: &[u8], job: &Job) -> Result<Vec<u8>, String> {
        if self.kind != Kind::Pdf || payload.len() > 48 * 1024 {
            return Err("Invalid privacy request.".into());
        }
        self.process_input(
            &self.source(),
            "privacy-copy",
            &[OsString::from("0")],
            96 * 1024 * 1024,
            job,
            Some(payload),
        )
    }

    pub(crate) fn sign_copy(
        &self,
        identity: &Path,
        password: &str,
        job: &Job,
    ) -> Result<Vec<u8>, String> {
        if !self.signing || password.chars().count() > 256 {
            return Err("Signing unavailable or passphrase exceeds its limit.".into());
        }
        self.process_input(
            &self.source(),
            "sign-copy",
            &[identity.into()],
            52 * 1024 * 1024,
            job,
            Some(password.as_bytes()),
        )
    }

    fn process_input(
        &self,
        source: &Path,
        operation: &str,
        args: &[OsString],
        limit: u64,
        job: &Job,
        input: Option<&[u8]>,
    ) -> Result<Vec<u8>, String> {
        if operation != "inspect-info" {
            self.check_processing()?;
        }
        let output = NamedTempFile::new_in(self.folder.path())
            .map_err(|_| "Cannot allocate a local output.")?;
        let mut grants = Grants::read(source);
        grants.output = Some(output.path());
        if matches!(
            operation,
            "edit" | "sign-copy" | "verify-signatures" | "compare"
        ) {
            grants.request = args.first().filter(|arg| *arg != "-").map(Path::new);
            grants.other = args.get(1).filter(|arg| *arg != "-").map(Path::new);
        }
        let argv = [
            OsStr::new("1"),
            OsStr::new(operation),
            source.as_os_str(),
            output.path().as_os_str(),
        ]
        .into_iter()
        .chain(args.iter().map(OsString::as_os_str));
        job.check()?;
        let mut child = Worker::start(grants, argv, input.is_some())?;
        if let Some(bytes) = input {
            child
                .input
                .take()
                .ok_or("Missing private worker channel.")?
                .write_all(bytes)
                .map_err(|_| "Cannot deliver private request.")?;
        }
        let status = child.wait(|| job.check())?;
        if !status.success() {
            return Err(match status.code() {
                Some(3) => "This PDF is password-protected. Open a decrypted copy in Studio.",
                Some(8) => "The PDF exceeds the 50 MiB input limit.",
                Some(9) => "The selected file has no PDF header. Check that the download contains a PDF.",
                Some(10) => "This operation supports PDFs containing 1–100 pages.",
                Some(11) => "The PDF page tree could not be read. Check that the file downloaded completely.",
                Some(13) => "PDF viewing supports files up to 2 GiB.",
                Some(14) => "PDF viewing supports up to 5,000 pages.",
                Some(12) => "PDFium could not read this PDF for the requested operation.",
                Some(4) => "Forms and signed PDFs are read-only in the page editor.",
                Some(7) => "Object edit unavailable. Check the selected occurrence, text and box dimensions.",
                Some(6) => "OCR found no additional text.",
                Some(5) => "This edit cannot preserve all catalog or navigation features.",
                _ if operation == "sign-copy" => "Signing failed. Check the identity, passphrase and unsigned source.",
                _ if operation == "verify-signatures" => "Cannot verify the signature structure or supplied evidence.",
                _ if operation == "catalog" => "This document uses a layer policy outside the editable subset.",
                _ if operation == "privacy-copy" => "Privacy export failed. Check the selected regions, passwords, document features and limits.",
                _ if operation.starts_with("print-") => "Print preparation failed. Check page ranges, supported fonts, interactive forms and document limits.",
                _ if operation.starts_with("import-") => {
                    "Office import failed. Check the file format, active content and size limits."
                }
                _ if operation.starts_with("publish-") => {
                    "Publishing failed. Check the Markdown text and size limits."
                }
                _ => return Err(format!("The PDF worker could not complete {operation} ({}).", status)) ,
            }
            .into());
        }
        let mut bytes = Vec::new();
        output
            .as_file()
            .take(limit + 1)
            .read_to_end(&mut bytes)
            .map_err(|_| "Cannot read the adapter output.")?;
        if bytes.is_empty() || bytes.len() as u64 > limit {
            return Err("The adapter output exceeded its bounds or was empty.".into());
        }
        Ok(bytes)
    }
    fn source(&self) -> PathBuf {
        self.folder.path().join("source.pdf")
    }

    pub fn publish(
        &self,
        draft: &str,
        profile: ExportProfile,
        job: &Job,
    ) -> Result<Vec<u8>, String> {
        let operation = match profile {
            ExportProfile::Html => "publish-html",
            ExportProfile::Epub => "publish-epub",
            _ => return Err("Choose HTML or EPUB.".into()),
        };
        let mut source = NamedTempFile::new_in(self.folder.path())
            .map_err(|_| "Cannot allocate draft snapshot.")?;
        source
            .write_all(draft.as_bytes())
            .map_err(|_| "Cannot store draft for publication.")?;
        self.process_source(
            source.path(),
            operation,
            &[OsString::from("0")],
            16 * 1024 * 1024,
            job,
        )
    }

    pub fn archived(&self) -> Arc<Document> {
        Arc::new(Document {
            viewer: Arc::default(),
            ..self.clone()
        })
    }

    pub fn edited(
        &self,
        edit: Edit,
        other: Option<&Document>,
        job: &Job,
    ) -> Result<Document, String> {
        if other.is_some_and(|d| d.kind != Kind::Pdf) {
            return Err("Select a PDF to merge.".into());
        }
        if let Edit::Ocr { language } = &edit {
            if !self.ocr_languages.contains(language) {
                return Err("The selected OCR language is unavailable.".into());
            }
        }
        let pages = edit.output_pages(self.pages, other.map(|d| d.pages))?;
        let mut request = NamedTempFile::new_in(self.folder.path())
            .map_err(|_| "Cannot allocate edit request.")?;
        serde_json::to_writer(request.as_file_mut(), &edit)
            .map_err(|_| "Cannot write edit request.")?;
        let mut args = vec![OsStr::to_os_string(request.path().as_os_str())];
        let mut protected_inputs = self.protected_inputs.clone();
        if let Some(doc) = other {
            Arc::make_mut(&mut protected_inputs).extend(doc.protected_inputs.iter().cloned());
            doc.check_processing()?;
            args.push(doc.source().into_os_string());
        }
        let bytes = self.engine_args("edit", &args, MAX_PDF, job)?;
        let folder = private_dir("azeo-edit-").map_err(|_| "Cannot allocate edited snapshot.")?;
        std::fs::write(folder.path().join("source.pdf"), &bytes)
            .map_err(|_| "Cannot store edited snapshot.")?;
        Ok(Document {
            protected_inputs,
            pages,
            bytes: bytes.len() as u64,
            folder: Arc::new(folder),
            viewer: Arc::default(),
            ..self.clone()
        })
    }
    pub fn compare(&self, revised: &Document, job: &Job) -> Result<Vec<u8>, String> {
        self.engine_args(
            "compare",
            &[revised.source().into_os_string()],
            128 * 1024,
            job,
        )
    }
    pub fn objects(&self, index: usize, job: &Job) -> Result<Vec<u8>, String> {
        if index >= self.pages {
            return Err("Page is outside this document.".into());
        }
        self.engine("objects", index, 512 * 1024, job)
    }
    pub fn render(&self, index: usize, job: &Job) -> Result<Vec<u8>, String> {
        if index >= self.pages {
            return Err("Page is outside this document.".into());
        }
        self.engine("render", index, 48 * 1024 * 1024, job)
    }
    pub fn view(&self, index: usize, query: ViewerQuery) -> Result<Vec<u8>, String> {
        if index >= self.pages {
            return Err("Page is outside this document.".into());
        }
        self.viewer.read(self.folder.path(), index, query)
    }
    pub fn export(
        &self,
        job: &Job,
        profile: ExportProfile,
        layout: bool,
    ) -> Result<Vec<u8>, String> {
        if layout && !self.layout {
            return Err("The installed PDF adapter does not include the Docling profile.".into());
        }
        let operation = match profile {
            ExportProfile::Markdown if layout => "export-layout",
            ExportProfile::Markdown => "export",
            ExportProfile::Html | ExportProfile::Epub => {
                return Err("Open a Markdown draft to publish.".into())
            }
            ExportProfile::WordFixed => "word-fixed",
            ExportProfile::Powerpoint => "powerpoint",
            ExportProfile::ExcelUs => "excel-us",
            ExportProfile::ExcelDe => "excel-de",
            ExportProfile::WordSemantic => "word-semantic",
        };
        self.engine(operation, 0, 130 * 1024 * 1024, job)
    }
}

#[derive(PartialEq)]
pub struct OutputState(Option<(u64, std::time::SystemTime)>);

impl OutputState {
    pub fn inspect(path: &Path) -> Result<Self, String> {
        match path.symlink_metadata() {
            Ok(meta) if meta.is_file() => Ok(Self(Some((
                meta.len(),
                meta.modified()
                    .map_err(|_| "Cannot inspect output modification time.")?,
            )))),
            Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(Self(None)),
            _ => Err("Choose a regular output file.".into()),
        }
    }
}

pub fn save_atomic(path: &Path, bytes: &[u8], confirmed: &OutputState) -> Result<(), String> {
    let folder = path.parent().ok_or("Invalid destination.")?;
    let mut output =
        NamedTempFile::new_in(folder).map_err(|_| "Cannot write to the selected folder.")?;
    output
        .write_all(bytes)
        .and_then(|_| output.as_file().sync_all())
        .map_err(|_| "Could not complete the output file.")?;
    if &OutputState::inspect(path)? != confirmed {
        return Err("The destination changed. Choose it again.".into());
    }
    if confirmed.0.is_none() {
        output.persist_noclobber(path)
    } else {
        output.persist(path)
    }
    .map_err(|_| "Could not replace the selected output file.")?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn revision_conflicts_history_limits_and_preserved_merge_inputs() {
        let directory = tempfile::tempdir().unwrap();
        let original = directory.path().join("original.pdf");
        let secondary = directory.path().join("secondary.pdf");
        fs::write(&original, b"original").unwrap();
        fs::write(&secondary, b"secondary").unwrap();
        let folder = tempfile::tempdir().unwrap();
        fs::write(folder.path().join("source.pdf"), b"accepted snapshot").unwrap();
        let doc = Document {
            name: "original.pdf".into(),
            kind: Kind::Pdf,
            pages: 1,
            layout: false,
            signing: false,
            ocr_languages: Vec::new(),
            export_profiles: Vec::new(),
            origin: original.canonicalize().unwrap(),
            protected_inputs: Arc::new(BTreeSet::from([secondary.canonicalize().unwrap()])),
            folder: Arc::new(folder),
            viewer: Arc::default(),
            asset_root: None,
            bytes: 50 * 1024 * 1024,
            revision: 0,
        };
        let mut store = Documents::default();
        let id = store.insert(doc.clone(), None).unwrap().id;
        let mut revision = 0;
        for _ in 0..5 {
            revision = store.set_edit(&id, revision, doc.clone()).unwrap().revision;
        }
        assert!(store.set_edit(&id, 0, doc.clone()).is_err());
        assert!(store.check_destination(&secondary).is_err());
        let copy = directory.path().join("copy.pdf");
        assert!(store
            .save_pdf(
                &id,
                revision,
                &original,
                &OutputState::inspect(&original).unwrap()
            )
            .is_err());
        let saved = store
            .save_pdf(&id, revision, &copy, &OutputState::inspect(&copy).unwrap())
            .unwrap();
        assert!(!saved.pdf_dirty);
        assert_eq!(fs::read(&copy).unwrap(), b"accepted snapshot");
        let earlier = store.travel(&id, revision, false).unwrap();
        assert!(earlier.pdf_dirty && earlier.can_redo_pdf);
        let oldest = store.travel(&id, earlier.revision, false).unwrap();
        assert!(!oldest.can_undo_pdf);
        let branch = store.set_edit(&id, oldest.revision, doc).unwrap();
        assert!(!branch.can_redo_pdf);
        assert_eq!(fs::read(original).unwrap(), b"original");
    }

    #[test]
    fn markdown_sessions_preserve_sources_and_limit_tabs() {
        let directory = tempfile::tempdir().unwrap();
        let original = directory.path().join("notes.md");
        fs::write(&original, "A\r\nβ\n").unwrap();
        let mut sessions = Documents::default();
        for _ in 0..MAX_TABS {
            let (doc, text) = snapshot(
                &original,
                &crate::jobs::Jobs::default().submit(None).unwrap(),
            )
            .unwrap();
            assert_eq!(text.as_deref(), Some("A\r\nβ\n"));
            sessions.insert(doc, text).unwrap();
        }
        let (extra, text) = snapshot(
            &original,
            &crate::jobs::Jobs::default().submit(None).unwrap(),
        )
        .unwrap();
        assert!(sessions.insert(extra, text).is_err());
        assert!(sessions.check_destination(&original).is_err());
        let copy = directory.path().join("copy.md");
        sessions.check_destination(&copy).unwrap();
        let state = OutputState::inspect(&copy).unwrap();
        save_atomic(&copy, b"Edited", &state).unwrap();
        sessions.rebind_saved_markdown("1", copy.clone());
        assert_eq!(sessions.get("1").unwrap().name, "copy.md");
        assert!(sessions.check_destination(&copy).is_err());
        sessions.close("1");
        assert!(sessions.get("1").is_err());
        assert_eq!(fs::read_to_string(original).unwrap(), "A\r\nβ\n");
        assert_eq!(fs::read_to_string(copy).unwrap(), "Edited");
    }

    #[test]
    fn changed_destinations_and_invalid_markdown_are_reported() {
        let directory = tempfile::tempdir().unwrap();
        let target = directory.path().join("notes.md");
        let absent = OutputState::inspect(&target).unwrap();
        fs::write(&target, "another writer").unwrap();
        assert!(save_atomic(&target, b"new", &absent).is_err());
        let before = OutputState::inspect(&target).unwrap();
        fs::write(&target, "changed").unwrap();
        assert!(save_atomic(&target, b"new", &before).is_err());
        let confirmed = OutputState::inspect(&target).unwrap();
        save_atomic(&target, b"new", &confirmed).unwrap();
        assert_eq!(fs::read_to_string(&target).unwrap(), "new");
        fs::write(&target, [0xff]).unwrap();
        assert!(snapshot(&target, &crate::jobs::Jobs::default().submit(None).unwrap()).is_err());
    }
}
