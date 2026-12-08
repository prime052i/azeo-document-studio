import { useEffect, useMemo, useRef, useState } from "react";
import type { Nodes, Text } from "mdast";
import { toString } from "mdast-util-to-string";
import { MarkdownProperties, type PropertyNode } from "./MarkdownProperties";
import { MarkdownPreview } from "./MarkdownPreview";
import { fromTextarea, parseMarkdown, replaceText, sourceOffset } from "./markdownModel";
import { type Tab } from "./workspace";

function nodePath(tree: Nodes, target: Nodes): number[] | undefined {
  if (tree === target) return [];
  if ("children" in tree) {
    for (const [index, child] of tree.children.entries()) {
      const path = nodePath(child,target);
      if (path) return [index,...path];
    }
  }
}

function propertyAt(tree: Nodes | undefined, path: number[] | undefined): PropertyNode | undefined {
  if (!tree || !path) return;
  let node: Nodes = tree;
  for (const index of path) {
    if (!("children" in node) || !node.children[index]) return;
    node = node.children[index];
  }
  if (node.type === "math" || node.type === "inlineMath" || node.type === "image") return node;
}

type Props = { tab: Tab; busy: boolean; change: (patch: Partial<Tab>) => void };
export function MarkdownEditor({ tab, busy, change }: Props) {
  const mode = tab.editorMode;
  const box = useRef<HTMLTextAreaElement>(null);
  const preview = useRef<HTMLElement>(null);
  const [error, setError] = useState("");
  const [path, setPath] = useState<number[]>();
  const [sync, setSync] = useState(true);
  const scrollSourceTo = (start: number, end: number) => {
    if (!box.current || !sync) return;
    const head = tab.draft.slice(0,start).replace(/\r\n/g,"\n").length;
    const tail = tab.draft.slice(0,end).replace(/\r\n/g,"\n").length;
    box.current.setSelectionRange(head,tail);
  };
  const parsed = useMemo(() => {
    if (mode === "source") return {};
    try { return { tree:parseMarkdown(tab.draft) }; }
    catch (failure) { return { error:String(failure) }; }
  }, [mode,tab.draft]);
  const property = propertyAt(parsed.tree,path);
  const headings = parsed.tree?.children.filter(node => node.type === "heading") ?? [];
  const history = tab.history;
  function edit(draft: string) {
    if (draft === tab.draft || busy) return;
    history.record(tab.draft,draft);
    change({draft}); setError("");
  }
  const historyRef = useRef<(redo: boolean) => void>(() => {});
  historyRef.current = (redo: boolean) => {
    if (!busy) change({draft:history.move(tab.draft,redo)});
    setError("");
  };
  useEffect(() => {
    const shortcut = (e: KeyboardEvent) => {
      if (document.querySelector(".md-properties[open]")) return;
      if ((e.metaKey || e.ctrlKey) && (e.key.toLowerCase() === "z" || (e.ctrlKey && e.key.toLowerCase() === "y"))) {
        e.preventDefault(); historyRef.current(e.shiftKey || e.key.toLowerCase() === "y");
      }
    };
    const beforeInput = (e: Event) => {
      if (document.querySelector(".md-properties[open]")) return;
      const type = (e as InputEvent).inputType;
      if (type === "historyUndo" || type === "historyRedo") { e.preventDefault(); historyRef.current(type === "historyRedo"); }
    };
    window.addEventListener("keydown",shortcut);
    window.addEventListener("beforeinput",beforeInput,true);
    return () => { window.removeEventListener("keydown",shortcut); window.removeEventListener("beforeinput",beforeInput,true); };
  }, []);
  function clickSource() {
    const el = box.current;
    if (!el || !preview.current || !sync) return;
    const offset = sourceOffset(tab.draft,el.selectionStart);
    const blocks = [...preview.current.querySelectorAll<HTMLElement>(".md-block")];
    const node = blocks.find(block => Number(block.dataset.end) >= offset) ?? blocks.at(-1);
    node?.scrollIntoView({block:"nearest"});
  }
  function positionScroll(from: HTMLElement, to: HTMLElement | null) {
    if (!sync || !to || mode !== "split" || !from.matches(":hover, :focus-within")) return;
    const extent = from.scrollHeight-from.clientHeight;
    if (extent > 0) {
      const target = from.scrollTop/extent*(to.scrollHeight-to.clientHeight);
      if (Math.abs(to.scrollTop-target) > 2) to.scrollTop = target;
    }
  }
  function visualChange(node: Text, value: string) {
    if (!parsed.tree || busy) return false;
    try { edit(replaceText(tab.draft,parsed.tree,node,value)); return true; }
    catch (failure) { setError(String(failure)); return false; }
  }
  return <div className="editor">
    <div className="editor-bar" role="toolbar" aria-label="Markdown editor">
      <label>View <select value={mode} onChange={e => change({editorMode:e.target.value as Tab["editorMode"]})}>
        <option value="source">Source</option><option value="split">Split</option><option value="visual">Visual</option>
      </select></label>
      <button disabled={busy || !history.canUndo} onClick={() => historyRef.current(false)}>Undo</button>
      <button disabled={busy || !history.canRedo} onClick={() => historyRef.current(true)}>Redo</button>
      {headings.length > 0 && <select aria-label="Heading outline" value="" onChange={e => {
        const node = headings[Number(e.target.value)];
        if (!node?.position) return;
        preview.current?.querySelector(`[data-start="${node.position.start.offset}"]`)?.scrollIntoView({block:"nearest"});
        scrollSourceTo(node.position.start.offset ?? 0,node.position.end.offset ?? 0);
      }}>
        <option value="" disabled>Headings</option>{headings.map((node,i) => <option key={i} value={i}>{toString(node)}</option>)}
      </select>}
      {mode === "split" && <label><input type="checkbox" checked={sync} onChange={e => setSync(e.target.checked)}/>Sync panes</label>}
    </div>
    {(error || parsed.error) && <div role="alert" className="error">{error || parsed.error}</div>}
    <div className="editor-panes">
      {(mode !== "visual" || parsed.error) && <textarea ref={box} id="source" aria-label="Markdown source" spellCheck={false}
        readOnly={busy} value={tab.draft} onSelect={e => { if (document.activeElement === e.currentTarget) clickSource(); }}
        onScroll={e => positionScroll(e.currentTarget,preview.current)}
        onChange={e => edit(fromTextarea(tab.draft,e.target.value))}/>}
      {parsed.tree && <div className="preview-pane" onScrollCapture={e => positionScroll(e.target as HTMLElement,box.current)}>
        <MarkdownPreview key={tab.assetRevision} tree={parsed.tree} source={tab.draft} id={tab.id} containerRef={preview}
          editing={mode === "visual" ? {change:visualChange,properties:node => setPath(nodePath(parsed.tree!,node)),busy} : undefined} select={scrollSourceTo}/>
      </div>}
    </div>
    {property && parsed.tree && <MarkdownProperties node={property} tree={parsed.tree} source={tab.draft}
      save={edit} close={() => setPath(undefined)}/>}
  </div>;
}
