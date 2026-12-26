// SPDX-License-Identifier: EPL-2.0
import { useEffect, useRef } from "react";
import { api, ApiError, type Gateway, type Session } from "../../api/client";
import { errorText, useI18n } from "../../i18n/I18n";
import { pollTask } from "../catalog/CatalogPanel";
import { Drivers } from "../../../embedded/Drivers";
import { Wires } from "../../../embedded/Wires";
import { RequestError, type Detail, type Graph, type Directory, type Workspace } from "../../../embedded/api";
import { useCenterLocale } from "../../../embedded/language";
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

  useEffect(() => {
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
    const write = method === "properties" || method === "delta";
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
      if (!result || typeof result !== "object" || (write && (result as {submitted?:boolean}).submitted !== true))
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

  const workspace: Workspace = {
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
  };

  return <div ref={root} className="remote-workspace">
    <style>{`@scope (.remote-workspace) { ${styles} }`}</style>
    {!ready && <p role="alert">{t("workspace.unavailable")}</p>}
    <div inert={!ready}>
      {view === "wires" ? <Wires api={workspace}/> : <Drivers api={workspace}/>}
    </div>
  </div>;
}
