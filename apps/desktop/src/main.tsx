import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { listen } from "@tauri-apps/api/event";
import { available, desktop, dirty, editTools, type ViewerCommand, type Action, type ActionId, type ExportProfile, type Opened, type Tab } from "./workspace";
import type { PdfOperation } from "./pdfEdits";
import { MarkdownHistory } from "./markdownModel";
import { MarkdownEditor } from "./MarkdownEditor";
import { ViewerData } from "./viewerData";
import { ComparePanel } from "./ComparePanel";
import { CertificatePanel } from "./CertificatePanel";
import { PrivacyPanel, type PrivacyAction } from "./PrivacyPanel";
import { PrintPanel, type PrintSettings, type PrintDestination } from "./PrintPanel";
import { PdfView } from "./PdfView";
import { ToolIcon } from "./ToolIcon";
import { DocumentMenu, menuAnchor, type MenuAnchor, type MenuTrigger } from "./DocumentMenu";
import { CommandRibbon, WorkspaceGuide } from "./CommandRibbon";
import "./style.css";

function Workspace() {
  const [showDocumentTools, setShowDocumentTools] = useState(false);
  const [tabs, setTabs] = useState<Tab[]>([]);
  const [activeId, activate] = useState("");
  const [compareOpen, setCompareOpen] = useState(false);
  const [certificateMode, setCertificateMode] = useState<"sign" | "verify" | null>(null);
  const [privacyMode, setPrivacyMode] = useState<"redact" | "encrypt" | null>(null);
  const [context, setContext] = useState<{anchor:MenuAnchor; id:string; items:ActionId[]} | null>(null);
  const [guideOpen, setGuideOpen] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const viewerCommand = useRef<((command: ViewerCommand) => void) | null>(null);
  const [printOpen, setPrintOpen] = useState(false);
  const [publication, setPublication] = useState<"html" | "epub">("html");
  const [pdfExport,setPdfExport] = useState<ExportProfile>("markdown");
  const [layoutExport, setLayoutExport] = useState(false);
  const [actions, setActions] = useState<Action[]>([]);
  const [jobId, setJobId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("Ready");
  const [error, setError] = useState("");
  const locked = useRef(false);
  const pendingFocus = useRef<{id:string; area:"tab" | "document"} | null>(null);
  const hasPending = useRef(false);
  const quitPending = useRef(false);
  const [viewerData] = useState(() => new ViewerData());
  const drag = useRef("");
  const active = tabs.find(tab => tab.id === activeId);
  const macMenus = actions.some(action => action.id === "documentTools");
  const showHeader = actions.length > 0 && (!macMenus || tabs.length > 1);
  const windowTitle = active ? active.name + (dirty(active) ? " — Edited" : "") : "Azeo Document Studio";
  useEffect(() => {
    if (macMenus) getCurrentWindow().setTitle(windowTitle).catch(failure => setError(String(failure)));
  }, [macMenus, windowTitle]);
  const enabled = available(tabs, active, busy || modalOpen);
  useEffect(() => {
    const observer = new MutationObserver(() => setModalOpen(Boolean(document.querySelector("dialog[open]"))));
    observer.observe(document.body, {subtree:true, childList:true, attributes:true, attributeFilter:["open"]});
    return () => observer.disconnect();
  }, []);
  const enabledKey = enabled.join(",");
  const dispatch = useRef<(id: ActionId | "quit" | "pending", target?: Tab) => void>(() => {});
  const name = (id: ActionId) => actions.find(a => a.id === id)?.label ?? "";
  const change = (id: string, patch: Partial<Tab>) =>
    setTabs(current => current.map(tab => tab.id === id ? { ...tab, ...patch } : tab));

  function contextMenu(event: MenuTrigger, tab: Tab, page?: number) {
    if (busy) return;
    const anchor = menuAnchor(event);
    if (!anchor) return;
    activate(tab.id);
    if (page !== undefined) change(tab.id, {page});
    const items: ActionId[] = page === undefined ? ["save", "export", "print", "close"] :
      ["width", "fit", "rotate", "crop", "highlight", "note"];
    setContext({anchor, id:tab.id, items});
  }
  function focusTab(id: string, area: "tab" | "document" = "tab") {
    pendingFocus.current = {id, area};
    activate(id);
  }
  useLayoutEffect(() => {
    if (pendingFocus.current?.id === activeId) {
      const element = pendingFocus.current.area === "document"
        ? (document.querySelector<HTMLElement>("#document-panel .paper-area, #document-panel #source, #document-panel .md-editable") ??
          document.querySelector<HTMLElement>("#document-panel .md-preview"))
        : document.getElementById("tab-" + activeId);
      element?.focus({preventScroll:true});
      pendingFocus.current = null;
    }
  }, [activeId, tabs]);
  function add(opened: Opened) {
    const imported = opened.kind === "markdown" && /\.(docx|xlsx|pptx)$/i.test(opened.name);
    const tab: Tab = { ...opened, text: imported ? null : opened.text, draft: opened.text ?? "", page: 0, zoom: "fit", editorMode:"source", history:new MarkdownHistory(), assetRevision:0, revision:0, pdfDirty:false, canUndoPdf:false, canRedoPdf:false, editTool:"rotate", editingPdf:false, focusView:false };
    setTabs(current => [...current, tab]); focusTab(tab.id, "document");
    setStatus(imported ? "Imported " + tab.name + " as Markdown" : "Opened " + tab.name);
  }
  function reportFailure(failure: unknown, label: string) {
    if (String(failure) === "Document operation cancelled.") setStatus("Operation cancelled");
    else if (String(failure) === "OCR found no additional text.") setStatus(String(failure));
    else { setError(String(failure)); setStatus(label); }
  }
  async function cancelJob(id: number) {
    try {
      await desktop.cancel(id);
    } catch (failure) { setError(String(failure)); }
  }
  function unlock() {
    locked.current = false; setBusy(false);
    if (quitPending.current) { quitPending.current = false; setTimeout(() => dispatch.current("quit"), 0); }
    else if (hasPending.current) { hasPending.current = false; setTimeout(() => dispatch.current("pending"), 0); }
  }
  async function savePrivacy(action:PrivacyAction) {
    if(!active || locked.current)return;
    locked.current=true;setBusy(true);setPrivacyMode(null);setCertificateMode(null);setError("");setStatus("Preparing PDF copy…");
    try {const saved=await desktop.privacy(active,action,setJobId);setStatus(saved?"Saved "+saved:"Save cancelled");}
    catch(failure){reportFailure(failure,"Privacy export failed");} finally {unlock();}
  }
  async function preparePrint(settings: PrintSettings, destination: PrintDestination) {
    if (!active || locked.current) return;
    locked.current = true; setBusy(true); setPrintOpen(false); setError(""); setStatus("Preparing print sheets…");
    try { setStatus(await desktop.print(active, settings, destination, setJobId) ?? "Save cancelled"); }
    catch (failure) { reportFailure(failure,"Print operation failed"); }
    finally { unlock(); }
  }
  async function pdfOperation(target:Tab, op:PdfOperation) {
    if (locked.current) return;
    locked.current = true; setBusy(true); setError("");
    try {
      if (op.action === "save") {
        const saved = await desktop.savePdfCopy(target.id,target.revision);
        if (saved) change(target.id,saved.state);
        setStatus(saved ? "Saved " + saved.name : "Save cancelled");
        return;
      }
      setStatus(op.action === "edit" && op.edit.kind === "ocr" ? "Recognizing text…" : "Updating PDF…");
      const state = op.action === "history" ? await desktop.pdfHistory(target.id,target.revision,op.redo) :
        await desktop.editPdf(target.id,target.revision,op.edit,op.additional,setJobId);
      viewerData.clear(target.id);
      change(target.id,{...state,page:Math.min(state.pages-1,target.page)});
      setStatus(op.action === "history" ? (op.redo ? "Redid PDF edit" : "Undid PDF edit") : "Applied PDF edit");
    } catch (failure) { reportFailure(failure, "PDF operation failed"); }
    finally { unlock(); }
  }
  async function run(id: ActionId | "quit" | "pending", target = active) {
    if (locked.current) {
      if (id === "pending") hasPending.current = true;
      if (id === "quit") quitPending.current = true;
      return;
    }
    if (id !== "quit" && document.querySelector("dialog[open]")) {
      if (id === "pending") hasPending.current = true;
      return;
    }
    if (id !== "pending" && id !== "quit" && !available(tabs, target, false).includes(id)) return;
    setContext(null);
    if (id === "guide") { setGuideOpen(true); return; }
    let directProfile: ExportProfile | undefined;
    if (target) {
      const tool = editTools.find(tool => tool === id);
      if (tool) { change(target.id, {focusView:false, editingPdf:true, editTool:tool}); return; }
      switch (id) {
        case "documentTools":
          if (target.focusView) change(target.id, {focusView:false});
          setShowDocumentTools(shown => target.focusView || !shown); return;
        case "focusView":
          pendingFocus.current = {id:target.id, area:"document"};
          change(target.id, {focusView:!target.focusView}); return;
        case "sidebar": case "thumbnails": case "outline":
          if (target.focusView) change(target.id, {focusView:false});
          viewerCommand.current?.(id); return;
        case "find": case "goToPage":
          viewerCommand.current?.(id); return;
        case "fit": case "width": case "actual": change(target.id, {zoom:id}); return;
        case "firstPage": change(target.id, {page:0}); return;
        case "lastPage": change(target.id, {page:target.pages-1}); return;
        case "previousPage": change(target.id, {page:target.page-1}); return;
        case "nextPage": change(target.id, {page:target.page+1}); return;
        case "source": case "split": case "visual": change(target.id, {editorMode:id}); return;
        case "undoDocument": case "redoDocument":
          if (target.kind === "pdf") await pdfOperation(target,{action:"history",redo:id === "redoDocument"});
          else change(target.id,{draft:target.history.move(target.draft, id === "redoDocument")});
          return;
        case "compare": setCompareOpen(true); return;
        case "redact": case "encrypt": setPrivacyMode(id); return;
        case "sign": case "verify": setCertificateMode(id); return;
        case "print": setPrintOpen(true); return;
        case "word-fixed": case "word-semantic": case "excel-us": case "excel-de": case "powerpoint":
        case "markdown": case "html": case "epub":
          directProfile = id; id = "export"; break;
      }
    }
    if (id === "save" && target?.kind === "pdf") {
      await pdfOperation(target,{action:"save"});
      return;
    }
    if (id === "previousTab" || id === "nextTab") {
      if (tabs.length > 1) {
        const next = (tabs.findIndex(t => t.id === activeId) + (id === "nextTab" ? 1 : -1) + tabs.length) % tabs.length;
        focusTab(tabs[next].id);
      }
      return;
    }
    locked.current = true; setBusy(true); setError("");
    try {
      if (id === "quit") {
        if (!tabs.some(dirty) || await desktop.discard()) await desktop.quit();
      } else if (id === "pending") {
        for (let i = 0; i < 8; i++) {
          try {
            const doc = await desktop.pending(setJobId);
            if (!doc) break;
            add(doc);
          } catch (failure) { reportFailure(failure, "Open failed"); }
        }
      } else if (id === "open") {
        setStatus("Opening document…");
        const doc = await desktop.open(setJobId);
        if (doc) add(doc); else setStatus("Open cancelled");
      } else if (target && id === "close") {
        if (dirty(target) && !await desktop.discard()) return;
        await desktop.close(target.id);
        viewerData.clear(target.id);
        const remaining = tabs.filter(t => t.id !== target.id);
        setTabs(remaining);
        if (target.id === activeId) {
          const next = remaining[Math.min(tabs.indexOf(target), remaining.length - 1)];
          if (next) focusTab(next.id, macMenus && remaining.length === 1 ? "document" : "tab");
          else { activate(""); requestAnimationFrame(() => document.getElementById("open-document")?.focus()); }
        }
        setStatus("Closed " + target.name);
      } else if (target && (id === "save" || id === "export")) {
        setStatus(id === "save" ? "Saving Markdown…" : "Exporting Markdown package…");
        const profile = directProfile ?? (id === "export" && target.kind === "markdown" ? publication : target.kind === "pdf" && target.export_profiles.includes(pdfExport) ? pdfExport : "markdown");
        if (profile !== "markdown") setStatus("Exporting document…");
        const saved = await desktop.save(target.id, target.kind === "markdown" ? target.draft : null, setJobId, target.kind === "pdf" && target.layout && layoutExport && profile === "markdown", profile);
        if (!saved) { setStatus("Save cancelled"); return; }
        if (target.kind === "markdown" && id === "save") change(target.id, { name: saved, text: target.draft, assetRevision:target.assetRevision+1 });
        setStatus("Saved " + saved);
      }
    } catch (err) { reportFailure(err, "Operation failed"); }
    finally { unlock(); }
  }
  dispatch.current = (id, target) => { void run(id, target); };
  useEffect(() => {
    if (!modalOpen && !locked.current && hasPending.current) {
      hasPending.current = false; dispatch.current("pending");
    }
  }, [modalOpen]);

  useEffect(() => {
    let disposed = false;
    const off: Array<() => void> = [];
    async function connect() {
      const subscriptions = await Promise.all([
        listen<ActionId | "quit">("workspace-action", e => dispatch.current(e.payload)),
        listen("pending-documents", () => dispatch.current("pending")),
      ]);
      if (disposed) { subscriptions.forEach(fn => fn()); return; }
      off.push(...subscriptions);
      const registry = await desktop.ready();
      if (!disposed) { setActions(registry); dispatch.current("pending"); }
    }
    connect().catch(err => setError(String(err)));
    return () => { disposed = true; off.forEach(fn => fn()); };
  }, []);

  useEffect(() => {
    if (actions.length) desktop.enable(enabledKey ? enabledKey.split(",") as ActionId[] : []).catch(err => setError(String(err)));
  }, [actions, enabledKey]);
  const openButton = <button id="open-document" className="primary" disabled={!actions.length || !enabled.includes("open")}
    onClick={() => dispatch.current("open")}><ToolIcon name="folder"/>{name("open") || "Open document…"}</button>;

  const documentTools = active && <div className="tools" role="group" aria-label="Document tools">
      <div className="tool-group" role="group" aria-label="File">{openButton}
        {!active.viewer_only && <button disabled={busy} onClick={() => dispatch.current("print")}><ToolIcon name="print"/>Print setup…</button>}
      </div>
        {active.viewer_only ? <span className="reading-mode" title="Editing and whole-document processing support up to 100 pages and 50 MiB.">Large PDF · reading mode</span> : <>
        {active.kind === "pdf" && <div className="tool-group" role="group" aria-label="Review and protection"><button disabled={busy || !tabs.some(t=>t.kind==="pdf" && !t.viewer_only && t.id!==active.id)}
          title="Compare with another open PDF" onClick={() => dispatch.current("compare")}><ToolIcon name="compare"/>Compare PDF…</button>
        {active.signing && <button disabled={busy} onClick={() => dispatch.current("verify")}><ToolIcon name="certificate"/>Certificates…</button>}
        <button disabled={busy} onClick={() => dispatch.current("redact")}><ToolIcon name="shield"/>PDF privacy…</button></div>}
        <div className="tool-group output-tools" role="group" aria-label="Save and export">
        {active.pdfDirty && !active.editingPdf && <button disabled={busy} onClick={() => dispatch.current("save")}><ToolIcon name="save"/>Save edited PDF as…</button>}
        {active.kind === "pdf" && active.export_profiles.length>0 && <label>Export format <select disabled={busy}
          value={active.export_profiles.includes(pdfExport) ? pdfExport : "markdown"} onChange={e => setPdfExport(e.target.value as typeof pdfExport)}>
          <option value="markdown">Markdown package</option>
          {active.export_profiles.includes("word-semantic") && <option value="word-semantic">Editable Word</option>}
          {active.export_profiles.includes("powerpoint") && <option value="powerpoint">Editable PowerPoint</option>}
          {active.export_profiles.includes("excel-us") && <option value="excel-us">Typed Excel · US locale</option>}
          {active.export_profiles.includes("excel-de") && <option value="excel-de">Typed Excel · German locale</option>}
          {active.export_profiles.includes("word-fixed") && <option value="word-fixed">Fixed-layout Word</option>}
        </select></label>}
        {active.kind === "pdf" && (!active.export_profiles.includes(pdfExport) || pdfExport === "markdown") && active.layout && <label className="reading-order"><input type="checkbox" disabled={busy}
          checked={layoutExport} onChange={e => setLayoutExport(e.target.checked)}/> Include reading order</label>}
        {active.kind === "markdown" && <><label>Publication format <select value={publication} disabled={busy}
          onChange={event => setPublication(event.target.value as "html" | "epub")}><option value="html">HTML</option><option value="epub">EPUB</option></select></label>
          <button disabled={busy} onClick={() => dispatch.current("export")}><ToolIcon name="export"/>Export Markdown…</button></>}
        <button className="output-action" disabled={busy} onClick={() => dispatch.current(active.kind === "pdf" ? "export" : "save")}>
          <ToolIcon name={active.kind === "pdf" ? "export" : "save"}/>{active.kind === "pdf" ? "Export…" : name("save")}</button>
        </div>
        </>}
      </div>;

  return <main className={active?.focusView ? "focus-view" : undefined} onKeyDown={event => {
    if (event.key === "Escape" && active?.focusView && !event.defaultPrevented &&
        !context && !event.nativeEvent.isComposing && !document.querySelector("dialog[open]")) {
      event.preventDefault(); dispatch.current("focusView");
    }
  }}>
    {showHeader && <header className={macMenus ? "document-tabs" : undefined}>
      {!macMenus && <div className="brand"><span className="brand-mark" aria-hidden="true"><i/></span><span>Azeo <strong>Document Studio</strong></span></div>}
      {active && <div className="tab-bar">
        <div role="tablist" aria-label="Documents">{tabs.map((tab, i) =>
          <button role="tab" key={tab.id} id={"tab-" + tab.id} aria-selected={tab.id === activeId}
            aria-controls={tab.id === activeId ? "document-panel" : undefined}
            tabIndex={tab.id === activeId ? 0 : -1} title={tab.name} draggable={!busy}
            onDragStart={e => { drag.current = tab.id; e.dataTransfer.setData("text/plain", tab.id); }}
            onDragOver={e => { if (drag.current) e.preventDefault(); }} onDragEnd={() => { drag.current = ""; }}
            onDrop={e => { e.preventDefault(); const from = tabs.find(t => t.id === drag.current); drag.current = "";
              if (!from || from === tab || busy) return; const sorted = tabs.filter(t => t !== from); sorted.splice(i, 0, from); setTabs(sorted); }}
            onContextMenu={event => contextMenu(event,tab)}
            onClick={() => { if (!busy) activate(tab.id); }} onAuxClick={e => { if (e.button === 1) dispatch.current("close", tab); }}
            onKeyDown={e => {
              if (busy) return;
              contextMenu(e,tab);
              const next = { ArrowLeft: (i + tabs.length - 1) % tabs.length, ArrowRight: (i + 1) % tabs.length, Home: 0, End: tabs.length - 1 }[e.key];
              if (next !== undefined) { e.preventDefault(); focusTab(tabs[next].id); }
              if (e.key === "Delete") { e.preventDefault(); dispatch.current("close", tab); }
            }}>
            <span className="type">{tab.kind === "pdf" ? "PDF" : "MD"}</span><span className="tab-name">{tab.name}</span>
            {dirty(tab) && <span aria-label="Unsaved changes" className="dirty">●</span>}
          </button>)}</div>
        <button className="close-tab" disabled={busy} aria-label="Close active tab" title="Close active tab" onClick={() => dispatch.current("close")}>×</button>
      </div>}
      {active && <button className="focus-toggle" aria-pressed={active.focusView} disabled={busy}
        onClick={() => dispatch.current("focusView")}><ToolIcon name="focus"/>{active.focusView ? "Exit Focus view" : "Focus view"}</button>}
    </header>}
    <div hidden={active?.focusView}>
    {actions.length > 0 && (macMenus
      ? showDocumentTools && documentTools
      : <CommandRibbon actions={actions} enabled={enabled} run={id => dispatch.current(id)}>{documentTools}</CommandRibbon>)}
    </div>
    {active ? <>
      <section id="document-panel" role={showHeader ? "tabpanel" : "region"}
        aria-labelledby={showHeader ? "tab-" + active.id : undefined} aria-label={showHeader ? undefined : active.name}>
        {active.kind === "pdf" ? <PdfView macTools={macMenus ? {actions, enabled, run:id => dispatch.current(id)} : undefined} pageMenu={(event,page) => contextMenu(event,active,page)} ref={viewerCommand} key={active.id + "/" + active.revision} tab={active} others={tabs.filter(t => t.kind === "pdf" && !t.viewer_only && t.id !== active.id)}
          busy={busy} perform={op => { void pdfOperation(active,op); }} data={viewerData} change={patch => change(active.id, patch)} /> :
          <MarkdownEditor key={active.id} tab={active} busy={busy} change={patch => change(active.id, patch)}/>}
      </section>
    </> : <section className="empty">
      <div className="welcome-card"><div className="welcome-copy">
        <h1>Open a document</h1><p>Choose a PDF, Markdown file or Office document from your computer.</p>{openButton}
      </div><div className="welcome-art" aria-hidden="true"><div className="back-sheet"/><div className="front-sheet"><i/><b/><b/><b/><em/><b/><b/></div></div></div>
    </section>}
    {error && <div className="error" role="alert">{error}</div>}
    {compareOpen && active && <ComparePanel before={active} revisions={tabs.filter(t=>t.kind==="pdf" && !t.viewer_only && t.id!==active.id)}
      busy={busy} close={()=>setCompareOpen(false)} compare={async other=>{
        if (locked.current) throw Error("Another operation is running.");
        locked.current=true; setBusy(true);
        try { return await desktop.compare(active, other, setJobId); } finally { unlock(); }
      }}/>}
    {certificateMode && active && <CertificatePanel initialMode={certificateMode} busy={busy} close={() => setCertificateMode(null)}
      sign={passphrase => savePrivacy({kind:"sign", passphrase})} verify={async (root, crl) => {
        if (locked.current) return null;
        locked.current = true; setBusy(true);
        try { return await desktop.verify(active, root, crl, setJobId); }
        finally { unlock(); }
      }}/>}
    {privacyMode && active && <PrivacyPanel initialMode={privacyMode} tab={active} close={()=>setPrivacyMode(null)} save={savePrivacy}/>}
    {context && context.id === activeId && !busy && !modalOpen && <DocumentMenu anchor={context.anchor}
      actions={context.items.flatMap(id => actions.filter(action => action.id === id))} enabled={enabled}
      close={() => setContext(null)} run={id => dispatch.current(id)}/>}
    {guideOpen && <WorkspaceGuide mac={macMenus} close={() => setGuideOpen(false)}/>}
    {printOpen && active && <PrintPanel busy={busy} onClose={() => setPrintOpen(false)} onPrepare={preparePrint} />}
    <footer><span role="status">{status}</span>{macMenus && !showHeader && active?.focusView &&
      <button disabled={busy} onClick={() => dispatch.current("focusView")}>Exit Focus view</button>}{jobId !== null && <button onClick={() => void cancelJob(jobId)}>Cancel operation</button>}{active && <span>{dirty(active) ? "Unsaved changes" : active.viewer_only ? "Large PDF · reading mode" : active.kind === "pdf" ? "PDF document" : "Markdown document"}</span>}</footer>
  </main>;
}

createRoot(document.getElementById("root")!).render(<Workspace />);
