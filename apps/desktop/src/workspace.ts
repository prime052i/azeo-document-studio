import { invoke } from "@tauri-apps/api/core";

import type { MarkdownHistory } from "./markdownModel";

export type ActionId = "open" | "save" | "export" | "close" | "previousTab" | "nextTab";
export type Action = { id: ActionId; label: string; shortcut: string };
export type Opened = { id: string; name: string; kind: "pdf" | "markdown"; pages: number; text: string | null };
export type Tab = Opened & { draft: string; page: number; zoom: string; editorMode: "source" | "split" | "visual"; history: MarkdownHistory; assetRevision: number };

export const desktop = {
  ready: () => invoke<Action[]>("workspace_ready"),
  enable: (enabled: ActionId[]) => invoke<void>("enable_actions", { enabled }),
  open: () => invoke<Opened | null>("open_document"),
  pending: () => invoke<Opened | null>("open_pending"),
  render: (id: string, index: number) => invoke<ArrayBuffer>("render_page", { id, index }),
  image: (id: string, relative: string) => invoke<ArrayBuffer>("markdown_image", { id, relative }),
  save: (id: string, text: string | null) => invoke<string | null>("save_document", { id, text }),
  close: (id: string) => invoke<void>("close_document", { id }),
  discard: () => invoke<boolean>("confirm_discard"),
  quit: () => invoke<void>("leave_workspace"),
};

export function dirty(tab: Tab) {
  return tab.kind === "markdown" && tab.draft !== tab.text;
}

export function available(tabs: Tab[], active: Tab | undefined, busy: boolean): ActionId[] {
  if (busy) return [];
  const ids: ActionId[] = tabs.length < 8 ? ["open"] : [];
  if (active) ids.push("close", active.kind === "pdf" ? "export" : "save");
  if (tabs.length > 1) ids.push("previousTab", "nextTab");
  return ids;
}
