// SPDX-License-Identifier: EPL-2.0
import { useLayoutEffect, useMemo, useRef } from "react";
import { api, ApiError, type Gateway, type Session } from "../../api/client";
import { errorText, useI18n } from "../../i18n/I18n";
import { pollTask } from "../catalog/CatalogPanel";
import { Drivers } from "../../../embedded/Drivers";
import { Wires } from "../../../embedded/Wires";
import { RequestError, type Detail, type Graph, type Directory, type Workspace } from "../../../embedded/api";
import { useCenterLocale } from "../../../embedded/language";
import { remoteExchange } from "./remoteExchange";
import { DialogRoot } from "../../../embedded/ChangeReview";
import changes from "../../../embedded/changes.css?inline";
import operations from "../../../embedded/operations/operations.css?inline";
import styles from "../../../embedded/style.css?inline";
import "./workspaceEditor.css";

type Props = { gateway: Gateway; user: Session; stale: boolean; view: "drivers" | "wires" };

// The local editors depend on the Workspace contract only. Do not create a
// LocalSession or expose a gateway URL, login cookie or general REST proxy.
export default function WorkspaceEditor({ gateway, user, stale, view }: Props) {
  const { t, locale } = useI18n();
  useCenterLocale(locale);
  const owner = useRef(new AbortController());
  const root = useRef<HTMLDivElement>(null);
  const uncertain = useRef("");
  const ready = !stale && gateway.enabled !== false && gateway.online && gateway.kuraAvailable;
  const writable = ready && gateway.capabilities.includes("kura.admin.write.v1");

  useLayoutEffect(() => {
    const controller = new AbortController();
    owner.current = controller;
    const dirty = () => !!root.current?.querySelector("[data-dirty=true]");
    const warn = (e: BeforeUnloadEvent) => {
      if (dirty()) e.preventDefault();
    };
    const follow = (e: MouseEvent) => {
      const link = e.target instanceof Element && e.target.closest("a[href]");
      if (link && !e.metaKey && !e.ctrlKey && !e.shiftKey && dirty() && !confirm(t("workspace.discard"))) {
        e.preventDefault();
        e.stopPropagation();
      }
    };
    window.addEventListener("beforeunload", warn);
    document.addEventListener("click", follow, true);
    return () => {
      window.removeEventListener("beforeunload", warn);
      document.removeEventListener("click", follow, true);
      controller.abort();
    };
  }, [t]);

  const unknown = (id: string) => new RequestError("OUTCOME_UNKNOWN", t("workspace.verify") + " " + id);
  async function task<T>(method: string, args: object, signal?: AbortSignal): Promise<T> {
    const write = method === "apply" || method === "write" || method === "properties" || method === "delta";
    if (!ready || (write && !writable)) throw new RequestError("FORBIDDEN", t("workspace.unavailable"));
    if (write && uncertain.current) throw unknown(uncertain.current);
    const key = crypto.randomUUID();
    const body = {
      idempotencyKey: key,
      operation: write ? "kura.admin.action" : "kura.catalog.read",
      [write ? "kuraAdminAction" : "kuraCatalogRead"]: { method: "kura.workspace." + method, ...args },
    };
    if (new TextEncoder().encode(JSON.stringify(body)).length > 60000)
      throw new RequestError("RESOURCE_EXHAUSTED", t("workspace.large"));
    const lifetime = owner.current.signal;
    const active = signal ? AbortSignal.any([signal, lifetime]) : lifetime;
    let id = "";
    try {
      active.throwIfAborted();
      const accepted = await api<{ id: string }>(`/gateways/${encodeURIComponent(gateway.id)}/tasks`,
        "POST", body, user.csrf, active);
      id = accepted.id;
      const result = await pollTask(id, gateway.id, write ? 53 : 49, active);
      if (!result || typeof result !== "object" || (write && method !== "write" && method !== "apply" && (result as {submitted?:boolean}).submitted !== true))
        throw new ApiError("PROTOCOL_MISMATCH", 0);
      return result as T;
    } catch (e) {
      if (write && (!(e instanceof ApiError) || e.status >= 500 ||
          ["TASK_PENDING", "UNKNOWN", "OUTCOME_UNKNOWN", "PROTOCOL_MISMATCH", "TIMEOUT"].includes(e.code))) {
        uncertain.current = id || key;
        throw unknown(uncertain.current);
      }
      throw new RequestError(e instanceof ApiError ? e.code : "UNAVAILABLE", errorText(e, t));
    }
  }

  function confirmEdit(target: string) {
    if (!confirm(t("workspace.confirm", {gateway: gateway.name + " (" + gateway.id + ")", target})))
      throw new RequestError("CANCELLED", t("workspace.cancel"));
  }

  const io = gateway.capabilities.includes("kura.workspace.io.v1");
  const files = gateway.capabilities.includes("kura.workspace.exchange.v1");
  const path = `/gateways/${encodeURIComponent(gateway.id)}/workspace/live`;
  async function read<T>(body:object, signal:AbortSignal):Promise<T> {
    if (!ready) throw new RequestError("FORBIDDEN",t("workspace.unavailable"));
    try {
      return await api<T>(path,"POST",body,user.csrf,AbortSignal.any([signal,owner.current.signal]));
    } catch (e) {
      throw new RequestError(e instanceof ApiError ? e.code : "UNAVAILABLE",errorText(e,t));
    }
  }

  // Heartbeats update the parent, but must not tear down the activity stream.
  const workspace: Workspace = useMemo<Workspace>(() => ({
    legacy: files && io && writable ? remoteExchange(read,async (id,fingerprint,signal)=>{
      return task("apply",{pid:id,workspace:{revision:fingerprint,changes:{},moves:[],added:[],removed:[]}},signal);
    }, confirmEdit, "kura.exchange."+gateway.id+"."+gateway.bindingGeneration+"."+user.id) : undefined,
    activity: io && ready ? signal => fetch("/api/v1"+path,{
      method:"POST", redirect:"error", mode:"same-origin", credentials:"same-origin", cache:"no-store",
      headers:{"X-CSRF-Token":user.csrf,"Content-Type":"application/json","Accept":"text/event-stream"},
      body:JSON.stringify({kind:"activity"}),signal:AbortSignal.any([signal,owner.current.signal]),
    }) : undefined,
    sample: io ? async (pid,channels,signal) => {
      const data=await read<{readings:import("../../../embedded/api").Reading[]}>({kind:"sample",pid,channels},signal);
      if (!Array.isArray(data.readings) || data.readings.length !== channels.length ||
          data.readings.some(r=>!channels.includes(r.name))) throw new ApiError("PROTOCOL_MISMATCH",0);
      return data.readings;
    } : undefined,
    writePoints: io && writable ? async ({pid,driver,revision,entries},signal) => {
      confirmEdit(pid);
      return task("write",{pid,workspace:{revision,driver,entries,changes:{},moves:[],added:[],removed:[]}},signal);
    } : undefined,
    exportGraph: io ? signal=>workspace.topology(signal) : undefined,
    exportChannels: io ? async (pid,signal) => {
      const channels:import("../../../embedded/ChannelFile").ChannelFile["channels"]=[];
      let revision:string|undefined, total=0;
      for(let page=0;page<=204;page++){
        const data=await read<Detail>({kind:"export",pid,page},signal);
        if (!page) { revision=data.revision; total=data.total; }
        if (data.item?.pid!==pid || data.item.kind!=="asset" || data.revision!==revision || data.page!==page ||
            data.total!==total || total>4096 || data.size!==20)
          throw new RequestError("CONFLICT",t("workspace.fileChanged"));
        for(const [name,fields] of Object.entries(data.channels)) channels.push({name,fields});
        if(channels.length===total) return {pid,revision,channels};
        if(channels.length!==(page+1)*20) break;
      }
      throw new RequestError("CONFLICT",t("workspace.fileChanged"));
    } : undefined,
    readOnlyReason: t("workspace.locked"),
    async directory(driver, page, q, signal) {
      const data = await task<Directory>("directory", {workspace:{driver, page, q}}, signal);
      if (data.page !== page || !Array.isArray(data.items)) throw new ApiError("PROTOCOL_MISMATCH", 0);
      return data;
    },
    async detail(pid, page, q, signal) {
      const data = await task<Detail>("detail", {target:pid, locale:locale.slice(0,2), workspace:{page,q}}, signal);
      if (data.item?.pid !== pid || data.page !== page || !Array.isArray(data.fields) || !data.channels)
        throw new ApiError("PROTOCOL_MISMATCH", 0);
      return writable ? data : {...data, revision:undefined};
    },
    async topology(signal) {
      const data = await task<Graph>("topology", {}, signal);
      if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) throw new ApiError("PROTOCOL_MISMATCH", 0);
      return writable && data.layoutDelta ? data : {...data, revision:undefined};
    },
    async properties(pid, revision, changes) {
      confirmEdit(pid);
      await task("properties", {pid, workspace:{revision, changes, moves:[], added:[], removed:[]}});
    },
    async layoutDelta(revision, moves, added, removed) {
      confirmEdit(t("workspace.wires"));
      await task("delta", {workspace:{revision, changes:{}, moves, added, removed}});
    },
    async layout() { throw new RequestError("UNSUPPORTED", t("workspace.locked")); },
  }),[files,io,ready,writable,user.id,gateway.bindingGeneration,gateway.id,gateway.name,user.csrf,locale,t]);

  return <div ref={root} className="remote-workspace">
    <style>{`@scope (.remote-workspace) { ${styles} ${changes} ${operations} }`}</style>
    {!ready && <p role="alert">{t("workspace.unavailable")}</p>}
    <DialogRoot.Provider value={root}>
    <div inert={!ready}>
      {view === "wires" ? <Wires api={workspace}/> : <Drivers api={workspace}/>}
    </div>
    </DialogRoot.Provider>
  </div>;
}
