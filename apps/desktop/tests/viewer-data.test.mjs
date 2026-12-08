import { test } from "node:test";
import assert from "node:assert/strict";
import { findMatches, ViewerData } from "../src/viewerData.ts";

test("literal UTF-16 ranges work with supplementary characters and regex punctuation", () => {
  assert.deepEqual(findMatches(["😀 A+B", "a+b"], "a+b").hits, [
    { page: 0, start: 3, end: 6 }, { page: 1, start: 0, end: 3 }
  ]);
  const many = findMatches(["a".repeat(1001)], "a");
  assert.equal(many.hits.length, 1000);
  assert.equal(many.truncated, true);
});

test("byte and entry bounds, session cleanup, priority and cancellation", async () => {
  let calls = [];
  let size = 16;
  let release, markEntered;
  const entered = new Promise(resolve => { markEntered = resolve; });
  const data = new ViewerData();
  const signal = new AbortController().signal;
  globalThis.window = { __TAURI_INTERNALS__: { invoke: async (_name, request) => {
    calls.push(request.index);
    if (request.index === 999) await new Promise(resolve => { release = resolve; markEntered(); });
    return new ArrayBuffer(size);
  } } };
  const read = (index, kind = "thumbnail", abort = signal) => data.read("tab", index, { kind }, abort);
  await read(0);
  await read(0);
  assert.deepEqual(calls, [0]);
  for (let i = 1; i <= 96; i++) await read(i);
  await read(0);
  assert.equal(calls.length, 98);
  data.clear("tab");
  size = 8 * 1024 * 1024;
  for (let i = 0; i < 4; i++) await read(i);
  calls = [];
  await read(3); await read(0);
  assert.deepEqual(calls, [0]);
  size = 8;
  data.clear("tab");
  calls = [];
  const blocked = read(999);
  await entered;
  const thumb = read(4), page = read(5, "preview");
  const abort = new AbortController();
  const cancelled = assert.rejects(read(6, "layer", abort.signal), { name: "AbortError" });
  abort.abort(); release();
  await Promise.all([blocked, thumb, page, cancelled]);
  assert.deepEqual(calls, [999, 5, 4]);
});
