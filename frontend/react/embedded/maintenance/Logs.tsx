// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { logsText } from "../i18n/logs.ts";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { download, useAction } from "../actions";
import { type LocalSession, RequestError, useResource } from "../api";
import { appendWindow, type LogRow, type WindowState, type Chunk, type Direction } from "./LogWindow";
import { dateTime, tr } from "../language";
import { Empty, Feedback, Icon, Page, Refresh, Search } from "../ui";

type Source = { pid: string; fileBytes: number | null };
type Sources = { sources: Source[]; maxPage: number; eventCapacity: number };
type Mode = "file" | "provider";
const root = "local/v1/logs/";
const title = (id: string) => id === "filesystem-kura-log" ? tr(logsText.kuraRuntime) :
  id === "filesystem-kura-audit-log" ? tr(logsText.kuraAudit) : id;
const pageSize = 200;

function Download({ api }: { api: LocalSession }) {
  const action = useAction();
  const [notes, set] = useState("");
  function save() {
    set("");
    void action.run(async signal => {
      const info: string[] = [];
      const file = await api.request<Blob>(root+"download",{ signal, response:"blob", timeout:150000,
        onHeaders: headers => {
          if (headers.get("X-Kura-Journal") !== "true") info.push(tr(logsText.kuraJournalUnavailable));
          if (headers.get("X-System-Journal") !== "true") info.push(tr(logsText.systemJournalUnavailable));
          const count = Number(headers.get("X-Skipped-Logs"));
          if (count > 0) info.push(tr(logsText.unreadableEntriesSkipped) + count);
        },
      });
      if (!file.size || !file.type.startsWith("application/zip")) throw new Error(tr(logsText.invalidLogArchive));
      download(file,"Kura_Logs.zip");
      set(["Kura_Logs.zip", (file.size/1048576).toFixed(2) + " MiB", ...info].join(" · "));
    },false);
  }
  return <div className="log-export">
    <button className="with-icon" type="button" disabled={action.busy} onClick={save}>
      {action.busy ? <i className="spinner"/> : <Icon name="transfer" size={16}/>}
      {action.busy ? tr(logsText.preparing) : tr(logsText.downloadLogZip)}
    </button>
    {notes && <small role="status">{notes}</small>}{action.notice}
  </div>;
}

export function Stream({ api, pid, mode, start }: { api: LocalSession; pid: string; mode: Mode; start?: string }) {
  const [rows, show] = useState<LogRow[]>([]);
  const [busy, loading] = useState<Direction>();
  const [error, fail] = useState("");
  const [expired, expire] = useState(false);
  const [sample, mark] = useState<Date>();
  const audit = pid === "filesystem-kura-audit-log";
  const [follow, watch] = useState(!audit);
  const [stack, trace] = useState(true);
  const [details, expand] = useState(false);
  const [wrap, setWrap] = useState(true);
  const [query, filter] = useState("");
  const [trimmed, trim] = useState(false);
  const viewport = useRef<HTMLDivElement>(null);
  const next = useRef<WindowState | undefined>(start ?
    {pages:[],before:null,after:start,catchingUp:false,awayFromHead:false} : undefined);
  const active = useRef<AbortController | undefined>(undefined);
  const anchor = useRef<{ id: string; top: number } | undefined>(undefined);
  const file = mode === "file";

  // Limit retained DOM and text even when a log is gigabytes long. Preserve the first
  // visible row when dropping newer pages during a long backward scroll.
  const load = useCallback(async (direction: Direction) => {
    if (active.current) return;
    const params = new URLSearchParams({ pid, mode, limit:String(pageSize) });
    if (direction !== "latest") {
      const field = direction === "older" ? "before" : "after";
      const cursor = next.current?.[field];
      if (!cursor) return;
      params.set(field,cursor);
    }
    const controller = new AbortController();
    active.current = controller;
    loading(direction); fail("");
    try {
      const data = await api.request<Chunk>(root+"lines?" + params, {signal:controller.signal});
      if (controller.signal.aborted) return;
      const box = viewport.current;
      if (direction === "newer" && box && box.scrollTop > 32) return;
      if (direction === "older" && box) {
        watch(false);
        const top = box.getBoundingClientRect().top;
        const first = Array.from(box.querySelectorAll<HTMLElement>("[data-log-row]"))
          .find(node => node.getBoundingClientRect().bottom > top);
        if (first) anchor.current = {id:first.dataset.logRow!,top:first.getBoundingClientRect().top};
      }
      const window = appendWindow(next.current,data,direction);
      next.current = window;
      trim(window.awayFromHead);
      if (direction !== "newer" || data.rows.length) show(window.pages.flatMap(page => page.rows));
      if (direction === "latest" && box) box.scrollTop = 0;
      mark(new Date());
    } catch (e) {
      if (!controller.signal.aborted) {
        // Never refill a post-apply panel with unrelated history after the original cursor expires.
        expire(!!start && e instanceof RequestError && (e.code === "LOG_CHANGED" || e.code === "LOG_SOURCE"));
        fail((e as Error).message); watch(false);
      }
    } finally {
      if (active.current === controller) { active.current = undefined; loading(undefined); }
    }
  },[api,pid,mode,start]);

  useLayoutEffect(() => {
    const box = viewport.current;
    const first = anchor.current;
    if (box && first) {
      const node = box.querySelector<HTMLElement>('[data-log-row="' + CSS.escape(first.id) + '"]');
      if (node) box.scrollTop += node.getBoundingClientRect().top - first.top;
    }
    anchor.current = undefined;
  },[rows]);

  useEffect(() => {
    void load(start ? "newer" : "latest");
    return () => { active.current?.abort(); active.current = undefined; };
  },[load,start]);
  useEffect(() => {
    if (!follow || busy || error || query || trimmed || !sample) return;
    const timer = window.setInterval(() => {
      if (!document.hidden) void load("newer");
    },next.current?.catchingUp ? 300 : 2500);
    return () => window.clearInterval(timer);
  },[busy,follow,load,error,query,sample,trimmed]);

  function newest() {
    filter(""); watch(!audit);
    if (viewport.current) viewport.current.scrollTop = 0;
    void load(start ? "newer" : "latest");
  }
  const term = query.trim().toLowerCase();
  const visible = term ? rows.filter(row => [row.text,stack && row.stack,details && row.details]
    .some(part => part && part.toLowerCase().includes(term))) : rows;
  const more = !start && !!next.current?.before;
  return <div className="log-stream">
    <div className="log-tools">
      <Search label={tr(logsText.searchLoadedEntries)} value={query}
        onChange={value => { filter(value); if (value) watch(false); }}/>
      <label className="maint-check"><input type="checkbox" checked={wrap} onChange={e => setWrap(e.target.checked)}/>
        {tr(logsText.wrapLines)}</label>
      {!file && <>
        <label className="maint-check"><input type="checkbox" checked={stack} onChange={e => trace(e.target.checked)}/>
          {tr(logsText.stackTraces)}</label>
        <label className="maint-check"><input type="checkbox" checked={details} onChange={e => expand(e.target.checked)}/>
          {tr(logsText.eventFields)}</label>
      </>}
      <button className="with-icon" type="button" disabled={expired || !!busy && busy !== "newer"} onClick={() => {
        if (follow && !trimmed) { watch(false); return; }
        if (trimmed || error) { newest(); watch(true); return; }
        if (viewport.current) viewport.current.scrollTop = 0;
        filter(""); watch(true); void load("newer");
      }}><Icon name="status" size={16}/>{follow && !trimmed ? tr(logsText.pause) : tr(logsText.followLatest)}</button>
      {!start && <button type="button" disabled={!!busy} onClick={newest}>{tr(logsText.reloadLatest)}</button>}
    </div>
    {audit && <p className="audit-note">{tr(logsText.readingLogsAddsAuditEntriesFollowingIsPaused)}</p>}
    {error && <Feedback error={error} reload={expired ? undefined : newest}/>}
    {expired && <a href="#/logs" target="_blank" rel="noreferrer" className="with-icon">
      <Icon name="launch" size={16}/>{tr(logsText.openCurrentLogsInANewWindow)}</a>}
    <div className="log-bar">
      <span className={follow && !trimmed ? "log-live" : ""}>
        {follow && !trimmed ? tr(logsText.following) : tr(logsText.paused)}
        {sample && " · " + sample.toLocaleTimeString([], { hour12:false })}</span>
      <span>{term && visible.length + " / "}{rows.length} {file ? tr(commonText.lines) : tr(logsText.events)}
        {" · "}{tr(logsText.newestFirst)}</span>
    </div>
    {trimmed && <div className="maint-warning">{tr(logsText.thisViewKeepsAWindowOfEntriesReload)}</div>}
    <div className={"log-viewport" + (wrap ? " wrap" : "")} tabIndex={0} role="region"
      aria-label={tr(logsText.logEntries)} ref={viewport} onScroll={e => {
        const box = e.currentTarget;
        if (box.scrollTop > 32) watch(false);
        if (box.scrollTop > 32 && box.scrollHeight-box.scrollTop-box.clientHeight < 120 && !busy && !error && more && !term)
          void load("older");
      }}>
      {busy === "latest" ? <Feedback/> : !visible.length && !error ?
        <Empty>{term ? tr(logsText.noMatchesInLoadedEntries) :
          tr(logsText.noEntriesYet)}</Empty> : null}
      <div className="log-entries">
        {visible.map(row => <div key={row.id} className="log-row" data-log-row={row.id}>
          {!file && <div className="log-origin">
            {!!row.timestamp && <time>{dateTime(row.timestamp*1000)}</time>}
            {row.priority && <span>{tr(commonText.priority)} {row.priority}</span>}</div>}
          <div>{row.text}{row.truncated && <em> … {tr(logsText.truncated)}</em>}</div>
          {!file && stack && row.stack && <div className="log-stack">{row.stack}</div>}
          {!file && details && row.details && <div className="log-details">{row.details}</div>}
        </div>)}
      </div>
      {!start && sample && !error && <div className="log-bottom">
        {more ? <button type="button" disabled={!!busy} onClick={() => void load("older")}>
          {busy === "older" ? tr(logsText.loading) : tr(logsText.loadOlderEntries)}</button> :
          tr(logsText.oldestAvailableEntry)}
      </div>}
    </div>
  </div>;
}

export default function Logs({ api }: { api: LocalSession }) {
  const state = useResource("logs",signal => api.request<Sources>(root+"sources",{signal}));
  const [pid, select] = useState("");
  const [picked, pick] = useState<Mode>("file");
  const source = state.data?.sources.find(item => item.pid === pid) ?? state.data?.sources[0];
  const mode = source?.fileBytes == null ? "provider" : picked;
  return <Page title={tr(commonText.deviceLogs)}
    description={tr(logsText.scrollDownForOlderEntriesFollowingPausesWhile)}
    tools={<><a href="#/logs" className="with-icon" target="_blank" rel="noreferrer">
      <Icon name="launch" size={16}/>{tr(logsText.openInNewWindow)}</a>
      <Refresh reload={state.reload}/><Download api={api}/></>}>
    <Feedback {...state}/>
    {state.data && <section className="surface log-panel">
      {source ? <>
        <div className="log-sources">
          <label>{tr(commonText.source)}<select value={source.pid} onChange={e => select(e.target.value)}>
            {state.data.sources.map(item => <option key={item.pid} value={item.pid}>{title(item.pid)}</option>)}
          </select></label>
          <div className="log-tabs">
            {source.fileBytes != null && <button aria-pressed={mode === "file"} onClick={() => pick("file")}>{tr(logsText.fileHistory)}</button>}
            <button aria-pressed={mode === "provider"} onClick={() => pick("provider")}>{tr(logsText.liveEvents)}</button>
          </div>
          <span>{mode === "file" ? (source.fileBytes!/1048576).toFixed(2) + " MiB" :
            tr(logsText.upTo) + state.data.eventCapacity + tr(logsText.eventCount)}</span>
        </div>
        <Stream key={source.pid + "/" + mode} api={api} pid={source.pid} mode={mode}/>
      </> : <Empty>{tr(logsText.noLogProvidersRegisteredYouCanStillTry)}</Empty>}
    </section>}
  </Page>;
}
