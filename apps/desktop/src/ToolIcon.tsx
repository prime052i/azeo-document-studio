// Original line icons share one stroke weight. The surrounding control supplies its name.
const paths = {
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

export function ToolIcon({name}: {name: keyof typeof paths}) {
  return <svg className="tool-icon" aria-hidden="true" focusable="false" viewBox="0 0 24 24"
    fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round">
    <path d={paths[name]}/>
  </svg>;
}
