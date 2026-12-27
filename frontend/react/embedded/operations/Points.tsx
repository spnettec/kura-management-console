// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { driversText } from "../i18n/drivers.ts";
import { useState } from "react";
import { type LocalSession, type PointWriter, type Detail, RequestError, useResource } from "../api";
import { useAction } from "../actions";
import { Launch, Popup } from "../ChangeReview";
import { metadataLocale, tr } from "../language";
import { Empty, Feedback, Search } from "../ui";

type Catalog = { drivers:string[]; instances:Record<string,string>; factories:{factory:string;kind:string}[] };
type Column = { id:string;name:string;type:string;description?:string;min?:string;max?:string;initial?:string;
  required:boolean;options:{value:string;label:string}[] };
const base = "local/v1/points/";
const literal = (text?:string) => text && !/^%[a-zA-Z0-9_.-]+$/.test(text) ? text : "";
function Descriptor({api, query}:{api:LocalSession;query:string}) {
  const request = query + "&locale=" + metadataLocale();
  const result=useResource(request, async signal=>{
    try { return await api.request<{columns:Column[]}>(base+"descriptor?"+request,{signal}); }
    catch(e) {
      if (e instanceof RequestError && e.code==="SCHEMA_UNAVAILABLE") throw new Error(
        tr(driversText.noDescriptorWasPublishedEnableADriverInstance));
      throw e;
    }
  });
  return <><Feedback {...result}/>{result.data &&
    <div className="point-schema">{result.data.columns.map(c=>{
      const title=literal(c.name)||c.id;
      const description=literal(c.description);
      return <details key={c.id}>
      <summary><b>{title}</b>{title!==c.id && <> · {c.id}</>} <small>{c.type}{c.required?" *":""}</small></summary>
      {description && <p>{description}</p>}
      <p>{tr(driversText.default)} {c.initial ?? "—"}
        {(c.min!=null || c.max!=null) && <> · {c.min || "—"} … {c.max || "—"}</>}</p>
      {c.options.length>0 && <p>{c.options.map(o=>o.value===o.label||!literal(o.label)?o.value:o.value+" ("+o.label+")").join(" / ")}</p>}
    </details>;})}</div>}</>;
}

function Discover({api,driver,close}:{api:LocalSession;driver?:string;close:()=>void}) {
  const result=useResource("catalog",signal=>api.request<Catalog>("local/v1/components/catalog",{signal}));
  const [byFactory,setMode]=useState(false);
  const [q,filter]=useState("");
  const [selection,select]=useState(driver ?? "");
  const candidates=byFactory?result.data?.factories.filter(f=>f.kind==="driver").map(f=>f.factory):result.data?.drivers;
  const list=candidates?.filter(pid=>pid.toLowerCase().includes(q.trim().toLowerCase())) ?? [];
  const current=list.includes(selection)?selection:list[0];
  const label=byFactory?tr(driversText.driverFactory):tr(driversText.driverInstance);
  return <Popup title={tr(driversText.discoverDrivers)} close={close}>
    <p>{tr(driversText.inspectRegisteredDriversFactoriesAndChannelDefinitionsWithout)}</p>
    <Feedback {...result}/>
    {result.data && <>
      <div className="local-tabs">{[tr(driversText.driverInstances),tr(driversText.driverFactories)].map((name,i)=>
        <button key={name} aria-pressed={byFactory===!!i} onClick={()=>{setMode(!!i);filter("");select(driver ?? "");}}>{name}</button>)}</div>
      <Search label={tr(driversText.filterById)} value={q} onChange={filter}/>
      {!current?<Empty>{tr(driversText.noMatchingInstances)}</Empty>:<>
        <label>{label} · {list.length}<select aria-label={label} value={current} onChange={e=>select(e.target.value)}>
          {list.map(pid=><option key={pid}>{pid}</option>)}</select></label>
        {!byFactory && <span>{tr(driversText.factory)} · {result.data.instances[current] ?? "—"}</span>}
        <Descriptor api={api} query={new URLSearchParams(byFactory?{factory:current}:{driver:current}).toString()}/>
      </>}
    </>}
  </Popup>;
}
export function DiscoveryButton(props:{api:LocalSession;driver?:string}) {
  return <Launch label={tr(driversText.discoverDrivers)}>{close=><Discover {...props} close={close}/>}</Launch>;
}

type Entry={channel:string;type:string;value:string};
type Result={name:string;status:"SUCCESS"|"FAILURE"|"UNKNOWN"};
function Write({write,data,close,points}:{write:PointWriter;data:Detail;close:()=>void;points:Entry[]}) {
  const action=useAction();
  const [draft,set]=useState(new Map<string,Entry>());
  const [review,show]=useState(false);
  const [results,report]=useState<Result[]>();
  const entries=[...draft.values()];
  const {pid,driver}=data.item;
  const edit=(entry:Entry,include=true)=>{
    const next=new Map(draft);
    if (include) next.set(entry.channel,entry); else next.delete(entry.channel);
    action.reset();
    set(next);
  };
  const dispatch=()=>action.run(async signal=>{
    const response=await write({pid,driver,revision:data.revision!,entries},signal);
    if (response?.pid!==pid || !Array.isArray(response.results) || response.results.length!==entries.length ||
      entries.some((e,i)=>response.results[i]?.name!==e.channel || !["SUCCESS","FAILURE","UNKNOWN"].includes(response.results[i].status)))
      throw new RequestError("OUTCOME_UNKNOWN",tr(driversText.unverifiedResponseReadThePointsBeforeAnotherWrite));
    report(response.results);
  });
  return <Popup title={tr(driversText.writeChannelValues)} close={close} busy={action.busy}>
    <p><strong>{pid}</strong> · {driver}</p>
    {!review ? <>
      <p>{tr(driversText.upTo16EnabledWritableChannelsOnThis)}</p>
      <div className="point-editor">{points.map(point=>{
        const {channel,type}=point;
        const item=draft.get(channel);
        return <div key={channel}>
          <label><input type="checkbox" checked={!!item} disabled={!item && entries.length>=16}
            onChange={e=>edit(point,e.target.checked)}/>{channel} <small>{type}</small></label>
          {item && (type==="BOOLEAN" ? <select aria-label={channel} value={item.value}
            onChange={e=>edit({...item,value:e.target.value})}><option>true</option><option>false</option></select> :
            <input aria-label={channel} autoComplete="off" spellCheck={false} maxLength={16384} value={item.value}
              onChange={e=>edit({...item,value:e.target.value})}/>)}
        </div>;
      })}</div>
      <div className="change-foot"><button disabled={!entries.length || entries.some(e=>!e.value && !["STRING","BYTE_ARRAY"].includes(e.type))}
        onClick={()=>show(true)}>{tr(driversText.reviewWrite)} · {entries.length}</button></div>
    </>:<>
      <p className="notice">{results ? tr(driversText.driverResponsesReadBackToVerifyActualValues) :
        tr(driversText.thisWritesToEquipmentImmediatelyEachChannelMay)}</p>
      <div className="point-editor">{entries.map((e,i)=><div key={e.channel}>
        <b>{e.channel} · {e.type}</b><code>{JSON.stringify(e.value)}</code>
        {results && <strong className={results[i].status==="SUCCESS"?"yes":"remove-button"} data-point-status={results[i].status}>
          {results[i].status==="SUCCESS"?tr(driversText.acknowledged):results[i].status==="FAILURE"?tr(driversText.writeFailed):tr(driversText.unconfirmedReadBack)}</strong>}
      </div>)}</div>
      {action.notice}
      <div className="change-foot">{results || action.uncertain?<button onClick={close}>{tr(driversText.done)}</button>:<>
        <button disabled={action.busy} onClick={()=>{action.reset();show(false);}}>{tr(commonText.back)}</button>
        <button disabled={action.disabled} className="change-danger" onClick={dispatch}>{tr(driversText.writeToDevice)}</button>
      </>}</div>
    </>}
  </Popup>;
}

export function WriteButton({api,writer,data,disabled}:{api?:LocalSession;writer?:PointWriter;data:Detail;disabled:boolean}) {
  const write:PointWriter=writer ?? ((body,signal)=>api!.request(base+"write",{
    body:{...body,entries:Object.fromEntries(body.entries.map((e,i)=>[i,e]))},signal}));
  const points=Object.entries(data.channels).flatMap(([channel,list])=>{
    const read=(suffix:string)=>list.find(f=>f.id===channel+"#"+suffix)?.value;
    const type=read("+value.type");
    return type && read("+enabled")==="true" && ["WRITE","READ_WRITE"].includes(read("+type") ?? "") ?
      [{channel,type,value:type==="BOOLEAN"?"false":""}]:[];
  });
  const empty=tr(driversText.noEnabledWritableChannelsOnThisPage);
  return <Launch label={tr(driversText.writeChannelValues)} title={points.length?undefined:empty}
    disabled={disabled || !points.length || !data.item.driver}>
    {close=><Write write={write} data={data} points={points} close={close}/>}
  </Launch>;
}
