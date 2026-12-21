// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { identityText } from "./i18n/identity.ts";
import { useState, type FormEvent, type ReactNode } from "react";
import type { LocalSession } from "./api";
import { backupId, hash, invalid, keyCall, uuid, type KeyRecord } from "./keyWorkflow";
import { tr } from "./language";
import { download, useAction } from "./actions";
import { Details, List } from "./ui";

type Archive = { records: KeyRecord[]; nextCursor?: string };
export function RecordInfo({ row }: { row: KeyRecord }) {
  const rows: [string,ReactNode][] = [
    [tr(commonText.state), row.state], [tr(identityText.receiptSource), row.resultSource],
    [tr(identityText.action),row.action], [tr(identityText.error),row.error], ["ID",row.operationId ?? row.handoffId],
    ["SHA-256",row.keySha256 ?? row.ringSha256], [tr(identityText.recordChecksum),row.reviewSha256],
  ];
  return <Details rows={rows.filter(r => r[1] != null)}/>;
}

function DownloadBackup({ row }: { row: KeyRecord }) {
  const generation = row.action === "generation-prepare";
  if (row.state !== "SUCCEEDED" || row.resultSource !== "ROOT_ORIGINAL" || !row.backupJson ||
      (!generation && row.action !== "backup-create")) return null;
  try { if (backupId(row.backupJson, generation) !== row.operationId) return null; }
  catch { return null; }
  return <button onClick={() => download(row.backupJson!,row.operationId + ".json")}>{tr(identityText.downloadEncryptedBackup)}</button>;
}

export function KeyHistory({ api, ready }: { api: LocalSession; ready: boolean }) {
  const [kind, pick] = useState("operation");
  const [records, show] = useState<KeyRecord[]>();
  const [cursor, next] = useState<string>();
  const [row, inspect] = useState<KeyRecord>();
  const action = useAction();
  const modes = [
    ["operation",tr(identityText.backupRestore)],["generation",tr(identityText.keyGeneration)],
    ["handoff",tr(identityText.handoff)],["admission",tr(identityText.reservations)],["archive",tr(identityText.archives)],
  ];
  const archive = kind === "archive";
  const admission = kind === "admission";
  function load(after = "") {
    void action.run(async signal => {
      inspect(undefined); next(undefined);
      if (archive) {
        const page = await keyCall<Archive>(api,signal,"archives",{cursor:after});
        if (!Array.isArray(page?.records) || page.records.length > 20) invalid();
        show(page.records); next(page.nextCursor);
      } else {
        const items = await keyCall<KeyRecord[]>(api,signal,kind + "s");
        if (!Array.isArray(items)) invalid();
        show(items);
      }
      action.reset();
    },false);
  }
  function lookup(id?: string, type?: string) {
    void action.run(async signal => {
      inspect(undefined);
      if (!uuid(id)) invalid();
      const reply = await keyCall(api, signal, kind, archive ? { id, kind: type } : { id });
      if ((reply.operationId ?? reply.handoffId) !== id || (archive && reply.kind !== type)) invalid();
      inspect(reply); action.reset();
    },false);
  }
  function search(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    lookup(String(new FormData(e.currentTarget).get("id")).trim());
  }
  function close(row: KeyRecord) {
    if (!row.closeAllowed || !uuid(row.operationId) || !ready || !confirm(tr(identityText.closeThisVerifiedUndispatchedReservation) + "\n" + row.operationId)) return;
    void action.run(async signal => {
      const result = await keyCall<{closed:boolean}>(api, signal,"close",{kind:row.kind,id:row.operationId});
      if (!result.closed) invalid();
      show(undefined); return tr(identityText.reservationClosedReviewTheRecordAgain);
    });
  }
  function archiveRow(row: KeyRecord, more: boolean) {
    if (!ready || !uuid(row.operationId) || !hash(row.reviewSha256) || !(more ? row.continueAllowed : row.archiveAllowed)
      || !confirm(tr(identityText.archiveTheRecordWithThisChecksum) + "\n" + row.operationId + "\n" + row.reviewSha256)) return;
    void action.run(async signal => {
      const reply = await keyCall(api,signal,"archive-record",{
        kind:row.kind,id:row.operationId,reviewSha256:row.reviewSha256,continueMetadata:more,
      });
      if (row.operationId !== reply.operationId || row.kind !== reply.kind) invalid();
      inspect(reply); show(undefined);
    });
  }
  return <div className="stack" data-dirty={action.busy}>
    <div className="controls">
      <select disabled={action.busy} aria-label={tr(identityText.recordType)} value={kind} onChange={e => {
        pick(e.target.value); inspect(undefined); show(undefined); next(undefined); action.reset();
      }}>{modes.map(([value,label]) => <option key={value} value={value}>{label}</option>)}</select>
      <button disabled={action.busy} onClick={() => load()}>{tr(identityText.readHistory)}</button>
      {cursor && <button disabled={action.busy} onClick={() => load(cursor)}>{tr(identityText.nextBatch)}</button>}
    </div>
    {!archive && !admission && <form className="controls" onSubmit={search} key={kind}>
      <input aria-label={tr(identityText.originalOperationId)} placeholder={tr(identityText.originalRequestUuid)} name="id" required maxLength={36} size={38}/>
      <button disabled={action.busy}>{tr(identityText.checkOriginal)}</button>
    </form>}
    {action.notice}
    {row && <><RecordInfo row={row}/>
      <div className="controls"><DownloadBackup row={row}/>
        {archive && row.archiveAllowed && <button disabled={!ready || action.disabled} onClick={() => archiveRow(row,false)}>{tr(identityText.archive)}</button>}
        {archive && row.continueAllowed && <button disabled={!ready || action.disabled} onClick={() => archiveRow(row,true)}>{tr(identityText.continueArchivingMetadata)}</button>}
      </div></>}
    {records && <List items={records} name={tr(identityText.history)} itemKey={r => (r.kind ?? kind) + (r.operationId ?? r.handoffId)}
      columns={["ID", tr(identityText.type),tr(commonText.state),tr(identityText.action)]}
      row={r => [<code>{r.operationId ?? r.handoffId}</code>, r.kind || r.action || kind, r.state,
        admission ? <button disabled={!ready || !r.closeAllowed || action.disabled} onClick={() => close(r)}>{tr(identityText.closeReservation)}</button> :
        <button disabled={action.busy} onClick={() => lookup(r.operationId ?? r.handoffId,r.kind)}>{tr(identityText.review)}</button>]}/>}
  </div>;
}
