export type Region = [number, number, number, number];
export type PdfEdit = { kind: "rotate"; page: number; degrees: number }
  | { kind:"form"; values: Record<string,string>; flatten:boolean }
  | { kind:"review"; operation:"stamp"|"watermark"|"compress"; text:string; pages:string }
  | { kind: "text-object"; page: number; object_id: string; text: string }
  | { kind: "layer"; layer_id: string; visible: boolean }
  | { kind: "reflow-object"; page: number; object_id: string; text: string; rect: Region }
  | { kind: "image-object" | "rectangle-object"; page: number; object_id: string; rect: Region }
  | { kind: "crop"; page: number; rect: Region }
  | { kind: "note" | "highlight"; page: number; rect: Region; text: string }
  | { kind: "ocr"; language: string } | { kind: "arrange"; pages: number[] } | { kind: "merge" };
export type PdfState = { pages:number; revision:number; pdfDirty:boolean; canUndoPdf:boolean; canRedoPdf:boolean };
export type PdfOperation = { action:"edit"; edit:PdfEdit; additional?:string }
  | { action:"history"; redo:boolean } | { action:"save" };

export function pageOrder(input: string, count: number) {
  const output: number[] = [];
  const used = new Set<number>();
  for (const field of input.split(",")) {
    const match = /^\s*(\d+)(?:\s*-\s*(\d+))?\s*$/.exec(field);
    if (!match) throw Error("Enter page numbers or ranges, such as 3, 1-2.");
    const first = Number(match[1]), last = Number(match[2] ?? match[1]);
    if (Math.min(first,last) < 1 || Math.max(first,last) > count) throw Error("Page is outside this document.");
    for (let n = first; ; n += first <= last ? 1 : -1) {
      if (used.has(n)) throw Error("Choose each page once.");
      used.add(n); output.push(n-1);
      if (n === last) break;
    }
  }
  return output;
}
