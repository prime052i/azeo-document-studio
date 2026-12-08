# Optional native reading-order projection

**Decision.** The Markdown layout profile adds a versioned word and block map plus a reading-order document. The existing native line map has offsets into the original Markdown. Replacing its text with a reordered projection would invalidate those offsets in existing readers. The manifest identifies both outputs. Each inferred block identifies the native words used to assemble it. Each fallback identifies the source lines or page image a reviewer can inspect. [Schema](../schemas/native-layout-1.0.0.json)

The optional adapter uses the local Docling Parse library with word cells enabled and model weights absent. A native worker advertises its profile during inspection. The browser and desktop expose the choice only where the dependency is provisioned. The standard profile continues to use pdfplumber. A model-based full-layout pipeline has separate provisioning, licensing and calibration requirements.

The protocol retains the original inspect/export operations and adds bounded capability inspection and layout export. Build the matching desktop shell and worker together. No persisted document conversion or migration runs on upgrade. Reverting the change and rebuilding restores the previous package writer. [Compatibility and qualification](../evidence/milestone-0.8.md)
