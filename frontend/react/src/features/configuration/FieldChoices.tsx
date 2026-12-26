// SPDX-License-Identifier: EPL-2.0
import "./choices.css";
import { useId, useState } from "react";

type Choice = { value: string; label?: string | null };

// Keep options inside the scrolling form. A portalled menu can obscure the
// field name or remain in the wrong position when a nested scroller moves.
export function FieldChoices({ id, options, value, disabled, change, zh }: {
  id: string; options?: readonly Choice[]; value: string; disabled: boolean;
  change: (value: string) => void; zh: boolean;
}) {
  const name = useId();
  const [query, filter] = useState("");
  const choices = options?.length ? options : [
    { value: "true", label: zh ? "是" : "Yes" }, { value: "false", label: zh ? "否" : "No" },
  ];
  const visible = choices.filter(o => [o.label, o.value].some(v => v?.toLowerCase().includes(query.trim().toLowerCase())));
  const hint = zh ? "搜索选项" : "Search options";
  return <div className="field-choices" role="radiogroup" aria-label={id}>
    {choices.length > 8 && <input type="search" aria-label={hint} placeholder={hint} disabled={disabled}
      value={query} onChange={e => filter(e.target.value)}/>}
    <div>{visible.map(option => <label key={option.value}>
      <input type="radio" name={name} value={option.value} disabled={disabled} checked={value === option.value}
        onChange={() => change(option.value)}/>
      <span>{option.label || option.value || "—"}</span>
    </label>)}
    {!visible.length && <span role="status">{zh ? "无匹配选项" : "No matching options"}</span>}</div>
  </div>;
}
