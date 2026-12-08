import { fromMarkdown } from "mdast-util-from-markdown";
import { gfmTableFromMarkdown } from "mdast-util-gfm-table";
import { mathFromMarkdown } from "mdast-util-math";
import { gfmTable } from "micromark-extension-gfm-table";
import { math } from "micromark-extension-math";
import type { Root, Nodes, Text, Image } from "mdast";

export type FormulaNode = Extract<Nodes, { type: "math" | "inlineMath" }>;

const options = {
  extensions: [gfmTable(), math()],
  mdastExtensions: [gfmTableFromMarkdown(), mathFromMarkdown()],
};

export function parseMarkdown(source: string): Root {
  if (source.length > 200_000) throw Error("Visual editing supports up to 200,000 characters. Source editing is available.");
  const tree = fromMarkdown(source, options);
  const pending: { node: Nodes; depth: number }[] = [{ node: tree, depth: 0 }];
  let count = 0;
  while (pending.length) {
    const { node, depth } = pending.pop()!;
    if (++count > 10_000 || depth > 64) throw Error("Document structure exceeds visual editing limits. Use Source.");
    if ("children" in node) for (const child of node.children) pending.push({ node: child, depth: depth + 1 });
  }
  return tree;
}

export function difference(before: string, after: string) {
  let start = 0;
  const stop = Math.min(before.length, after.length);
  while (start < stop && before[start] === after[start]) start++;
  let left = before.length, right = after.length;
  while (left > start && right > start && before[left-1] === after[right-1]) { left--; right--; }
  return { start, removed: before.slice(start,left), inserted: after.slice(start,right) };
}

export function sourceOffset(source: string, offset: number) {
  let i = 0, normalized = 0;
  while (normalized < offset && i < source.length) {
    i += source[i] === "\r" && source[i+1] === "\n" ? 2 : 1;
    normalized++;
  }
  return i;
}

export function fromTextarea(source: string, value: string) {
  if (!source.includes("\r")) return value;
  const edit = difference(source.replace(/\r\n?/g, "\n"), value);
  const start = sourceOffset(source, edit.start);
  const end = sourceOffset(source, edit.start + edit.removed.length);
  const lineEnding = source.slice(start).match(/\r\n|\r|\n/)?.[0] ?? source.match(/\r\n|\r|\n/)?.[0] ?? "\n";
  return source.slice(0, start) + edit.inserted.replace(/\n/g, lineEnding) + source.slice(end);
}

export function replaceText(source: string, tree: Root, node: Text, value: string): string {
  if (value === node.value) return source;
  if (/[\n\r]/.test(value)) throw Error("Use Source to edit text across lines.");
  // Entities preserve boundary whitespace and literal punctuation in every inline context,
  // including table cells and emphasis next to a delimiter. Keep ordinary text readable.
  const literal = value.replace(/^[ \t]+|[ \t]+$|[!-/:-@\x5b-\x60{-~]/g,
    part => [...part].map(c => `&#${c.charCodeAt(0)};`).join(""));
  return replaceNode(source, tree, node, { value }, literal);
}

function replaceNode(source: string, tree: Root, node: Nodes, fields: object, markdown: string) {
  const start = node.position?.start.offset, end = node.position?.end.offset;
  if (start === undefined || end === undefined) throw Error("Missing source position. Edit this element in Source.");
  const draft = source.slice(0,start) + markdown + source.slice(end);
  const strip = (key: string, v: unknown) => key === "position" || key === "data" ? undefined : v;
  const expected = JSON.stringify(tree, (key, v) => v === node ? { ...node, ...fields } : strip(key,v));
  if (JSON.stringify(parseMarkdown(draft), strip) !== expected)
    throw Error("This edit changes the surrounding Markdown structure. Use Source to apply it.");
  return draft;
}

export function replaceFormula(source: string, tree: Root, node: FormulaNode, value: string) {
  if (value === node.value) return source;
  const runs = value.match(/\$+/g) ?? [];
  const fence = "$".repeat(Math.max(node.type === "math" ? 2 : 1, ...runs.map(s => s.length+1)));
  const newline = source.match(/\r\n|\r|\n/)?.[0] ?? "\n";
  const markdown = node.type === "inlineMath" ? fence + value + fence :
    fence + (node.meta ?? "") + newline + value.replace(/\r\n?|\n/g,newline) + newline + fence;
  return replaceNode(source,tree,node,{ value },markdown);
}

export function replaceImage(source: string, tree: Root, node: Image, alt: string, url: string) {
  if (alt === (node.alt ?? "") && url === node.url) return source;
  if (!url || /[<>\r\n]/.test(url)) throw Error("Enter a relative image filename.");
  const safeAlt = alt.replace(/[&[\]\\]/g, c => `&#${c.charCodeAt(0)};`);
  const title = node.title ? ' "' + node.title.replace(/["\\]/g, c => "\\" + c) + '"' : "";
  return replaceNode(source,tree,node,{ alt:alt || null, url },`![${safeAlt}](<${url}>${title})`);
}

type Edit = ReturnType<typeof difference>;

export class MarkdownHistory {
  private edits: Edit[] = [];
  private cursor = 0;
  get canUndo() { return this.cursor > 0; }
  get canRedo() { return this.cursor < this.edits.length; }

  record(before: string, after: string) {
    if (before === after) return;
    this.edits.splice(this.cursor);
    this.edits.push(difference(before, after));
    let units = this.edits.reduce((n, e) => n + e.removed.length + e.inserted.length, 0);
    while (this.edits.length > 100 || (units > 2_100_000 && this.edits.length > 1)) {
      const removed = this.edits.shift()!;
      units -= removed.inserted.length + removed.removed.length;
    }
    this.cursor = this.edits.length;
  }

  move(source: string, redo: boolean) {
    if (redo ? !this.canRedo : !this.canUndo) return source;
    const entry = this.edits[redo ? this.cursor : this.cursor-1];
    const [removed, inserted] = redo ? [entry.removed,entry.inserted] : [entry.inserted,entry.removed];
    if (source.slice(entry.start, entry.start + removed.length) !== removed) throw Error("Source and undo history differ.");
    this.cursor += redo ? 1 : -1;
    return source.slice(0,entry.start) + inserted + source.slice(entry.start + removed.length);
  }
}
