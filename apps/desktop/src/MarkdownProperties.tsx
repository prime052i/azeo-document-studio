import { useEffect, useRef, useState } from "react";
import type { Image, Root } from "mdast";
import { replaceFormula, replaceImage, type FormulaNode } from "./markdownModel";

export type PropertyNode = FormulaNode | Image;

export function MarkdownProperties({ node, tree, source, save, close }: {
  node: PropertyNode; tree: Root; source: string; save: (source: string) => void; close: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [value, setValue] = useState(node.type === "image" ? node.url : node.value);
  const [alt, setAlt] = useState(node.type === "image" ? node.alt ?? "" : "");
  const [error, setError] = useState("");
  useEffect(() => { dialog.current?.showModal(); }, []);
  function apply() {
    try {
      const next = node.type === "image" ? replaceImage(source,tree,node,alt,value) : replaceFormula(source,tree,node,value);
      save(next); close();
    } catch (failure) { setError(String(failure)); }
  }
  return <dialog ref={dialog} className="md-properties" aria-labelledby="property-title" onCancel={close}>
    <h2 id="property-title">{node.type === "image" ? "Image properties" : "Edit equation"}</h2>
    {node.type === "image" ? <>
      <label>Image path<input value={value} maxLength={2048} onChange={e => setValue(e.target.value)}/></label>
      <label>Alternative text<input value={alt} maxLength={4096} onChange={e => setAlt(e.target.value)}/></label>
    </> : <label>LaTeX<textarea aria-label="LaTeX" value={value} maxLength={4096}
      onChange={e => setValue(e.target.value)}/></label>}
    {error && <p role="alert">{error}</p>}
    <div><button onClick={close}>Cancel</button><button className="primary" onClick={apply}>Apply</button></div>
  </dialog>;
}
