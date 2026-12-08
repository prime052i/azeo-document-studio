import { PdfReviewEditor } from "./PdfReviewEditor";
import { PdfLayerEditor } from "./PdfLayerEditor";
import { PdfObjectEditor } from "./PdfObjectEditor";
import { useState } from "react";
import { pageOrder, type PdfOperation, type Region } from "./pdfEdits";
import type { Tab } from "./workspace";
export type RegionTool = "crop" | "highlight" | "note";
export type EditTool = RegionTool | "rotate" | "arrange" | "merge" | "ocr" | "objects" | "layers" | "form" | "review";
const languages: Record<string, string> = {eng: "English", fra: "French", deu: "German"};

export function PdfEditBar({ tab, others, busy, perform, tool, setTool, region, setRegion }: {
  tab:Tab; others:Tab[]; busy:boolean; perform:(op:PdfOperation) => void;
  tool:EditTool; setTool:(mode:EditTool) => void; region:Region; setRegion:(box:Region) => void;
}) {
  const [language,setLanguage] = useState(tab.ocr_languages[0] ?? "");
  const [note,setNote] = useState("");
  const [order,setOrder] = useState(`1-${tab.pages}`);
  const [other,setOther] = useState(others[0]?.id ?? "");
  const [error,setError] = useState("");
  function apply() {
    try {
      setError("");
      if (tool === "ocr") perform({action:"edit",edit:{kind:tool,language}});
      else if (tool === "arrange") perform({action:"edit",edit:{kind:tool,pages:pageOrder(order,tab.pages)}});
      else if (tool === "merge") perform({action:"edit",edit:{kind:tool},additional:other});
      else if (tool === "crop") perform({action:"edit",edit:{kind:tool,page:tab.page,rect:region}});
      else if (tool === "highlight" || tool === "note") perform({action:"edit",edit:{kind:tool,page:tab.page,rect:region,text:note}});
    } catch (failure) { setError(String(failure)); }
  }
  return <fieldset className="pdf-editor" disabled={busy}><legend>PDF editing</legend>
    <select aria-label="PDF edit tool" value={tool} onChange={e => {setError("");setTool(e.target.value as EditTool);}}>
      <option value="rotate">Rotate page</option><option value="objects">Edit page objects</option><option value="layers">Layers and form type</option><option value="arrange">Reorder or extract</option>
      {tab.ocr_languages.length > 0 && <option value="ocr">Recognize text</option>}
      <option value="form">Fill or flatten form</option><option value="review">Marks and compression</option>
      <option value="merge">Append PDF</option><option value="crop">Crop page</option>
      <option value="highlight">Highlight region</option><option value="note">Add note</option>
    </select>
    {tool === "layers" ? <PdfLayerEditor key={tab.id+":"+tab.revision} tab={tab} perform={perform}/> : tool === "form" || tool === "review" ? <PdfReviewEditor key={tool+tab.revision} tab={tab} tool={tool} perform={perform}/> : tool === "objects" ? <PdfObjectEditor key={tab.id+":"+tab.revision+":"+tab.page} tab={tab} perform={perform}/> : tool === "rotate" ? <>
      <button onClick={() => perform({action:"edit",edit:{kind:"rotate",page:tab.page,degrees:-90}})}>Rotate left</button>
      <button onClick={() => perform({action:"edit",edit:{kind:"rotate",page:tab.page,degrees:90}})}>Rotate right</button>
    </> : <>
      {tool === "ocr" && <label>Recognition language <select value={language} onChange={e => setLanguage(e.target.value)}>
        {tab.ocr_languages.map(code => <option key={code} value={code}>{languages[code]}</option>)}</select></label>}
      {tool === "arrange" && <label>Keep pages in order <input value={order} maxLength={500} onChange={e => setOrder(e.target.value)} /></label>}
      {tool === "merge" && (others.length ? <label>Append <select value={other} onChange={e => setOther(e.target.value)}>
        {others.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}</select></label> : <span>Open a second PDF to append its pages.</span>)}
      {["crop","highlight","note"].includes(tool) && <div className="region-values">
        <span>Drag a region or enter percentages.</span>
        {["Left","Top","Right","Bottom"].map((label,i) => <label key={label}>{label}
          <input type="number" min="0" max="100" step="0.1" value={Number((region[i]*100).toFixed(2))}
            onChange={e => {const next:Region = [...region]; next[i]=Math.max(0,Math.min(100,Number(e.target.value)))/100; setRegion(next);}}/></label>)}
      </div>}
      {tool === "note" && <label>Note <input maxLength={4096} value={note} onChange={e => setNote(e.target.value)}/></label>}
      <button disabled={(tool === "merge" && !others.some(t => t.id === other)) || (tool === "note" && !note.trim())}
        onClick={apply}>Apply</button>
    </>}
    <button disabled={!tab.canUndoPdf} onClick={() => perform({action:"history",redo:false})}>Undo PDF edit</button>
    <button disabled={!tab.canRedoPdf} onClick={() => perform({action:"history",redo:true})}>Redo PDF edit</button>
    <button disabled={!tab.pdfDirty} onClick={() => perform({action:"save"})}>Save edited PDF as…</button>
    {error && <span role="alert">{error}</span>}
  </fieldset>;
}
