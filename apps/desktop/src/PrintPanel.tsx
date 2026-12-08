import { useEffect, useRef, useState } from "react";

export type PrintSettings = { paper: "letter" | "a4"; layout: "single" | "two-up" | "booklet"; pages: string };
export type PrintDestination = "file" | "printer";

export function PrintPanel({busy, onClose, onPrepare}: {
  busy: boolean;
  onClose: () => void;
  onPrepare: (settings: PrintSettings, destination: PrintDestination) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [paper, setPaper] = useState<PrintSettings["paper"]>("letter");
  const [layout, setLayout] = useState<PrintSettings["layout"]>("single");
  const [pages, setPages] = useState("");
  useEffect(() => { dialog.current?.showModal(); }, []);
  return <dialog ref={dialog} aria-labelledby="print-heading" onCancel={event => {
    event.preventDefault(); if (!busy) onClose();
  }}>
    <h2 id="print-heading">Print sheets</h2>
    <fieldset className="print-settings" disabled={busy}>
      <label>Paper <select value={paper} onChange={e => setPaper(e.target.value as PrintSettings["paper"])}>
        <option value="letter">US Letter</option><option value="a4">A4</option></select></label>
      <label>Layout <select value={layout} onChange={e => setLayout(e.target.value as PrintSettings["layout"])}>
        <option value="single">Single page</option><option value="two-up">Two per sheet</option><option value="booklet">Booklet</option></select></label>
      <label>Pages <input value={pages} maxLength={400} placeholder="All pages or 1-3,5" onChange={e => setPages(e.target.value)} /></label>
      {layout === "booklet" && <p>Print in landscape, double-sided, flipping on the short edge.</p>}
      <div className="tools"><button onClick={() => onPrepare({paper,layout,pages},"file")}>Save print PDF…</button>
        {/Mac/i.test(navigator.platform) && <button onClick={() => onPrepare({paper,layout,pages},"printer")}>System print preview…</button>}
        <button onClick={onClose}>Close</button></div>
    </fieldset>
  </dialog>;
}
