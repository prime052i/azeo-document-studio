import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from "react";
import type { Region } from "./pdfEdits";
import { type Hit, type Layer, type Query, ViewerData } from "./viewerData";

export function useViewerResult<T>(data: ViewerData, id: string, page: number, kind: Query["kind"], enabled = true, column = 0, row = 0) {
  const key = [id, page, kind, column, row].join("/");
  const [state, setState] = useState<{ key: string; value?: T; error?: string }>();
  useEffect(() => {
    if (!enabled) { setState(undefined); return; }
    const controller = new AbortController();
    const binary = ["preview", "thumbnail", "tile"].includes(kind);
    let url: string | undefined;
    const query: Query = kind === "tile" ? { kind, column, row } : { kind };
    data.read(id, page, query, controller.signal).then(buffer => {
      if (controller.signal.aborted) return;
      const value = binary ? (url = URL.createObjectURL(new Blob([buffer], { type: "image/png" }))) :
        JSON.parse(new TextDecoder().decode(buffer));
      setState({ key, value });
    }).catch(error => { if (!controller.signal.aborted) setState({ key, error: String(error) }); });
    return () => { controller.abort(); if (url) URL.revokeObjectURL(url); };
  }, [key, id, page, kind, data, enabled, column, row]);
  return enabled && key === state?.key ? state : undefined;
}

function useVisible(ref: RefObject<Element | null>) {
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const observer = new IntersectionObserver(entries => setVisible(entries[0].isIntersecting));
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [ref]);
  return visible;
}
type ImageProps = { data: ViewerData; id: string; page: number };

export function Thumbnail(props: ImageProps) {
  const ref = useRef<HTMLSpanElement>(null);
  const visible = useVisible(ref);
  const result = useViewerResult<string>(props.data, props.id, props.page, "thumbnail", visible);
  return <span ref={ref} className="thumbnail">{result?.value && <img src={result.value} alt="" />}
    {result?.error && <span title={result.error} aria-label="Thumbnail unavailable">!</span>}</span>;
}

const tileSize = 768;
function Tile({ data, id, page, column, row, width, height }: ImageProps & { column: number; row: number; width: number; height: number }) {
  const result = useViewerResult<string>(data, id, page, "tile", true, column, row);
  return <span className="raster-tile" style={{ left: column * tileSize, top: row * tileSize, width, height }}>
    {result?.value && <img alt="" src={result.value}/>}
    {result?.error && <span role="alert">{result.error}</span>}</span>;
}

function TextLayer({ layer, hit }: { layer: Layer; hit?: Hit }) {
  let offset = 0;
  const glyphs = layer.glyphs.map(([char, box], i) => {
    const start = offset; offset += char.length;
    return { char, box, i, selected: hit && offset > hit.start && start < hit.end };
  });
  return <svg className="text-layer" viewBox={`0 0 ${layer.width} ${layer.height}`} preserveAspectRatio="none"
    aria-label="Page text" onCopy={e => {
      const selection = window.getSelection();
      if (!selection?.rangeCount || selection.isCollapsed) return;
      const range = selection.getRangeAt(0);
      const selected = [...e.currentTarget.querySelectorAll("tspan")].filter(node => range.intersectsNode(node));
      if (selected.length) {
        const first = Number(selected[0].dataset.index), last = Number(selected[selected.length - 1].dataset.index);
        e.clipboardData.setData("text/plain", layer.glyphs.slice(first, last + 1).map(g => g[0]).join(""));
        e.preventDefault();
      }
    }}>
    <g className="matches">{glyphs.map(({ selected, box, i }) => selected && box &&
      <rect key={i} x={box[0]} y={box[1]} width={box[2]-box[0]} height={box[3]-box[1]} />)}</g>
    <text xmlSpace="preserve">{glyphs.map(({ char, box, i }) => box ?
      <tspan data-index={i} key={i} x={box[0]} y={box[3]} fontSize={box[3]-box[1]} textLength={box[2]-box[0]}
        lengthAdjust="spacingAndGlyphs">{char}</tspan> : <tspan data-index={i} key={i}>{char}</tspan>)}</text>
  </svg>;
}

function RegionSelector({ region, change }: { region:Region; change:(next:Region) => void }) {
  const start = useRef<[number,number] | null>(null);
  function point(e:React.PointerEvent<SVGSVGElement>): [number,number] {
    const rect = e.currentTarget.getBoundingClientRect();
    return [Math.min(1,Math.max(0,(e.clientX-rect.left)/rect.width)),Math.min(1,Math.max(0,(e.clientY-rect.top)/rect.height))];
  }
  function drag(e:React.PointerEvent<SVGSVGElement>) {
    if (!start.current) return;
    const [x,y] = point(e), [sx,sy] = start.current;
    if (x !== sx && y !== sy) change([Math.min(x,sx),Math.min(y,sy),Math.max(x,sx),Math.max(y,sy)]);
  }
  return <svg className="region-selector" viewBox="0 0 1 1" preserveAspectRatio="none" aria-label="Editable page region"
    onPointerDown={e => { if (e.button === 0) { start.current=point(e); e.currentTarget.setPointerCapture(e.pointerId); } }}
    onPointerMove={drag} onPointerUp={e => { drag(e); start.current=null; }} onLostPointerCapture={() => { start.current=null; }}>
    <rect x={region[0]} y={region[1]} width={Math.max(0,region[2]-region[0])} height={Math.max(0,region[3]-region[1])} vectorEffect="non-scaling-stroke"/>
  </svg>;
}

export function ViewerSurface({ data, id, page, name, zoom, navigate, hit, region, setRegion, reportScale }: ImageProps & {
  reportScale?: (value: number) => void;
  region?:Region; setRegion:(next:Region) => void; name: string; zoom: string; navigate: (key: string) => void; hit?: Hit;
}) {
  const preview = useViewerResult<string>(data, id, page, "preview");
  const layer = useViewerResult<Layer>(data, id, page, "layer");
  const ref = useRef<HTMLDivElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const [tiles, setTiles] = useState<number[]>([]);
  const [space, setSpace] = useState([1, 1]);
  const [natural, setNatural] = useState([1, 1]);
  useEffect(() => {
    const observer = new ResizeObserver(entries => {
      const { width, height } = entries[0].contentRect;
      setSpace([Math.max(1,width), Math.max(1,height)]);
    });
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  useEffect(() => { ref.current?.scrollTo(0, 0); }, [id, page]);
  useEffect(() => {
    if (hit && layer?.value) ref.current?.querySelector(".matches rect")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [hit, layer?.value]);
  const w = layer?.value?.width ?? natural[0], h = layer?.value?.height ?? natural[1];
  const percent = zoom === "actual" ? 200 : Number(zoom);
  const fixed = percent >= 25 && percent <= 200;
  const fitsDisplayLimit = Math.ceil(Math.max(w,h)*percent/100) <= 64*tileSize;
  const useFixed = fixed && layer?.value && fitsDisplayLimit;
  const detail = useFixed && percent === 200;
  const scale = useFixed ? percent/100 : zoom === "width" ? space[0]/w : Math.min(space[0]/w,space[1]/h);
  useLayoutEffect(() => { reportScale?.(layer?.value ? Math.round(scale*100) : 0); }, [scale, layer?.value, reportScale]);
  const width = Math.max(1, Math.round(w*scale)), height = Math.max(1, Math.round(h*scale));
  const cols = Math.ceil(width/tileSize), rows = Math.ceil(height/tileSize);
  useLayoutEffect(() => {
    const area = ref.current, pageElement = stage.current;
    if (!detail || !area || !pageElement) { setTiles([]); return; }
    function update() {
      const a = area!.getBoundingClientRect(), p = pageElement!.getBoundingClientRect();
      const left = Math.max(0, Math.floor((a.left-p.left)/tileSize));
      const top = Math.max(0, Math.floor((a.top-p.top)/tileSize));
      const right = Math.min(cols, Math.ceil((a.right-p.left)/tileSize));
      const bottom = Math.min(rows, Math.ceil((a.bottom-p.top)/tileSize));
      const visible: number[] = [];
      for (let y = top; y < bottom; y++) for (let x = left; x < right; x++) visible.push(y*cols+x);
      setTiles(current => current.length === visible.length && current.every((v,i) => v === visible[i]) ? current : visible);
    }
    update();
    area.addEventListener("scroll", update, { passive: true });
    return () => area.removeEventListener("scroll", update);
  }, [detail, cols, rows, space, preview?.value]);
  return <div ref={ref} className="paper-area" tabIndex={0} aria-label="PDF page view" onKeyDown={e => {
    if (["PageDown","PageUp","Home","End"].includes(e.key)) { e.preventDefault(); navigate(e.key); }
  }}>
    {preview?.value ? <div ref={stage} className="paper-stage" style={{ width, height }}>
      <img className="paper" src={preview.value} alt={name + ", page " + (page + 1)} draggable={false}
        onLoad={e => setNatural([e.currentTarget.naturalWidth, e.currentTarget.naturalHeight])}/>
      {detail && tiles.map(i => {
        const col = i%cols, row = Math.floor(i/cols);
        return <Tile key={page + "/" + i} data={data} id={id} page={page} column={col} row={row}
          width={Math.min(tileSize,width-col*tileSize)} height={Math.min(tileSize,height-row*tileSize)}/>;
      })}
      {layer?.value && <TextLayer layer={layer.value} hit={hit}/>}
      {region && <RegionSelector region={region} change={setRegion}/>}
    </div> : <p role="status">{preview?.error ?? "Rendering page…"}</p>}
    {layer?.error && <p role="alert">Page text unavailable. {layer.error}</p>}
    {fixed && layer?.value && !fitsDisplayLimit && <p role="status">Page exceeds the zoom limit. Showing the fitted preview.</p>}
  </div>;
}
