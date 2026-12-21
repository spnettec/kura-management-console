// SPDX-License-Identifier: EPL-2.0
import { apiText } from "./i18n/api.ts";
import { commonText } from "./i18n/common.ts";
import { Component, useState, type ReactNode } from "react";
import {useBranding} from "./operations/Theme";
import { tr } from "./language";

const paths = {
  services: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 17h6m-3-3v6",
  diagnostics: "M3 12h4l3-9 4 18 3-9h4 M3 6V3h3 M18 21h3v-3",
  protection: "M12 2 4 5v6q0 7 8 11Q20 18 20 11V5z M8 11l3 3 5-6",
  events: "M3 5h16M3 11h8M3 17h6M17 12a5 5 0 1 0 .001 0M17 14v3l2 1",
  remote: "M7 6h10M7 18h10M12 6v12M3 3h4v6H3zM17 3h4v6h-4zM3 15h4v6H3zM17 15h4v6h-4z",
  ssl: "M12 2 4 5v6q0 7 8 11Q20 18 20 11V5z M9 11h6v5H9z M10 11V9a2 2 0 0 1 4 0v2",
  logs: "M5 3h14v18H5z M8 8h8M8 12h8M8 16h5",
  scripts: "m7 7-5 5 5 5M17 7l5 5-5 5M14 4l-4 16",
  plus: "M12 5v14M5 12h14",
  transfer: "M8 3v13m-4-4 4 4 4-4M16 21V8m-4 4 4-4 4 4",
  remove: "M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
  check: "m5 12 4 4L19 6",
  copy: "M9 9h11v12H9zM15 6V3H4v12h2",
  home: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  device: "M4 3h16v7H4z M4 14h16v7H4z M7 6.5h1m3 0h5m-9 11h1m3 0h5",
  drivers: "M8 3v5m8-5v5 M5 8h14v3a7 7 0 0 1-14 0z M12 18v4",
  wires: "M2 9h6v6H2z M16 3h6v6h-6z M16 15h6v6h-6z M8 12h4V6h4m-4 6v6h4",
  configuration: "M3 6h3m4 0h11M3 12h11m4 0h3M3 18h4m4 0h10M6 4h4v4H6z M14 10h4v4h-4z M7 16h4v4H7z",
  snapshots: "M3 10a9 9 0 1 1 1 7M3 4v6h6M12 7v5l4 2",
  inventory: "M12 2 2 7l10 5 10-5z M2 7v10l10 5 10-5V7M12 12v10M7 4.5l10 5",
  users: "M15 21v-2a5 5 0 0 0-5-5H8a5 5 0 0 0-5 5v2M5 7a4 4 0 1 0 8 0 4 4 0 0 0-8 0M17 4a4 4 0 0 1 0 7m1 4q3 1 3 5",
  account: "M8 8a4 4 0 1 0 8 0 4 4 0 0 0-8 0 M4 21a8 7 0 0 1 16 0",
  keys: "M11 14a5.5 5.5 0 1 1-2-2L18 3h4v4h-3v3h-3l-5 5M6.5 17.5h.1",
  certificates: "M12 2 3.5 5v6q0 7 8.5 11Q20.5 18 20.5 11V5z M8 12l3 3 5-6",
  network: "M9 2h6v6H9z M2 16h6v6H2z M16 16h6v6h-6z M12 8v4M5 16v-4h14v4",
  cloud: "M6 19a5 5 0 0 1-1-10 7 7 0 0 1 13-.5A5.4 5.4 0 0 1 18 19Z",
  deployment: "M12 3v12m-5-5 5 5 5-5M3 14v6h18v-6",
  back: "M19 12H5m6 6-6-6 6-6",
  next: "m9 6 6 6-6 6",
  refresh: "M3 10a9 9 0 0 1 16-4l2 3M21 4v5h-5m5 5a9 9 0 0 1-16 4l-2-3m0 5v-5h5",
  menu: "M3 5h18M3 12h18M3 19h18",
  close: "m5 5 14 14M5 19 19 5",
  logout: "M10 3H4v18h6m0-9h11m-5-5 5 5-5 5",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6",
  launch: "M14 3h7v7M11 13 21 3m-3 11v6H4V6h6",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 4v3",
  globe: "M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0M3 12h18m-9-9c-5 4-5 14 0 18 5-4 5-14 0-18",
  clock: "M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0M12 7v5l4 2",
  status: "M2 12h5l3-8 4 16 3-8h5",
  help: "M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0 M12 11v5m0-9v.1",
};
export type Glyph = keyof typeof paths;
export function Icon({ name, size = 18 }: { name: Glyph; size?: number }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]} /></svg>;
}
export function Brand() {
  const {brand,title,logo}=useBranding();
  return <div className="brand">{logo?<img alt={brand} src={logo}/>:<b>{brand}</b>}<span/><strong>{title}</strong></div>;
}

export function Page({ title, description, tools, children }: {
  title: string; description?: ReactNode; tools?: ReactNode; children: ReactNode;
}) {
  return <main className="local-page"><div className="page-heading">
    <div><h1>{title}</h1>{description && <p>{description}</p>}</div>
    {tools && <div className="controls">{tools}</div>}
  </div>{children}</main>;
}
export function Refresh({ reload, busy }: { reload: () => void; busy?: boolean }) {
  return <button className="with-icon" type="button" disabled={busy} onClick={reload}>
    <Icon name="refresh" size={16}/>{tr(commonText.refresh)}</button>;
}
export function Feedback({ data, error, reload }: { data?: unknown; error?: string; reload?: () => void }) {
  return error ? <div className="feedback" role="alert">{error}
    {reload && <button type="button" onClick={reload}>{tr(commonText.readAgain)}</button>}</div> :
    data == null ? <div className="feedback" role="status"><span className="spinner" />{tr(commonText.loading)}</div> : null;
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="local-empty"><Icon name="help" size={22}/>{children}</div>;
}
export function Details({ rows }: { rows: [string, ReactNode][] }) {
  return <dl className="kv">{rows.map(([key, value]) =>
    <div key={key}><dt>{key}</dt><dd>{value === "" || value == null || value === "N/A" ? "—" : value}</dd></div>)}</dl>;
}
export function Search({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return <div className="local-search"><Icon name="search" size={17}/>
    <input type="search" aria-label={label} placeholder={label} value={value} onChange={e => onChange(e.target.value)}/></div>;
}

export function List<T>({ items, columns, row, name, limit = 20, itemKey }: {
  items: T[]; columns: string[]; row: (item: T) => ReactNode[]; name: string; limit?: number; itemKey: (item: T) => string;
}) {
  const [page, change] = useState(0);
  const pages = Math.max(1, Math.ceil(items.length / limit));
  const index = Math.min(page, pages - 1);
  if (!items.length) return <Empty>{tr(apiText.noMatchingRecords)}</Empty>;
  return <><div className="table-scroll"><table aria-label={name} className="local-table">
    <thead><tr>{columns.map(label => <th key={label} scope="col">{label}</th>)}</tr></thead>
    <tbody>{items.slice(index * limit, (index + 1) * limit).map(item => <tr key={itemKey(item)}>
      {row(item).map((cell, i) => <td key={columns[i]}>{cell}</td>)}</tr>)}</tbody>
  </table></div>
  <div className="local-pager"><span>{index * limit + 1} – {Math.min((index + 1) * limit, items.length)} / {items.length}</span>
    {pages > 1 && <><button disabled={!index} onClick={() => change(index - 1)}>{tr(commonText.previous)}</button>
    <span>{index + 1} / {pages}</span>
    <button disabled={index === pages - 1} onClick={() => change(index + 1)}>{tr(commonText.next)}</button></>}
  </div></>;
}

export class PageError extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    return this.state.failed ? <div role="alert" className="feedback">
      {tr(apiText.pageUnavailableCheckTheServiceAndReload)}
      <button onClick={() => location.reload()}>{tr(apiText.reload)}</button></div> : this.props.children;
  }
}
