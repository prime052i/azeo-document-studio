import { useEffect, useState } from "react";
import { desktop, type Tab } from "./workspace";
import type { PdfOperation, Region } from "./pdfEdits";

export type EditableObject = {id: string; kind: "text" | "image"; bounds: Region; text: string; font: string};

export function PdfObjectEditor({tab,perform}: {tab: Tab; perform: (op: PdfOperation) => void}) {
  const [items,setItems] = useState<EditableObject[] | null>(null);
  const [current,setCurrent] = useState<EditableObject | null>(null);
  const [text,setText] = useState("");
  const [bounds,setBounds] = useState<Region>([0,0,1,1]);
  const [error,setError] = useState("");
  const choose = (item: EditableObject | null) => {
    setCurrent(item); setText(item?.text ?? ""); setBounds(item?.bounds ?? [0,0,1,1]);
  };
  useEffect(() => {
    let live=true;
    desktop.objects(tab.id,tab.revision,tab.page).then(result => {
      if(live){ setItems(result); choose(result[0] ?? null); }
    }).catch(reason => { if(live)setError(String(reason)); });
    return () => { live=false; };
  },[tab.id,tab.revision,tab.page]);
  if(error) return <span role="alert">{error}</span>;
  if(!items) return <span role="status">Inspecting page objects…</span>;
  if(!current) return <span>No supported text runs or image placements on this page.</span>;
  return <>
    <label>Page object <select value={current.id} onChange={e => choose(items.find(item => item.id===e.target.value) ?? null)}>
      {items.map((item,i) => <option key={item.id} value={item.id}>
        {i+1}. {item.kind==="text" ? item.text : "Image"} · {Math.round(item.bounds[0]*100)}%, {Math.round(item.bounds[1]*100)}%
      </option>)}</select></label>
    {current.kind==="text" ? <label>Replacement text ({current.font}) <input maxLength={512} value={text} onChange={e => setText(e.target.value)}/></label> :
      <div className="region-values">{["Left %","Top %","Right %","Bottom %"].map((label,i) => <label key={label}>{label}
        <input type="number" min="0" max="100" step="0.1" value={Number((100*bounds[i]).toFixed(3))}
          onChange={e => {const fresh:Region=[...bounds];fresh[i]=Number(e.target.value)/100;setBounds(fresh);}}/></label>)}</div>}
    <button disabled={current.kind==="text" ? !text || text===current.text : bounds.every((v,i) => v===current.bounds[i])}
      onClick={() => perform({action:"edit",edit:current.kind==="text" ? {kind:"text-object",page:tab.page,object_id:current.id,text}
        : {kind:"image-object",page:tab.page,object_id:current.id,rect:bounds}})}>Apply object edit</button>
  </>;
}
