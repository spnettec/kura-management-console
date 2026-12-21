// SPDX-License-Identifier: EPL-2.0
import { accessText } from "../i18n/access.ts";
import { commonText } from "../i18n/common.ts";
import { type LocalSession, useResource } from "../api";
import { useAction, completed } from "../actions";
import { Details, Empty, Feedback, Page, Refresh } from "../ui";
import { tr } from "../language";

type State = {admin:boolean;available:boolean;threatManager:boolean;debug:boolean|null;
  sensors:{name:string;tampered:boolean|null;properties:Record<string,string>}[]};

export default function Protection({api}:{api:LocalSession}){
  const load=useResource("protection",signal=>api.request<State>("local/v1/protection/status",{signal}));
  const action=useAction(), data=load.data;
  const available=(v:boolean)=>v?tr(accessText.available):tr(accessText.notInstalledOrInactive);
  function operation(key:string,label:string,disabled:boolean){
    const note=key==="resetTamper"?tr(accessText.inspectTheDeviceAndRecordAlarmsBeforeResetting):
      tr(accessText.verifyTheCurrentStateBeforeAcceptingItAs);
    return <button disabled={disabled||action.disabled} onClick={()=>{
      if(!confirm(label+"\n"+note))return;
      void action.run(async signal=>{
        await api.request("local/v1/protection/apply",{signal,body:{action:key,confirm:true}});
        load.reload();return completed();
      });
    }}>{label}</button>;
  }
  return <Page title={tr(commonText.securityMaintenance)} tools={<Refresh reload={load.reload} busy={action.busy}/>}>
    <Feedback {...load}/>{action.notice}
    {data && <><section className="surface stack operations"><h2>{tr(accessText.runtimeProtection)}</h2>
      <Details rows={[[tr(accessText.securityService),available(data.available)],[tr(accessText.threatManager),available(data.threatManager)],
        [tr(accessText.debugMode),data.debug==null?"—":data.debug?tr(accessText.on):tr(commonText.off)]]}/>
      {data.admin && <><p>{tr(accessText.onlyReloadFingerprintsFollowingAVerifiedChange)}</p>
        <div className="controls">{operation("reloadPolicy",tr(accessText.reloadPolicyFingerprint),!data.available)}
        {operation("reloadCommandLine",tr(accessText.reloadCommandLineFingerprint),!data.available)}</div></>}
    </section>
    <section className="surface stack operations"><div className="controls"><h2>{tr(accessText.tamperDetection)}</h2>
      {operation("resetTamper",tr(accessText.resetTamperStatus),!data.sensors.length)}</div>
      {data.sensors.length===0 && <Empty>{tr(accessText.noTamperDetectorsFound)}</Empty>}
      {data.sensors.map((s,i)=><div key={i} className="ops-inset"><strong>{s.name} · {s.tampered==null?tr(accessText.unavailable):s.tampered?tr(accessText.triggered):tr(accessText.clear)}</strong>
        <Details rows={Object.entries(s.properties)}/></div>)}
    </section></>}
  </Page>;
}
