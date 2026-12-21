// SPDX-License-Identifier: EPL-2.0
import { logsText } from "../i18n/logs.ts";
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import type { LocalSession } from "../api";
import { tr } from "../language";

const Stream = lazy(() => import("./Logs").then(module => ({default:module.Stream})));
type Mark = { pid: string; mode: "file" | "provider"; after: string };

// Capture before dispatch, so even entries emitted synchronously by the write are visible.
// A log read failure must never turn a successful write into an unknown outcome or a retry.
export function useLogWatch(api?: LocalSession) {
  const [enabled, enable] = useState(false);
  const [result, set] = useState<{label:string; mark?:Mark; error?:string}>();
  const pending = useRef<AbortController | undefined>(undefined);
  useEffect(() => () => pending.current?.abort(), []);
  async function start(label: string, signal?: AbortSignal) {
    set(undefined);
    if (!api || !enabled) return true;
    const controller = new AbortController();
    pending.current = controller;
    const lifetime = signal ? AbortSignal.any([controller.signal,signal]) : controller.signal;
    try {
      const mark = await api.request<Mark>("local/v1/logs/position",{signal:lifetime,timeout:4000});
      if (!mark?.after || !mark.pid || !["provider","file"].includes(mark.mode))
        throw new Error(tr(logsText.missingLogPosition));
      if (!lifetime.aborted) set({label,mark});
    } catch (e) {
      if (!lifetime.aborted) set({label,error:(e as Error).message});
    } finally {
      pending.current = undefined;
    }
    return !lifetime.aborted;
  }
  function option(busy: boolean) {
    return api && <label className="maint-check log-opt-in">
      <input type="checkbox" checked={enabled} disabled={busy} onChange={e => enable(e.target.checked)}/>
      {tr(logsText.followLogsOnApply)}
    </label>;
  }
  const panel = api && result && <section className="log-watch">
    <div className="maint-heading">
      <strong>{tr(logsText.runtimeLogsSinceSubmission)} · {result.label}</strong>
      <button type="button" onClick={() => set(undefined)}>{tr(logsText.closeLogs)}</button>
    </div>
    {result.error && <p className="maint-warning" role="status">
      {tr(logsText.unableToFollowLogsCheckTheWriteResult)}{result.error}</p>}
    {result.mark && <Suspense fallback={<i className="spinner"/>}>
      <Stream key={result.mark.after} api={api} mode={result.mark.mode} pid={result.mark.pid} start={result.mark.after}/>
    </Suspense>}
  </section>;
  return { option, start, panel };
}
