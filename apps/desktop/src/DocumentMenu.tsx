import { useLayoutEffect, useRef, type KeyboardEvent, type MouseEvent } from "react";
import type { Action, ActionId } from "./workspace";

export type MenuAnchor = { element: HTMLElement; x: number; y: number };
export type MenuTrigger = MouseEvent<HTMLElement> | KeyboardEvent<HTMLElement>;

export function menuAnchor(event: MenuTrigger): MenuAnchor | undefined {
  if ("key" in event && event.key !== "ContextMenu" && !(event.key === "F10" && event.shiftKey)) return;
  event.preventDefault();
  const element = event.currentTarget;
  const {left, bottom} = element.getBoundingClientRect();
  return {element, x:"clientX" in event && (event.clientX !== 0 || event.clientY !== 0) ? event.clientX : left,
    y:"clientY" in event && (event.clientX !== 0 || event.clientY !== 0) ? event.clientY : bottom};
}

export function DocumentMenu({anchor, actions, enabled, run, close, triggerToggles = false}: {
  anchor: MenuAnchor; actions: Action[]; enabled: ActionId[]; run: (id: ActionId) => void; close: () => void; triggerToggles?: boolean;
}) {
  const menu = useRef<HTMLDivElement>(null);
  const closeRef = useRef(close);
  closeRef.current = close;
  useLayoutEffect(() => {
    const box = menu.current!;
    function position() {
      const rect = anchor.element.getBoundingClientRect();
      const x = triggerToggles ? rect.left : anchor.x;
      const y = triggerToggles ? rect.bottom : anchor.y;
      box.style.left = Math.max(0, Math.min(x, innerWidth-box.offsetWidth)) + "px";
      box.style.top = Math.max(0, Math.min(y, innerHeight-box.offsetHeight)) + "px";
    }
    position();
    const first = box.querySelector<HTMLButtonElement>("button:not(:disabled)");
    (first ?? box).focus();
    const outside = (event: PointerEvent) => {
      const target = event.target as Node;
      if (!box.contains(target) && !(triggerToggles && anchor.element.contains(target))) closeRef.current();
    };
    const resize = triggerToggles ? position : () => closeRef.current();
    window.addEventListener("pointerdown", outside, true);
    window.addEventListener("resize", resize);
    return () => { window.removeEventListener("pointerdown", outside, true); window.removeEventListener("resize", resize); };
  }, [anchor, triggerToggles]);
  const dismiss = () => { close(); anchor.element.focus(); };
  return <div ref={menu} className="document-menu" role="menu" tabIndex={-1} aria-label="Document commands"
    onBlur={e => { if (e.relatedTarget && !e.currentTarget.contains(e.relatedTarget) && !(triggerToggles && anchor.element.contains(e.relatedTarget))) close(); }}
    onKeyDown={e => {
      if (e.key === "Escape" || e.key === "Tab") { if (e.key === "Escape") e.preventDefault(); dismiss(); return; }
      const items = Array.from(menu.current!.querySelectorAll<HTMLButtonElement>("button:not(:disabled)"));
      if (!items.length) return;
      const i = items.indexOf(document.activeElement as HTMLButtonElement);
      const next = {ArrowDown:(i+1)%items.length, ArrowUp:(i+items.length-1)%items.length, Home:0, End:items.length-1}[e.key];
      if (next !== undefined) { e.preventDefault(); items[next].focus(); }
    }}>
    {actions.map(action => <button key={action.id} tabIndex={-1} role="menuitem" disabled={!enabled.includes(action.id)}
      onClick={() => { dismiss(); run(action.id); }}>{action.label}</button>)}
  </div>;
}
