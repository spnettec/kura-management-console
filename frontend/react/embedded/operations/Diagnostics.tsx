// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { inventoryText } from "../i18n/inventory.ts";
import { useState } from "react";
import { type LocalSession, useResource } from "../api";
import { Details, Empty, Feedback, List, Page, Refresh, Search } from "../ui";
import { completed, useAction } from "../actions";
import { tr } from "../language";

type Props = { api:LocalSession; admin:boolean; inventory:boolean; properties:boolean };
type Status = {
  uptimeMs:number; heapUsed:number; heapCommitted:number; heapMax:number; threads:number;
  device:string; firmware:string; arch:string; osVersion:string; kura:string; topChannel:number; systemUptimeMs:number;
  processors:number; javaVersion:string; vendor:string; "java.vm.name"?:string; "java.vm.version"?:string;
  "org.osgi.framework.vendor"?:string; "org.osgi.framework.version"?:string;
  os:string; model:string; modelId:string; serial:string; part:string; bios:string; mac:string; internet:string;
  systemMemory?:{totalKiB:number; availableKiB:number}|null; interfaces:{name:string; up:boolean; addresses:string[]}[]|null;
  watchdog?:{state:string; open:boolean; device:string; refreshMs:number; lastRefresh:string; failure:string};
  position?:{latitude:number;longitude:number;altitude:string};
};
type ThreadInfo = {id:number;name:string;group:string;state:string;priority:number;daemon:boolean;loader:string;frames:string[]};
type Entry = { name:string; version:string; type:string; [key:string]:unknown };
const root = "local/v1/diagnostics/";
const duration = (ms:number) => !Number.isFinite(ms) || ms<0 ? "—"
  : ms<60000 ? Math.floor(ms/1000)+" s" : Math.floor(ms/3600000)+" h "+Math.floor(ms/60000)%60+" min";
const systemSize = (kib?:number) => kib==null ? "—" : kib>=1048576
  ? (kib/1048576).toFixed(2)+" GiB" : mb(kib*1024);
const mb = (bytes:number) => bytes>=0 ? (bytes/1048576).toFixed(1)+" MiB" : "—";
const text = (v:unknown) => v == null ? "" : typeof v==="object"?JSON.stringify(v):String(v);
const searchBy = (q:string) => (entry:object) => Object.values(entry).some(v=>text(v).toLowerCase().includes(q.trim().toLowerCase()));

export default function Diagnostics(props: Props) {
  const [tab, select] = useState("status");
  const tabs = [["status",tr(inventoryText.status)],["threads",tr(inventoryText.jvmThreads)],
    ...(props.properties ? [["properties",tr(inventoryText.properties)]] : []),
    ...(props.inventory ? [["systemPackages",tr(inventoryText.systemPackages)]] : []),
    ["containers",tr(commonText.containers)],["images",tr(inventoryText.images)]];
  return <Page title={tr(commonText.diagnostics)} description={tr(inventoryText.liveDataAndTimestampsFromThisGateway)}>
    <div className="surface stack operations">
      <div className="local-tabs ops-tabs">{tabs.map(([key,title])=><button key={key} onClick={()=>select(key)}
        aria-pressed={tab===key} data-tool={key}>{title}</button>)}</div>
      {tab==="status" ? <StatusPanel api={props.api}/> : tab==="threads"?<Threads api={props.api}/> :
       <Resources {...props} key={tab} tab={tab} title={tabs.find(row=>row[0]===tab)![1]}/>}
    </div>
  </Page>;
}

function StatusPanel({api}:{api:LocalSession}) {
  const load=useResource("health", signal=>api.request<Status>(root+"status",{signal}));
  const data=load.data;
  const states:Record<string,string>={
    DISABLED:tr(inventoryText.disabled), SUPERVISING:tr(inventoryText.supervising),
    DEVICE_UNAVAILABLE:tr(inventoryText.deviceUnavailable), REBOOT_REQUESTED:tr(inventoryText.rebootRequested),
    UNAVAILABLE:tr(inventoryText.unavailable), IP_ONLY:tr(inventoryText.ipOnly), FULL:tr(inventoryText.connected)
  };
  const wd=data?.watchdog, loc=data?.position;
  return <><Feedback {...load}/>{data && <>
    <div className="controls"><h2>{tr(inventoryText.runtime)}</h2><Refresh reload={load.reload}/></div>
    <div className="ops-metrics">
      <div><span>{tr(inventoryText.jvmUptime)}</span><strong>{duration(data.uptimeMs)}</strong></div>
      <div><span>{tr(inventoryText.usedCommittedHeap)}</span><strong>{mb(data.heapUsed)}</strong><small>{mb(data.heapCommitted)}</small></div>
      <div><span>{tr(inventoryText.heapLimit)}</span><strong>{mb(data.heapMax)}</strong></div>
      <div><span>{tr(inventoryText.liveThreads)}</span><strong>{data.threads}</strong></div>
    </div>
    <div className="ops-columns">
      <section><h2>{tr(inventoryText.device)}</h2>
        <Details rows={[[tr(commonText.deviceName),data.device],[tr(commonText.model),data.model],[tr(inventoryText.modelId),data.modelId],
          [tr(inventoryText.serialNumber),data.serial==="UNKNOWN"?"—":data.serial],[tr(inventoryText.partNumber),data.part],["BIOS",data.bios],
          [tr(commonText.firmware),data.firmware],[tr(commonText.os),[data.os,data.osVersion,data.arch].filter(Boolean).join(" ")],
          [tr(inventoryText.systemUptime),duration(data.systemUptimeMs)],
          [tr(inventoryText.processors),data.processors>0?data.processors:"—"],
          [tr(inventoryText.systemMemory),systemSize(data.systemMemory?.totalKiB)],
          [tr(inventoryText.availableMemory),systemSize(data.systemMemory?.availableKiB)]]}/>
      </section>
      <section><h2>{tr(inventoryText.services)}</h2>
        <Details rows={[["Kura",data.kura],["Java",[data.vendor,data.javaVersion].filter(Boolean).join(" ")],
          ["JVM",[data["java.vm.name"],data["java.vm.version"]].filter(Boolean).join(" ")],
          ["OSGi",[data["org.osgi.framework.vendor"],data["org.osgi.framework.version"]].filter(Boolean).join(" ")],
          [tr(inventoryText.wiFiChannelLimit),data.topChannel===2147483647 ? tr(inventoryText.notSet) : data.topChannel>0?data.topChannel:"—"],
          [tr(inventoryText.internet),states[data.internet]??data.internet],["MAC",data.mac],
          [tr(inventoryText.watchdog),wd?.state ? states[wd.state]??wd.state : tr(inventoryText.serviceUnavailable)],
          ...(wd ? [[tr(inventoryText.devicePath),wd.device],[tr(inventoryText.refreshInterval),wd.refreshMs+" ms"],
            [tr(inventoryText.lastRefresh),wd.lastRefresh],[tr(inventoryText.failure),wd.failure]] as [string,string][]:[]),
          [tr(inventoryText.location),loc?loc.latitude.toFixed(6)+", "+loc.longitude.toFixed(6)+" · "+loc.altitude:tr(inventoryText.noPositionData)]]}/>
      </section>
    </div>
    <h2>{tr(inventoryText.networkInterfaces)}</h2>
    {data.interfaces ? <List name={tr(inventoryText.interfaces)} columns={[tr(commonText.name),tr(commonText.state),tr(commonText.addresses)]}
      items={data.interfaces} itemKey={e=>e.name} row={e=>[e.name,e.up?tr(inventoryText.up):tr(inventoryText.down),e.addresses.join(" · ")]}/> :
      <Empty>{tr(inventoryText.interfacesUnavailable)}</Empty>}
  </>}</>;
}

function Threads({api}:{api:LocalSession}) {
  const [q, search]=useState("");
  const [selected, select]=useState<number>();
  const load=useResource("threads",signal=>api.request<{threads:ThreadInfo[]}>(root+"threads",{signal}));
  const trace=useResource(String(selected),signal=>selected ? api.request<{threads:ThreadInfo[]}>(root+"threads?id="+selected,{signal}) : Promise.resolve({threads:[]}));
  return <>
    <div className="controls"><Search label={tr(inventoryText.nameGroupOrState)} value={q} onChange={search}/>
      <Refresh reload={()=>{load.reload();trace.reload();}}/></div><Feedback {...load}/>
    {selected && <section className="ops-inset"><div className="controls"><strong>#{selected}　{trace.data?.threads[0]?.name}</strong>
      <button onClick={()=>select(undefined)}>{tr(inventoryText.closeStack)}</button></div><Feedback {...trace}/>
      {trace.data && <pre>{trace.data.threads[0]?.frames.join("\n")||tr(inventoryText.threadEndedOrNoFramesAvailable)}</pre>}</section>}
    {load.data && <List name={tr(inventoryText.jvmThreads)} key={q} columns={["ID",tr(commonText.name),tr(inventoryText.group),tr(commonText.state),tr(commonText.priority),tr(commonText.actions)]}
      items={load.data.threads.filter(searchBy(q))} itemKey={t=>String(t.id)} row={t=>[t.id,<span title={t.loader}>{t.name}{t.daemon&&<small> · {tr(inventoryText.daemon)}</small>}</span>,
      t.group,t.state,t.priority,<button onClick={()=>select(t.id)}>{tr(inventoryText.stackTrace)}</button>]}/>}
  </>;
}

type ResourceProps=Props & {tab:string;title:string};
function Resources({api,tab,title,admin}:ResourceProps) {
  const [q, search]=useState("");
  const action=useAction();
  const load=useResource(tab,async signal=>{
    if(tab==="properties"){
      const data=await api.request<{kuraProperties:Record<string,unknown>}>("system/v1/properties/kura",{signal});
      return {items:Object.entries(data.kuraProperties).sort(([a],[b])=>a.localeCompare(b)).map(([name,value]):Entry=>({name,version:text(value),type:""}))};
    }
    const data=await api.request<{available?:boolean; containers?:Entry[]; images?:Entry[]; systemPackages?:Entry[]}>(
      tab==="systemPackages" ? "inventory/v1/systemPackages" : root+tab,{signal});
    if(data.available===false) return {absent:true,items:[]};
    const items=tab==="systemPackages" ? data.systemPackages : tab==="containers" ? data.containers : data.images;
    if(!Array.isArray(items)) throw new Error(tr(inventoryText.unexpectedInventory));
    return {items};
  });
  function change(label:string,id:string,body:object){
    if(!admin||!confirm(label+" · "+id+"?"))return;
    void action.run(async signal=>{
      await api.request(root+"workloads",{signal,body});
      load.reload();return completed();
    });
  }
  const name=tr(commonText.name), version=tr(commonText.version), actions=tr(commonText.actions);
  const props=tab==="properties", packages=tab==="systemPackages", container=tab==="containers";
  const cols=props ? [name,tr(inventoryText.value)] : packages ? [name,version,tr(commonText.type)] :
    container ? [name,tr(inventoryText.image),tr(commonText.status),actions] : [name,tr(inventoryText.tag),tr(inventoryText.architecture),actions];
  return <>
    <div className="controls"><Search label={tr(inventoryText.search)+title} value={q} onChange={search}/><Refresh reload={load.reload} busy={action.busy}/></div>
    {action.notice}<Feedback {...load}/>
    {load.data?.absent ? <Empty>{tr(inventoryText.containerOrchestrationIsUnavailableOnThisGateway)}</Empty> :
      load.data && <List key={q} name={title} items={load.data.items.filter(searchBy(q))} columns={cols}
        itemKey={r=>[r.name,r.imageName,r.imageTag,r.containerName,r.version,r.type].join("/")} row={r=>{
          if(props)return [r.name,r.version];
          if(packages)return [r.name,r.version,r.type];
          if(container){
            const state=text(r.containerState).toUpperCase();
            const running=state==="ACTIVE";
            const controllable=running||["INSTALLED","FAILED"].includes(state);
            const label=running?tr(inventoryText.stop):tr(inventoryText.start);
            const id=text(r.containerName);
            return [id,text(r.containerImage)+":"+text(r.containerImageTag),text(r.containerState),
              admin && <button disabled={!id||!r.containerId||!controllable||action.disabled||(r.frameworkManaged??r.isFrameworkManaged)!==false} onClick={()=>change(label,id,{action:running?"stop":"start",name:id,state,id:r.containerId})}>{label}</button>];
          }
          const imageName=text(r.imageName), imageTag=text(r.imageTag),label=tr(inventoryText.deleteImage);
          return [imageName,imageTag,text(r.imageArch),admin&&<button disabled={!r.imageId||!imageName||!imageTag||action.disabled} className="danger"
            onClick={()=>change(label,imageName+":"+imageTag,{action:"delete",id:r.imageId,name:imageName,tag:imageTag})}>{label}</button>];
        }}/>}
  </>;
}
