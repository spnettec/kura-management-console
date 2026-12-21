// SPDX-License-Identifier: EPL-2.0
import { configurationText } from "../i18n/configuration.ts";
import { useState } from "react";
import type { Configuration } from "../../src/features/configuration/model";
import { useResource, type LocalSession } from "../api";
import { Launch, Popup } from "../ChangeReview";
import { tr } from "../language";
import { Feedback, List, Search } from "../ui";

type Target = { pid:string; name:string; filter:string };
type Props = { api:LocalSession; pid:string; field:string };
function useTargets({api,pid,field}:Props) {
  const path = "local/v1/configuration/targets?"+new URLSearchParams({pid,field});
  return useResource(path,signal=>api.request<{targets:Target[]}>(path,{signal}));
}

export function TargetField(props:Props & { value:string; change:(v:string)=>void; disabled:boolean }) {
  const {value,change,disabled,field}=props;
  const choices=useTargets(props);
  return <div className="stack">
    <input aria-label={field} value={value} onChange={e=>change(e.target.value)} disabled={disabled}/>
    <Feedback {...choices}/>
    {!!choices.data?.targets.length && <select disabled={disabled} value="" aria-label={tr(configurationText.pickRunningService)}
      onChange={e=>{ if (e.target.value) change(e.target.value); }}>
      <option value="">{tr(configurationText.selectAServiceToFillTheTargetFilter)}</option>
      {choices.data.targets.map(t=><option key={t.pid} value={t.filter}>{t.pid===t.name?t.pid:t.name+" · "+t.pid}</option>)}
    </select>}
  </div>;
}

export function TargetLookup({api,view}:{api:LocalSession;view:Configuration}) {
  const fields = view.properties.filter(p=>p.id.endsWith(".target") && p.type==="STRING" && !p.redacted).map(p=>p.id);
  if (!fields.length) return null;
  const label=tr(configurationText.serviceReferences);
  return <Launch icon="configuration" label={label}>{close=>
    <Popup title={label+" · "+view.pid} close={close}>
      <TargetTable api={api} pid={view.pid} fields={fields}/>
    </Popup>}
  </Launch>;
}

function TargetTable({api,pid,fields}:{api:LocalSession;pid:string;fields:string[]}) {
  const [field,select]=useState(fields[0]);
  const [query,search]=useState("");
  const results=useTargets({api,pid,field});
  return <div className="stack">
    <div className="controls">
      <select value={field} aria-label={tr(configurationText.referenceField)} onChange={e=>select(e.target.value)}>
        {fields.map(name=><option key={name}>{name}</option>)}
      </select>
      <Search value={query} onChange={search} label={tr(configurationText.searchServices)}/>
    </div>
    <Feedback {...results}/>
    {results.data && <List name={tr(configurationText.bindingCandidates)}
      columns={["PID",tr(configurationText.serviceName),tr(configurationText.targetFilter)]}
      items={results.data.targets.filter(t=>(t.pid+" "+t.name).toLowerCase().includes(query.trim().toLowerCase()))}
      itemKey={t=>t.pid} row={t=>[t.pid,t.name,<code>{t.filter}</code>]}/>}
  </div>;
}
