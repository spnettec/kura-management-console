// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { servicesText } from "./i18n/services.ts";
import { useState, type FormEvent } from "react";
import { useResource, type LocalSession } from "./api";
import { tr } from "./language";
import { Feedback, List, Page, Refresh } from "./ui";
import { completed, fileFrom, useAction } from "./actions";
import { PackageSource } from "./operations/PackageSource";
import { Network } from "./Network";
import { I18nProvider } from "../src/i18n/I18n";
import { ConfigurationPanel } from "../src/features/configuration/ConfigurationPanel";
import { localReader, type CloudScope } from "./localReader";
import type { Language } from "./language";
import { ScriptEditor, scriptMode } from "./maintenance/Scripts";

type Props = { api: LocalSession; admin: boolean };
type Extensions = Props & { available?: (key:string) => boolean; id: "network" | "cloud" | "deployment"; interfaces?: boolean; transactions?: boolean; firewall?: boolean; cloudSettings?: boolean; inventory?: boolean; language: Language };
export default function Extensions(props: Extensions) {
  if (props.id === "network") return <Network {...props}/>;
  if (props.id === "cloud") return <Cloud {...props}/>;
  return <Packages {...props}/>;
}

type Package = { name: string; version: string; signed?:boolean };
function Packages({ api, admin, inventory }: Extensions) {
  const title = tr(servicesText.osgiDeploymentPackages);
  const list = useResource("packages", async signal => {
    const data=await api.request<Package[]>("deploy/v2",{signal});
    if (!inventory || !data.length) return data;
    const extra=await api.request<{deploymentPackages:Package[]}>("inventory/v1/deploymentPackages",{signal}).catch(()=>undefined);
    const signatures=new Map(extra?.deploymentPackages.map(item=>[JSON.stringify([item.name,item.version]),item.signed]));
    return data.map(item=>({...item,signed:signatures.get(JSON.stringify([item.name,item.version]))}));
  });
  const action = useAction();
  const [dirty, edit] = useState(false);
  const accepted = () => tr(servicesText.requestAcceptedInstallationAndRemovalRunAsynchronouslyRefresh);
  function install(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    void action.run(async signal => {
      const file = fileFrom(new FormData(form),"file",25 * 1024 * 1024,/^[a-zA-Z0-9][a-zA-Z0-9_.+-]*\.dp$/i);
      if (!confirm(tr(servicesText.installThisPackageFromATrustedSource)+"\n"+file.name)) return;
      const body = new FormData();
      body.set("file",file,file.name);
      form.reset(); edit(false);
      await api.request("deploy/v2/_upload",{body,signal,timeout:120000});
      list.reload(); return accepted();
    });
  }
  function uninstall(row: Package) {
    if (!confirm(tr(servicesText.removeThisPackage)+"\n"+row.name+" · "+row.version)) return;
    void action.run(async signal => {
      await api.request("deploy/v2/"+encodeURIComponent(row.name),{method:"DELETE",signal});
      list.reload(); return accepted();
    });
  }
  return <Page title={title} tools={<Refresh busy={action.busy} reload={() => list.reload()}/>}>
    <section className="surface stack" data-dirty={dirty || action.busy}>
      {admin && list.data && <form className="controls" onSubmit={install}>
        <label>{tr(servicesText.selectPackage)} · .dp ≤ 25 MiB
          <input type="file" accept=".dp" name="file" required disabled={action.disabled} onChange={() => edit(true)}/></label>
        <button className="primary" disabled={action.disabled}>{tr(servicesText.uploadAndInstall)}</button>
      </form>}
      {admin && list.data && <PackageSource api={api} action={action} installed={list.reload}/>}
      {action.notice}
      <Feedback {...list}/>
      {list.data && <List name={title} columns={[tr(commonText.name),tr(commonText.version),tr(commonText.signed),tr(commonText.actions)]}
        items={list.data} itemKey={row => row.name} row={row => [row.name,row.version,row.signed===true?tr(commonText.present):row.signed===false?tr(commonText.absent):"—",
          admin && /^[a-zA-Z0-9][a-zA-Z0-9_.-]*$/.test(row.name) && <button className="danger"
            disabled={action.disabled} onClick={() => uninstall(row)}>{tr(servicesText.uninstall)}</button>]}/>}
    </section>
  </Page>;
}

type Endpoint = { cloudConnectionFactoryPid: string; cloudEndpointPid: string; state: string; cloudEndpointType: string };
type Channel = { pid: string; factoryPid: string; type: string; cloudEndpointPid: string };
type Instances = { cloudEndpointInstances: Endpoint[]; pubsubInstances: Channel[] };
type Factory = { cloudConnectionFactoryPid: string; factoryPid?: string; defaultCloudEndpointPid?: string; defaultPid?: string };
type Factories = { cloudConnectionFactories: Factory[]; pubSubFactories: Factory[] };

type CloudChange = { root:string; factory:string; channel?:string; channelFactory?:string; name?:string; description?:string };
const cloudQuery = (target:CloudScope) => new URLSearchParams({factory:target.factory,root:target.root,
  ...(target.channel?{channel:target.channel}:{})}).toString();
function Cloud({ api, admin, cloudSettings, language }: Extensions) {
  const [settings,configure] = useState<CloudScope>();
  const prefix = "cloudconnection/v1/";
  const list = useResource("connections", signal => api.request<Instances>(prefix+"instances",{signal}));
  const action = useAction();
  const [view, select] = useState<"cloudEndpoint" | "pubSub">();
  const [ids, show] = useState<string[]>();
  const refresh = () => { show(undefined); select(undefined); list.reload(); };
  function change(path: string, body: object, label: string, method: "POST" | "DELETE" = "POST") {
    if (!admin || !confirm(label)) return;
    void action.run(async signal => {
      await api.request(prefix+path,{body,method,signal});
      refresh();
      return completed();
    });
  }
  function lifecycle(command: CloudChange, remove=false) {
    const {root,factory,channel,channelFactory,name,description}=command;
    if (!admin) return;
    const title=remove? tr(servicesText.removeTheFollowingSettings):tr(servicesText.createInstance);
    if (!cloudSettings) {
      const target=channel?{pid:channel,factoryPid:channelFactory,...(remove?{}:{cloudEndpointPid:root})}:
        {cloudConnectionFactoryPid:factory,cloudEndpointPid:root};
      change(channel?"pubSub":"cloudEndpoint",target,title+"\n"+(channel || root),remove?"DELETE":"POST");
      return;
    }
    void action.run(async signal=>{
      const scope=remove || channel ? await api.request<{revision:string;pids:string[]}>(
        "local/v1/cloud/scope?"+cloudQuery({root,factory,...(remove && channel?{channel}:{})}),{signal}):undefined;
      if(scope && (!/^[a-f0-9]{64}$/.test(scope.revision) || !scope.pids?.includes(remove && channel?channel:root)))
        throw new Error(tr(servicesText.cannotVerifyRelatedConfigurations));
      if(!confirm(title+"\n"+(remove?scope!.pids.join("\n"):channel || root)))return;
      await api.request("local/v1/cloud/lifecycle?"+cloudQuery(command),{signal,
        body:{action:remove?"delete":"create",channelFactory,name,description,revision:scope?.revision}});
      // Readiness observation only. The mutation above is never retried.
      for(let i=0;i<8;i++){
        await new Promise(resolve=>setTimeout(resolve,300));
        signal.throwIfAborted();
        const current=await api.request<Instances>(prefix+"instances",{signal}).catch(()=>undefined);
        if(!current)break;
        const present=channel?current.pubsubInstances.some(item=>item.pid===channel):
          current.cloudEndpointInstances.some(item=>item.cloudEndpointPid===root);
        if(present!==remove){refresh();return completed();}
      }
      refresh();
      return tr(servicesText.submittedRefreshToCheckTheServiceState);
    });
  }
  function inspect({cloudConnectionFactoryPid,cloudEndpointPid}: Endpoint) {
    void action.run(async signal => {
      show(undefined);
      const result = await api.request<{pids:string[]}>(prefix+"cloudEndpoint/stackComponentPids",
        { signal, body:{ cloudConnectionFactoryPid,cloudEndpointPid }, mutation:false });
      show(result.pids);
    },false);
  }
  const title = tr(commonText.cloudConnections);
  const pubSub = tr(servicesText.publishersSubscribers);
  if (settings) return <Page title={settings.channel || settings.root} description={tr(servicesText.onlyTheSelectedComponentChangesAllRelatedRevisions)}
    tools={<button onClick={()=>{
      if (!document.querySelector("[data-dirty=true]") || confirm(tr(servicesText.discardUnsavedEdits))) {
        configure(undefined);refresh();
      }
    }}>{tr(servicesText.backToConnections)}</button>}>
    <div className="surface" data-cloud-scope="">
      <I18nProvider embeddedLocale={language}>
        <ConfigurationPanel reader={localReader(api,admin,undefined,false,settings)} textEditor={(field,value,change,disabled,read)=>{
          const mode=scriptMode(field.id,field.description,read);
          return mode===undefined?null:<ScriptEditor {...{api,value,change,disabled}} language={mode} name={field.id}/>;
        }}/>
      </I18nProvider>
    </div>
  </Page>;
  return <Page title={title} tools={<Refresh reload={refresh} busy={action.busy}/>}>
    <section className="surface stack" data-dirty={!!view || action.busy}>
      {action.notice}
      <Feedback {...list}/>
      {list.data && <>
        {admin && <div className="controls">
          <button disabled={action.disabled} onClick={() => select("cloudEndpoint")}>{tr(servicesText.newConnection)}</button>
          <button disabled={!list.data.cloudEndpointInstances.length || action.disabled} onClick={() => select("pubSub")}>{tr(servicesText.newPublisherOrSubscriber)}</button>
        </div>}
        {admin && view && <CloudForm key={view} api={api} kind={view} endpoints={list.data.cloudEndpointInstances} disabled={action.disabled}
          cancel={() => select(undefined)} save={lifecycle} conditional={!!cloudSettings}/>}
        <List items={list.data.cloudEndpointInstances} itemKey={row => row.cloudEndpointPid} name={title}
          columns={[tr(commonText.connection),tr(commonText.type),tr(commonText.status),tr(commonText.actions)]}
          row={row => {
            const { cloudEndpointPid,cloudConnectionFactoryPid } = row;
            const online = row.state === "CONNECTED";
            const label = online ? tr(servicesText.disconnect) : tr(servicesText.connect);
            return [cloudEndpointPid,row.cloudEndpointType,row.state,<div className="controls">
              <button disabled={action.busy} onClick={() => inspect(row)}>{tr(servicesText.components)}</button>
              {admin && cloudSettings && <button disabled={action.busy || !!view}
                onClick={()=>configure({root:cloudEndpointPid,factory:cloudConnectionFactoryPid})}>{tr(servicesText.configureStack)}</button>}
              {admin && <><button disabled={action.disabled || (!online && row.state !== "DISCONNECTED")}
                onClick={() => change("cloudEndpoint/"+(online ? "disconnect" : "connect"),{cloudEndpointPid},label+" · "+cloudEndpointPid+"?")}>{label}</button>
              <button className="danger" disabled={action.disabled || online}
                onClick={() => lifecycle({root:cloudEndpointPid,factory:cloudConnectionFactoryPid},true)}>
                {tr(commonText.remove)}</button></>}
            </div>];
          }}/>
        {ids && <List name={tr(servicesText.components)} columns={["PID"]} items={ids} itemKey={id => id} row={id => [id]}/>}
        <h2>{pubSub}</h2>
        <List items={list.data.pubsubInstances} itemKey={row => row.pid} name={pubSub}
          columns={["PID",title,tr(commonText.type),tr(commonText.actions)]}
          row={({pid,factoryPid,cloudEndpointPid,type}) => {
            const endpoint=list.data?.cloudEndpointInstances.find(e=>e.cloudEndpointPid===cloudEndpointPid);
            const scope={root:cloudEndpointPid, factory:endpoint?.cloudConnectionFactoryPid ?? "", channel:pid};
            return [pid,cloudEndpointPid,type,admin && <div className="controls">
              {cloudSettings && <button disabled={!endpoint || action.busy || !!view} onClick={()=>configure(scope)}>
                {tr(servicesText.configure)}</button>}
              <button className="danger" disabled={action.disabled || (!!cloudSettings && !endpoint)}
                onClick={() => lifecycle({...scope,channelFactory:factoryPid},true)}>{tr(commonText.remove)}</button>
            </div>];
          }}/>
      </>}
    </section>
  </Page>;
}

function CloudForm({ api,kind,endpoints,save,cancel,disabled,conditional }: { api:LocalSession; kind:string; endpoints:Endpoint[];
  save:(body:CloudChange) => void; conditional:boolean; cancel:() => void; disabled:boolean }) {
  const factories = useResource("factories",signal => api.request<Factories>("cloudconnection/v1/factories",{signal}));
  const [target, choose] = useState(endpoints[0]?.cloudEndpointPid);
  const factory = endpoints.find(e => e.cloudEndpointPid === target)?.cloudConnectionFactoryPid;
  const channel = kind === "pubSub";
  const options = channel ? factories.data?.pubSubFactories.filter(f => f.cloudConnectionFactoryPid === factory).map(f => f.factoryPid!) :
    factories.data?.cloudConnectionFactories.map(f => f.cloudConnectionFactoryPid);
  const [choice,pick]=useState("");
  const selected=options?.includes(choice)?choice:options?.[0];
  const hints=useResource(String(selected), signal=>!conditional || !selected || channel?Promise.resolve(undefined):
    api.request<{suggested:string;pattern:string}>("local/v1/cloud/scope?factory="+encodeURIComponent(selected),{signal}));
  const suggested=hints.data?.suggested || factories.data?.cloudConnectionFactories.find(
    f=>f.cloudConnectionFactoryPid===selected)?.defaultCloudEndpointPid;
  const [pidText,enter]=useState("");
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const pid = String(data.get("pid")).trim(), factoryPid = String(data.get("factory"));
    if (!/^[a-zA-Z0-9_.-]{1,200}$/.test(pid) || !options?.includes(factoryPid)) return;
    const extra=conditional?{name:String(data.get("name")||""),description:String(data.get("description")||"")}:{};
    if(channel && target && factory) save({root:target,factory,channel:pid,channelFactory:factoryPid,...extra});
    if(!channel) save({root:pid,factory:factoryPid,...extra});
  }
  return <form onSubmit={submit} className="local-form">
    <Feedback {...factories}/>
    {channel && <label>{tr(commonText.connection)}<select value={target} onChange={e => choose(e.target.value)}>
      {endpoints.map(row => <option key={row.cloudEndpointPid}>{row.cloudEndpointPid}</option>)}</select></label>}
    <label>{tr(servicesText.factory)}<select required name="factory" value={selected || ""} onChange={e=>pick(e.target.value)}>
      {options?.map(pid => <option key={pid}>{pid}</option>)}</select></label>
    <label>PID<input required name="pid" maxLength={200} value={pidText} onChange={e=>enter(e.target.value)} pattern={"[a-zA-Z0-9_.\\-]+"}/></label>
    {conditional && <>
      {!channel && suggested && <button type="button" onClick={()=>enter(suggested)}>{tr(servicesText.useSuggestedId)} · {suggested}</button>}
      {hints.data?.pattern && <span>{tr(servicesText.idPattern)} <code>{hints.data.pattern}</code></span>}
      <label>{tr(servicesText.displayNameOptional)}<input name="name" maxLength={128}/></label>
      <label>{tr(servicesText.descriptionOptional)}<input name="description" maxLength={512}/></label>
    </>}
    <div className="controls"><button className="primary" disabled={!options?.length || disabled}>{tr(servicesText.create)}</button>
      <button type="button" disabled={disabled} onClick={cancel}>{tr(commonText.cancel)}</button></div>
  </form>;
}
