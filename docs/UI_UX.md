# Commercial-grade UI/UX specification

## Design language

Professional neutral silver-blue, not a copy of Acrobat. Native system typography (Segoe UI on Windows, SF system font on macOS), compact density option; 4 px spacing base, 8/12/16/24 spacing, 4–8 px radius, 1 px borders. Semantic tokens light: canvas #E7EDF3, surface #F7F9FC, border #C4D0DC, text #263849, muted #60758A, accent #235E9B. Dark palette must be separately contrast-tested; no simply inverted page colors. Status colors reserved for warnings/errors/success; also labels/icons. Use licensed consistent line icons. Minimum pointer target 32×32 desktop, 44×44 touch. No tiny unreadable toolbar text. Follow system scaling and reduced motion.

## Desktop layout

Top native menu File/Edit/View/Document/Convert/Tools/Window/Help; toolbar context group with open/save/undo/redo/search and active tool actions. Tab strip for docs; close dirty tab confirmation; middle-click close and drag reordering. Left 240px dock: thumbnails, outline, bookmarks, attachments, layers, search, project tree. Main flexible canvas: page/continuous/dual page, source/edit/preview split; drag divider, maximize pane, synchronized scroll toggle. Right 300px dock: tool options, annotations, properties, validation, extracted blocks, conversion settings. Bottom status: file type, pages, zoom, selection, job progress, source state, warnings. Command palette Cmd/Ctrl+Shift+P. Panels collapse; workspace presets saved; no modal for long-running operations. At 1024px collapse docks; on 4K support crisp rendering and multiple monitors. Canvas prioritized over ornamental ribbon.

## Screen contracts

| Screen | Primary tasks | Required states |
|---|---|---|
| Home | recent, pinned, new PDF/MD, open folder, recover | empty, missing file, recovery, privacy clear |
| PDF | render, select text, search, zoom, navigate, annotations | loading tile, password, corrupt, unsupported font, dirty, signed |
| Organize | thumbnails, range selection, drag reorder, rotate/crop, extract/merge | selection count, undo, destination, overwrite warning |
| Markdown | source/WYSIWYG/split, outline, math/table/image editing | dirty, conflict, parser error, missing asset, unsafe HTML |
| Convert | choose output/profile/pages, estimate, job queue, compare source | engine unavailable, downloading model only on consent, partial, failed, cancelled |
| Layout inspector | source overlays by type, order arrows, edit block/cell | confidence unknown, unresolved, review complete |
| Office export | Word flowing/fixed/visual, Excel sheet mapping/locale, PPT visual/editable | unsupported options disabled with explanation; fidelity report |
| OCR | language, page range, deskew, engine, preview | no language/model, password, scanned/native overlap, low confidence |
| Forms | fields panel, fill/author, tab order, validation | locked/signed, malformed field, required missing |
| Security | password, permissions, redaction, signature verification | permanent destructive confirmation, trust unknown, invalid signature |
| Print | pagination, paper/printer, scale, ranges, duplex, n-up/booklet/poster | no printer, offline, unsupported option, preview pending, spool error |
| Compare | two revisions, text/object/visual overlay, diff navigator | alignment unknown, page missing, filter, export |
| Settings | general, appearance, conversion engines, privacy, performance, updates | policy-controlled, restart required, unavailable backend |

## Interaction details

Search: Ctrl/Cmd+F, match count, next/previous, highlight results, current doc vs library. Zoom: Ctrl/Cmd+wheel, +/- and fit width/page, keep cursor anchor. Native text selection and clipboard use original text ranges. Keyboard navigation PageUp/PageDown/Home/End; escape cancels mode; visible focus ring; announce status without stealing focus. Undo Ctrl/Cmd+Z, redo platform standard. Save Ctrl/Cmd+S, Save As Shift modifier; print Ctrl/Cmd+P; open Ctrl/Cmd+O; preferences Cmd+, on macOS. Distinguish window close vs tab close. Windows supports standard Alt menus, macOS global menu and traffic lights. Right-click context menus adapt to selection; commands same as toolbar and accessible by keyboard.

## Editor requirements

Markdown AST round-trip preserves unsupported syntax or shows loss warning before WYSIWYG transformation. Source mode default for precision; WYSIWYG edits semantic blocks, not generated HTML strings. Live preview debounce, incremental render and safe local asset resolver. Table grid supports rectangular selection, keyboard edit, row/column insert, CSV paste and undo; merged tables use HTML. Equation editor with source and rendered preview, syntax errors plus original crop for converted math. Source sync maps page polygon to block ID and Markdown range; reverse mapping survives edits via stable IDs and revision updates. Drag figure assets, caption/alt text, link references. Do not execute diagram scripts or arbitrary embedded HTML. Print preview independent of editor viewport, shows page breaks and overflow.

## Visual QA

Design tokens/component catalog, state screenshots for each screen, viewport 1024×768, 1440×900, 1920×1080, 4K/200%, light/dark/system, long filenames, RTL/mixed scripts, screen reader and keyboard-only. Use native platform screenshot baselines separately to avoid font/render differences. Test context menus, focus after modal dismissal, resize, multi-monitor DPI, unsaved tab close, invalid path, cancellation and recovery. No pixel-only testing in place of functionality. Commercial UX requires observed user testing: open/search/annotate/convert/review/print without training. The 0.3 native shell implements light design tokens, document tabs, Markdown source editing, keyboard page navigation and an adaptive page dock. Platform validation is tracked in the [desktop evidence](evidence/milestone-0.3.md). Accessible split view and math remain later milestones.
