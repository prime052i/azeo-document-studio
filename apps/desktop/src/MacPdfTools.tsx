import { useEffect, useState, type RefObject } from "react";
import { createPortal } from "react-dom";
import { DocumentMenu, type MenuAnchor } from "./DocumentMenu";
import { ToolIcon, type IconName } from "./ToolIcon";
import type { Action, ActionId, Tab } from "./workspace";

export type ToolbarCommands = { actions: Action[]; enabled: ActionId[]; run: (id: ActionId) => void };

type Props = ToolbarCommands & {
  tab: Tab;
  openInspector: () => void;
  finding: boolean;
  toggleFind: () => void;
  findButton: RefObject<HTMLButtonElement | null>;
};

export function MacPdfTools({tab, actions, enabled, run, openInspector, finding, toggleFind, findButton}: Props) {
  const [compact, setCompact] = useState(() => matchMedia("(max-width: 1000px)").matches);
  useEffect(() => {
    const limit = matchMedia("(max-width: 1000px)");
    const resize = () => setCompact(limit.matches);
    limit.addEventListener("change",resize);
    return () => limit.removeEventListener("change",resize);
  }, []);
  function button(label: string, icon: IconName, id: ActionId) {
    return <button className="mac-tool" disabled={!enabled.includes(id)} onClick={() => run(id)}>
      <ToolIcon name={icon}/>{label}
    </button>;
  }
  function menu(label: string, icon: IconName, ids: ActionId[]) {
    return <MacToolMenu {...{actions, enabled, run, label, icon, ids}}/>;
  }
  const more: ActionId[] = compact ? ["fit","width","actual"] : [];
  if (!tab.viewer_only) {
    if (compact) more.push("highlight","note","objects","form","review","compare","redact","sign","verify");
    more.push("rotate","crop","arrange","ocr","export","print");
  }
  more.push("documentTools","focusView");
  return <>
    {!tab.viewer_only && !compact && <>
      {button("Objects","objects","objects")}
      {button("Highlight","highlight","highlight")}
      {menu("Markup","note",["note","highlight"])}
      {button("Forms","form","form")}
      {menu("Review Tools","review",["review","compare","redact","sign","verify"])}
    </>}
    <span className="mac-tools-space" aria-hidden="true"/>
    <button ref={findButton} className="mac-tool" aria-expanded={finding} onClick={toggleFind}>
      <ToolIcon name="search"/>Find</button>
    {!tab.viewer_only && <>
      <button className="mac-tool" disabled={!enabled.includes("objects")} aria-expanded={tab.editingPdf}
        aria-controls={tab.editingPdf ? "pdf-inspector" : undefined} onClick={openInspector}>
        <ToolIcon name="edit"/>Edit PDF</button>
      {!compact && button("Compare","compare","compare")}
    </>}
    {menu("More","more",more)}
  </>;
}

export function MacToolMenu({actions, enabled, run, label, icon, ids}: ToolbarCommands & {
  label: string; icon?: IconName; ids: ActionId[];
}) {
  const [anchor, setAnchor] = useState<MenuAnchor | null>(null);
  return <>
    <button className={icon ? "mac-tool mac-popup" : "mac-sidebar-options"} aria-label={label} aria-haspopup="menu"
      aria-expanded={Boolean(anchor)} disabled={!ids.some(id => enabled.includes(id))}
      onClick={event => {
        const element = event.currentTarget;
        const {left, bottom} = element.getBoundingClientRect();
        setAnchor(current => current ? null : {element, x:left, y:bottom});
      }}>{icon && <><ToolIcon name={icon}/>{label}</>}</button>
    {anchor && createPortal(<DocumentMenu anchor={anchor} actions={ids.flatMap(id => actions.filter(a => a.id === id))}
      enabled={enabled} close={() => setAnchor(null)} run={run} triggerToggles/>, document.body)}
  </>;
}
