// SPDX-License-Identifier: EPL-2.0
import { useState, type ReactNode } from "react";
import "./services.css";

export type ServiceItem = { pid: string; name?: string; factory?: string | null };
export function ServiceList<T extends ServiceItem>({ items, selected, disabled, select, zh, icon }: {
  items: T[]; selected?: string; disabled: boolean; select: (item: T) => void; zh: boolean; icon?: ReactNode;
}) {
  const [query, search] = useState("");
  const [limit, more] = useState(50);
  const term = query.trim().toLowerCase();
  const matches = items.filter(item => [item.name, item.pid, item.factory].some(s => s?.toLowerCase().includes(term)));
  const hint = zh ? "搜索名称、PID 或工厂" : "Search name, PID or factory";
  return <div className="gw-directory">
    <div className="gw-search"><input type="search" placeholder={hint} aria-label={hint} value={query}
      onChange={e => { search(e.target.value); more(50); }}/>
      <small aria-live="polite">{matches.length} / {items.length}</small></div>
    <div className="service-items" key={term}>
      {matches.slice(0,limit).map(item =>
        <button key={item.pid} type="button" data-service={item.pid} disabled={disabled}
          aria-pressed={selected === item.pid} onClick={() => select(item)}>
          {icon}<span><strong>{item.name || item.pid}</strong>
            {item.name && <small dir="ltr">{item.pid}</small>}
            {item.factory && <span dir="ltr" className="gw-factory">{item.factory}</span>}
          </span>
        </button>)}
      {!matches.length && <p role="status">{zh ? "没有匹配的记录" : "No matching records"}</p>}
      {matches.length > limit && <button type="button" onClick={() => more(limit+50)}>
        {zh ? "显示更多" : "Show more"}</button>}
    </div>
  </div>;
}
