// Original line icons share one stroke weight. The surrounding control supplies its name.
const paths = {
  objects: "M5 5h14v14H5z M3 3h4v4H3z M17 3h4v4h-4z M3 17h4v4H3z M17 17h4v4h-4z",
  highlight: "m5 15 9-11 5 4-9 11-5-4z M5 15l-2 5 6-1 M12 21h9",
  review: "M4 4h16v12h-8l-6 4v-4H4z M8 8h8 M8 12h5",
  more: "M4 12h.2 M12 12h.2 M20 12h.2",
  fitWidth: "M3 5v14 M21 5v14 M6 12h12 M9 9l-3 3 3 3 M15 9l3 3-3 3",
  undo: "M9 4 3 10l6 5 M4 10h10a6 6 0 0 1 0 12",
  redo: "m15 4 6 6-6 5 M20 10H10a6 6 0 0 0 0 12",
  close: "m6 6 12 12 M18 6 6 18",
  crop: "M6 3v15h15 M3 6h15v15",
  rotate: "M18 8a7 7 0 1 0 1 8 M18 3v5h-5",
  note: "M3 4h18v13h-9l-5 4v-4H3z M7 8h10 M7 12h6",
  zoomOut: "M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0z M15 15l6 6 M7 10h6",
  zoom: "M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0z M15 15l6 6 M7 10h6 M10 7v6",
  left: "m14 5-7 7 7 7", right: "m10 5 7 7-7 7",
  form: "M4 3h16v18H4z M7 7h3v3H7z M13 8h4 M7 14h10 M7 17h6",
  guide: "M12 6C9 4 6 4 2 5v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1z M12 6v14",
  focus: "M3 9V3h6 M15 3h6v6 M21 15v6h-6 M9 21H3v-6",
  folder: "M3 7V5a1 1 0 0 1 1-1h6l2 3h7a1 1 0 0 1 1 1v2 M3 8v11a1 1 0 0 0 1 1h14l3-10H7l-3 9",
  print: "M7 8V3h10v5 M7 17H4V9h16v8h-3 M7 14h10v7H7z M17 11h1",
  compare: "M9 4H3v15h6 M15 4h6v15h-6 M12 2v20 M6 8h2 M16 8h2 M6 12h2 M16 12h2",
  certificate: "M15 13a5 5 0 1 1 0-10 5 5 0 0 1 0 10z M12 13l-1 8 4-3 4 3-1-8 M3 6h4 M3 10h3 M3 14h5",
  shield: "M12 2.5 20 6v6c0 4.5-4 7.5-8 9.5C8 19.5 4 16.5 4 12V6z M9 12l2 2 4-5",
  export: "M11 4H5v16h13v-6 M13 4h7v7 M20 4l-9 9",
  save: "M4 3h13l3 3v15H4z M8 3v6h8V3 M8 21v-7h8v7",
  sidebar: "M3 4h18v16H3z M9 4v16 M5.5 8h1 M5.5 12h1",
  search: "M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0z M14.5 14.5 21 21",
  edit: "M4 20l4.5-1 12-12-3.5-3.5-12 12z M14.5 6l3.5 3.5",
  outline: "M9 6h11 M9 12h11 M9 18h11 M4 6h.5 M4 12h.5 M4 18h.5",
  pages: "M6 3h9l4 4v14H6z M14 3v5h5 M9 12h7 M9 15h5",
} as const;

export type IconName = keyof typeof paths;

export function ToolIcon({name}: {name: IconName}) {
  return <svg className="tool-icon" aria-hidden="true" focusable="false" viewBox="0 0 24 24"
    fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round">
    <path d={paths[name]}/>
  </svg>;
}
