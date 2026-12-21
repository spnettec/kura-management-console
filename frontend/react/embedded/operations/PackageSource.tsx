// SPDX-License-Identifier: EPL-2.0
import { servicesText } from "../i18n/services.ts";
import { useState } from "react";
import { RequestError, type LocalSession } from "../api";
import { type useAction } from "../actions";
import { Details } from "../ui";
import { tr } from "../language";

type Descriptor={ nodeId:string; dpUrl:string; minKuraVersion?:string; maxKuraVersion?:string;
  currentKuraVersion?:string; isCompatible:boolean };
const marketplace="https://marketplace.eclipse.org/marketplace-client-intro?mpc_install=";
function nodeId(value:string) {
  return /^(?:https:\/\/marketplace\.eclipse\.org\/(?:marketplace-client-intro\?mpc_install=|node\/))?([1-9][0-9]{0,11})\/?$/.exec(value.trim())?.[1];
}

function secure(value:string) {
  if(!/^https:\/\/[^/]/i.test(value) || value.length>2048 || /[\s\\#]/.test(value)) return;
  try {
    const url=new URL(value);
    if(url.protocol==="https:" && url.host && !url.username && !url.password && url.pathname!=="/") return url.href;
  } catch { /* Show a validation message without echoing rejected URLs. */ }
}

export function PackageSource({api, action, installed}:{api:LocalSession;action:ReturnType<typeof useAction>;installed:()=>void}) {
  const [market,choose]=useState(false);
  const [text,enter]=useState("");
  const [descriptor,show]=useState<Descriptor>();
  const node=nodeId(text);
  const address=secure((market?descriptor?.dpUrl:text)?.trim() ?? "");
  function change(value:string) { enter(value);show(undefined); }
  const inspect=()=>action.run(async signal=>{
    if (!node) return;
    const result=await api.request<Descriptor>("deploy/v2/_packageDescriptor",
      {method:"PUT",mutation:false,body:{url:marketplace+node},signal});
    if (result?.nodeId!==node || typeof result.dpUrl!=="string" || typeof result.isCompatible!=="boolean" ||
        ![result.minKuraVersion,result.maxKuraVersion,result.currentKuraVersion].every(s=>s==null || typeof s==="string"))
      throw new Error(tr(servicesText.cannotMatchTheDescriptorToThisMarketplaceId));
    show(result);
  },false);
  function install() {
    if (!address || (market && descriptor?.isCompatible!==true))return;
    if(!confirm(tr(servicesText.theGatewayWillDownloadAndRunThisPackage)+"\n"+address))return;
    void action.run(async signal=>{
      const value=await api.request<string>("deploy/v2/_install",{signal,body:{url:address},timeout:120000});
      if(value!=="INSTALLING" && value!=="REQUEST_RECEIVED") {
        throw new RequestError("OUTCOME_UNKNOWN",tr(servicesText.unknownResponseVerifyInventoryFirst));
      }
      change(""); installed();
      return value==="INSTALLING"?tr(servicesText.thisUrlIsAlreadyBeingInstalledCheckThe):
        tr(servicesText.acceptedRefreshTheInventoryToCheckTheVersion);
    });
  }
  return <details className="package-source" data-dirty={!!text || action.busy}>
    <summary>{tr(servicesText.installFromUrlOrEclipseMarketplace)}</summary>
    <div className="stack">
      <div className="local-tabs ops-tabs">{["HTTPS",tr(servicesText.eclipseMarketplace)].map((label,i)=>
        <button key={label} type="button" disabled={action.disabled} aria-pressed={market===!!i}
          onClick={()=>{if(market!==!!i){choose(!!i);change("");}}}>{label}</button>)}</div>
      <label className="maint-field">{market?tr(servicesText.marketplaceIdOrInstallLink):tr(servicesText.trustedHttpsPackageUrl)}
        <input name="packageSource" maxLength={2048} autoComplete="off" spellCheck={false}
          placeholder={market?"123456":"https://packages.example.org/driver.dp"}
          value={text} disabled={action.disabled} onChange={e=>change(e.target.value)}/></label>
      {market && <div className="controls"><button type="button" disabled={action.disabled || !node} onClick={inspect}>
        {tr(servicesText.checkCompatibility)}</button></div>}
      {market && descriptor && <>
        <Details rows={[[tr(servicesText.currentKura),descriptor.currentKuraVersion],
          [tr(servicesText.versionRange),(descriptor.minKuraVersion || "—")+" … "+(descriptor.maxKuraVersion || "—")],
          [tr(servicesText.packageUrl),address]]}/>
        <p role="status" className={descriptor.isCompatible?"notice good":"feedback"}>
          {descriptor.isCompatible?tr(servicesText.compatible):tr(servicesText.incompatibleOrMissingCompatibilityDeclarationInstallationBlocked)}</p>
      </>}
      {text && (market?!node:!address) && <p className="muted">{market?tr(servicesText.enterANumericIdOrStandardInstallLink):
        tr(servicesText.useHttpsWithoutCredentialsOrFragments)}</p>}
      {descriptor && !address && <p role="alert">{tr(servicesText.noUsableHttpsUrlInThisDescriptor)}</p>}
      <div className="controls"><button className="primary" disabled={action.disabled || !address || (market && !descriptor?.isCompatible)}
        onClick={install}>{tr(servicesText.downloadAndInstall)}</button></div>
    </div>
  </details>;
}
