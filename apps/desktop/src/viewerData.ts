import { invoke } from "@tauri-apps/api/core";

export type Bounds = [number, number, number, number];
export type Layer = { width: number; height: number; glyphs: [string, Bounds | null][] };
export type Bookmark = { title: string; level: number; page: number | null };
export type Query = { kind: "preview" | "thumbnail" | "text" | "pagetext" | "outline" | "layer" }
  | { kind: "tile"; column: number; row: number };

type Request = { priority: number; run: () => Promise<void> };
const byteBudget = 24 * 1024 * 1024;

// One scheduler per workspace. Read-only results belong to an immutable tab snapshot.
export class ViewerData {
  private queue: Request[] = [];
  private running = false;
  private bytes = 0;
  private generation = 0;
  private cache = new Map<string, ArrayBuffer>();

  clear(id: string) {
    this.generation++;
    for (const [key, value] of this.cache) {
      if (key.startsWith(id + "/")) { this.cache.delete(key); this.bytes -= value.byteLength; }
    }
  }

  read(id: string, index: number, query: Query, signal: AbortSignal): Promise<ArrayBuffer> {
    const key = [id, index, query.kind, query.kind === "tile" ? query.column + "," + query.row : ""].join("/");
    const generation = this.generation;
    const cached = this.cache.get(key);
    signal.throwIfAborted();
    if (cached) {
      this.cache.delete(key); this.cache.set(key, cached);
      return Promise.resolve(cached);
    }
    return new Promise((resolve, reject) => {
      const cancel = () => {
        this.queue = this.queue.filter(request => request !== job);
        reject(new DOMException("View changed", "AbortError"));
      };
      const job: Request = {
        priority: query.kind === "thumbnail" ? 2 : query.kind === "tile" ? 1 : 0,
        run: async () => {
          try {
            const value = await invoke<ArrayBuffer>("viewer_query", { id, index, query });
            if (signal.aborted) return;
            if (generation !== this.generation) { resolve(value); return; }
            const previous = this.cache.get(key);
            if (previous) { this.bytes -= previous.byteLength; this.cache.delete(key); }
            while (this.cache.size && (this.cache.size >= 96 || this.bytes + value.byteLength > byteBudget)) {
              const [old, buffer] = this.cache.entries().next().value!;
              this.cache.delete(old); this.bytes -= buffer.byteLength;
            }
            if (value.byteLength <= byteBudget) { this.cache.set(key, value); this.bytes += value.byteLength; }
            resolve(value);
          } catch (error) { reject(error); }
          finally { signal.removeEventListener("abort", cancel); }
        },
      };
      if (this.queue.length >= 128) { reject(new Error("Viewer request queue is full.")); return; }
      signal.addEventListener("abort", cancel, { once: true });
      this.queue.push(job);
      this.queue.sort((a, b) => a.priority - b.priority);
      void this.drain();
    });
  }
  private async drain() {
    if (this.running) return;
    this.running = true;
    try { while (this.queue.length) await this.queue.shift()!.run(); }
    finally { this.running = false; }
  }
}

export type Hit = { page: number; start: number; end: number };

export function findMatches(pages: string[], query: string, firstPage = 0): { hits: Hit[]; truncated: boolean } {
  if (!query.trim()) return { hits: [], truncated: false };
  const pattern = new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "giu");
  const hits: Hit[] = [];
  for (const [page, text] of pages.entries()) {
    for (const match of text.matchAll(pattern)) {
      if (hits.length === 1000) return { hits, truncated: true };
      hits.push({ page: firstPage + page, start: match.index!, end: match.index! + match[0].length });
    }
  }
  return { hits, truncated: false };
}
