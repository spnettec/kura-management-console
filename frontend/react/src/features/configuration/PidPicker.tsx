// SPDX-License-Identifier: EPL-2.0
import { useEffect, useId, useRef, useState } from "react";
import { useI18n } from "../../i18n/I18n";

// Expand in the form's flow even inside a scrollable snapshot or a dialog.
// The input is a filter only. A free-form string can never be a request target.
export function PidPicker({ items, pid, disabled, choose }: {
  items: string[]; pid?: string; disabled: boolean; choose: (pid: string) => void;
}) {
  const { t } = useI18n();
  const id = useId();
  const [query, setQuery] = useState<string>();
  const [index, move] = useState(-1);
  const [limit, extend] = useState(40);
  const current = useRef<HTMLLIElement>(null);
  const expanded = !disabled && query !== undefined;
  const term = query?.trim().toLowerCase() ?? "";
  const rows = expanded ? items.filter(s => s.toLowerCase().includes(term)) : [];
  useEffect(() => { current.current?.scrollIntoView({block:"nearest"}); }, [index]);
  function search(text?: string) { setQuery(text); move(-1); extend(40); }
  function pick(value: string) { search(); if (value !== pid) choose(value); }
  return <div className="gw-pids">
    <input id={id} role="combobox" autoComplete="off" aria-autocomplete="list"
      aria-controls={id+"-items"} aria-expanded={expanded} aria-label={t("configuration.pid")}
      aria-activedescendant={index >= 0 && expanded ? id+"-"+index : undefined}
      placeholder={expanded ? t("configuration.choose") : pid} disabled={disabled}
      value={query ?? pid ?? ""} title={pid} onFocus={e => e.target.select()}
      onClick={() => { if (!expanded) search(""); }} onBlur={() => search()}
      onChange={e => search(e.target.value)}
      onKeyDown={e => {
        if (e.nativeEvent.isComposing) return;
        if (e.key === "Escape" && expanded) { e.preventDefault(); e.stopPropagation(); search(); }
        if (e.key === "Enter" && expanded) {
          e.preventDefault();
          const value = rows[index] ?? (rows.length === 1 ? rows[0] : undefined);
          if (value) pick(value);
        }
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
          e.preventDefault();
          if (!expanded) { search(""); move(0); return; }
          const next = Math.min(rows.length-1, Math.max(0,index+(e.key === "ArrowDown" ? 1 : -1)));
          if (next >= limit) extend(limit+40);
          move(next);
        }
      }}/>
    {expanded && <ul role="listbox" id={id+"-items"} aria-label={t("configuration.pid")} key={query}
      onScroll={e => {
        const box = e.currentTarget;
        if (box.scrollTop + box.clientHeight >= box.scrollHeight-20 && limit < rows.length) extend(limit+40);
      }}>
      {rows.slice(0,limit).map((value,i) =>
        <li role="option" id={id+"-"+i} key={value} aria-selected={pid === value} ref={index === i ? current : undefined}
          data-active={index === i} onMouseDown={e => e.preventDefault()} onClick={() => pick(value)}>{value}</li>)}
      {!rows.length && <li role="presentation">{t("configuration.empty")}</li>}
    </ul>}
  </div>;
}
