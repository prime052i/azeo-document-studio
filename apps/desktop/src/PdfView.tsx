import { type Ref, useImperativeHandle, useEffect, useMemo, useRef, useState } from "react";
import type { MenuTrigger } from "./DocumentMenu";
import { ToolIcon } from "./ToolIcon";
import { PdfEditBar, type EditTool } from "./PdfEditBar";
import type { PdfOperation, Region } from "./pdfEdits";
import { Thumbnail, useViewerResult, ViewerSurface } from "./ViewerSurface";
import { findMatches, type Bookmark, ViewerData } from "./viewerData";
import { type Tab, type ViewerCommand } from "./workspace";

export function PdfView({ pageMenu, ref, tab, change, data, others, busy, perform }: { pageMenu: (event:MenuTrigger, page:number) => void; ref: Ref<(command: ViewerCommand) => void>; tab: Tab; others:Tab[]; busy:boolean; perform:(op:PdfOperation) => void; data: ViewerData; change: (patch: Partial<Tab>) => void }) {
  const tool = tab.editTool;
  const setTool = (editTool: EditTool) => change({editTool});
  const [region,setRegion] = useState<Region>([0.1,0.1,0.9,0.9]);
  const [panel, setPanel] = useState("pages");
  const [showNav, setShowNav] = useState(() => !tab.viewer_only && window.matchMedia("(min-width: 1025px)").matches);
  useEffect(() => {
    const desktopWidth = window.matchMedia("(min-width: 1025px)");
    const resize = () => setShowNav(!tab.viewer_only && desktopWidth.matches);
    desktopWidth.addEventListener("change", resize);
    return () => desktopWidth.removeEventListener("change", resize);
  }, [tab.viewer_only]);
  const [finding, setFinding] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const field = useRef<HTMLInputElement>(null);
  const findButton = useRef<HTMLButtonElement>(null);
  const changeRef = useRef(change);
  changeRef.current = change;
  const outline = useViewerResult<Bookmark[]>(data, tab.id, 0, "outline", panel === "outline");
  const firstPage = tab.viewer_only ? tab.page : 0;
  const index = useViewerResult<string[]>(data, tab.id, firstPage, tab.viewer_only ? "pagetext" : "text", finding && Boolean(query.trim()));
  const { hits, truncated } = useMemo(() => findMatches(index?.value ?? [], query, firstPage), [index?.value, query, firstPage]);
  const selected = active < hits.length ? active : 0;
  const hit = finding ? hits[selected] : undefined;
  useEffect(() => { if (hit) changeRef.current({ page: hit.page }); }, [hit]);
  useEffect(() => { if (finding) field.current?.focus(); }, [finding]);
  const jump = useRef<HTMLInputElement>(null);
  const [showJump, setShowJump] = useState(false);
  useImperativeHandle(ref, () => command => {
    switch (command) {
      case "find": setFinding(true); field.current?.focus(); field.current?.select(); break;
      case "sidebar": setShowNav(visible => tab.focusView || !visible); break;
      case "thumbnails": case "outline": setPanel(command === "outline" ? "outline" : "pages"); setShowNav(true); break;
      case "goToPage":
        setShowJump(true);
        requestAnimationFrame(() => { jump.current?.focus(); jump.current?.select(); });
        break;
    }
  }, [tab.focusView]);
  const go = (page: number) => change({ page: Math.min(tab.pages-1, Math.max(0, page)) });
  const step = (direction: number) => { if (hits.length) setActive(n => (n + direction + hits.length) % hits.length); };
  const closeFind = () => { setFinding(false); findButton.current?.focus(); };

  const start = tab.viewer_only ? Math.floor(tab.page / 24) * 24 : 0;
  const count = tab.viewer_only ? Math.min(24, tab.pages - start) : tab.pages;

  return <div className="pdf-view">
    <div className="viewer-bar">
      <button className="toggle-nav" aria-controls="pdf-navigation" aria-expanded={showNav && !tab.focusView} onClick={() => {
        if (tab.focusView) change({focusView:false});
        setShowNav(tab.focusView || !showNav);
      }}><ToolIcon name="sidebar"/>Sidebar</button>
      <span>Page {tab.page+1} of {tab.pages}</span>
      {(tab.viewer_only || showJump) && <form onSubmit={event => {
        event.preventDefault();
        const input = event.currentTarget.elements.namedItem("page") as HTMLInputElement;
        if (input.reportValidity()) { go(input.valueAsNumber - 1); setShowJump(false); }
      }}>
        <input ref={jump} key={tab.page} name="page" type="number" aria-label="Go to page" required min={1} max={tab.pages} defaultValue={tab.page+1}/>
        <button type="submit">Go</button>
      </form>}
      <button aria-label="Previous page" disabled={!tab.page} onClick={() => go(tab.page-1)}>‹</button>
      <button aria-label="Next page" disabled={tab.page === tab.pages-1} onClick={() => go(tab.page+1)}>›</button>
      <button ref={findButton} aria-expanded={finding} onClick={() => finding ? closeFind() : setFinding(true)}><ToolIcon name="search"/>Find</button>
      {!tab.viewer_only && <button disabled={busy} aria-controls={tab.editingPdf && !tab.focusView ? "pdf-inspector" : undefined} aria-expanded={tab.editingPdf && !tab.focusView} onClick={() => change({focusView:false, editingPdf:tab.focusView || !tab.editingPdf})}><ToolIcon name="edit"/>Edit PDF</button>}
      <label>Zoom <select value={tab.zoom} onChange={e => change({ zoom: e.target.value })}>
        <option value="fit">Fit page</option><option value="width">Fit width</option><option value="actual">200% detail</option>
      </select></label>
    </div>
    {finding && <div className="find-bar" role="search" onKeyDown={e => {
      if (e.key === "Escape") { e.preventDefault(); closeFind(); }
      if (e.key === "Enter" && e.target === field.current) step(e.shiftKey ? -1 : 1);
    }}>
      <input ref={field} type="search" aria-label={tab.viewer_only ? "Find text on current page" : "Find text in PDF"} placeholder={tab.viewer_only ? "Find on this page" : undefined} maxLength={256} value={query}
        onChange={e => { setActive(0); setQuery(e.target.value); }}/>
      <span aria-live="polite">{!query.trim() ? "" : index?.error || (!index?.value ? "Searching…" :
        hits.length ? `${selected+1} of ${hits.length}${truncated ? "+" : ""}` : "No matches")}</span>
      <button disabled={!hits.length} onClick={() => step(-1)} aria-label="Previous match">‹</button>
      <button disabled={!hits.length} onClick={() => step(1)} aria-label="Next match">›</button>
      <button onClick={closeFind}>Done</button>
    </div>}
    <div className="pdf-body">
      <nav className="pages" id="pdf-navigation" hidden={!showNav || tab.focusView} aria-label="PDF navigation">
        <label><ToolIcon name={panel === "pages" ? "pages" : "outline"}/><select aria-label="Navigation panel" value={panel} onChange={e => setPanel(e.target.value)}>
          <option value="pages">Thumbnails</option><option value="outline">Outline</option></select></label>
        {panel === "pages" ? Array.from({ length: count }, (_, i) => start + i).map(page => <button key={page}
          onContextMenu={event => pageMenu(event,page)} onKeyDown={event => pageMenu(event,page)}
          aria-label={"Page " + (page+1)} aria-current={page === tab.page ? "page" : undefined} onClick={() => go(page)}>
          <Thumbnail data={data} id={tab.id} page={page}/>{page+1}</button>) :
          outline?.value?.length ? outline.value.map((b, i) => <button key={i} disabled={b.page === null}
            style={{ paddingLeft: 8 + Math.min(8,b.level)*10 }} onClick={() => b.page !== null && go(b.page)}>
            {b.title || "Untitled bookmark"}</button>) : <p>{outline?.error ?? (outline?.value ? "No bookmarks." : "Reading outline…")}</p>}
      </nav>
      <div className="viewer">
        <ViewerSurface region={!tab.focusView && tab.editingPdf && !busy && ["crop","note","highlight"].includes(tool) ? region : undefined}
          setRegion={setRegion} data={data} id={tab.id} page={tab.page} name={tab.name} zoom={tab.zoom}
          hit={hit?.page === tab.page ? hit : undefined}
          navigate={key => go(key === "Home" ? 0 : key === "End" ? tab.pages-1 : tab.page + (key === "PageDown" ? 1 : -1))}/>
      </div>
      {tab.editingPdf && <aside hidden={tab.focusView} className="inspector" id="pdf-inspector" aria-label="PDF edit inspector">
        <PdfEditBar tab={tab} others={others} busy={busy} perform={perform} tool={tool} setTool={setTool} region={region} setRegion={setRegion}/>
      </aside>}
    </div>
  </div>;
}
