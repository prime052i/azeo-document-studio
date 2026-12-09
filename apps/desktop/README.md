# Native desktop workspace

The Tauri 2 development shell opens up to eight local PDF, Markdown and supported Office documents. Each tab keeps its page, zoom or draft. The File menu and toolbar open native file panels. PDF export calls the same versioned Markdown package adapter as the browser. Markdown Save As writes a separate file. The PDF viewer supports native text selection, document search, thumbnails, outline and tiled detail zoom. Browser preview, Office exports and browser print remain available via the repository's Python entry point.


In Finder, select **Open With → Azeo Document Studio** to open a PDF, Markdown file, Word document (DOCX), Excel workbook (XLSX) or PowerPoint presentation (PPTX). Office files open as Markdown drafts. Exported HTML opens with your usual browser. [Document icons](../../docs/evidence/document-associations.md)

## Desktop workspace

The top bar holds document tabs. Use the icon toolbar for opening, printing, comparing, protecting and exporting a document. In a PDF tab, **Sidebar** shows thumbnails or the outline and **Edit PDF** opens the edit inspector on the right. The canvas resizes when either panel opens. [Mac screenshot](../../docs/evidence/macos-workspace-inspector.png)

On macOS, use the system menu bar for File, Edit, View, Page Layout, Convert, Review, Forms, Protect, Window and Help. For the optional toolbar and export settings, choose **View → Show or hide document tools**. On Windows, choose **Home** in the in-window ribbon. **Convert → Editable Word…** opens a destination picker directly. Right-click a document tab or page thumbnail for its actions. With keyboard focus on either, press Shift+F10 to open its context menu and Escape to close it. **Help → Workspace guide…** opens offline help. [Mac welcome screen](../../docs/evidence/macos-native-menu-welcome.png)

On Windows, click a ribbon category to open it and click it again to fold it away. **Focus view** hides the document tools and PDF side panels for the current tab. Use **View → Toggle Focus view** (⌘⇧J on Mac) or the button beside the tabs. Press **Escape** to return. PDF navigation, Find, zoom, Markdown editing and document status remain available. [Focus view on Mac](../../docs/evidence/macos-focus-view.png)

## Read a large PDF

Use **Open document…** to open a PDF up to 5,000 pages and 2 GiB. Documents above 100 pages or 50 MiB open in reading mode. Enter a page number and choose **Go** to jump directly to that page. **Find** searches the current page in reading mode. Editing, conversion and print preparation support documents up to 100 pages and 50 MiB.

## Build and run

Use an architecture-matched Python 3.10–3.14 virtual environment, stable Rust and Node 22.12 or newer. macOS requires the Apple command-line developer tools and SDK. Windows requires the MSVC C++ build tools, Windows SDK and WebView2 runtime. The Python bundler runs on the target operating system and CPU. The repository's Mac verification used Apple Silicon.

From the repository root with the Python environment activated, run

```sh
python -m pip install -e ".[desktop-build,dev]"
python apps/desktop/engine/build.py
cd apps/desktop
npm ci
npm run desktop
```

The shell embeds its compiled React assets. The PDF adapter is a sibling executable packaged with Python, PDFium and the extraction libraries. The installed app can run offline without a Python installation. Rebuild the adapter after changing the Python conversion code. To build an application bundle on macOS, run `npm run bundle -- --bundles app` from this directory. The CLI prints the output path. Signing for distribution and installer qualification have separate release gates.

## Working with documents

- Use File → Open document or Cmd/Ctrl+O. The app also accepts local filenames as launch arguments.
- Use the tab strip or Ctrl+Tab to switch documents. In the focused tab strip, Left/Right and Home/End move focus and selection. Delete closes the focused tab. Drag a tab to reorder it.
- In the focused PDF canvas, use Page Up/Down and Home/End. Export Markdown package writes a ZIP containing the original PDF, page evidence and the 0.2 source map.
- During an open, edit or Markdown-package export, choose Cancel operation in the status bar to discard the pending result. If a PDF worker fails, the original stays available for retry.
- Use Find or Cmd/Ctrl+F in a PDF to search native text across its pages. Enter and Shift+Enter navigate matches. Choose Outline in the navigation panel for local bookmarks. Detail zoom fetches tiles as you pan.
- Choose Edit PDF to rotate the current page, reorder or extract a page sequence, or append another open PDF. Crop, highlight and note accept a dragged rectangle or numeric percentages. Enter note text before applying. The page preview updates after each successful edit. Use Undo PDF edit, Redo PDF edit or Save edited PDF as. Cmd/Ctrl+S also saves the edited copy. Cropping only changes the visible area.
- In Markdown, use the View selector for Source, Split or Visual. Split pairs the source with a read-only preview. Click a preview block to select its source and use the heading selector to jump within the document. Sync panes links their scroll positions.
- Visual mode edits single-line text directly, including headings and table cells. Edit equation changes LaTeX. Image properties edits the reference and alternative text. Static PNG previews resolve relative to the Markdown file. The source view preserves other formats and raw syntax. Undo and Redo work across view changes within each tab.
- Choose **Print setup** to select Letter or A4, a page range and a sheet layout. **Save print PDF** writes a separate sheet file. On macOS, **System print preview** opens the system panel. For a booklet, print the landscape sheets double-sided with short-edge flipping. [Print exercise](../../docs/evidence/milestone-0.17.md)
- Open a DOCX, XLSX or PPTX to import its text into an unsaved Markdown tab. Choose HTML or EPUB under Publication format and use Export Markdown. Save As writes an editable Markdown copy. [Coverage](../../docs/evidence/milestone-0.16.md)
- Edit Markdown as UTF-8 and use Cmd/Ctrl+S to choose a destination. Open source files are protected. Closing an edited tab or quitting with unsaved work prompts for confirmation. Crash recovery remains a later milestone.

## Verification

Build the adapter and frontend first. Run `cargo test --locked --features custom-protocol` in `src-tauri` for host file and session checks. An opt-in `native-smoke` feature drives a real webview with synthetic documents. The feature exists only in test builds. The manual desktop CI workflow contains the OS-specific commands. [Milestone evidence](../../docs/evidence/milestone-0.3.md) · [Manual workflow](../../.github/workflows/desktop.yml)

## Build the optional Docling profile

In the project environment install `python -m pip install -e ".[desktop-build,layout]"`. From the repository root run `python apps/desktop/engine/build.py --layout` and rebuild the shell. Open a PDF and select **Include reading order**, then export the Markdown package. The checkbox appears when the worker reports the installed provider. The ordinary engine build excludes the optional packages. The layout profile uses local native text and requires no model download. [Verification and supported layouts](../../docs/evidence/milestone-0.8.md)

## Searchable PDF development build

An OCR-enabled worker adds **Edit PDF → Recognize text**. Pick English, French or German, apply, then use Find and **Save edited PDF as…**. The operation supports cancellation and undo. Build with the `ocr` and `desktop-build` extras and `python apps/desktop/engine/build.py --ocr-models /path/to/tessdata`. Add `--layout` when both optional profiles are required. [Model provisioning](../../docs/CONVERSION.md#offline-searchable-pdf)

## Certificate signatures

With Python 3.11 or later, install `python -m pip install -e ".[desktop-build,signing]"` at the repository root. Include `--signing` when running `python apps/desktop/engine/build.py`, then rebuild the shell. Open **Certificates…** to sign an unsigned, form-free PDF with a local PKCS#12 identity, or verify signatures using an optional trust root and certificate revocation list. Verification works offline. Without revocation evidence, the report shows **unknown**. [Scope and verification](../../docs/evidence/milestone-0.21.md)

## macOS virtual PDF printer

The macOS bundle includes a per-user CUPS capture service. After copying the bundle to Applications, install the queue from your own login session with the following command.

```sh
python3 "/Applications/Azeo Document Studio.app/Contents/Resources/printer/manage.py" install
```

Choose **Azeo Studio PDF** in the system print panel. PDFs arrive in **~/Library/Application Support/Azeo Document Studio/Print Inbox**. The service checks for jobs every ten seconds. It saves a private file for each submitted PDF document and releases the held job after delivery. Use one copy and one page per sheet. Compose page ranges or booklet layouts in Studio's print setup before submission. The helper also recovers immediately completed jobs from local CUPS retention. Keep the login session and helper active while printing. Check the inbox for a job-specific notice if delivery fails.

To uninstall, run the same command with `remove` before moving the application to Trash. Existing captured PDFs stay in your inbox. [Platform evidence](../../docs/evidence/milestone-0.25.md)

## Advanced PDF edits

Under **Edit PDF → Edit page objects**, select an isolated text run and enable **Reflow in box** to wrap replacement text in the selected rectangle. Percentages are relative to the displayed crop. The original font and size are preserved. The editor accepts ASCII words separated by single spaces and explicit line breaks. It rejects overflow. To move or resize a supported painted rectangle, select it from the same menu and enter the new bounds.

**Edit PDF → Layers and form type** shows supported optional-content groups. A checkbox changes the default visibility in the saved copy. Use undo or redo to review a change and **Save edited PDF as…** to keep it. Complex layer policies and XFA editing remain outside the supported profile. [Fidelity evidence](../../docs/evidence/milestone-0.26.md)
