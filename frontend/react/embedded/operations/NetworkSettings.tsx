// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { networkText } from "../i18n/network.ts";
import { useState, type FormEvent } from "react";
import { type LocalSession, RequestError, useResource } from "../api";
import { useAction } from "../actions";
import { tr } from "../language";
import { Feedback, List, Refresh, Search } from "../ui";

const endpoints = {
  networkManager:"NetworkConfigurationService",
  legacyIpv4:"FirewallConfigurationService",
  legacyIpv6:"ipv6.FirewallConfigurationServiceIPv6"
};
type Backend = keyof typeof endpoints;
type Attribute = { id:string; name:string; description?:string; type:string; cardinality:number; defaultValue?:string;
  option?:{ value:string; label:string }[]; min?:string; max?:string; isRequired?:boolean };
type Property = { type:string; value:unknown };
type Config = { pid:string; definition?:{ ad?:Attribute[] }; properties:Record<string,Property> };
type Props = { api:LocalSession; available:(key:string)=>boolean };
const base = "networkConfiguration/v1/configurableComponents/configurations";
const pidOf = (backend:Backend) => "org.eclipse.kura.net.admin."+endpoints[backend];
const changed = () => new RequestError("CONFLICT",tr(networkText.networkSettingsOrProviderChangedRefreshAndReview));
const invalid = () => new Error(tr(networkText.checkFieldTypesLimitsAndRequiredValues));
const caption = (key:Backend) => key==="networkManager" ? "NetworkManager" : key==="legacyIpv4" ? "IPv4" : "IPv6";
async function read(api:LocalSession,backend:Backend,signal:AbortSignal) {
  const pid = pidOf(backend);
  const answer = await api.request<{configs:Config[]}>(base+"/byPid",{body:{pids:[pid]},mutation:false,signal});
  if (answer.configs.length!==1 || answer.configs[0].pid!==pid) throw changed();
  return answer.configs[0];
}
const signature = (config:Config) => JSON.stringify(Object.keys(config.properties).sort().map(key=>[key,config.properties[key].type,config.properties[key].value]));

export default function NetworkSettings({api,available}:Props) {
  const enabled = (Object.keys(endpoints) as Backend[]).filter(available);
  const [selected,select] = useState<Backend>();
  const current = selected && enabled.includes(selected) ? selected : enabled[0];
  if (!current) return null;
  return <section className="surface stack">
    <h2>{tr(networkText.localNetworkSettings)}</h2>
    <p className="notice">{tr(networkText.theseChangesApplyDirectlyAndCanCutOff)}</p>
    <div className="controls">{enabled.map(key=><button key={key} aria-pressed={current===key}
      onClick={()=>{
        if (current!==key && canLeave()) select(key);
      }}>{key==="networkManager"?caption(key):tr(networkText.firewall)+caption(key)}</button>)}</div>
    <Provider key={current} api={api} backend={current}/>
  </section>;
}
function canLeave() {
  return !document.querySelector("[data-network-edit=true]") || confirm(tr(networkText.discardPendingNetworkEdits));
}
type EditorProps = { config:Config; disabled:boolean; save:(fields:Record<string,Property>)=>void };
function Provider({api,backend}:{api:LocalSession;backend:Backend}) {
  const view = useResource(backend, signal=>read(api,backend,signal));
  const action = useAction();
  const config = view.data;
  const [section,select]=useState<Section>("open.ports");
  function save(properties:Record<string,Property>) {
    if (!config || action.disabled || !Object.keys(properties).length) return;
    if (!confirm(tr(networkText.applyNowAccessCanBeLostConfirmAn)
        +"\n"+caption(backend)+" · "+Object.keys(properties).join("\n"))) return;
    void action.run(async signal=>{
      const features = await api.capabilities(signal);
      if (!features.features.includes(backend) || signature(config)!==signature(await read(api,backend,signal))) throw changed();
      await api.request(base+"/_update",{method:"PUT",signal,body:{configs:[{pid:config.pid,properties}],takeSnapshot:true}});
      view.reload();
      return tr(networkText.theGatewayAcceptedTheUpdateVerifySettingsAnd);
    });
  }
  return <>
    <div className="controls"><Refresh busy={action.busy} reload={()=>{if(canLeave()){action.reset(); view.reload();}}}/></div>
    <Feedback {...view}/>{action.notice}
    {config && (backend==="networkManager" ?
      <Adapters config={config} disabled={action.disabled} save={save}/> :
      <Rules section={section} select={select} config={config} disabled={action.disabled} save={save} ipv6={backend==="legacyIpv6"}/>)}
  </>;
}

const prefix = /^net\.interface\.(.+?)\.config\.(.+)$/;
const secret = (a:Attribute) => a.type==="PASSWORD" || /password|passphrase|secret|(^|\.)(psk|pin|puk|passkey)($|\.)/i.test(a.id);
const initial = (config:Config,a:Attribute) => {
  if (secret(a)) return "";
  const value = config.properties[a.id]?.value ?? a.defaultValue;
  return Array.isArray(value) ? value.join("\n") : value==null?"":String(value);
};
function property(a:Attribute,raw:string) {
  const scalar = (v:string) => {
    if (a.type==="BOOLEAN") {
      if (!["true","false"].includes(v)) throw invalid();
      return v==="true";
    }
    if (["STRING","PASSWORD","CHAR","CHARACTER"].includes(a.type)) {
      if (a.isRequired && !v || /CHAR/.test(a.type) && v.length!==1) throw invalid();
      return v;
    }
    if (!["INTEGER","LONG","SHORT","BYTE","FLOAT","DOUBLE"].includes(a.type) || !v.trim()) throw invalid();
    const value=Number(v);
    if (!Number.isFinite(value) || (!["FLOAT","DOUBLE"].includes(a.type) && !Number.isSafeInteger(value))
      || (a.min && value<Number(a.min)) || (a.max && value>Number(a.max))) throw invalid();
    return value;
  };
  if (!a.cardinality) return {type:a.type,value:scalar(raw)};
  const lines=raw===""?[]:raw.split(/\r?\n/);
  if (lines.length>Math.abs(a.cardinality)) throw invalid();
  return {type:a.type,value:lines.map(scalar)};
}

function Adapters({config,save,disabled}:EditorProps) {
  const attrs = (config.definition?.ad??[]).filter(a=>prefix.test(a.id));
  const names = [...new Set(attrs.map(a=>a.id.match(prefix)![1]))];
  const [name,pick]=useState(names[0]);
  const [draft,edit]=useState<Record<string,string>>({});
  const [filter,search]=useState("");
  const [error,fail]=useState("");
  const dirty=Object.keys(draft).length>0;
  const fields=attrs.filter(a=>a.id.match(prefix)![1]===name);
  const groups=new Map<string,Attribute[]>();
  fields.filter(a=>(a.name+" "+a.id).toLowerCase().includes(filter.trim().toLowerCase())).forEach(a=>{
    const group=a.id.match(prefix)![2].split(".")[0];
    if (!groups.has(group)) groups.set(group,[]);
    groups.get(group)!.push(a);
  });
  function apply(e:FormEvent) {
    e.preventDefault();
    fail("");
    try { save(Object.fromEntries(fields.filter(a=>Object.hasOwn(draft,a.id)).map(a=>[a.id,property(a,draft[a.id])]))); }
    catch(e) { fail((e as Error).message); }
  }
  if (!names.length) return <p>{tr(networkText.noInterfaceDefinitionsFromThisProvider)}</p>;
  return <form onSubmit={apply} className="stack" autoComplete="off" data-network-edit={dirty} data-dirty={dirty}>
    <div className="controls">
      <select aria-label={tr(networkText.configureAdapter)} value={name} disabled={disabled} onChange={e=>{
        if (canLeave()) {pick(e.target.value);edit({});fail("");search("");}
      }}>{names.map(n=><option key={n}>{n}</option>)}</select>
      <Search label={tr(networkText.filterSettings)} value={filter} onChange={search}/>
      <button className="primary" disabled={disabled||!dirty}>{tr(networkText.applyChanges)} · {Object.keys(draft).length}</button>
    </div>
    {error && <p role="alert">{error}</p>}
    {Array.from(groups,([group,items])=><details key={name+"-"+group} open={!!filter || group==="ip4"}>
      <summary>{({ip4:"IPv4",ip6:"IPv6",wifi:"Wi-Fi",modem:tr(networkText.cellular)} as Record<string,string>)[group]??group.toUpperCase()} · {items.length}</summary>
      <div className="ops-columns network-fields">{items.map(a=>{
        const value=draft[a.id] ?? initial(config,a);
        const change=(v:string)=>{const next={...draft}; if(v===initial(config,a)) delete next[a.id];else next[a.id]=v;edit(next);fail("");};
        const options=a.option?.length?a.option:a.type==="BOOLEAN"?[{value:"true",label:tr(commonText.yes)},{value:"false",label:tr(commonText.no)}]:[];
        return <label key={a.id}><span>{a.name||a.id} {draft[a.id]!=null?" •":""}</span>
          {secret(a)?<input type="password" value={value} autoComplete="new-password" placeholder={tr(networkText.emptyPreservesTheValue)} onChange={e=>change(e.target.value)}/>:
          a.cardinality?<textarea rows={3} value={value} onChange={e=>change(e.target.value)}/>:
          options.length?<select value={value} onChange={e=>change(e.target.value)}>
            {!options.some(o=>o.value===value) && <option>{value}</option>}
            {options.map(o=><option key={o.value} value={o.value}>{o.label}</option>)}</select>:
          <input value={value} onChange={e=>change(e.target.value)}/>}
          <small>{a.id.match(prefix)![2]}{a.cardinality?tr(networkText.oneValuePerLine):""}</small>
          {a.description && <small>{a.description}</small>}
        </label>;
      })}</div></details>)}
    {!groups.size && <small>{tr(networkText.noMatchingFields)}</small>}
  </form>;
}

type Section="open.ports"|"port.forwarding"|"nat";
function columns(key:Section) {
  const common=[tr(networkText.allowedCidr),tr(networkText.allowedMac),tr(networkText.sourcePorts)];
  const protocol=tr(commonText.protocol);
  const mask=tr(commonText.masquerade);
  if (key==="open.ports") return [tr(networkText.openPort),protocol,common[0],tr(networkText.allowedInterface),
    tr(networkText.excludedInterface),common[1],common[2]];
  if (key==="port.forwarding") return [tr(networkText.ingress),tr(networkText.egress),tr(networkText.destinationIp),protocol,
    tr(networkText.inputPort),tr(networkText.outputPort),mask,...common];
  return [tr(networkText.sourceInterface),tr(networkText.destinationInterface),protocol,tr(networkText.source),tr(networkText.destination),mask];
}
function Rules({ipv6,config,disabled,save,section,select}:EditorProps & {ipv6:boolean; section:Section; select:(next:Section)=>void}) {
  const key=(ipv6?"firewall.ipv6.":"firewall.")+section;
  const labels=columns(section);
  const [editing,edit]=useState<number>();
  const current=config.properties[key]?.value??"";
  const encoded=typeof current==="string"?current.split(";").filter(Boolean):[];
  const rows=encoded.map(v=>v.split(","));
  const valid=typeof current==="string" && rows.every(r=>r.length===labels.length+1 && r.at(-1)==="#");
  const submit=(records:string[])=>save({[key]:{type:"STRING",value:records.map(r=>r+";").join("")}});
  const protocol=section==="open.ports"?1:section==="port.forwarding"?3:2;
  const mask=section==="open.ports"?-1:section==="port.forwarding"?6:5;
  const title=section==="open.ports"?tr(networkText.openPorts):section==="port.forwarding"?tr(commonText.portForwarding):"NAT";
  return <div className="stack" data-network-edit={editing!=null} data-dirty={editing!=null}>
    <div className="controls">
      <select aria-label={tr(networkText.ruleType)} value={section} onChange={e=>select(e.target.value as Section)} disabled={editing!=null}>
        <option value="open.ports">{tr(networkText.openPorts)}</option><option value="port.forwarding">{tr(commonText.portForwarding)}</option>
        <option value="nat">NAT</option>
      </select>
      <button disabled={disabled||!valid||editing!=null} onClick={()=>edit(rows.length)}>{tr(networkText.addRule)}</button>
    </div>
    {!valid?<p className="feedback">{tr(networkText.existingRulesCannotBeParsedLosslesslyEditingDisabled)}</p>:
      <List name={title} items={rows.map((r,i)=>({r,i}))} itemKey={({i})=>String(i)} columns={[...labels,tr(commonText.actions)]}
        row={({r,i})=>[...r.slice(0,-1).map(v=>v||"—"),<div className="controls">
          <button disabled={disabled||editing!=null} onClick={()=>edit(i)}>{tr(commonText.edit)}</button>
          <button disabled={disabled||editing!=null} onClick={()=>submit(encoded.filter((_,n)=>n!==i))}>{tr(commonText.remove)}</button>
        </div>]}/>}
    {editing!=null && <form className="stack" onSubmit={e=>{
      e.preventDefault();
      const fd=new FormData(e.currentTarget);
      const next=encoded.slice();
      next[editing]=labels.map((_,i)=>String(fd.get(String(i))).trim()).join(",")+",#";
      submit(next);
    }}>
      <h3>{title} · {editing+1}</h3>
      <div className="ops-columns network-fields">{labels.map((label,i)=>{
        const value=rows[editing]?.[i];
        const range=section==="open.ports"&&i===0;
        const port=section==="port.forwarding" && (i===4||i===5);
        return <label key={label}>{label}
          {i===protocol?<select name={String(i)} defaultValue={value??"tcp"}>
            {section==="nat" && <option value="">{tr(networkText.all)}</option>}
            <option>tcp</option><option>udp</option></select>:
          i===mask?<select name={String(i)} defaultValue={value??"false"}><option value="false">{tr(commonText.no)}</option>
            <option value="true">{tr(commonText.yes)}</option></select>:
          <input name={String(i)} defaultValue={value} maxLength={256}
            required={range||port||section==="port.forwarding"&&i===2||section==="nat"&&i<2}
            type={port?"number":"text"} min={port?1:undefined} max={port?65535:undefined}
            pattern={port?undefined:range?"[0-9]{1,5}(:[0-9]{1,5})?":"[^,;#]*"} placeholder={range?"443 · 8000:8010":""}/>}
        </label>;
      })}</div>
      <div className="controls"><button type="button" disabled={disabled} onClick={()=>edit(undefined)}>{tr(commonText.cancel)}</button>
        <button className="primary" disabled={disabled}>{tr(networkText.applyRule)}</button></div>
    </form>}
  </div>;
}
