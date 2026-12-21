// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { logsText } from "../i18n/logs.ts";
import { useEffect, useState } from "react";
import type { LocalSession } from "../api";
import { List, Page, Refresh, Search } from "../ui";
import { tr } from "../language";

type Entry={id:number;timestamp:number;topic:string;fields:Record<string,string>};
type Batch={generation:string;latest:number;gap:boolean;events:Entry[]};
export default function Events({api}:{api:LocalSession}){
  const [batch,set]=useState<Batch>(),[paused,pause]=useState(false),[error,fail]=useState(""),[v,reload]=useState(0);
  const [query,search]=useState(""),[topic,filter]=useState("");
  const families=[["BundleEvent","OSGi"],["configuration",tr(logsText.config)],["/agent/",tr(logsText.deployment)],
    ["CloudConnection",tr(logsText.cloud)],["ROLE_",tr(logsText.accounts)],["/tamper/",tr(logsText.tamper)],["/configurable/",tr(commonText.containers)]];
  useEffect(()=>{
    if(paused)return;
    const controller=new AbortController(),signal=controller.signal;
    let generation="",after=0,timer=0;
    const update=async()=>{
      try{
        const cursor=generation?"?generation="+encodeURIComponent(generation)+"&after="+after:"";
        const next=await api.request<Batch>("local/v1/events"+cursor,{signal});
        if(signal.aborted)return;
        generation=next.generation;after=next.latest;
        set(old=>!old||!cursor||next.gap?next:{...next,gap:old.gap,events:[...next.events,...old.events].slice(0,256)});
        fail("");
      }catch(e){if(!signal.aborted)fail((e as Error).message);return;}
      if(!signal.aborted)timer=window.setTimeout(update,2000);
    };
    void update();
    return ()=>{controller.abort();clearTimeout(timer);};
  },[api,v,paused]);
  const rows=(batch?.events??[]).filter(e=>e.topic.includes(topic)&&(e.topic+" "+JSON.stringify(e.fields)).toLowerCase().includes(query.trim().toLowerCase()));
  return <Page title={tr(commonText.systemEvents)} description={tr(logsText.last256EventsRefreshedEvery2Seconds)}
    tools={<><button onClick={()=>pause(!paused)} disabled={!!error}>{paused?tr(logsText.resume):tr(logsText.pauseDisplay)}</button>
      <Refresh reload={()=>{pause(false);reload(v+1);}}/></>}>
    <section className="surface stack operations"><div className="controls"><Search value={query} label={tr(logsText.topicOrObject)} onChange={search}/>
      <select value={topic} aria-label={tr(logsText.eventCategory)} onChange={e=>filter(e.target.value)}>
        <option value="">{tr(logsText.allEvents)}</option>{families.map(([id,name])=><option key={id} value={id}>{name}</option>)}</select></div>
      {error&&<div className="feedback" role="alert">{error}</div>}
      {batch?.gap&&<p className="maint-warning">{tr(logsText.serviceRestartedOrCursorExpiredLatestEventsLoaded)}</p>}
      {batch&&<List name={tr(commonText.systemEvents)} items={rows} key={topic+query} itemKey={e=>String(e.id)}
        columns={[tr(logsText.time),tr(logsText.category),tr(logsText.event),tr(logsText.object)]}
        row={e=>[new Date(e.timestamp).toLocaleString(),families.find(([id])=>e.topic.includes(id))?.[1]??"—",
          <details><summary>{e.topic.split("/").pop()}</summary><code>{e.topic}</code></details>,
          Object.entries(e.fields).map(([key,value])=><div key={key}>{key} · {value}</div>)]}/>}
    </section>
  </Page>;
}
