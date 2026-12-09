import { useEffect, useRef, useState, type ReactNode } from "react";
import { ToolIcon, type IconName } from "./ToolIcon";
import type { Action, ActionId } from "./workspace";

const commandIcons: Partial<Record<ActionId, IconName>> = {
  focusView:"focus", open:"folder", save:"save", export:"export", print:"print", close:"close", find:"search",
  undoDocument:"undo", redoDocument:"redo", objects:"edit", ocr:"search", sidebar:"sidebar",
  outline:"outline", fit:"zoom", width:"zoom", actual:"zoom", firstPage:"left", previousPage:"left",
  nextPage:"right", lastPage:"right", previousTab:"left", nextTab:"right", rotate:"rotate", crop:"crop",
  merge:"compare", layers:"pages", note:"note", highlight:"edit", review:"edit", compare:"compare",
  form:"form", redact:"shield", encrypt:"shield", sign:"certificate", verify:"certificate", guide:"guide",
};

export function CommandRibbon({ actions, enabled, run, children }: {
  actions: Action[]; enabled: ActionId[]; run: (id: ActionId) => void; children: ReactNode;
}) {
  const [group, setGroup] = useState<string | null>(null);
  const groups = ["Home", ...new Set(actions.map(action => action.group))];
  return <>
    <nav aria-label="Command categories" className="ribbon-tabs">
      {groups.map((name, i) => <button key={name} aria-expanded={group === name}
        onClick={() => setGroup(current => current === name ? null : name)} onKeyDown={e => {
          const next = {ArrowLeft:(i + groups.length - 1) % groups.length, ArrowRight:(i + 1) % groups.length,
            Home:0, End:groups.length - 1}[e.key];
          if (next === undefined) return;
          e.preventDefault(); setGroup(groups[next]);
          (e.currentTarget.parentElement?.children[next] as HTMLButtonElement)?.focus();
        }}>{name}</button>)}
    </nav>
    {group === null ? null : group === "Home" ? children :
      <div className="ribbon-commands" role="group" aria-label={group + " commands"}>
        {actions.filter(command => command.group === group).map(command =>
          <button key={command.id} data-command={command.id} disabled={!enabled.includes(command.id)}
            onClick={() => run(command.id)}><ToolIcon name={commandIcons[command.id] ?? (group === "Convert" ? "export" : "pages")}/>{command.label}</button>)}
      </div>}
  </>;
}

export function WorkspaceGuide({close, mac}: {close: () => void; mac: boolean}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => { dialog.current?.showModal(); }, []);
  return <dialog ref={dialog} className="workspace-guide" aria-labelledby="guide-title" onCancel={close}>
    <h2 id="guide-title">Workspace guide</h2>
    <dl>
      {mac ? <>
        <dt>File → Export</dt><dd>Choose an output format and save a local copy.</dd>
        <dt>View and Go</dt><dd>Show the sidebar, fit the page or jump to a page. Focus View gives the document more space.</dd>
        <dt>Edit and Arrange</dt><dd>Find text, recognize text, crop or rotate a page, or reorder and extract pages.</dd>
        <dt>Tools and Format</dt><dd>Add a note, highlight a region or fill a form under Tools. Choose Format to redact regions.</dd>
      </> : <><dt>File and View</dt><dd>Open a local document, switch views, jump to a page or search its text. Use Focus view for more space. Press Escape to restore the workspace.</dd>
      <dt>Edit and Page Layout</dt><dd>Choose a PDF tool, set its options in the inspector, then save an edited copy.</dd>
      <dt>Convert</dt><dd>Choose an output format and a destination. Markdown documents can publish to HTML or EPUB.</dd>
      <dt>Review, Forms and Protect</dt><dd>Add notes, fill fields, compare open PDFs or create protected copies.</dd></>}
      <dt>Large PDFs</dt><dd>Reading mode supports up to 5,000 pages and 2 GiB. Find searches the current page.</dd>
    </dl><button onClick={close}>Close</button>
  </dialog>;
}
