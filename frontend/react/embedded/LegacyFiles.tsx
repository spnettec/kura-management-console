// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { configurationText } from "./i18n/configuration.ts";
import { useState } from "react";
import { type ExchangeClient, useResource } from "./api";
import { download, fileFrom, useAction } from "./actions";
import { ReceiptLookup, ChangeReview, Launch, Popup, type DialogTask, type ChangeRequest, type Review } from "./ChangeReview";
import { Feedback, Icon } from "./ui";
import { tr } from "./language";
import { configurationPids } from "../src/features/configuration/model";

type Scope = "device" | "wires" | "channels";
type Format = "xml" | "json" | "csv";
type Export = { scope: Scope; format: Format; pid?: string; pids?: string[]; snapshot?: string };

async function save(api: ExchangeClient, params: Export, signal: AbortSignal) {
  const file = await api.request<Blob>("local/v1/exchange/download", {
    body: params, mutation: false, signal, timeout: 120000, response: "blob",
  });
  if (!file.size || !file.type.startsWith("application/octet-stream")) throw new Error(tr(configurationText.invalidExport));
  const base = params.pid ? "asset_" + params.pid : params.snapshot ? "snapshot_" + params.snapshot : "wires";
  download(file,base+"."+params.format);
}

function Picker({ pids, selected, pick }: {
  pids: string[]; selected: Set<string>; pick: (chosen: Set<string>) => void;
}) {
  const [filter,set] = useState("");
  const [page,go] = useState(0);
  const matches = pids.filter(pid => pid.toLowerCase().includes(filter.trim().toLowerCase()));
  const size = 8;
  return <div className="pid-picker">
    <div className="controls">
      <input type="search" aria-label={tr(configurationText.searchPid)} placeholder={tr(configurationText.searchPid)}
        value={filter} onChange={e => {set(e.target.value);go(0);}}/>
      <button type="button" onClick={() => pick(new Set([...selected,...matches]))}>{tr(configurationText.selectMatches)}</button>
      <button type="button" onClick={() => pick(new Set())}>{tr(commonText.clear)}</button>
    </div>
    <div className="pid-list">
      {matches.slice(page*size,(page+1)*size).map(pid => <label key={pid}>
        <input type="checkbox" checked={selected.has(pid)} onChange={e => {
          const next = new Set(selected);
          if (e.target.checked) next.add(pid); else next.delete(pid);
          pick(next);
        }}/><span>{pid}</span>
      </label>)}
      {!matches.length && <p>{tr(commonText.noMatches)}</p>}
    </div>
    <div className="controls"><strong>{tr(configurationText.selected)} {selected.size} / {pids.length}</strong>
      <button type="button" aria-label={tr(commonText.previous)} disabled={!page} onClick={() => go(page-1)}><Icon name="back" size={15}/></button>
      <span>{page+1} / {Math.max(1, Math.ceil(matches.length/size))}</span>
      <button type="button" aria-label={tr(commonText.next)} disabled={(page+1)*size >= matches.length} onClick={() => go(page+1)}><Icon name="next" size={15}/></button>
    </div>
  </div>;
}

export function SelectionDownload({ api, snapshot, close }: { api: ExchangeClient; snapshot: string; close: () => void }) {
  const state = useResource(snapshot, async signal => {
    const result = await api.request<{ snapshot: string; pids: unknown; portable: unknown }>(
      "local/v1/exchange/selection?snapshot=" + encodeURIComponent(snapshot), { signal });
    const pids = configurationPids(result.pids);
    const eligible = configurationPids(result.portable);
    const all = new Set(pids);
    if (result.snapshot !== snapshot || !eligible.every(pid => all.has(pid))) throw new Error(tr(configurationText.componentListMismatch));
    return { pids, eligible };
  });
  const [selected, pick] = useState(new Set<string>());
  const action = useAction();
  return <Popup title={tr(configurationText.exportSelection)} busy={action.busy} close={close}>
    <p className="muted">{tr(configurationText.snapshot)} · {snapshot}</p>
    {state.data ? <>
      <div className="controls">
        <button type="button" disabled={!state.data.eligible.length || action.busy}
          onClick={() => pick(new Set(state.data!.eligible))}>{tr(configurationText.selectTransferableComponents)} · {state.data.eligible.length}</button>
        <small>{tr(configurationText.basedOnCurrentServicesAndWritePolicyCheck)}</small>
      </div>
      <Picker pids={state.data.pids} selected={selected} pick={pick}/>
    </> : <Feedback {...state}/>}
    <div className="change-foot">{(["xml","json"] as const).map(format =>
      <button type="button" key={format} disabled={!selected.size || action.busy} onClick={() => {
        void action.run(async signal => {
          await save(api,{ scope:"device", snapshot, format, pids:[...selected] },signal);
          return tr(configurationText.downloadStartedKeepTheFilePrivate);
        },false);
      }}>{tr(configurationText.export)}{format.toUpperCase()}</button>)}</div>
    {action.notice}
  </Popup>;
}

function ImportSelection({ plan, request, task }: { plan: Review; request: ChangeRequest; task: DialogTask }) {
  const list = plan.pids ?? [];
  const [selected, pick] = useState(new Set(list.filter((_,i) => request.selection?.[i] !== "0")));
  const [open, set] = useState(false);
  if (!list.length) return null;
  return <>
    <button disabled={task.busy} type="button" onClick={() => set(true)}>
      {tr(configurationText.chooseComponents)} · {request.selection ? request.selection.replaceAll("0","").length : list.length} / {list.length}
    </button>
    {open && <Popup title={tr(configurationText.chooseComponents)} close={() => set(false)}>
      <Picker pids={list} selected={selected} pick={pick}/>
      <div className="change-foot">
        <button type="button" onClick={() => set(false)}>{tr(commonText.cancel)}</button>
        <button type="button" className="primary" disabled={!selected.size} onClick={() => {
          set(false);
          task.preview({ ...request, selection: list.map(pid => selected.has(pid) ? "1" : "0").join("") });
        }}>{tr(configurationText.updatePreview)}</button>
      </div>
    </Popup>}
  </>;
}

type ArchiveIndex = { pids: string[]; drivers: string[] };

function ChooseParts({ info, original, partial, task, cancel }: {
  info: ArchiveIndex; original: ChangeRequest; partial: ChangeRequest; task: DialogTask; cancel: () => void;
}) {
  const [selected,pick] = useState(new Set<string>());
  return <Popup title={tr(configurationText.selectComponents)} close={cancel}>
    <p className="muted">{tr(configurationText.onANewGatewayImportDriversFirstOnce)}</p>
    {!!info.drivers.length && <div className="controls">
      <button type="button" onClick={() => pick(new Set(info.drivers))}>
        {tr(configurationText.selectDriversOnly)} · {info.drivers.length}
      </button>
    </div>}
    <Picker pids={info.pids} selected={selected} pick={pick}/>
    <div className="change-foot">
      <button type="button" onClick={cancel}>{tr(commonText.cancel)}</button>
      <button type="button" disabled={!selected.size} className="primary" onClick={() => {
        cancel();
        task.preview({ ...partial, next: original,
          selection: info.pids.map(pid => selected.has(pid) ? "1" : "0").join("") });
      }}>{tr(configurationText.previewSelection)}</button>
    </div>
  </Popup>;
}

function Upload({ api, task, scope, pid }: { api: ExchangeClient; task: DialogTask; scope: Scope; pid?: string }) {
  const csv = scope === "channels";
  const [choice, show] = useState<{ info: ArchiveIndex; original: ChangeRequest; partial: ChangeRequest }>();
  const [error, report] = useState("");
  const help = csv ? tr(configurationText.web2ColumnsExportsUseChannelIdsAsNames) :
    scope === "wires" ? tr(configurationText.includesTheGraphComponentSettingsAndLinkedDrivers) :
    tr(configurationText.useXmlOrJsonFromWeb2OrThis);
  return <div className="stack">
    {choice && <ChooseParts {...choice} task={task} cancel={() => show(undefined)}/>}
    {pid && <div className="change-caption">{pid}</div>}
    <p className="muted">{help}</p>
    {scope !== "device" && <div className="change-export">
      <strong>{tr(configurationText.exportCurrentSettings)}</strong>
      <div className="controls">{((csv ? ["csv"] : ["xml","json"]) as Format[]).map(format =>
        <button type="button" key={format} disabled={task.busy} onClick={() => void task.run(async signal => {
          await save(api,{scope,pid,format},signal);
          return tr(configurationText.downloadStartedKeepTheFilePrivate);
        },false)}>{tr(configurationText.export)}{format.toUpperCase()}</button>)}</div>
    </div>}
    <form className="local-form" onSubmit={event => {
      event.preventDefault();
      report("");
      try {
        const form = new FormData(event.currentTarget);
        const file = fileFrom(form,"archive",(csv ? 4 : 48)*1024*1024,csv ? /\.csv$/i : /\.(xml|json)$/i);
        const query = new URLSearchParams({ scope, format:file.name.split(".").pop()!.toLowerCase() });
        if (pid) query.set("pid",pid);
        if (form.has("empty")) query.set("emptyStrings","true");
        if (form.has("replace")) query.set("replace","true");
        const original = { path:"local/v1/exchange/import?"+query, body:file.slice(0,file.size,"application/octet-stream"),
          label:[pid,file.name,(file.size/1024).toFixed(1)+" KiB"].filter(Boolean).join(" · ") };
        if (!csv && (event.nativeEvent as SubmitEvent).submitter?.getAttribute("name") === "choose") {
          // This pass reads identifiers only. Partial imports always use the
          // device validator; the follow-up keeps the original Wires scope.
          query.set("scope","device");
          const partial = { ...original, path:"local/v1/exchange/import?"+query };
          void task.run(async signal => {
            const info = await api.request<ArchiveIndex>(partial.path + "&inspect=true",
              { signal, body:partial.body, mutation:false, timeout:120000 });
            const ids = new Set(info?.pids);
            if (!Array.isArray(info?.pids) || !ids.size || ids.size !== info.pids.length ||
                info.pids.some(pid => typeof pid !== "string") || !Array.isArray(info.drivers) ||
                !info.drivers.every(pid => ids.has(pid))) throw new Error(tr(configurationText.invalidFileDirectory));
            show({ info, original, partial });
          },false);
        } else task.preview(original);
      } catch(e) { report((e as Error).message); }
    }}>
      <label>{tr(configurationText.importFile)}<input name="archive" required disabled={task.busy} type="file"
        accept={csv ? ".csv" : ".xml,.json"}/></label>
      {csv && <label className="change-checkbox"><input type="checkbox" name="replace"/>
        {tr(configurationText.replaceAllChannelsAndRemoveThoseAbsentFrom)}</label>}
      {csv && <label className="change-checkbox"><input type="checkbox" name="empty"/>
        {tr(configurationText.convertBlankOptionalStringsToEmptyStrings)}</label>}
      {error && <div role="alert">{error}</div>}
      <div className="change-foot"><button type="button" onClick={task.close} disabled={task.busy}>{tr(commonText.cancel)}</button>
        {!csv && <button type="submit" name="choose" disabled={task.busy}>{tr(configurationText.selectComponents)}</button>}
        <button type="submit" className="primary" disabled={task.busy}>{tr(configurationText.previewImport)}</button></div>
    </form>
  </div>;
}

export function LegacyFiles({ api, scope, pid, disabled, reload }: {
  api: ExchangeClient; scope: Scope; pid?: string; disabled?: boolean; reload: () => void;
}) {
  const label = { device:tr(configurationText.importSnapshot), wires:tr(configurationText.wiresSnapshot),
    channels:tr(configurationText.legacyCsv) }[scope];
  return <Launch label={label} icon="transfer" disabled={disabled}>
    {close => <ChangeReview api={api} title={label} close={close} reload={reload}
      selection={(plan,request,task) => <ImportSelection key={plan.operationId} {...{ plan,request,task }}/>}>
      {task => <Upload {...{ pid,scope,api,task }}/> }
    </ChangeReview>}
  </Launch>;
}

function ArchiveExport({api,close}:{api:ExchangeClient;close:()=>void}) {
  const snapshots=useResource("available",async signal=>{
    const {snapshots}=await api.request<{snapshots:string[]}>("local/v1/exchange/snapshots",{signal});
    if(!snapshots.length || !snapshots.every(s=>/^\d+$/.test(s))) throw new Error(tr(configurationText.invalidExport));
    return snapshots;
  });
  const [chosen,pick]=useState("");
  const snapshot=chosen || snapshots.data?.[0];
  const action=useAction();
  return <Popup title={tr(configurationText.bulkExport)} close={close} busy={action.busy}>
    <p className="muted">{tr(configurationText.bulkScope)}</p>
    {snapshot ? <>
      <label>{tr(configurationText.snapshot)} <select value={snapshot} disabled={action.busy}
        onChange={e=>pick(e.target.value)}>{snapshots.data?.map(id=><option key={id}>{id}</option>)}</select></label>
      <div className="change-foot">
        <Launch label={tr(configurationText.exportSelection)} disabled={action.busy}>
          {done=><SelectionDownload api={api} snapshot={snapshot} close={done}/>}
        </Launch>
        {(["xml","json"] as const).map(format=><button type="button" key={format} disabled={action.busy}
          onClick={()=>void action.run(async signal=>{
            await save(api,{scope:"device",snapshot,format},signal);
            return tr(configurationText.downloadStartedKeepTheFilePrivate);
          },false)}>{tr(configurationText.export)}{format.toUpperCase()}</button>)}
      </div>
    </> : <Feedback {...snapshots}/>}
    {action.notice}
  </Popup>;
}

export function ArchiveControls({api,disabled,reload}:{api:ExchangeClient;disabled:boolean;reload:()=>void}) {
  return <div className="actions archive-actions">
    <Launch label={tr(configurationText.bulkExport)} disabled={disabled}>{close=><ArchiveExport api={api} close={close}/>}</Launch>
    <LegacyFiles api={api} scope="device" disabled={disabled} reload={reload}/>
    <Launch label={tr(configurationText.fileReceipt)}>{close=><ReceiptLookup api={api} close={close}/>}</Launch>
  </div>;
}
