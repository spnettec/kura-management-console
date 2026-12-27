// SPDX-License-Identifier: EPL-2.0
import { changesText } from "./i18n/changes.ts";
import { commonText } from "./i18n/common.ts";
import { createContext, useContext, useEffect, useId, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { RequestError, type LocalSession, type ExchangeClient } from "./api";
import { useAction } from "./actions";
import { useLogWatch } from "./maintenance/LogWatch";
import { tr } from "./language";
import { Icon, type Glyph } from "./ui";

export const DialogRoot = createContext<{readonly current: HTMLElement | null} | null>(null);
export type Management = { api: LocalSession; exchange: boolean; scripts?: boolean; logs?: boolean; points?: boolean; icons?: boolean };
export type ChangeRequest = { path: string; body: unknown; selection?: string; label: string; next?: ChangeRequest };
type Counts = { creates: number; updates: number; deletes: number };
export type Review = Counts & {
  operationId: string; fingerprint: string; latest: string; fields: number; unchanged: number;
  excluded: string[]; protectedFields?: number; pids?: string[]; nodes?: number; edges?: number;
  removedEdges?: number; detached?: number; addedChannels?: number; removedChannels?: number;
  channelChanges?: Record<string, "create" | "update" | "delete">; detachedPids?: string[];
  channels?: number; replace?: boolean; editedChannels?: number; matchedChannels?: number; pid?: string; factory?: string;
  changes: { pid: string; fields: number; removed: number; keys: string[]; action: "update" | "create" | "delete" }[];
};
type Receipt = Counts & { operationId: string; state: string; reason: string };
const idPattern = /^op-[a-f\d]{8}-(?:[a-f\d]{4}-){3}[a-f\d]{12}$/;
const lastId = "kura.lastComponentOperation";
const protocol = () => new Error(tr(changesText.cannotVerifyTheGatewayResponse));
export type DialogTask = {
  preview: (request: ChangeRequest) => void;
  run: ReturnType<typeof useAction>["run"];
  busy: boolean;
  close: () => void;
};

export function Launch({ label, icon, title, disabled, className, children }: {
  label: string; icon?: Glyph; title?: string; disabled?: boolean; className?: string;
  children: (close: () => void) => ReactNode;
}) {
  const [open, show] = useState(false);
  return <>
    <button type="button" aria-haspopup="dialog" disabled={disabled} title={title}
      className={"with-icon " + (className ?? "")} onClick={() => show(true)}>
      {icon && <Icon name={icon} size={16}/>}{label}
    </button>
    {open && children(() => show(false))}
  </>;
}

export function Popup({ title, close, busy, children }: {
  title: string; close: () => void; busy?: boolean; children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const heading = useId();
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  const host = useContext(DialogRoot);
  return createPortal(<dialog ref={ref} className="change-dialog" aria-labelledby={heading}
    onCancel={e => { e.preventDefault(); if (!busy) close(); }}>
    <div className="change-head"><h2 id={heading}>{title}</h2>
      <button type="button" aria-label={tr(commonText.close)} disabled={busy} onClick={close}><Icon name="close"/></button>
    </div>
    <div className="change-body">{children}</div>
  </dialog>, host?.current ?? document.body);
}

function Summary({ plan }: { plan: Review }) {
  const [query, filter] = useState("");
  const [page, move] = useState(0);
  const perPage = 12;
  const byChannel = plan.channelChanges !== undefined;
  const rows = byChannel ? Object.entries(plan.channelChanges!).map(([pid,action]) =>
    ({pid, action, keys:[] as string[], fields:0, removed:0})) : plan.changes;
  const matches = rows.filter(row => row.pid.toLowerCase().includes(query.toLowerCase().trim()));
  const pages = Math.max(1, Math.ceil(matches.length / perPage));
  const metric = (name: string, n: number) => <div><span>{name}</span><strong>{n}</strong></div>;
  const labels = { create: tr(commonText.create), update: tr(changesText.update), delete: tr(commonText.delete) };
  return <>
    <div className="change-metrics">
      {plan.addedChannels != null ? <>
        {metric(tr(changesText.addChannels),plan.addedChannels)}
        {metric(tr(changesText.editChannels),plan.editedChannels!)}
        {metric(tr(changesText.removeChannels),plan.removedChannels!)}
      </> : <>
        {metric(tr(changesText.create),plan.creates)}
        {metric(tr(changesText.updateComponent),plan.updates)}
        {metric(tr(changesText.delete),plan.deletes)}
        {metric(tr(changesText.unchanged),plan.unchanged)}
      </>}
    </div>
    {plan.channels != null && <p>{plan.replace ? tr(changesText.channelsAfterReplacement) :
      tr(changesText.channelsAfterMerge)} · {plan.channels}</p>}
    {plan.nodes != null && <p>{tr(changesText.resultingCanvas)} · {plan.nodes} {tr(commonText.nodes)} · {plan.edges} {tr(commonText.wires)}</p>}
    {plan.removedEdges != null && <p className="change-warning">
      {tr(changesText.removesIncidentWiresAndKeepsTheInstanceWires)} · {plan.removedEdges}</p>}
    {!!plan.detached && <details className="change-warning"><summary>
      {tr(changesText.nodesRemovedFromTheCanvasInstancesRetained)} · {plan.detached}</summary>
      {plan.detachedPids?.map(pid => <div key={pid}>{pid}</div>)}</details>}
    {!!plan.matchedChannels && <p className="muted">{tr(changesText.repeatedNamesMatchedByDriverAddress)} · {plan.matchedChannels}</p>}
    {plan.excluded.length > 0 && <details className="change-warning"><summary>
      {tr(changesText.protectedOrUnsupportedComponentsSkipped)} · {plan.excluded.length}</summary>
      {plan.excluded.map(pid => <div key={pid}>{pid}</div>)}</details>}
    {!!plan.protectedFields && <p className="muted">{tr(changesText.protectedFieldsLeftUnchanged)} · {plan.protectedFields}</p>}
    {plan.changes.length > 0 ? <>
      {rows.length > perPage && <div className="controls change-pager">
        <input type="search" aria-label={tr(changesText.filterChanges)}
          placeholder={byChannel ? tr(changesText.filterChannels) : tr(changesText.filterChangesByPid)}
          value={query} onChange={e => { filter(e.target.value); move(0); }}/>
        <span>{matches.length} {tr(changesText.items)}</span>
        <button type="button" aria-label={tr(changesText.previousChanges)} disabled={!page} onClick={() => move(page-1)}>
          <Icon name="back" size={15}/></button>
        <span>{page+1} / {pages}</span>
        <button type="button" aria-label={tr(changesText.nextChanges)} disabled={page >= pages-1} onClick={() => move(page+1)}>
          <Icon name="next" size={15}/></button>
      </div>}
      <div className="change-list" key={page+"-"+query}>
        {matches.slice(page*perPage,(page+1)*perPage).map(row => <div key={row.pid} data-change={row.action}>
          <span>{labels[row.action]}</span><div><b>{row.pid}</b>
            {row.keys.length > 0 && <small>{row.keys.join(", ")}{row.fields > row.keys.length && " …"}</small>}
          </div>
          {byChannel ? <small>{tr(changesText.channel)}</small> :
            <small>{row.fields + row.removed} {tr(changesText.fields)}</small>}
        </div>)}
        {!matches.length && <div>{tr(commonText.noMatches)}</div>}
      </div>
    </> : <div role="status" className="feedback">{tr(changesText.noChangesToWrite)}</div>}
    <p className="muted">{tr(changesText.baseSnapshot)} · {plan.latest}</p>
  </>;
}

function ReceiptStatus({ id, value, refresh, busy }: { id: string; value?: Receipt; refresh: () => void; busy: boolean }) {
  const committed = value?.state === "CORE_COMMITTED";
  const rejected = value?.state === "REJECTED" || value?.state === "CANCELLED";
  return <div className="stack" data-receipt={value?.state ?? "pending"}>
    <div className={"change-result" + (committed ? " success" : "")} role="status">
      <Icon name={committed ? "check" : "help"} size={23}/>
      <strong>{committed ? tr(changesText.configurationAndSnapshotSaved) :
        rejected ? tr(changesText.operationDeclinedReadTheCurrentStateAgain) :
        tr(changesText.verifyThisOperationDoNotSubmitAgain)}</strong>
    </div>
    {committed && <p>{tr(changesText.checkTheConfigurationAndRunningServicesAfterRefresh)}</p>}
    <div className="change-id"><span>{tr(changesText.operationId)}</span><code>{id}</code>
      <small>{value?.state} {value?.reason}</small></div>
    {!committed && !rejected && <button type="button" disabled={busy} onClick={refresh}>{tr(changesText.checkOriginalOperation)}</button>}
  </div>;
}

function checkReceipt(value: Receipt, id: string) {
  if (value?.operationId !== id || !["CORE_COMMITTED","REJECTED","RESERVED","CANCELLED","NOT_FOUND","RECOVERED","UNKNOWN"].includes(value.state))
    throw protocol();
  return value;
}

async function readReceipt(api: ExchangeClient, id: string, signal: AbortSignal) {
  if (!idPattern.test(id)) throw new Error(tr(changesText.checkTheOperationId));
  return checkReceipt(await api.request<Receipt>("local/v1/components/receipt?id="+id,{ signal }),id);
}

export function ReceiptLookup({ api, close }: { api: ExchangeClient; close: () => void }) {
  const action = useAction();
  const [id, set] = useState(() => {
    try { return sessionStorage.getItem(api.receiptKey ?? lastId) ?? ""; } catch { return ""; }
  });
  const [result, save] = useState<Receipt>();
  const refresh = () => action.run(async signal => { save(await readReceipt(api,id,signal)); }, false);
  return <Popup title={tr(commonText.operationReceipt)} close={close} busy={action.busy}>
    <form className="local-form" onSubmit={e => {e.preventDefault(); void refresh();}}>
      <label>{tr(changesText.operationId)}<input value={id} required placeholder="op-…" onChange={e => {
        set(e.target.value.trim()); save(undefined);
      }}/></label>
      <button type="submit" disabled={action.busy}>{tr(changesText.lookUpReceipt)}</button>
    </form>
    {action.notice}
    {result && <ReceiptStatus value={result} id={result.operationId} refresh={refresh} busy={action.busy}/>}
  </Popup>;
}

export function ChangeReview({ api, title, close, reload, children, selection, initial, logs }: {
  initial?: ChangeRequest; logs?: boolean;
  api: ExchangeClient; title: string; close: () => void; reload: (pid?: string) => void;
  children: (dialog: DialogTask) => ReactNode;
  selection?: (p: Review, req: ChangeRequest, task: DialogTask) => ReactNode;
}) {
  const [review, reviewSet] = useState<{ plan: Review; request: ChangeRequest }>();
  const [sent, mark] = useState<string>();
  const log = useLogWatch(logs && "policy" in api ? api as LocalSession : undefined);
  const [needsRefresh, changed] = useState(false);
  const [receipt, save] = useState<Receipt>();
  const [blocked, block] = useState(false);
  const action = useAction();
  const done = () => {
    if (action.busy) return;
    close();
    if (sent || needsRefresh) { api.clearDetails(); reload(receipt?.state === "CORE_COMMITTED" ? review?.plan.pid : undefined); }
  };
  const task: DialogTask = {
    busy: action.busy, run: action.run, close: done,
    preview(request) {
      // A failed re-preview must never allow the previous selection to be submitted.
      block(true);
      void action.run(async signal => {
        const plan = await api.request<Review>(request.path, { signal, body: request.body,
          selection: request.selection, mutation: false, timeout: 120000 });
        if (!plan || !idPattern.test(plan.operationId) || !/^[a-f\d]{64}$/.test(plan.fingerprint)
            || !Array.isArray(plan.changes) || plan.changes.length !== plan.creates + plan.updates + plan.deletes
            || !Array.isArray(plan.excluded)) throw protocol();
        block(false);
        reviewSet({ request, plan });
      }, false);
    },
  };
  const started = useRef(false);
  useEffect(() => {
    if (initial && !started.current) { started.current = true; task.preview(initial); }
  }, [initial]);
  const submit = () => {
    if (!review?.plan.changes.length || blocked || sent || action.busy) return;
    const { request, plan } = review;
    void action.run(async signal => {
      // Cancelling the remote target check must not create a pending receipt.
      api.confirmTarget?.(plan.operationId);
      if (!await log.start(request.label,signal)) return;
      mark(plan.operationId);
      try { sessionStorage.setItem(api.receiptKey ?? lastId,plan.operationId); } catch { /* the ID remains visible */ }
      try {
        const value = await api.request<Receipt>(request.path, { signal, body: request.body, selection: request.selection,
          review: plan, mutation: true, timeout: 180000 });
        save(checkReceipt(value,plan.operationId));
      } catch (e) {
        if (e instanceof RequestError && e.status >= 400 && e.status < 500 && e.status !== 408) {
          block(true); mark(undefined);
        }
        throw e;
      }
    });
  };
  const refresh = () => action.run(async signal => { save(await readReceipt(api,sent!,signal)); },false);
  const destructive = !!(review?.plan.deletes || review?.plan.removedChannels || review?.plan.detached || review?.plan.removedEdges);
  return <Popup close={done} busy={action.busy} title={sent ? tr(commonText.operationReceipt) :
    review ? tr(changesText.reviewChanges) : title}>
    <div hidden={!!review || !!sent}>{children(task)}</div>
    {sent ? <>
      {action.busy && !receipt ? <div className="feedback" role="status"><i className="spinner"/>{tr(changesText.checkingOperation)} {sent}</div> :
        <ReceiptStatus value={receipt} id={sent} refresh={refresh} busy={action.busy}/>}
      {log.panel}
      {receipt?.state === "CORE_COMMITTED" && review?.request.next &&
        <p className="muted">{tr(changesText.waitForTheServicesToStartTheNext)}</p>}
      <div className="change-foot">
        {receipt?.state === "CORE_COMMITTED" && review?.request.next &&
          <button type="button" disabled={action.busy} onClick={() => {
            const next = review.request.next!;
            api.clearDetails(); changed(true); action.reset(); mark(undefined); save(undefined); reviewSet(undefined);
            task.preview(next);
          }}>{tr(changesText.previewFullFile)}</button>}
        <button type="button" className="primary" onClick={done} disabled={action.busy}>
        {tr(changesText.closeAndRefresh)}</button></div>
    </> : review && <>
      <div className="change-caption">{review.request.label}</div>
      {selection?.(review.plan,review.request,task)}
      <Summary key={"summary-" + review.plan.operationId} plan={review.plan}/>
      {log.option(action.busy)}
      <div className="change-foot">
        <button type="button" disabled={action.busy} onClick={initial ? done : () => { reviewSet(undefined); action.reset(); }}>
          {tr(commonText.back)}</button>
        <button type="button" className={destructive ? "change-danger" : "primary"} disabled={action.busy || blocked ||
          !review.plan.changes.length} onClick={submit}>{tr(changesText.applyChanges)}</button>
      </div>
    </>}
    {action.busy && !sent && <p className="feedback" role="status"><i className="spinner"/>{tr(changesText.processingConfiguration)}</p>}
    {action.notice}
  </Popup>;
}
