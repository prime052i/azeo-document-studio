import { Fragment, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Nodes, Root, Text } from "mdast";
import type { PropertyNode } from "./MarkdownProperties";
import { desktop } from "./workspace";

function Formula({ value, display }: { value: string; display: boolean }) {
  const ref = useRef<HTMLSpanElement>(null);
  useLayoutEffect(() => {
    const target = ref.current;
    if (!target) return;
    target.textContent = value;
    if (value.length > 4096) return;
    let current = true;
    import("katex").then(({ default: renderer }) => {
      if (current) renderer.render(value, target, {
        displayMode: display, output: "mathml", trust: false, strict: "error",
        maxExpand: 250, maxSize: 10, throwOnError: false, macros: {},
      });
    }).catch(() => { if (current) target.textContent = "Formula preview unavailable: " + value; });
    return () => { current = false; };
  }, [value,display]);
  return <span className="formula" ref={ref} />;
}

function Picture({ id, url, alt }: { id: string; url: string; alt: string }) {
  const [result, setResult] = useState<{ key: string; image?: string; error?: string }>();
  const ref = useRef<HTMLSpanElement>(null);
  const key = id + "/" + url;
  useEffect(() => {
    let disposed = false;
    let objectUrl: string | undefined;
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      observer.disconnect();
      const read = async () => {
        const path = decodeURIComponent(url);
        if (!/\.png$/i.test(path) || /(^\/|[:\\?#]|(?:^|\/)\.\.(?:\/|$))/.test(path))
          throw Error("Preview supports relative PNG images inside the document folder.");
        const bytes = await desktop.image(id,path);
        if (disposed) return;
        objectUrl = URL.createObjectURL(new Blob([bytes], {type:"image/png"}));
        setResult({key, image:objectUrl});
      };
      read().catch(error => { if (!disposed) setResult({key, error:String(error)}); });
    });
    if (ref.current) observer.observe(ref.current);
    return () => { disposed = true; observer.disconnect(); if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [id,url,key]);
  const current = result?.key === key ? result : undefined;
  return <span ref={ref} className="md-picture">{current?.image ? <img src={current.image} alt={alt}/> :
    <span>{alt || "Image"} · {current?.error || "Loading image…"}</span>}</span>;
}

type Editing = { change: (node: Text, value: string) => boolean; properties: (node: PropertyNode) => void; busy: boolean };

function EditableText({ node, editing }: { node: Text; editing: Editing }) {
  const ref = useRef<HTMLSpanElement>(null);
  useLayoutEffect(() => {
    if (ref.current && ref.current.textContent !== node.value) ref.current.textContent = node.value;
  }, [node.value]);
  function apply() {
    const el = ref.current;
    if (el && !editing.change(node, el.textContent ?? "")) el.textContent = node.value;
  }
  return <span ref={ref} className="md-editable" role="textbox" aria-label="Edit text" tabIndex={0}
    contentEditable={editing.busy ? false : "plaintext-only"} suppressContentEditableWarning
    onBeforeInput={e => {
      const kind = (e.nativeEvent as InputEvent).inputType;
      if (kind === "insertParagraph" || kind === "insertLineBreak") e.preventDefault();
    }}
    onInput={e => { if (!(e.nativeEvent as InputEvent).isComposing) apply(); }}
    onCompositionEnd={apply}/>;
}

export function MarkdownPreview({ tree, source, id, editing, select, containerRef }: {
  tree: Root; source: string; id: string; editing?: Editing;
  select: (start: number, end: number) => void;
  containerRef: React.RefObject<HTMLElement | null>;
}) {
  const definitions = useMemo(() => new Map(tree.children.flatMap(node =>
    node.type === "definition" ? [[node.identifier,node.url] as const] : [])), [tree]);
  let imageCount = 0;
  function render(node: Nodes): ReactNode {
    const children = () => "children" in node && node.children.map((child, i) =>
      <Fragment key={i}>{render(child)}</Fragment>);
    const original = () => source.slice(node.position?.start.offset,node.position?.end.offset);
    switch (node.type) {
      case "heading": {
        const Tag = (["h1","h2","h3","h4","h5","h6"] as const)[node.depth-1];
        return <Tag>{children()}</Tag>;
      }
      case "paragraph": return <p>{children()}</p>;
      case "text": return editing && !/[\r\n]/.test(node.value) ? <EditableText node={node} editing={editing}/> : node.value;
      case "emphasis": return <em>{children()}</em>;
      case "strong": return <strong>{children()}</strong>;
      case "blockquote": return <blockquote>{children()}</blockquote>;
      case "list": return node.ordered ? <ol start={node.start ?? 1}>{children()}</ol> : <ul>{children()}</ul>;
      case "listItem": return <li>{children()}</li>;
      case "break": return <br/>;
      case "thematicBreak": return <hr/>;
      case "code": return <pre><code>{node.value}</code></pre>;
      case "inlineCode": return <code>{node.value}</code>;
      case "math": case "inlineMath": return <>
        <Formula value={node.value} display={node.type === "math"}/>
        {editing && <button className="inline-tool" disabled={editing.busy} onClick={() => editing.properties(node)}>Edit equation</button>}
      </>;
      case "link": case "linkReference": return <span className="md-link" title={node.type === "link" ? node.url : definitions.get(node.identifier)}>{children()}</span>;
      case "image": case "imageReference": {
        const url = node.type === "image" ? node.url : definitions.get(node.identifier);
        if (!url || ++imageCount > 16) return <code>{original()}</code>;
        return <><Picture id={id} url={url} alt={node.alt || ""}/>
          {editing && node.type === "image" && <button className="inline-tool" disabled={editing.busy}
            onClick={() => editing.properties(node)}>Image properties</button>}</>;
      }
      case "table": {
        const rows = node.children.map((row, i) => {
          const Cell = i === 0 ? "th" : "td";
          return <tr key={i}>{row.children.map((cell,j) =>
            <Cell key={j} style={{textAlign:node.align?.[j] ?? undefined}}>{render(cell)}</Cell>)}</tr>;
        });
        return <table><thead>{rows[0]}</thead><tbody>{rows.slice(1)}</tbody></table>;
      }
      case "tableCell": return children();
      default: return <code className="md-verbatim">{original()}</code>;
    }
  }
  return <article tabIndex={-1} ref={containerRef} className="md-preview" aria-label={editing ? "Visual editor" : "Markdown preview"}>
    {tree.children.map((node,i) => <div className="md-block" key={i} data-start={node.position?.start.offset}
      data-end={node.position?.end.offset} onClick={() => select(node.position?.start.offset ?? 0,node.position?.end.offset ?? 0)}>
      {render(node)}</div>)}
  </article>;
}
