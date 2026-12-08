import { useEffect, useState } from "react";
import { desktop, type Tab } from "./workspace";
import type { PdfOperation } from "./pdfEdits";

export function PdfLayerEditor({tab, perform}:{tab:Tab; perform:(op:PdfOperation)=>void}) {
  const [report, setReport] = useState<Awaited<ReturnType<typeof desktop.layers>>>();
  const [error, setError] = useState("");
  useEffect(()=>{
    let current = true;
    desktop.layers(tab.id,tab.revision).then(value=>{if(current)setReport(value);})
      .catch(reason=>{if(current)setError(String(reason));});
    return ()=>{current=false;};
  },[tab.id,tab.revision]);
  if (error) return <span role="alert">{error}</span>;
  if (!report || report.message) return <span role="status">{report?.message || "Reading document layers…"}</span>;
  return <fieldset><legend>Default layer visibility in the saved copy</legend>
    {report.layers.map(layer=><label key={layer.id}><input type="checkbox" checked={layer.visible}
      onChange={e=>perform({action:"edit",edit:{kind:"layer",layer_id:layer.id,visible:e.target.checked}})}/>{layer.name}</label>)}
  </fieldset>;
}
