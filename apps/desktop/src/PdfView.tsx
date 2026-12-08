import { useEffect, useState, type RefObject } from "react";
import { desktop, type Tab } from "./workspace";

export function PdfView({ tab, change, queue }: { tab: Tab; queue: RefObject<Promise<void>>; change: (patch: Partial<Tab>) => void }) {
  const [image, setImage] = useState<{ key: string; url?: string; error?: string }>();
  const key = tab.id + "/" + tab.page;
  useEffect(() => {
    let current = true;
    let url: string | undefined;
    // Skip queued requests if the user navigates again before the adapter is free.
    queue.current = queue.current.then(async () => {
      if (!current) return;
      const bytes = await desktop.render(tab.id, tab.page);
      if (!current) return;
      url = URL.createObjectURL(new Blob([bytes], { type: "image/png" }));
      setImage({ key, url });
    }).catch((error) => { if (current) setImage({ key, error: String(error) }); });
    return () => { current = false; if (url) URL.revokeObjectURL(url); };
  }, [key, tab.id, tab.page, queue]);
  const selected = image?.key === key ? image : undefined;
  const go = (n: number) => change({ page: Math.min(tab.pages - 1, Math.max(0, n)) });
  return <div className="pdf-view">
    <nav className="pages" aria-label="PDF pages">
      <h2>Pages</h2>
      {Array.from({ length: tab.pages }, (_, i) => <button key={i} aria-current={i === tab.page ? "page" : undefined}
        onClick={() => go(i)}><span className="page-glyph" aria-hidden="true"/>{i + 1}</button>)}
    </nav>
    <div className="viewer">
      <div className="viewer-bar">
        <span>Page {tab.page + 1} of {tab.pages}</span>
        <button aria-label="Previous page" disabled={tab.page === 0} onClick={() => go(tab.page - 1)}>‹</button>
        <button aria-label="Next page" disabled={tab.page + 1 === tab.pages} onClick={() => go(tab.page + 1)}>›</button>
        <label>Zoom <select value={tab.zoom} onChange={e => change({ zoom: e.target.value })}>
          <option value="fit">Fit page</option><option value="width">Fit width</option><option value="actual">Image pixels</option>
        </select></label>
      </div>
      <div className="paper-area" tabIndex={0} aria-label="PDF page view" onKeyDown={e => {
        if (["PageDown", "PageUp", "Home", "End"].includes(e.key)) {
          e.preventDefault(); go(e.key === "Home" ? 0 : e.key === "End" ? tab.pages - 1 : tab.page + (e.key === "PageDown" ? 1 : -1));
        }
      }}>
        {selected?.url ? <img className={"paper " + tab.zoom} src={selected.url} alt={tab.name + ", page " + (tab.page + 1)} />
          : <p role="status">{selected?.error ?? "Rendering page…"}</p>}
      </div>
    </div>
  </div>;
}
