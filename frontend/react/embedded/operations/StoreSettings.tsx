// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { identityText } from "../i18n/identity.ts";
import { useState } from "react";
import { type LocalSession, useResource } from "../api";
import { ChangeReview, Launch, ReceiptLookup, type ChangeRequest } from "../ChangeReview";
import { tr } from "../language";
import { Empty, Feedback, Icon, Refresh } from "../ui";

type Catalog={instances:string[];factories:string[];directory:string;libraries:string[]};
type Fields=Record<string,string|boolean|string[]|number>;
type Instance={pid:string;factory:string;revision:string;bound:boolean;system:boolean;values:Fields};
type Props={api:LocalSession;catalog:Catalog;reload:(pid?:string)=>void};
const root="local/v1/stores/";
const file="org.eclipse.kura.core.keystore.FilesystemKeystoreServiceImpl";
const pathKey="keystore.path";
const lib="library.path";
const random="randomize.password";
const units=["SECONDS","MINUTES","HOURS","DAYS"];
const defaults:Fields={
  "crl.management.enabled":true, "verify.crl":true, "crl.reject.expired":false,
  "crl.check.interval":"5","crl.check.interval.time.unit":"MINUTES",
  "crl.update.interval":"1","crl.update.interval.time.unit":"DAYS"
};
const typeName=(f:string)=>f===file?tr(identityText.fileKeystore):"PKCS#11";

function Form({api,catalog,reload,current}:Props & {current?:Instance}) {
  const [name,rename]=useState(current?.pid ?? "");
  const pid=name.trim();
  const [factory,choose]=useState(current?.factory ?? catalog.factories[0]);
  const [changes,edit]=useState<Fields>({});
  const [secret,password]=useState("");
  const [again,repeat]=useState("");
  const [request,review]=useState<ChangeRequest>();
  const defaultsForType:Fields=factory===file?{[random]:true,[pathKey]:catalog.directory+"/"+pid+".ks"}:{[lib]:catalog.libraries[0] ?? ""};
  const initial:Fields={...defaults,...defaultsForType,...current?.values};
  const values:Fields={...initial,...changes};
  const modify=(key:string,value:string|boolean)=>{
    const next={...changes};
    if(String(value)===String(initial[key] ?? "")) delete next[key]; else next[key]=value;
    edit(next);
  };
  const dirty=!!(Object.keys(changes).length || (!current && pid) || secret || again);
  const isFile=factory===file;
  const auto=isFile && !!values[random];
  const usable=isFile || current || catalog.libraries.length>0;
  const writable=!current?.system && usable;
  const ready=dirty && pid && usable && (auto || (secret===again && (secret || current || !isFile)));
  const input=(key:string,label:string,kind="text",disabled=false)=><label className="maint-field">{label}
    <input name={key} value={String(values[key] ?? "")} type={kind} autoComplete="off" disabled={disabled}
      onChange={e=>modify(key,e.target.value)}/></label>;
  const check=(key:string,label:string)=><label className="maint-check"><input type="checkbox" name={key}
    checked={values[key]===true} onChange={e=>{if(key===random){password("");repeat("");}modify(key,e.target.checked);}}/>{label}</label>;
  const interval=(key:string,label:string)=><div className="store-interval">
    {input(key,label,"number")}
    <select aria-label={label+tr(identityText.unitSuffix)} value={String(values[key+".time.unit"])}
      onChange={e=>modify(key+".time.unit",e.target.value)}>
      {units.map((u,i)=><option key={u} value={u}>{[tr(identityText.seconds),tr(identityText.minutes),tr(identityText.hours),tr(identityText.days)][i]}</option>)}
    </select></div>;
  function preview(remove=false) {
    const patch:Fields=current?{...changes}:{...values};
    if (secret && !auto) patch[isFile?"keystore.password":"pin"]=secret;
    if(typeof patch["crl.urls"]==="string") patch["crl.urls"]=patch["crl.urls"].split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
    review({path:root+"change",label:(remove?tr(identityText.removeService):typeName(factory))+" · "+pid,body:{
      pid,factory,action:remove?"delete":current?"update":"create",revision:current?.revision,values:remove?undefined:patch
    }});
  }
  return <section className="surface ssl-form" data-store={current?.pid ?? "new"} data-dirty={dirty}>
    <div className="maint-heading">
      <h2><Icon name="lock"/>{current?.pid ?? tr(identityText.newKeystore)}</h2>
      {current && !current.bound && <button className="remove-button" disabled={dirty} onClick={()=>preview(true)}>
        {tr(identityText.removeService)}</button>}
    </div>
    {current?.bound && <p className="notice">{tr(identityText.builtInOrInUseStoresCannotBe)}</p>}
    {current ? <b>{typeName(factory)}</b>:<div className="maint-grid">
      <label className="maint-field">{tr(identityText.serviceId)}<input name="pid" value={name} maxLength={128}
        onChange={e=>rename(e.target.value)}/></label>
      <label className="maint-field">{tr(commonText.type)}<select name="factory" value={factory} onChange={e=>{
        choose(e.target.value);edit({});password("");repeat("");
      }}>{catalog.factories.map(f=><option key={f} value={f}>{typeName(f)}</option>)}</select></label>
    </div>}
    {isFile ? <>
      {input(pathKey,tr(identityText.filePath),"text",!!current?.system)}
      {writable && <small>{tr(identityText.useANewKsP12PfxOrJks)}</small>}
      {writable && <>{check(random,tr(identityText.generateAPasswordOnTheGateway))}</>}
    </>:<>
      {!usable?<p className="notice">{tr(identityText.noPkcs11LibraryHasBeenApprovedCheck)}</p>:
        <label className="maint-field">{tr(identityText.nativeLibrary)}<select name={lib} value={String(values[lib])} onChange={e=>modify(lib,e.target.value)}>
          {[...new Set([String(values[lib]),...catalog.libraries])].map(k=><option key={k}>{k}</option>)}</select></label>}
      <div className="maint-grid">
        {input("slot",tr(identityText.slot),"number",!!String(values["slot.list.index"] ?? ""))}
        {input("slot.list.index",tr(identityText.slotListIndex),"number",!!String(values.slot ?? ""))}
        {input("enabled.mechanisms",tr(identityText.enabledMechanisms))}
        {input("disabled.mechanisms",tr(identityText.disabledMechanisms))}
      </div>
      {input("attributes",tr(identityText.attributes))}
    </>}
    {writable && !auto && <div className="maint-grid">
      <label className="maint-field">{isFile?tr(identityText.keystorePassword):"PIN"}
        <input autoComplete="new-password" name="secret" type="password" value={secret} maxLength={512}
          placeholder={current?tr(identityText.leaveBlankToKeep):undefined} onChange={e=>password(e.target.value)}/></label>
      <label className="maint-field">{tr(identityText.enterAgain)}
        <input autoComplete="new-password" name="again" type="password" value={again} maxLength={512} onChange={e=>repeat(e.target.value)}/></label>
      {again && secret!==again && <span role="alert">{tr(identityText.valuesDoNotMatch)}</span>}
    </div>}
    {check("crl.management.enabled",tr(identityText.manageCertificateRevocationListsCrl))}
    {values["crl.management.enabled"]===true && <>
      <div className="maint-grid">
        {check("verify.crl",tr(identityText.verifyCrls))}
        {check("crl.reject.expired",tr(identityText.rejectExpiredCrls))}
        {interval("crl.check.interval",tr(identityText.checkInterval))}
        {interval("crl.update.interval",tr(identityText.updateInterval))}
      </div>
      <label className="maint-field">{tr(identityText.crlUrlsOnePerLineUpToFive)}
        <textarea rows={3} name="crl.urls" value={Array.isArray(values["crl.urls"])?values["crl.urls"].join("\n"):String(values["crl.urls"] ?? "")}
          onChange={e=>modify("crl.urls",e.target.value)}/></label>
      {input("crl.store.path",tr(identityText.crlFilePath))}
    </>}
    <div className="controls"><button className="primary" disabled={!ready} onClick={()=>preview()}>{tr(commonText.previewChanges)}</button>
      <button onClick={()=>{edit({});password("");repeat("");rename(current?.pid ?? "");}} disabled={!dirty}>{tr(identityText.reset)}</button></div>
    {request && <ChangeReview api={api} title={tr(identityText.reviewServiceSettings)} initial={request}
      close={()=>review(undefined)} reload={id=>reload((request.body as {action:string}).action==="delete"?undefined:id)}
      selection={()=> (request.body as {action:string}).action==="delete" ?
        <p>{tr(identityText.removesServiceConfigurationAndKeepsTheFileOn)}</p>:
        <p>{tr(identityText.checkTheChangedFieldsPasswordsAndPinsAre)}</p>}>
      {task=><button onClick={task.close} disabled={task.busy}>{tr(commonText.back)}</button>}
    </ChangeReview>}
  </section>;
}

function Existing({pid,...props}:Props & {pid:string}) {
  const state=useResource(pid, signal=>props.api.request<Instance>(root+"configuration?pid="+encodeURIComponent(pid),{signal}));
  return state.data?<Form {...props} current={state.data}/>:<Feedback {...state}/>;
}

export function StoreSettings({api}:{api:LocalSession}) {
  const [pick,set]=useState<string|null>();
  const [pending,wait]=useState<string>();
  const result=useResource("stores:"+pending,async signal=>{
    const load=()=>api.request<Catalog>(root+"catalog",{signal});
    let data=await load();
    for (let i=0;i<6 && pending && !data.instances.includes(pending);i++) {
      await new Promise(resolve=>setTimeout(resolve,350));signal.throwIfAborted();data=await load();
    }
    return data;
  });
  const catalog=result.data;
  const instances=catalog?.instances ?? [];
  const selected=pick===null ? null:pick && instances.includes(pick)?pick:instances[0];
  const allow=()=>!document.querySelector("[data-store][data-dirty=true]") ||
    confirm(tr(identityText.discardUnsavedEdits));
  const choose=(id:string|null)=>{if(allow()){wait(undefined);set(id);}};
  const reload=(id?:string)=>{set(id);wait(id);result.reload();};
  return <>
    <div className="controls">
      <button className="primary with-icon" disabled={!catalog?.factories.length || selected===null} onClick={()=>choose(null)}>
        <Icon name="plus"/>{tr(identityText.newKeystore)}</button>
      <Launch label={tr(commonText.operationReceipt)} icon="clock">{close=><ReceiptLookup api={api} close={close}/>}</Launch>
      <Refresh reload={()=>{if(allow())result.reload();}}/>
    </div>
    <Feedback {...result}/>
    {catalog && <>
      {pending && !instances.includes(pending) && <p role="status" className="notice">{tr(identityText.committedRefreshOnceTheServiceIsReady)}</p>}
      <div className="ssl-layout">
        <div className="surface ssl-list">
          <h2>{tr(commonText.keystoreServices)} <span>{instances.length}</span></h2>
          {instances.map(pid=><button key={pid} aria-pressed={selected===pid} onClick={()=>{if(pid!==selected)choose(pid);}}>
            <Icon name="lock" size={16}/><span>{pid}</span></button>)}
          {!instances.length && <Empty>{tr(identityText.noKeystoresConfigured)}</Empty>}
        </div>
        {selected===null?<Form api={api} catalog={catalog} reload={reload}/>:selected &&
          <Existing api={api} catalog={catalog} reload={reload} key={selected} pid={selected}/>}
      </div>
    </>}
  </>;
}
