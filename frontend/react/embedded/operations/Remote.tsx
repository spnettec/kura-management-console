// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { remoteText } from "../i18n/remote.ts";
import { useEffect, useState, type FormEvent } from "react";
import { changeCsr, csrKey, foundOriginal, readCsr, validId, type CsrIntent } from "./CsrReference";
import { type LocalSession, useResource } from "../api";
import { useAction, download, completed } from "../actions";
import { operationId } from "../operationId";
import { Details, Feedback, List, Page, Refresh } from "../ui";
import { tr } from "../language";

const prefix="local/v1/remote/";
type Status={enabled:boolean;bound:boolean;canControl:boolean;recoveryRequired:boolean;connectionState:string;
  activeRequests:number;endpoint?:string;gatewayId?:string;bindingGeneration?:string;revision:string};
type Enrollment={canEnroll:boolean;legacyIdentity:boolean;bound:boolean;recoveryRequired:boolean;
  acceptedRequestId?:string;clientCertificateSha256?:string};
type Fields=Record<string,string>;
type Info={installed:boolean;bridge:boolean;status?:Status;enrollment?:Enrollment;eligibility?:Fields};
type History={context?:string;requests:Fields[];renewals:Fields[]};
function saveReference(key:string,value:string){
  try {
    localStorage.setItem(key,value);
    if(localStorage.getItem(key)===value)return;
  } catch { /* No dispatch until we can recover the original identifier. */ }
  throw new Error(tr(remoteText.allowSiteStorageToKeepTheOriginalRequest));
}
function reference(key:string){
  try{return localStorage.getItem(key)??"";}catch{return "";}
}
async function publicFile(data: FormData,key:string){
  const file=data.get(key);
  if(!(file instanceof File)||!file.size||file.size>120*1024)throw new Error(tr(remoteText.eachCertificateFileMustBeAtMost120));
  const raw=await file.text();
  if(!raw.includes("-----BEGIN CERTIFICATE-----")||/PRIVATE KEY/.test(raw))throw new Error(tr(remoteText.choosePublicPemCertificatesOnly));
  return raw;
}

function centerState(value?:string) {
  switch (value) {
    case "UNBOUND": return tr(remoteText.notBound);
    case "DISABLED": return tr(commonText.disabled);
    case "CONNECTING": return tr(commonText.connecting);
    case "CONNECTED": return tr(commonText.connected);
    case "DISCONNECTED": return tr(remoteText.disconnected);
    case "RECOVERY_REQUIRED": return tr(remoteText.recoveryRequired);
    default: return tr(remoteText.unknown);
  }
}

function Connections({info}:{info:Info}) {
  const {status,bridge,enrollment}=info;
  const state=status?.connectionState;
  const warn=state==="DISCONNECTED" || state==="RECOVERY_REQUIRED";
  const unknown=tr(remoteText.unknown);
  return <>
    <div className="ops-links" role="status">
      <div data-link="bridge" data-tone={status?"good":"warn"}>
        <span>{tr(remoteText.localBridge)}</span>
        <strong>{status?tr(remoteText.available):bridge?tr(remoteText.readFailed):tr(remoteText.unavailable)}</strong>
        <small>Kura ↔ Agent</small>
      </div>
      <div data-link="center" data-tone={state==="CONNECTED"?"good":warn?"warn":"neutral"}>
        <span>{tr(remoteText.managementCenter)}</span>
        <strong>{centerState(state)}</strong>
        <small>{state||tr(remoteText.waitingForAgentStatus)}</small>
      </div>
      <div data-link="control">
        <span>{tr(remoteText.channelControl)}</span>
        <strong>{!status?unknown:status.canControl?tr(remoteText.allowed):tr(remoteText.readOnly)}</strong>
        <small>{tr(remoteText.grantedByTheGatewayAgent)}</small>
      </div>
    </div>
    {!status && <p className="maint-warning">{bridge?
      tr(remoteText.bridgeServiceLoadedButAgentStatusIsUnavailable):
      tr(remoteText.agentInstalledBridgeUnavailableLocalIdentityPreparationIs)}</p>}
    {state==="DISCONNECTED" && <p className="maint-warning">{tr(remoteText.remoteAccessIsEnabledCheckTheCenterAddress)}</p>}
    {status?.recoveryRequired && <p className="maint-warning">{tr(remoteText.theGatewayRequiresRecoveryVerifyTheOriginalOperation)}</p>}
    {enrollment?.legacyIdentity && <p className="ops-restriction">{tr(remoteText.thisGatewayUsesALegacyIdentityTheCsr)}</p>}
  </>;
}

export default function Remote({api,self}:{api:LocalSession;self:string}){
  const info=useResource("remote-status",signal=>api.request<Info>(prefix+"status",{signal}));
  const history=useResource("remote-history",signal=>api.request<History>(prefix+"requests",{signal}));
  const action=useAction();
  const status=info.data?.status, enrollment=info.data?.enrollment, eligibility=info.data?.eligibility;
  const ref="kura.local.remote.v1."+self, intentKey=ref+".csr",renewKey=ref+".renew";
  const [journal,remember]=useState(()=>readCsr(intentKey));
  const {intent,observed,blocked}=journal;
  const [gateway,setId]=useState("");
  const [selected,select]=useState(intent?.request??"");
  const [receipt,changeReceipt]=useState(""),[review,setReview]=useState<Fields>();
  const [operation,setOperation]=useState(()=>reference(renewKey)),[result,setResult]=useState<Fields>();
  const [dirty,edit]=useState(false);
  const data=history.data, context=data?.context;
  const matches=foundOriginal(data,intent);
  const row=selected===intent?.request && !matches ? undefined : data?.requests.find(r=>r.requestId===selected);
  const busy=action.busy, disabled=action.disabled;
  const staged=!!row?.certificateStageSha256&&!!context;
  useEffect(()=>{
    const changed=(event:StorageEvent)=>{
      if(event.key!==null && event.key!==csrKey && event.key!==intentKey)return;
      const next=readCsr(intentKey);
      remember(previous=>!next.intent && previous.intent && !previous.observed ? {...previous,blocked:true} : next);
    };
    window.addEventListener("storage",changed);
    return ()=>window.removeEventListener("storage",changed);
  },[intentKey]);
  useEffect(()=>{
    if(!intent||blocked||observed||!matches)return;
    const controller=new AbortController();
    changeCsr(intentKey,intent,"observe",controller.signal).then(()=>{
      if(!controller.signal.aborted)remember(readCsr(intentKey));
    }).catch(()=>{
      if(!controller.signal.aborted){
        const next=readCsr(intentKey);
        remember(next.observed ? next : {...next,blocked:true});
      }
    });
    return ()=>controller.abort();
  },[intentKey,intent,matches,observed,blocked]);

  function refresh(){
    if(dirty&&!confirm(tr(remoteText.discardUnsubmittedInput)))return;
    remember(readCsr(intentKey));
    action.reset();setReview(undefined);changeReceipt("");edit(false);info.reload();history.reload();
  }
  function selectRequest(id:string){
    if(dirty && !confirm(tr(remoteText.discardUnsubmittedInput)))return;
    select(id);changeReceipt("");setReview(undefined);edit(false);
  }
  const submit=<T,>(signal:AbortSignal,body:object,mutation=true)=>api.request<T>(prefix+"action",{signal,body,mutation,timeout:90000});
  function toggle(){
    if(!status?.canControl||status.recoveryRequired||!confirm(status.enabled?tr(remoteText.disableTheRemoteChannelTheAgentStaysRunning):tr(remoteText.enableTheRemoteChannel)))return;
    void action.run(async signal=>{await submit(signal,{action:"enable",revision:status.revision,enabled:!status.enabled});info.reload();return completed();});
  }
  async function record(item:CsrIntent, op:"reserve"|"acknowledge", signal:AbortSignal){
    try {
      await changeCsr(intentKey,item,op,signal);
      signal.throwIfAborted();
      remember(readCsr(intentKey));
    } catch {
      if(!signal.aborted)remember(readCsr(intentKey));
      throw new Error(tr(remoteText.theOriginalReferenceChangedOrCouldNotBe));
    }
  }
  function prepare(e:FormEvent<HTMLFormElement>){
    e.preventDefault();
    if(!data||intent||blocked||dirty||!confirm(tr(remoteText.generateAKeyAndCsrThePrivateKey)))return;
    void action.run(async signal=>{
      const latest=await api.request<History>(prefix+"requests",{signal});
      if((latest.context??null)!==(context??null))throw new Error(tr(remoteText.requestContextChangedRefreshThePage));
      const original={context:context??operationId(),request:operationId(),gateway:gateway.trim()};
      await record(original,"reserve",signal);
      select(original.request);
      const response=await api.request<Fields>(prefix+"action",{signal,body:{action:"prepare",...original},mutation:true,timeout:15000});
      if(response.requestId!==original.request||response.gatewayId!==original.gateway)throw new Error(tr(remoteText.checkTheOriginalId));
      history.reload();return completed();
    });
  }
  function acknowledge(){
    if(!intent||!matches||!observed||blocked||dirty||
      !confirm(tr(remoteText.verifiedTheOriginalRequestOnlyTheBrowserReference)))return;
    void action.run(async signal=>{
      const latest=await api.request<History>(prefix+"requests",{signal});
      if(!foundOriginal(latest,intent))throw new Error(tr(remoteText.originalRequestUnverifiedRefreshWithoutResubmitting));
      await record(intent,"acknowledge",signal);
      selectRequest("");setId("");history.reload();
    },false);
  }
  function associate(){
    if(!row||context||!row.csrPem||!row.publicKeySha256||!confirm(
      tr(remoteText.confirmThisLocalLegacyRequestCreateACorrelation)
      +"\n"+row.gatewayId+" · "+row.requestId+"\nSHA-256 · "+row.publicKeySha256))return;
    void action.run(async signal=>{
      const next=operationId();
      const value=await submit<Fields>(signal,{action:"associate",context:next,request:row.requestId,
        gateway:row.gatewayId,publicKeySha256:row.publicKeySha256});
      if(value.context!==next||value.request!==row.requestId)throw new Error(tr(remoteText.refreshAndCheckTheRequest));
      history.reload();return completed();
    });
  }
  function stage(e:FormEvent<HTMLFormElement>){
    e.preventDefault();
    const input=new FormData(e.currentTarget);
    if(!context||!row||!confirm(tr(remoteText.stageTheVerifiedEndpointAndCertificateChain)))return;
    void action.run(async signal=>{
      const [client,issuer,console]=await Promise.all(["client","issuer","console"].map(k=>publicFile(input,k)));
      await submit(signal,{action:"stage",context,request:row.requestId,endpoint:input.get("endpoint"),client,issuer,console});
      edit(false);history.reload();return completed();
    });
  }
  const original={context,request:row?.requestId,stage:row?.certificateStageSha256};
  function bind(){
    if(!staged||!status||!enrollment?.canEnroll||!confirm(tr(remoteText.confirmFirstBindingTo)+row?.endpoint+"\n"+row?.clientCertificateSha256))return;
    void action.run(async signal=>{
      await submit(signal,{action:"bind",...original,revision:status.revision});
      info.reload();history.reload();return completed();
    });
  }
  function check(){
    setReview(undefined);
    void action.run(async signal=>{setReview(await submit<Fields>(signal,{action:"review",...original,receipt},false));},false);
  }
  function renew(){
    if(!review||review.stageSha256!==original.stage||review.requestId!==original.request||
      !confirm(tr(remoteText.applyTheReviewedClientCertificateRenewal)))return;
    const reviewed=review;setReview(undefined);
    void action.run(async signal=>{
      const id=operationId();
      saveReference(renewKey,id);setOperation(id);setResult(undefined);
      const outcome=await submit<Fields>(signal,{action:"renew",...original,revision:reviewed.revision,
        previous:reviewed.previousReceiptSha256,operation:id,receipt});
      setResult(outcome);edit(false);changeReceipt("");history.reload();info.reload();
    });
  }
  function query(id:string){
    setOperation(id);setResult(undefined);
    void action.run(async signal=>{setResult(await api.request<Fields>(prefix+"renewal?operation="+encodeURIComponent(id),{signal}));},false);
  }
  const yes=(v:boolean)=>v?tr(commonText.yes):tr(commonText.no);
  const statusNote=tr(remoteText.checkTheOriginalIdDoNotResubmitWhile);
  return <Page title={tr(commonText.remoteManagement)} tools={<Refresh reload={refresh} busy={busy}/>}
      description={tr(remoteText.theGatewayControlsManagementAccessRegistrationTransferAnd)}>
    <section className="surface stack operations" data-dirty={busy||dirty}>
      <div className="controls"><h2>{tr(remoteText.agentChannel)}</h2>
        {status&& <button onClick={toggle} disabled={disabled||!status.canControl||status.recoveryRequired}>
          {status.enabled?tr(remoteText.disableRemoteAccess):tr(remoteText.enableRemoteAccess)}</button>}</div>
      <Feedback {...info}/>
      {info.data&&<Connections info={info.data}/>}
      {status&&<Details rows={[[tr(remoteText.remoteAccessEnabled),yes(status.enabled)],
        [tr(remoteText.bound),yes(status.bound)],[tr(remoteText.gatewayId),status.gatewayId],[tr(remoteText.endpoint),status.endpoint],
        [tr(remoteText.activeRequests),status.activeRequests],[tr(remoteText.bindingGeneration),status.bindingGeneration],
        [tr(remoteText.recoveryRequired),yes(status.recoveryRequired)],[tr(remoteText.currentClientCertificate),enrollment?.clientCertificateSha256],
        [tr(remoteText.certificateExpires),eligibility?.clientCertificateNotAfter]]}/>}
      <details><summary>{tr(remoteText.registerAtTheGateway)}</summary>
        <p>{tr(remoteText.forRegularEnrollmentUseACenterIssuedAuth)}</p>
        <code>yofcgw start --auth-key=&lt;{tr(remoteText.authKey)}&gt;</code></details>
      {action.notice}
      <h2>{tr(remoteText.localIdentitiesCertificateRequests)}</h2>
      <Feedback {...history}/>
      {blocked&&<p className="maint-warning" role="alert">{tr(remoteText.cannotSafelyRetainTheOriginalRequestCheckSite)}</p>}
      {intent&&<div className={matches&&observed?"ops-reference":"maint-warning"} role="status">
        <div>{tr(remoteText.originalRequestId)} · <code>{intent.request}</code></div>
        {matches&&observed ? <div className="controls">
          <span>{tr(remoteText.originalRequestVerified)}</span>
          <button disabled={busy||blocked||dirty} onClick={acknowledge}>{tr(remoteText.startANewKeyRequest)}</button></div>
          : <p>{statusNote} {tr(remoteText.refreshOnTheOriginalGatewayToVerifyThe)}</p>}
      </div>}
      {data&&<>
        <form className="controls" onSubmit={prepare}>
          <label>{tr(remoteText.gatewayId)}<input name="gateway" maxLength={128} value={intent?.gateway??gateway} pattern={"[A-Za-z0-9][A-Za-z0-9_.\\-]{0,127}"} required
            readOnly={!!intent||busy} placeholder={status?.gatewayId||"gateway-001"} onChange={e=>setId(e.target.value)}/></label>
          <button type="submit" disabled={disabled||!!intent||blocked||dirty}>{tr(remoteText.prepareCsr)}</button>
        </form>
        {data.requests.length>0&&<List name="CSR" items={data.requests} columns={[tr(remoteText.request),tr(remoteText.gatewayId),tr(remoteText.stage),tr(commonText.actions)]}
          itemKey={i=>i.requestId} row={i=>[i.requestId,i.gatewayId,i.stageState??"CSR",<button disabled={busy} onClick={()=>selectRequest(i.requestId)}>{tr(remoteText.inspect)}</button>]}/>}
        {row&&<section key={row.requestId} className="ops-inset stack">
          <div className="controls"><h3>{row.gatewayId} · {row.requestId}</h3>{row.csrPem&&<button onClick={()=>download(row.csrPem,row.requestId+".csr")}>{tr(remoteText.downloadCsr)}</button>}</div>
          <Details rows={[["SHA-256",row.publicKeySha256],[tr(remoteText.endpoint),row.endpoint],
            [tr(remoteText.clientCertificate),row.clientCertificateSha256],[tr(remoteText.expires),row.notAfter]]}/>
          {row.csrPem&&<details><summary>{tr(remoteText.viewCsr)}</summary><pre>{row.csrPem}</pre></details>}
          {row.stageState==="RECOVERY_REQUIRED"&&<p className="maint-warning">{tr(remoteText.incompleteRequestManualRecoveryRequired)}</p>}
          {!context&&<div className="maint-warning"><p>{tr(remoteText.checkTheGatewayIdOriginalRequestAndPublic)}</p>
          {row.csrPem&&row.publicKeySha256&&row.stageState!=="RECOVERY_REQUIRED"&&
            <button disabled={disabled} onClick={associate}>{tr(remoteText.linkLegacyRequest)}</button>}</div>}
          {row.csrPem&&context&&!staged&&<form className="local-form" onChange={()=>edit(true)} onSubmit={stage}>
            <label>{tr(remoteText.endpoint)}<input name="endpoint" type="url" required placeholder="https://…"/></label>
            {[["client",tr(remoteText.clientChain)],["issuer",tr(remoteText.issuerCa)],["console",tr(remoteText.centerCa)]].map(([k,label])=>
              <label key={k}>{label}<input name={k} type="file" accept=".pem,.crt,.cer" required/></label>)}
            <button disabled={disabled}>{tr(remoteText.validateAndStage)}</button></form>}
          {staged&&<button disabled={disabled||!enrollment?.canEnroll||!status} onClick={bind}>{tr(remoteText.bindIdentity)}</button>}
          {staged&&eligibility?.canRenew==="true"&&<div className="stack"><label>{tr(remoteText.renewalReceiptJson)}
            <textarea disabled={busy} value={receipt} onChange={e=>{changeReceipt(e.target.value);edit(!!e.target.value);setReview(undefined);}}/></label>
            <button disabled={busy||!receipt} onClick={check}>{tr(remoteText.reviewRenewal)}</button>
            {review&&<><Details rows={Object.entries(review)}/><button className="primary" disabled={disabled} onClick={renew}>{tr(remoteText.confirmRenewal)}</button></>}
          </div>}
        </section>}
      </>}
      <h2>{tr(remoteText.renewalHistory)}</h2>
      <div className="controls"><input aria-label={tr(remoteText.renewalId)} value={operation} onChange={e=>{setOperation(e.target.value);setResult(undefined);}}/>
        <button disabled={!validId(operation)||busy} onClick={()=>query(operation)}>{tr(remoteText.checkOriginalOutcome)}</button></div>
      {result&&<><Details rows={Object.entries(result)}/>{result.state==="UNKNOWN"&&<p className="maint-warning">{statusNote}</p>}</>}
      {data&&data.renewals.length>0&&<List name={tr(remoteText.renewals)} items={data.renewals}
        columns={[tr(remoteText.id),tr(remoteText.result),tr(commonText.actions)]} itemKey={r=>r.operationId}
        row={r=>[r.operationId,r.state,<button disabled={busy} onClick={()=>query(r.operationId)}>{tr(remoteText.query)}</button>]}/>}
    </section>
  </Page>;
}
