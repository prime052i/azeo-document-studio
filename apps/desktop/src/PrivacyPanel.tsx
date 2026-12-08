import { useEffect, useRef, useState } from "react";
import { desktop, type Tab } from "./workspace";
import type { Region } from "./pdfEdits";

export type PrivacyAction = {kind:"sign";passphrase:string} | {kind:"encrypt";user_password:string;owner_password:string;allow_print:boolean;allow_copy:boolean}
  | {kind:"redact";regions:{page:number;rect:Region}[]};

export function PrivacyPanel({tab,close,save,initialMode}:{tab:Tab;initialMode:"redact"|"encrypt";close:()=>void;save:(action:PrivacyAction)=>void}) {
  const dialog=useRef<HTMLDialogElement>(null);
  const [mode,setMode]=useState<string>(initialMode), [page,setPage]=useState(tab.page);
  const [rect,setRect]=useState<Region>([.1,.1,.5,.2]);
  const [regions,setRegions]=useState<{page:number;rect:Region}[]>([]);
  const [image,setImage]=useState(""),[error,setError]=useState("");
  const user=useRef<HTMLInputElement>(null), owner=useRef<HTMLInputElement>(null);
  const [print,setPrint]=useState(false),[copy,setCopy]=useState(false);
  useEffect(()=>{dialog.current?.showModal()},[]);
  useEffect(()=>{
    if(mode!=="redact")return;
    let live=true, url="";
    setImage("");setError("");
    desktop.render(tab.id,page).then(data=>{if(live){url=URL.createObjectURL(new Blob([data],{type:"image/png"}));setImage(url)}})
      .catch(e=>{if(live)setError(String(e))});
    return ()=>{live=false;if(url)URL.revokeObjectURL(url)};
  },[tab.id,page,mode]);
  const valid=rect[0]<rect[2] && rect[1]<rect[3] && rect.every(n=>n>=0 && n<=1);
  return <dialog ref={dialog} aria-labelledby="privacy-heading" onCancel={close}>
    <h2 id="privacy-heading">PDF privacy</h2><label>Operation <select value={mode} onChange={e=>setMode(e.target.value)}>
      <option value="redact">Redact regions</option><option value="encrypt">Password protection</option></select></label>
    {mode==="encrypt" ? <form onSubmit={e=>{e.preventDefault();save({kind:"encrypt",user_password:user.current!.value,owner_password:owner.current!.value,allow_print:print,allow_copy:copy})}}>
      <label>Open password <input ref={user} type="password" autoComplete="new-password" required maxLength={127}/></label>
      <label>Owner password <input ref={owner} type="password" autoComplete="new-password" required maxLength={127}/></label>
      <label><input type="checkbox" checked={print} onChange={e=>setPrint(e.target.checked)}/>Allow printing</label>
      <label><input type="checkbox" checked={copy} onChange={e=>setCopy(e.target.checked)}/>Allow copying</label>
      <button>Save protected PDF…</button></form> : <>
      <p>The copy contains only page images. Added regions become black pixels. Text selection, forms, metadata and attachments are removed.</p>
      <label>Page <input type="number" min={1} max={tab.pages} value={page+1} onChange={e=>setPage(Math.max(0,Math.min(tab.pages-1,Number(e.target.value)-1)))}/></label>
      {image && <div className="privacy-preview"><img src={image} alt={"Redaction preview, page "+(page+1)}/>
        {[...regions.filter(r=>r.page===page).map(r=>r.rect),...(valid?[rect]:[])].map((r,i,all)=><span key={i}
        style={{left:r[0]*100+"%",top:r[1]*100+"%",width:(r[2]-r[0])*100+"%",height:(r[3]-r[1])*100+"%",opacity:i===all.length-1 && valid ? .5 : 1}}/>)}</div>}
      <div className="region-values">{["Left %","Top %","Right %","Bottom %"].map((label,i)=><label key={label}>{label}
        <input type="number" min={0} max={100} step="0.1" value={Number((rect[i]*100).toFixed(3))} onChange={e=>{const next:Region=[...rect];next[i]=Number(e.target.value)/100;setRect(next)}}/></label>)}</div>
      <button disabled={!image || !valid || regions.length>=256} onClick={()=>setRegions([...regions,{page,rect}])}>Add region</button>
      <button disabled={!regions.length} onClick={()=>setRegions(regions.slice(0,-1))}>Remove last region</button>
      <p role="status">{error || regions.length+" regions added"}</p>
      <button disabled={!regions.length} onClick={()=>save({kind:"redact",regions})}>Save redacted PDF…</button></>}
    <button onClick={close}>Close</button></dialog>;
}
