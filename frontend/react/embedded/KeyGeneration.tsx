// SPDX-License-Identifier: EPL-2.0
import { identityText } from "./i18n/identity.ts";
import { useState, type FormEvent } from "react";
import type { LocalSession } from "./api";
import { download, fileFrom, useAction } from "./actions";
import { backupId, hash, invalid, keyCall, parseFlow, passphrase, persist, publicRecord, steps, storageFault,
  workflowKey, type KeyRecord, type Workflow } from "./keyWorkflow";
import { ids, inspect, preparing, reopen, type Evidence } from "./generation";
import { tr } from "./language";
import { RecordInfo } from "./KeyHistory";
import { Details } from "./ui";

export function KeyGeneration({ api, ready }: { api: LocalSession; ready: boolean }) {
  const read = () => publicRecord(workflowKey,parseFlow);
  const [local, setLocal] = useState(read);
  const [source, setSource] = useState<KeyRecord>();
  const [evidence, show] = useState<Evidence>({});
  const [plan, preview] = useState<KeyRecord>();
  const [dirty, edit] = useState(false);
  const action = useAction();
  const flow = local.data;
  const checks = flow && inspect(flow,evidence,plan);
  const { prepared, verified, grant } = evidence;
  const blocked = !ready || local.fault || action.disabled;
  const unknown = () => tr(identityText.originalReceiptUnconfirmedCheckTheOriginalIdDo);

  async function remember(next: Workflow, signal: AbortSignal) {
    signal.throwIfAborted();
    await persist(workflowKey,local.raw,next);
    signal.throwIfAborted();
    const current = read();
    if (current.raw !== JSON.stringify(next)) storageFault();
    setLocal(current);
  }
  async function lookup(signal: AbortSignal, w: Workflow) {
    const get = (id: string) => keyCall(api,signal,"generation",{id});
    const result: Evidence = {};
    if (w.preparationSent) result.prepared = await get(w.preparationId);
    if (w.verificationSent) result.verified = await get(w.verificationId);
    if (w.issuanceSent) result.grant = await keyCall(api,signal,"handoff",{id:w.handoffId});
    return result;
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (blocked || flow?.verificationSent) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const verify = flow?.preparationSent;
    void action.run(async signal => {
      const secret = passphrase(data,!verify);
      form.reset(); edit(false);
      if (!verify && source) {
        const next = preparing(source,flow);
        await remember(next,signal);
        const record = await keyCall(api,signal,"prepare",{id:next.preparationId,key:next.sourceKeySha256,
          ring:next.sourceRingSha256 ?? "",passphrase:secret});
        show({prepared:record});
        if (!inspect(next,{prepared:record}).prepared) throw new Error(unknown());
      } else if (flow && checks?.prepared && prepared) {
        const backup = await fileFrom(data,"backup",49152,/\.json$/i).text();
        if (backupId(backup,true) !== flow.preparationId) invalid();
        const next = { ...flow, verificationSent:true };
        await remember(next,signal);
        const record = await keyCall(api,signal,"verify",{id:flow.verificationId, preparation:flow.preparationId,
          ring:prepared.ringSha256,backup,passphrase:secret});
        show({prepared,verified:record});
        if (!inspect(next,{prepared,verified:record}).verified) throw new Error(unknown());
      }
    });
  }
  const issue = () => action.run(async signal => {
    if (!flow || !checks?.planned || flow.issuanceSent || !plan || !prepared) invalid();
    const next = {...flow, issuanceSent:true};
    await remember(next,signal);
    const record = await keyCall(api,signal,"issue",{ ...ids(flow), ringSha256:prepared.ringSha256,cohortSha256:plan.cohortSha256 });
    delete record.token;
    show({prepared,verified,grant:record});
    if (!inspect(next,{prepared,verified,grant:record},plan).signed) throw new Error(unknown());
  });
  return <div className="stack" data-dirty={dirty || action.busy}>
    <p>{tr(identityText.prepareAKeyAndVerifyTheDownloadedEncrypted)}</p>
    {local.fault && <p role="alert">{tr(identityText.cannotVerifyLocalRecordsCheckTheOriginalId)}</p>}
    {flow && <>
      <details><summary>{tr(identityText.handoffRequestIds)}</summary>
        <Details rows={steps.map(name => [name,<code>{flow[name]}</code>])}/>
        {flow.closedAttempts?.map(item => <details key={item.step+item.handoffId+item.verificationId}>
          <summary>{tr(identityText.previousIds)} · {item.step}</summary>
          <Details rows={steps.map(name => [name,item[name]])}/></details>)}
      </details>
      <button disabled={action.busy} onClick={() => action.run(async signal => {
        preview(undefined); show({}); setSource(undefined);
        const records = await lookup(signal,flow);
        show(records);
        const status = inspect(flow,records);
        if (!status.replace && (flow.issuanceSent ? !status.signed : flow.verificationSent ? !status.verified :
          flow.preparationSent && !status.prepared)) throw new Error(unknown());
        action.reset();
      },false)}>{tr(identityText.checkOriginalIds)}</button>
    </>}
    {action.notice}
    {!flow?.preparationSent && <>
      <button disabled={blocked} onClick={() => action.run(async signal => {
        setSource(undefined);
        const result = await keyCall(api,signal,"source");
        if (result.state !== "SOURCE_RECORDED" || result.resultSource !== "ROOT_READ" || !hash(result.sourceKeySha256)) invalid();
        setSource(result);
      },false)}>{tr(identityText.readSourceFingerprint)}</button>
      {source && <code>{source.sourceKeySha256}</code>}
    </>}
    {prepared && <RecordInfo row={prepared}/>}
    {checks?.prepared && <button onClick={() => download(prepared!.backupJson!, flow!.preparationId+".json")}>
      {tr(identityText.downloadEncryptedBackup)}</button>}
    {(!flow?.preparationSent ? source : checks?.prepared && !flow.verificationSent) &&
      <form key={String(flow?.preparationSent)} onSubmit={submit} className="local-form" onChange={() => edit(true)}>
        {flow?.preparationSent && <label>{tr(identityText.selectTheDownloadedBackup)}
          <input name="backup" type="file" required accept=".json"/></label>}
        <label>{tr(identityText.backupPassphrase)}<input type="password" name="passphrase" autoComplete="new-password" required/></label>
        {!flow?.preparationSent && <label>{tr(identityText.repeatPassphrase)}
          <input type="password" name="repeat" autoComplete="new-password" required/></label>}
        <button className="primary" disabled={blocked}>{flow?.preparationSent ? tr(identityText.verifyBackup) : tr(identityText.prepareNewKey)}</button>
      </form>}
    {verified && <RecordInfo row={verified}/>}
    {flow && checks?.verified && !flow.issuanceSent && <>
      <button disabled={action.busy} onClick={() => action.run(async signal => {
        preview(undefined);
        const result = await keyCall(api,signal,"plan",{preparation:flow.preparationId,verification:flow.verificationId,ring:prepared!.ringSha256});
        if (!inspect(flow,evidence,result).planned) invalid();
        preview(result);
      },false)}>{tr(identityText.reviewPublicationPlan)}</button>
      {checks.planned && <form className="stack" onSubmit={event => {event.preventDefault(); void issue();}}>
        <Details rows={[[tr(identityText.keyRing),plan!.ringSha256],[tr(identityText.cohort),plan!.cohortSha256]]}/>
        <label><input type="checkbox" required/> {tr(identityText.iCheckedBothFingerprintsAndAuthorizeThisHandoff)}</label>
        <div><button className="primary" disabled={blocked}>{tr(identityText.issueHandoff)}</button></div>
      </form>}
    </>}
    {grant && <RecordInfo row={grant}/>}
    {flow && checks?.signed && <button disabled={action.busy} onClick={() => action.run(async signal => {
      const result = await keyCall(api,signal,"token",{ id:flow.handoffId });
      const token = result.token;
      delete result.token;
      if (!inspect(flow,{prepared,verified,grant:result}).signed || result.cohortSha256 !== grant!.cohortSha256 ||
        !token || !/^KURA-HANDOFF-1\.[0-9a-f-]{36}\.[a-f0-9]{64}$/.test(token) || token.split(".")[1] !== flow.handoffId) invalid();
      signal.throwIfAborted();
      download(token,flow.handoffId+".txt");
    },false)}>{tr(identityText.downloadHandoffCredentialKeepItPrivate)}</button>}
    {flow && checks?.replace && <button disabled={action.busy} onClick={() => action.run(async signal => {
      const step = checks.replace!;
      const result = await lookup(signal,flow);
      const next = reopen(flow,result,step);
      await remember(next,signal);
      show({prepared:next.preparationSent ? result.prepared : undefined,verified:next.verificationSent ? result.verified : undefined});
      setSource(undefined); preview(undefined); action.reset();
      return tr(identityText.previousIdsKeptNewIdsCreatedWithoutSubmitting);
    },false)}>{tr(identityText.checkClosedStepAndReplaceIds)}</button>}
  </div>;
}
