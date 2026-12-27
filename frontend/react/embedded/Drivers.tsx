// SPDX-License-Identifier: EPL-2.0
import { FieldChoices } from "../src/features/configuration/FieldChoices";
import { displayDescription } from "../src/features/configuration/display";
import { commonText } from "./i18n/common.ts";
import { driversText } from "./i18n/drivers.ts";
import {ComponentIcon} from "./operations/Theme";
import { DiscoveryButton, WriteButton } from "./operations/Points";
import type { Management } from "./ChangeReview";
import { InstanceButton } from "./InstanceControls";
import { LegacyFiles, ArchiveControls } from "./LegacyFiles";
import { channelCsv, channelDraft } from "./ChannelFile";
import { FileExchange } from "./FileExchange";
import { metadataLocale, tr } from "./language.ts";
import { useState, useEffect } from "react";
import {
  type Item,
  type Reading,
  type Detail,
  type Workspace,
  type Field,
  type Page,
  useResource,
  RequestError,
} from "./api";
import { useLogWatch } from "./maintenance/LogWatch";
import { ScriptEditor, scriptLanguageName, scriptMode } from "./maintenance/Scripts";

export function Pager({ data, go }: { data: Page; go: (n: number) => void }) {
  const pages = Math.max(1, Math.ceil(data.total / data.size));
  return (
    <div className="pager">
      <span>{tr(driversText.totalItems, { count: data.total })}</span>
      <button
        aria-label={tr(commonText.previous)}
        disabled={!data.page}
        onClick={() => go(data.page - 1)}
      >
        ‹
      </button>
      {data.page + 1} / {pages}
      <button
        aria-label={tr(commonText.next)}
        disabled={data.page + 1 >= pages}
        onClick={() => go(data.page + 1)}
      >
        ›
      </button>
    </div>
  );
}

export function State({
  error,
  reload,
}: {
  error?: string;
  reload: () => void;
}) {
  return error ? (
    <div className="notice" role="alert">
      {error} <button onClick={reload}>{tr(commonText.reload)}</button>
    </div>
  ) : (
    <p className="empty" role="status">
      {tr(commonText.loading)}
    </p>
  );
}
export function canLeave() {
  return (
    !document.querySelector("[data-form-dirty=true]") ||
    confirm(tr(driversText.discardUnsavedEditsAndSwitchComponents))
  );
}
function Search({
  placeholder,
  initial,
  onSearch,
}: {
  placeholder: string;
  initial: string;
  onSearch: (value: string) => void;
}) {
  const [value, setValue] = useState(initial);
  useEffect(() => {
    if (value.trim() === initial) return;
    const id = setTimeout(() => onSearch(value.trim()), 220);
    return () => clearTimeout(id);
  }, [value, initial]);
  return (
    <input
      className="search"
      type="search"
      aria-label={placeholder}
      placeholder={placeholder}
      value={value}
      onChange={(e) => setValue(e.target.value)}
    />
  );
}

function Browse({
  api,
  driver,
  selected,
  select,
}: {
  api: Workspace;
  driver?: string;
  selected?: string;
  select: (i: Item) => void;
}) {
  const [{ page, q }, seek] = useState({ page: 0, q: "" });
  const { data, error, reload } = useResource(
    JSON.stringify([driver, page, q]),
    (s) => api.directory(driver, page, q, s),
  );
  const isDriver = driver === undefined;
  return (
    <section className="browse panel">
      <div className="subtitle">
        <h2>
          {isDriver ? tr(commonText.drivers) : tr(commonText.assets)}{" "}
          <small>{data ? (isDriver ? data.drivers : data.total) : "…"}</small>
        </h2>
        <button className="quiet" onClick={reload}>
          {tr(commonText.refresh)}
        </button>
      </div>
      <Search
        initial={q}
        placeholder={isDriver ? tr(driversText.searchDriversOrPid) : tr(driversText.searchAssetsOrPid)}
        onSearch={(q) => seek({ page: 0, q })}
      />
      {!data ? (
        <State error={error} reload={reload} />
      ) : (
        <>
          <div className="list" key={page + q}>
            {data.items.map((i) => (
              <button
                key={i.pid}
                data-item={i.pid}
                className={i.pid === selected ? "chosen" : ""}
                onClick={() => select(i)}
              >
                <i className={i.kind} />
                <div>
                  <b>{i.name}</b>
                  <small>
                    {i.name !== i.pid ? i.pid : isDriver ? i.factory : i.driver}
                  </small>
                </div>
                {isDriver ? (
                  <span title={tr(driversText.assetCount)}>{data.counts[i.pid]}</span>
                ) : (
                  "›"
                )}
              </button>
            ))}
            {!data.total && (
              <p className="empty">{isDriver ? tr(driversText.noMatchingDrivers) : tr(driversText.noMatchingAssets)}</p>
            )}
          </div>
          <Pager data={data} go={(page) => seek({ page, q })} />
        </>
      )}
    </section>
  );
}

export function Drivers({ api, access }: { api: Workspace; access?: Management }) {
  const [generation, bump] = useState(0);
  const [locked, lock] = useState(false);
  const [driver, pick] = useState<Item>();
  const [item, open] = useState<Item>();
  const [all, setAll] = useState(false);
  const refresh = (created?: string, kind?: "driver" | "asset") => {
    if (!kind && driver?.pid === item?.pid) pick(undefined);
    open(undefined);
    if (created && kind) {
      const next = {pid:created, name:created, kind, driver:driver?.pid ?? "", factory:""};
      if (kind === "driver") { pick(next); setAll(false); }
      else { pick(undefined); setAll(true); }
      open(next);
    }
    bump(n => n+1);
  };
  const select = (i: Item) => {
    if (item?.pid !== i.pid && !canLeave()) return;
    if (i.kind === "driver") {
      pick(i);
      setAll(false);
    }
    open(i);
  };
  return (
    <main className="page">
      <div className="title">
        <h1>{tr(commonText.driversAssets)}</h1>
        <button
          className="quiet"
          onClick={() => {
            if (canLeave()) {
              pick(undefined);
              open(undefined);
              setAll(!all);
            }
          }}
        >
          {all ? tr(driversText.groupByDriver) : tr(driversText.allAssets)}
        </button>
        {api.legacy && <ArchiveControls api={api.legacy} disabled={locked} reload={()=>refresh()}/>}
        {access && <div className="actions">
          {access.points && <DiscoveryButton api={access.api} driver={driver?.pid}/>}
          <InstanceButton access={access} disabled={locked} target={{kind:"driver"}} reload={id => refresh(id,"driver")}/>
          <InstanceButton access={access} disabled={locked} target={{kind:"asset",driver:driver?.pid ?? item?.driver}}
            reload={id => refresh(id,"asset")}/>
        </div>}
      </div>
      <div className="columns" key={generation}>
        <Browse api={api} selected={driver?.pid} select={select} />
        {driver || all ? (
          <Browse
            key={driver?.pid || "all"}
            api={api}
            driver={driver?.pid || ""}
            selected={item?.pid}
            select={select}
          />
        ) : (
          <section className="panel">
            <h2>{tr(commonText.assets)}</h2>
            <p className="empty">{tr(driversText.selectADriverToSeeItsAssets)}</p>
          </section>
        )}
        <section className="panel detail">
          {item ? (
            <Inspector key={item.pid} api={api} pid={item.pid} access={access} changed={refresh} onLock={lock}/>
          ) : (
            <div className="hint">
              <span>≡</span>
              <h2>{tr(commonText.configuration)}</h2>
              <p>{tr(driversText.selectADriverOrAssetToInspectIts)}</p>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}

type Draft = { revision?: string; changes: Map<string, string> };
function useSamples(
  api: Workspace,
  pid: string,
  data: Detail | undefined,
  live: boolean,
) {
  const [samples, display] = useState<Map<string, Reading>>(new Map());
  const [error, fail] = useState("");
  useEffect(() => {
    display(new Map());
    fail("");
    if (!live || !data || !api.sample) return;
    const names = Object.entries(data.channels)
      .filter(([name, list]) => {
        const read = (suffix: string) =>
          list.find((f) => f.id === name + "#" + suffix)?.value;
        return (
          read("+enabled") === "true" &&
          ["READ", "READ_WRITE"].includes(read("+type") || "")
        );
      })
      .map(([name]) => name);
    if (!names.length) {
      fail(tr(driversText.noEnabledReadableChannelsOnThisPage));
      return;
    }
    const controller = new AbortController();
    const { signal } = controller;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        if (!document.hidden) {
          const values = await api.sample!(pid, names, signal);
          if (!signal.aborted) display(new Map(values.map((r) => [r.name, r])));
        }
        if (!signal.aborted) timer = setTimeout(poll, 3000);
      } catch (e) {
        if (!signal.aborted) {
          display(new Map());
          fail((e as Error).message);
        }
      }
    }
    void poll();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [api, pid, data, live]);
  return { samples, error };
}
function formatSample(reading?: Reading) {
  if (!reading) return "—";
  const status = reading.channelStatus?.channelFlag;
  if (status && status !== "SUCCESS") return status;
  return [String(reading.value ?? "—"), reading.unit].filter(Boolean).join(" ");
}
export function Inspector({ api, pid, access, changed, onLock }: {
  api: Workspace; pid: string; access?: Management; changed?: () => void; onLock?: (value: boolean) => void;
}) {
  const [{ page, q }, seek] = useState({ page: 0, q: "" });
  const { data: loaded, error, reload } = useResource(
    JSON.stringify([pid, page, q, metadataLocale()]),
    (s) => api.detail(pid, page, q, s),
  );
  const data = loaded ?? (!error ? api.cachedDetail?.(pid, page, q) : undefined);
  useEffect(() => {
    if (!data?.revision || !api.prefetchDetail) return;
    // Only a displayed page can schedule its neighbours. No recursive prefetch.
    const timer = window.setTimeout(() => {
      if (document.hidden) return;
      if ((page + 1) * data.size < data.total) api.prefetchDetail?.(pid, page + 1, q);
      if (page > 0) api.prefetchDetail?.(pid, page - 1, q);
    }, 85);
    return () => window.clearTimeout(timer);
  }, [api, pid, data, page, q]);
  const log = useLogWatch(access?.logs ? access.api : undefined);
  const [draft, set] = useState<Draft>({ changes: new Map() });
  const [busy, working] = useState(false);
  const [blocked, block] = useState(false);
  const [notice, say] = useState("");
  const [expanded, expand] = useState("");
  const dirty = draft.changes.size > 0;
  const [live, watch] = useState(false);
  useEffect(() => {
    onLock?.(dirty || busy);
    return () => onLock?.(false);
  }, [dirty, busy, onLock]);
  const { samples, error: sampleError } = useSamples(
    api,
    pid,
    data,
    live && !dirty,
  );
  const stale = dirty && draft.revision !== data?.revision;
  function reset() {
    if (dirty && !confirm(tr(driversText.discardAllEditsToThisComponentAndReload))) return;
    set({ changes: new Map() });
    say("");
    block(false);
    api.refreshDetail?.();
    reload();
  }
  if (!data)
    return (
      <div data-dirty={dirty} data-form-dirty={dirty}>
        <State error={error} reload={reload} />
      </div>
    );
  const { item, fields, revision, channels } = data;
  // Put the language selector before the editor without mutating the cached detail.
  const scriptNode = fields.some(field => field.id === "script" || field.id === "condition");
  const controls = scriptNode ? [...fields.filter(f => f.id === "language"), ...fields.filter(f => f.id !== "language")] : fields;
  function change(f: Field, text: string) {
    watch(false);
    const changes = new Map(draft.changes);
    if (text === (f.value ?? "")) changes.delete(f.id);
    else changes.set(f.id, text);
    set({ revision, changes });
    say("");
  }
  function control(f: Field) {
    const key = !f.name || /(?:^|#)%/.test(f.name) ? f.id.slice(f.id.indexOf("#") + 1) : f.name;
    const hint = [displayDescription(f.description), f.id].filter(Boolean).join("\n");
    const value = draft.changes.get(f.id) ?? f.value ?? "";
    const options = f.type === "BOOLEAN" ? ["true", "false"] : f.options;
    const disabled = stale || busy || blocked || !revision || !f.writable;
    if (access?.scripts && f.type === "STRING" && !options.length && !f.id.includes("#")) {
      const mode = scriptMode(f.id,f.description,id => draft.changes.get(id) ?? fields.find(field => field.id === id)?.value);
      if (mode !== undefined) return <div key={f.id} className="wire-script">
        <span title={hint}>{key}</span>
        <ScriptEditor api={access.api} value={value} language={mode} name={f.id}
          disabled={disabled} change={value => change(f,value)}/>
      </div>;
    }
    const className = draft.changes.has(f.id) ? "changed" : "";
    if (options.length) {
      const choices = (options.includes(value) ? options : [value,...options]).map(op => ({
        value:op,
        label:f.optionLabels && Object.hasOwn(f.optionLabels, op) ? f.optionLabels[op] :
          scriptNode && f.id === "language" ? scriptLanguageName(op) :
          op === "true" ? tr(commonText.yes) : op === "false" ? tr(commonText.no) : op,
      }));
      const input = <FieldChoices id={key} value={value} options={choices} disabled={disabled}
        change={v => change(f,v)} zh={metadataLocale()==="zh"}/>;
      return <div key={f.id} className={"driver-choice "+className}>
        <span title={hint}>{key}</span>
        {choices.length <= 3 ? input : <details>
          <summary>{choices.find(o => o.value === value)?.label || "—"}</summary>
          {input}
        </details>}
      </div>;
    }
    return (
      <label key={f.id} className={className}>
        <span title={hint}>{key}</span>
          <input
            aria-label={f.id}
            value={value}
            disabled={disabled}
            onChange={(e) => change(f, e.target.value)}
          />
      </label>
    );
  }
  async function submit() {
    if (!revision || !dirty || stale || blocked || busy) return;
    working(true);
    say("");
    try {
      if (!await log.start(pid)) return;
      await api.properties(pid, revision, Object.fromEntries(draft.changes));
      set({ changes: new Map() });
      say(tr(driversText.submittedVerifyTheReturnedValues));
      reload();
    } catch (e) {
      if (
        e instanceof RequestError &&
        ["CONFLICT", "OUTCOME_UNKNOWN"].includes(e.code)
      )
        block(true);
      say((e as Error).message);
    } finally {
      working(false);
    }
  }
  return (
    <div
      className="inspector"
      data-detail={pid}
      data-dirty={dirty || busy}
      data-form-dirty={dirty || busy}
    >
      <div className="subtitle">
        <div>
          <h2>{access?.icons && <ComponentIcon api={access.api} factory={item.factory}/>}{item.name}</h2>
          <small>
            {item.pid}　{item.factory}
          </small>
        </div>
        <div className="actions">
          <button onClick={reset} disabled={busy}>
            {tr(driversText.reload)}
          </button>
          <button
            className="primary"
            disabled={
              busy || blocked || !dirty || stale || draft.changes.size > 64
            }
            onClick={submit}
          >
            {tr(driversText.save)}{dirty ? " · " + draft.changes.size : ""}
          </button>
        </div>
      </div>
      {dirty && log.option(busy)}
      {log.panel}
      {api.legacy && item.kind === "asset" && <LegacyFiles scope="channels" api={api.legacy} pid={pid}
          disabled={busy || dirty || live || blocked || !revision} reload={reset}/>}
      {api.writePoints && data.pointWrite && item.kind === "asset" &&
        <div className="instance-actions"><WriteButton writer={api.writePoints} data={data}
          disabled={busy || dirty || live || blocked || !revision}/></div>}
      {access && changed && (item.kind === "asset" || item.kind === "driver") &&
        <div className="instance-actions">
          {access.points && item.kind === "asset" && <WriteButton api={access.api} data={data}
          disabled={busy || dirty || live || blocked || !revision}/>}
        {access.exchange && item.kind === "asset" && <LegacyFiles scope="channels" api={access.api} pid={pid}
            disabled={busy || dirty || live || blocked || !revision} reload={reset}/>}
          <InstanceButton access={access} disabled={busy || dirty || live || blocked || !revision}
            target={{kind:item.kind,pid}} reload={changed}/>
        </div>}
      {!revision && (
        <p className="notice">{api.readOnlyReason ?? tr(driversText.noRevisionIsAvailableForSafeEditingRead)}</p>
      )}
      {stale && <p role="alert">{tr(driversText.anotherSessionChangedThisConfigurationReloadBeforeEditing)}</p>}
      {draft.changes.size > 64 && (
        <p role="alert">{tr(driversText.upTo64ChangesAreAllowedPerSave)}</p>
      )}
      {notice && (
        <p role="status" className="notice">
          {notice}
        </p>
      )}
      <details open={item.kind !== "asset"}>
        <summary>{tr(driversText.properties)} {fields.length}</summary>
        <div className="formgrid">{controls.map((f) => control(f))}</div>
      </details>
      {item.kind === "asset" && (
        <>
          <div className="subtitle">
            <h3>
              {tr(driversText.channels)} <small>{data.total}</small>
            </h3>
            {api.sample && <button
              aria-pressed={live}
              disabled={dirty || busy}
              onClick={() => watch(!live)}
            >
              {live ? tr(driversText.stop) : tr(driversText.liveRead)}
            </button>}
            <Search
              initial={q}
              placeholder={tr(driversText.searchChannels)}
              onSearch={(q) => seek({ page: 0, q })}
            />
          </div>
          {api.exportChannels && <FileExchange format="CSV" filename={pid + "-channels.csv"}
            help={tr(driversText.allChannelsOfThisAssetKeepColumnHeadings)}
            disabled={busy || dirty || live || blocked} writable={!!revision}
            read={async signal => {
              const asset = await api.exportChannels!(pid, signal);
              if (asset.pid !== pid || asset.revision !== revision)
                throw new Error(tr(driversText.assetChangedReloadFirst));
              return channelCsv(asset);
            }} preview={async (text, signal) => {
              const asset = await api.exportChannels!(pid, signal);
              if (asset.pid !== pid || asset.revision !== revision)
                throw new Error(tr(driversText.assetChangedReloadFirst));
              const changes = channelDraft(asset, text);
              return () => { set({ revision, changes }); say(""); return changes.size > 0; };
            }} />}
          {dirty && <details className="channel-changes" open>
            <summary>{tr(driversText.pendingChanges)} · {draft.changes.size}</summary>
            <dl>{[...draft.changes].map(([key,value]) => <div key={key}>
              <dt>{key}</dt><dd>{value || tr(driversText.empty)}</dd>
            </div>)}</dl>
          </details>}
          {live &&
            (sampleError ? (
              <p role="alert">{sampleError}</p>
            ) : (
              <p className="sampling">
                {tr(driversText.readsEnabledChannelsOnThisPageEvery3)}
              </p>
            ))}
          <div className="channels">
            <div className="row head">
              <span>{tr(driversText.channelName)}</span>
              <span>{live ? tr(driversText.value) : tr(commonText.type)}</span>
              <span>{tr(driversText.dataType)}</span>
              <span>{tr(driversText.enabled)}</span>
              <span />
            </div>
            {Object.entries(channels).map(([name, list]) => {
              const read = (id: string) => {
                const key = name + "#" + id;
                return (
                  draft.changes.get(key) ??
                  list.find((f) => f.id === key)?.value
                );
              };
              const enabled = read("+enabled") === "true";
              return (
                <div key={name} data-channel={name}>
                  <button
                    className="row"
                    aria-expanded={expanded === name}
                    onClick={() => expand(expanded === name ? "" : name)}
                  >
                    <b>{name}</b>
                    {live ? (
                      <span data-live-value={name}>
                        {formatSample(samples.get(name))}
                      </span>
                    ) : (
                      <span>{read("+type")}</span>
                    )}
                    <span>{read("+value.type")}</span>
                    <span className={enabled ? "yes" : ""}>
                      {enabled ? tr(commonText.yes) : tr(commonText.no)}
                    </span>
                    <span>{expanded === name ? "−" : "+"}</span>
                  </button>
                  {expanded === name && (
                    <div className="formgrid">
                      {list.map(control)}
                    </div>
                  )}
                </div>
              );
            })}
            {data.total === 0 && <p className="empty">{tr(driversText.noMatchingChannels)}</p>}
          </div>
          <Pager data={data} go={(page) => seek({ page, q })} />
        </>
      )}
    </div>
  );
}
