// SPDX-License-Identifier: EPL-2.0
import { identityText } from "./i18n/identity.ts";
import { useEffect, useState, type FormEvent } from "react";
import { useResource, type LocalSession } from "./api";
import { useAction, download, fileFrom } from "./actions";
import { backupId, hash, intentKey, invalid, keyCall, parseIntent, passphrase, persist, publicRecord,
  storageFault, succeeded, terminal, workflowKey, type Intent, type KeyRecord } from "./keyWorkflow";
import { KeyGeneration } from "./KeyGeneration";
import { KeyHistory, RecordInfo } from "./KeyHistory";
import { tr } from "./language";
import { Details, Feedback, Page, Refresh } from "./ui";

export default function Keys({ api }: { api: LocalSession }) {
  const [tab, select] = useState(0);
  const [epoch, reset] = useState(0);
  const status = useResource("status", signal => api.request<KeyRecord>("local/v1/keys/status", { signal }));
  const ready = status.data?.state === "STATUS" && status.data.resultSource === "ROOT_READ" && hash(status.data.keySha256);
  const tabs = [tr(identityText.backupRestore), tr(identityText.keyHandoff), tr(identityText.actionHistory), tr(identityText.recovery)];
  useEffect(() => {
    const event = (e: StorageEvent) => {
      if (e.key == null || [intentKey, workflowKey].includes(e.key)) reset(v => v+1);
    };
    window.addEventListener("storage", event);
    return () => window.removeEventListener("storage", event);
  }, []);
  return <Page title={tr(identityText.gatewayEncryptionKeys)} tools={<Refresh reload={status.reload}/>}>
    <section className="surface">
      <Feedback {...status}/>
      {status.data && (ready ? <Details rows={[
        [tr(identityText.systemKeyService),status.data.keyReady ? tr(identityText.ready) : tr(identityText.keyMissing)],
        [tr(identityText.currentSha256),<code>{status.data.keySha256}</code>],
      ]}/> : <p className="notice">{tr(identityText.systemKeyServiceUnavailableNewWritesAreBlocked)}</p>)}
    </section>
    <section className="surface stack">
      <div className="local-tabs">{tabs.map((label,i) =>
        <button key={i} aria-pressed={tab===i} onClick={() => {
          if (tab !== i && (!document.querySelector("[data-dirty=true]") ||
            confirm(tr(identityText.clearTheFormAndKeepOriginalRequestIds)))) select(i);
        }}>{label}</button>)}</div>
      <div key={epoch}>
        {tab === 0 ? <Backup api={api} ready={ready} create={!!status.data?.keyReady} reload={status.reload}/> :
          tab === 1 ? <KeyGeneration api={api} ready={ready}/> :
          tab === 2 ? <KeyHistory api={api} ready={ready}/> : <Recovery api={api}/>}
      </div>
    </section>
  </Page>;
}

function Backup({ api, ready, create, reload }: { api: LocalSession; ready: boolean; create: boolean; reload: () => void }) {
  const load = () => publicRecord(intentKey, parseIntent);
  const [saved, update] = useState(load);
  const [record, show] = useState<KeyRecord>();
  const [restore, mode] = useState(false);
  const [review, inspect] = useState<{ raw: string; row: KeyRecord }>();
  const [dirty, mark] = useState(false);
  const [confirmed, check] = useState(false);
  const pending = saved.data;
  const action = useAction();
  const disabled = !ready || saved.fault || action.disabled || !!pending;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (disabled) return;
    const element = event.currentTarget;
    const data = new FormData(element);
    await action.run(async signal => {
      const phrase = passphrase(data, !restore);
      const raw = restore ? await fileFrom(data, "backup", 49152, /\.json$/i).text() : "";
      signal.throwIfAborted();
      if (restore && !review) {
        const id = backupId(raw);
        const row = await keyCall(api, signal, "inspect", { backup: raw, passphrase: phrase });
        if (row.state !== "INSPECTED" || !hash(row.keySha256) || row.backupOperationId !== id) invalid();
        inspect({ raw, row }); check(false);
        return;
      }
      if (restore && (!review || raw !== review.raw || !confirmed || !review.row.restoreAllowed ||
        !review.row.sameDeviceKey || !hash(review.row.keySha256))) invalid();
      if (!restore && !create) invalid();
      if (!confirm(restore ? tr(identityText.restoreFromTheVerifiedLocalBackup) :
        tr(identityText.createAnEncryptedBackupKeepItsPassphraseSafe))) return;
      const id = crypto.randomUUID();
      const intent: Intent = { schema: intentKey, operationId: id, action: restore ? "restore" : "backup-create",
        expectedKeySha256: restore ? review!.row.keySha256! : "" };
      await persist(intentKey, null, intent);
      update(load()); element.reset(); inspect(undefined); mark(false); check(false); show(undefined);
      const result = await keyCall(api, signal, restore ? "restore" : "create", restore ?
        { id, passphrase: phrase, backup: raw, expectedKeySha256: intent.expectedKeySha256 } : { id, passphrase: phrase });
      if (result.operationId !== id || result.action !== intent.action) invalid();
      show(result); reload();
    }, !restore || !!review);
  }
  const reviewed = review?.row;
  return <div className="stack" data-dirty={dirty || action.busy}>
    {action.notice}
    {saved.fault && <p role="alert">{tr(identityText.cannotVerifyTheSavedRequestInspectTheOriginal)}</p>}
    {pending ? <>
      <Details rows={[[tr(identityText.originalRequest),pending.operationId],[tr(identityText.action),pending.action]]}/>
      {!terminal(pending,record) && <p className="notice">{tr(identityText.lookUpTheOriginalIdNewRequestsAre)}</p>}
      {record && <RecordInfo row={record}/>}
      <div className="controls">
        <button disabled={action.busy} onClick={() => void action.run(async signal => {
          const result = await keyCall(api, signal, "operation", { id: pending.operationId });
          if (result.operationId !== pending.operationId) invalid(); show(result);
        },false)}>{tr(identityText.checkOriginalOperation)}</button>
        {succeeded(record, pending.operationId, "backup-create") && terminal(pending, record) &&
          <button className="primary" onClick={() => download(record!.backupJson!, pending.operationId + ".json")}>{tr(identityText.downloadEncryptedBackup)}</button>}
        <button disabled={action.busy || !terminal(pending,record)} onClick={() => void action.run(async () => {
          if (!terminal(pending,record) || !saved.raw) storageFault();
          if (!confirm(tr(identityText.haveYouCheckedTheReceiptAndSecuredThe))) return;
          await persist(intentKey, saved.raw, null); update(load()); show(undefined); action.reset();
        },false)}>{tr(identityText.acknowledgeReceipt)}</button>
      </div>
    </> : <>
      <div className="controls">
        <button disabled={action.busy} aria-pressed={!restore} className={!restore ? "primary" : ""} onClick={() => { mode(false); inspect(undefined); check(false); mark(false); }}>{tr(identityText.createBackup)}</button>
        <button disabled={action.busy} aria-pressed={restore} className={restore ? "primary" : ""} onClick={() => { mode(true); inspect(undefined); check(false); mark(false); }}>{tr(identityText.restoreBackup)}</button>
      </div>
      <form key={String(restore)} className="local-form" onSubmit={submit} onChange={event => {
        if (!(event.target instanceof HTMLInputElement && event.target.type === "checkbox")) { inspect(undefined); check(false); }
        mark(true);
      }}>
        <fieldset disabled={disabled}>
          {restore && <label>{tr(identityText.encryptedBackup)} · JSON ≤ 48 KiB<input type="file" required accept=".json" name="backup"/></label>}
          <label>{tr(identityText.backupPassphrase)} · 12–256
            <input type="password" autoComplete="new-password" name="passphrase" required minLength={12} maxLength={512}/></label>
          {!restore && <label>{tr(identityText.confirmPassphrase)}<input type="password" autoComplete="new-password" name="repeat" required/></label>}
          {reviewed && <>
            <Details rows={[[tr(identityText.backupKeySha256),reviewed.keySha256],[tr(identityText.created),reviewed.createdAt]]}/>
            {reviewed.restoreAllowed && reviewed.sameDeviceKey ?
              <label className="check"><input type="checkbox" checked={confirmed} onChange={e => check(e.target.checked)}/>
                {tr(identityText.iVerifiedTheDeviceKeyFingerprintAndApprove)}</label> :
              <p role="alert">{tr(identityText.backupMismatchOrRestorationDenied)}</p>}
          </>}
          <button className={restore && review ? "danger" : "primary"} disabled={restore ? Boolean(review && !confirmed) : !create}>
            {restore ? review ? tr(identityText.restoreKey) : tr(identityText.inspectBackup) : tr(identityText.createEncryptedBackup)}</button>
        </fieldset>
      </form>
    </>}
  </div>;
}

function Recovery({ api }: { api: LocalSession }) {
  const info = useResource("recovery", async signal => {
    const result = JSON.parse(await keyCall<string>(api, signal, "recovery"));
    if (!hash(result?.certificateSha256) || result.recoveryPort !== 9443 || result.agentRequired !== false ||
        !result.certificatePem?.startsWith("-----BEGIN CERTIFICATE-----")) invalid();
    const link = new URL("/", location.origin);
    link.port = "9443";
    return { address: link.href, pem: String(result.certificatePem), fingerprint: String(result.certificateSha256) };
  });
  return <div className="stack">
    <p>{tr(identityText.ifKuraCannotStartOpenTheIndependentRecovery)}</p>
    <Feedback {...info}/>
    {info.data && <><Details rows={[[tr(identityText.recoveryUrl), <a href={info.data.address} target="_blank" rel="noreferrer">{info.data.address}</a>],
      ["SHA-256",<code>{info.data.fingerprint}</code>]]}/>
      <div className="controls">
        <button onClick={() => download(info.data!.pem, "kura-recovery.pem")}>{tr(identityText.downloadRecoveryCertificate)}</button>
        <button onClick={() => download(["YOFC Kura", info.data!.address, "SHA-256 " + info.data!.fingerprint,
          tr(identityText.verifyTheFingerprintBeforeConnectingCheckTheOriginal)].join("\n"),
          "kura-recovery.txt")}>{tr(identityText.saveRecoveryInformation)}</button>
      </div></>}
  </div>;
}
