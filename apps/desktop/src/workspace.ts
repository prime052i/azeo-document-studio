import { Channel, invoke } from "@tauri-apps/api/core";

import type { SignatureReport } from "./CertificatePanel";
import type { PrivacyAction } from "./PrivacyPanel";
import type { EditTool } from "./PdfEditBar";
import type { EditableObject } from "./PdfObjectEditor";
import type { PrintSettings, PrintDestination } from "./PrintPanel";
import type { PdfEdit, PdfState } from "./pdfEdits";
import type { MarkdownHistory } from "./markdownModel";

export const editTools = ["objects","ocr","rotate","crop","arrange","merge","layers","highlight","note","review","form"] as const satisfies readonly EditTool[];
export type ViewerCommand = "find" | "sidebar" | "thumbnails" | "outline" | "goToPage";
export type ActionId = EditTool | ExportProfile | ViewerCommand | "open" | "save" | "export" | "print" | "close"
  | "previousTab" | "nextTab" | "undoDocument" | "redoDocument" | "fit" | "width" | "actual"
  | "firstPage" | "previousPage" | "nextPage" | "lastPage" | "source" | "split" | "visual"
  | "documentTools" | "focusView" | "compare" | "sign" | "verify" | "redact" | "encrypt" | "guide";
export type Action = { id: ActionId; group: string; label: string; shortcut: string | null };
export type ExportProfile = "markdown" | "word-fixed" | "word-semantic" | "excel-us" | "excel-de" | "powerpoint" | "html" | "epub";
export type Opened = { id: string; name: string; kind: "pdf" | "markdown"; pages: number; viewer_only: boolean; layout: boolean; signing: boolean; ocr_languages: string[]; export_profiles: ExportProfile[]; text: string | null };
export type Tab = Opened & PdfState & { focusView:boolean; editTool: EditTool; editingPdf:boolean; draft: string; page: number; zoom: string; editorMode: "source" | "split" | "visual"; history: MarkdownHistory; assetRevision: number };

export type PageChange = {
  before: number | null; after: number | null; status: string;
  text_changed: boolean | null; visual_changed: boolean | null; size_changed: boolean | null;
};
export type JobNotice = (id: number | null) => void;

async function documentJob<T>(command: string, args: Record<string, unknown>, notice: JobNotice): Promise<T> {
  const onJob = new Channel<number>();
  onJob.onmessage = notice;
  try {
    return await invoke<T>(command, { ...args, onJob });
  } finally {
    onJob.onmessage = () => {};
    notice(null);
  }
}

export const desktop = {
  ready: () => invoke<Action[]>("workspace_ready"),
  enable: (enabled: ActionId[]) => invoke<void>("enable_actions", { enabled }),
  open: (notice: JobNotice) => documentJob<Opened | null>("open_document", {}, notice),
  pending: (notice: JobNotice) => documentJob<Opened | null>("open_pending", {}, notice),
  fields: async (id:string, revision:number): Promise<{name:string;value:string;page:number;max_length:number;required:boolean}[]> => {
    const data=await invoke<ArrayBuffer>("form_fields",{id,revision});
    return JSON.parse(new TextDecoder().decode(data));
  },
  layers: async (id: string, revision: number): Promise<{xfa:boolean;message:string;layers:{id:string;name:string;visible:boolean}[]}> => {
    const bytes = await invoke<ArrayBuffer>("inspect_catalog",{id,revision,section:"layers"});
    return JSON.parse(new TextDecoder().decode(bytes));
  },
  objects: async (id: string, revision: number, index: number): Promise<EditableObject[]> => {
    const bytes = await invoke<ArrayBuffer>("editable_objects", {id,revision,index});
    return JSON.parse(new TextDecoder().decode(bytes));
  },
  render: (id: string, index: number) => invoke<ArrayBuffer>("render_page", { id, index }),
  editPdf: (id:string, revision:number, edit:PdfEdit, additional:string | undefined, notice: JobNotice) => documentJob<PdfState>("edit_pdf", {id,revision,edit,additional:additional ?? null}, notice),
  pdfHistory: (id:string, revision:number, redo:boolean) => invoke<PdfState>("pdf_history",{id,revision,redo}),
  savePdfCopy: (id:string, revision:number) => invoke<{name:string;state:PdfState} | null>("save_pdf_copy",{id,revision}),
  image: (id: string, relative: string) => invoke<ArrayBuffer>("markdown_image", { id, relative }),
  save: (id: string, text: string | null, notice: JobNotice, layout = false, profile: ExportProfile = "markdown") => documentJob<string | null>("save_document", { id, text, layout, profile }, notice),
  verify: (tab: Tab, root: boolean, crl: boolean, notice: JobNotice) =>
    documentJob<SignatureReport[] | null>("verify_signatures", {id: tab.id, revision: tab.revision, root, crl}, notice),
  compare: async (tab: Tab, other: Tab, notice: JobNotice): Promise<PageChange[]> => {
    const data = await documentJob<ArrayBuffer>("compare_pdf", {
      id:tab.id, revision:tab.revision, other:other.id, otherRevision:other.revision,
    }, notice);
    return JSON.parse(new TextDecoder().decode(data));
  },
  privacy: (tab:Tab, action:PrivacyAction, notice: JobNotice) => documentJob<string|null>("privacy_copy",{id:tab.id,revision:tab.revision,action},notice),
  print: (tab: Tab, settings: PrintSettings, destination: PrintDestination, notice: JobNotice) =>
    documentJob<string | null>("print_document", {id: tab.id, request: {settings, destination, revision: tab.revision,
      draft: tab.kind === "markdown" ? tab.draft : null}}, notice),
  cancel: (id: number) => invoke<boolean>("cancel_job", { id }),
  close: (id: string) => invoke<void>("close_document", { id }),
  discard: () => invoke<boolean>("confirm_discard"),
  quit: () => invoke<void>("leave_workspace"),
};

export function dirty(tab: Tab) {
  return tab.kind === "pdf" ? tab.pdfDirty : tab.draft !== tab.text;
}

export function available(tabs: Tab[], active: Tab | undefined, busy: boolean): ActionId[] {
  if (busy) return [];
  const ids: ActionId[] = ["guide"];
  if (tabs.length < 8) ids.push("open");
  if (tabs.length > 1) ids.push("previousTab", "nextTab");
  if (!active) return ids;
  ids.push("close", "focusView", "documentTools");
  if (active.kind === "markdown") {
    ids.push("save", "export", "print", "source", "split", "visual", "html", "epub");
    if (active.history.canUndo) ids.push("undoDocument");
    if (active.history.canRedo) ids.push("redoDocument");
    return ids;
  }
  ids.push("find", "goToPage", "sidebar", "thumbnails", "outline", "fit", "width", "actual");
  if (active.page > 0) ids.push("previousPage", "firstPage");
  if (active.page + 1 < active.pages) ids.push("nextPage", "lastPage");
  if (active.viewer_only) return ids;
  ids.push("print", "export", "markdown", ...active.export_profiles, "redact", "encrypt");
  const secondPdf = tabs.some(t => t.id !== active.id && t.kind === "pdf" && !t.viewer_only);
  ids.push(...editTools.filter(tool => (tool !== "ocr" || active.ocr_languages.length > 0) && (tool !== "merge" || secondPdf)));
  if (secondPdf) ids.push("compare");
  if (active.signing) ids.push("sign", "verify");
  if (active.pdfDirty) ids.push("save");
  if (active.canUndoPdf) ids.push("undoDocument");
  if (active.canRedoPdf) ids.push("redoDocument");
  return ids;
}
