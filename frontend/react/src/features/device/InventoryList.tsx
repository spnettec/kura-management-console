// SPDX-License-Identifier: EPL-2.0
import { useMemo, useState, type ReactNode } from "react";
import "./device.css";

export type Item = {
  name: string; version?: string; signed?: boolean; id?: number;
  type?: string; state?: string; bundleInfos?: Item[];
};
type Kind = "bundles" | "deploymentPackages" | "systemPackages";
const states = new Map([
  ["ACTIVE", ["运行中", "Active"]], ["RESOLVED", ["已解析", "Resolved"]],
  ["INSTALLED", ["已安装", "Installed"]], ["STARTING", ["启动中", "Starting"]],
  ["STOPPING", ["停止中", "Stopping"]], ["UNINSTALLED", ["已卸载", "Uninstalled"]],
]);
const names = {
  bundles: ["运行模块", "Bundles"], deploymentPackages: ["部署包", "Deployment packages"],
  systemPackages: ["系统包", "System packages"],
};
const object = (value: unknown): value is Record<string, unknown> => !!value && typeof value === "object" && !Array.isArray(value);
function valid(value: unknown, nested = false): value is Item {
  return object(value) && typeof value.name === "string" &&
    [value.version, value.type, value.state].every(v => v == null || typeof v === "string") &&
    (value.id == null || Number.isSafeInteger(value.id)) &&
    (value.signed == null || typeof value.signed === "boolean") &&
    (value.bundleInfos == null || (!nested && Array.isArray(value.bundleInfos) && value.bundleInfos.every(v => valid(v, true))));
}
export function inventoryRows(input: unknown, kind: Kind): Item[] | undefined {
  const rows = object(input) ? input[kind] ?? (kind === "systemPackages" ? input.packages : undefined) : input;
  return Array.isArray(rows) && rows.every(v => valid(v)) ? rows : undefined;
}

// An action addresses a name/version pair, not the numeric OSGi ID. Check the entire unfiltered list.
const protectedBundle = /^(org\.eclipse\.(osgi|equinox|kura\.(web|management|rest|core|configuration|http|identity))|org\.apache\.felix)/;
export function bundleAction(item: Item, rows: Item[]) {
  if (!item.id || item.id < 0 || !item.name.trim() || !item.version?.trim() || protectedBundle.test(item.name)
    || rows.filter(b => b.name === item.name && b.version === item.version).length !== 1) return;
  if (item.state === "ACTIVE") return "stop";
  if (item.state === "RESOLVED") return "start";
}

export function InventoryList({ items, kind, zh, action }: {
  items: Item[]; kind: Kind; zh: boolean; action?: (item: Item) => ReactNode;
}) {
  const [query, search] = useState("");
  const [filter, select] = useState("");
  const [page, turn] = useState(0);
  const [order, sort] = useState<{ key: "name" | "id"; desc: boolean }>({ key: kind === "bundles" ? "id" : "name", desc: false });
  const bundle = kind === "bundles", system = kind === "systemPackages";
  const lang = zh ? 0 : 1;
  const state = (value?: string) => states.get(value ?? "")?.[lang] ?? value ?? "—";
  const counts = useMemo(() => {
    const counts = new Map<string, number>();
    for (const b of items) if (b.state) counts.set(b.state, (counts.get(b.state) ?? 0) + 1);
    return counts;
  }, [items]);
  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const collator = new Intl.Collator(zh ? "zh-CN" : "en", {numeric:true});
    return items.filter(b => (!filter || filter === b.state) &&
      [b.id, b.name, b.version, b.type, b.state, ...b.bundleInfos?.map(i => i.name) ?? []].join(" ").toLowerCase().includes(q))
      .sort((a,b) => (order.desc ? -1 : 1) * (order.key === "id" ? (a.id ?? 0)-(b.id ?? 0) : collator.compare(a.name,b.name)));
  }, [items, query, filter, order, zh]);
  const start = Math.min(page, Math.max(0, Math.ceil(rows.length/20)-1)) * 20;
  const heading = (key: "name" | "id", label: string) => <th aria-sort={order.key !== key ? "none" : order.desc ? "descending" : "ascending"}>
    <button type="button" onClick={() => { turn(0); sort({key, desc: order.key === key && !order.desc}); }}>
      {label} <span aria-hidden>{order.key !== key ? "↕" : order.desc ? "↓" : "↑"}</span>
    </button></th>;
  const placeholder = zh ? "搜索名称、版本或 ID" : "Search name, version or ID";
  const badge = (value?: string) => <span className="gw-state" data-state={value} title={value}>{state(value)}</span>;
  return <div className="gw-inventory">
    <div className="gw-toolbar">
      <input type="search" aria-label={placeholder} placeholder={placeholder} value={query}
        onChange={e => { search(e.target.value); turn(0); }}/>
      {bundle && ["", ...new Set([...counts.keys(), ...(filter ? [filter] : [])])].map(key =>
        <button type="button" key={key} aria-pressed={filter === key} onClick={() => { select(key); turn(0); }}>
          {key ? state(key) : zh ? "全部状态" : "All states"} · {key ? counts.get(key) ?? 0 : items.length}
        </button>)}
    </div>
    {rows.length ? <div className="gw-table-scroll"><table aria-label={names[kind][lang]}>
      <thead><tr>{bundle && heading("id","ID")}{heading("name",zh ? "名称" : "Name")}
        <th>{zh ? "版本" : "Version"}</th>{bundle && <th>{zh ? "状态" : "State"}</th>}
        <th>{system ? zh ? "类型" : "Type" : zh ? "签名" : "Signed"}</th>
        {action && <th>{zh ? "操作" : "Actions"}</th>}</tr></thead>
      <tbody>{rows.slice(start,start+20).map((b,i) => <tr key={JSON.stringify([b.id,b.name,b.version,i])}>
        {bundle && <td>{b.id ?? "—"}</td>}<td><code>{b.name}</code>
          {!!b.bundleInfos?.length && <details><summary>{names.bundles[lang]} · {b.bundleInfos.length}</summary>
            {b.bundleInfos.map((child,j) => <div key={j}>{child.name} · {child.version} {badge(child.state)}</div>)}</details>}
        </td><td>{b.version || "—"}</td>{bundle && <td>{badge(b.state)}</td>}
        <td>{system ? b.type || "—" : b.signed == null ? "—" : b.signed ? zh ? "有" : "Yes" : zh ? "无" : "No"}</td>
        {action && <td>{action(b) ?? "—"}</td>}</tr>)}</tbody>
    </table></div> : <p role="status">{zh ? "暂无匹配记录" : "No matching records"}</p>}
    {!!rows.length && <div className="gw-toolbar"><span>{start+1} – {Math.min(start+20, rows.length)} / {rows.length}</span>
      {rows.length>20 && <><button type="button" disabled={!start} onClick={() => turn(start/20-1)}>{zh ? "上一页" : "Previous"}</button>
      <button type="button" disabled={start+20>=rows.length} onClick={() => turn(start/20+1)}>{zh ? "下一页" : "Next"}</button></>}
    </div>}
  </div>;
}
