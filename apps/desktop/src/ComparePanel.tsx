import { useEffect, useRef, useState } from "react";
import type { PageChange, Tab } from "./workspace";

type Props = {
  before: Tab; revisions: Tab[]; busy: boolean; close: () => void;
  compare: (revised: Tab) => Promise<PageChange[]>;
};

export function ComparePanel({before, revisions, busy, close, compare}: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [id, setId] = useState(revisions[0]?.id ?? "");
  const [rows, setRows] = useState<PageChange[]>([]);
  const [error, setError] = useState("");
  useEffect(() => { dialog.current?.showModal(); }, []);
  async function compareSelected() {
    const other = revisions.find(t => t.id === id);
    if (!other) return;
    setError(""); setRows([]);
    try { setRows(await compare(other)); } catch (failure) { setError(String(failure)); }
  }
  return <dialog ref={dialog} aria-labelledby="compare-heading"
    onCancel={e=>{e.preventDefault(); if (!busy) close();}}>
    <h2 id="compare-heading">Compare PDF revisions</h2>
    <p>Original document · {before.name}</p>
    <label>Revised document <select value={id} disabled={busy} onChange={e=>{setId(e.target.value);setRows([]);}}>
      {revisions.map(tab=><option key={tab.id} value={tab.id}>{tab.name}</option>)}
    </select></label>
    <p>Page appearance is compared at 384 pixels on the longer side.</p>
    <button disabled={busy || !id} onClick={compareSelected}>Compare pages</button>
    <span role="status">{busy ? "Comparing pages…" : error}</span>
    {!!rows.length && <table><thead><tr>{["Original", "Revised", "Result", "Changes"].map(h=><th key={h}>{h}</th>)}</tr></thead>
      <tbody>{rows.map((r,i)=><tr key={i}><td>{r.before ?? "—"}</td><td>{r.after ?? "—"}</td><td>{r.status}</td>
        <td>{[r.text_changed && "Text", r.visual_changed && "Appearance", r.size_changed && "Page size"].filter(Boolean).join(", ") || "—"}</td></tr>)}</tbody></table>}
    <button onClick={close} disabled={busy}>Close</button>
  </dialog>;
}
