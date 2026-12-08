import { useEffect, useState } from "react";
import { desktop, type Tab } from "./workspace";
import type { PdfOperation } from "./pdfEdits";

export function PdfReviewEditor({tab,tool,perform}: {tab:Tab;tool:"form"|"review";perform:(op:PdfOperation)=>void}) {
  const [fields,setFields]=useState<Awaited<ReturnType<typeof desktop.fields>> | null>(null);
  const [values,setValues]=useState<Record<string,string>>({});
  const [flatten,setFlatten]=useState(false);
  const [error,setError]=useState("");
  const [operation,setOperation]=useState<"stamp"|"watermark"|"compress">("stamp");
  const [text,setText]=useState("REVIEW"), [pages,setPages]=useState("");
  useEffect(()=>{
    if(tool!=="form")return;
    let live=true;
    desktop.fields(tab.id,tab.revision).then(items=>{if(live)setFields(items)}).catch(e=>{if(live)setError(String(e))});
    return ()=>{live=false};
  },[tool,tab.id,tab.revision]);
  if(tool==="form"){
    if(error)return <span role="alert">{error}</span>;
    if(!fields)return <span role="status">Reading form fields…</span>;
    if(!fields.length)return <span>This document has no interactive fields.</span>;
    const changes=Object.fromEntries(fields.filter(f=>Object.hasOwn(values,f.name) && values[f.name]!==f.value).map(f=>[f.name,values[f.name]]));
    return <>{fields.map(f=><label key={f.name}>{f.name} (page {f.page}) <input required={f.required} maxLength={f.max_length}
      value={Object.hasOwn(values,f.name)?values[f.name]:f.value} onChange={e=>setValues({...values,[f.name]:e.target.value})}/></label>)}
      <label><input type="checkbox" checked={flatten} onChange={e=>setFlatten(e.target.checked)}/>Flatten fields</label>
      <button disabled={!flatten && !Object.keys(changes).length} onClick={()=>perform({action:"edit",edit:{kind:"form",values:changes,flatten}})}>Apply form changes</button></>;
  }
  return <><label>Operation <select value={operation} onChange={e=>setOperation(e.target.value as typeof operation)}>
    <option value="stamp">Review stamp</option><option value="watermark">Watermark</option><option value="compress">Lossless compression</option></select></label>
    {operation!=="compress" && <><label>Mark text <input maxLength={64} value={text} onChange={e=>setText(e.target.value)}/></label>
      <label>Pages <input maxLength={400} value={pages} placeholder="All pages or 1-3,5" onChange={e=>setPages(e.target.value)}/></label></>}
    <button onClick={()=>perform({action:"edit",edit:{kind:"review",operation,text:operation==="compress"?"":text,pages:operation==="compress"?"":pages}})}>Apply review operation</button></>;
}
