// SPDX-License-Identifier: EPL-2.0
import { apiText } from "./i18n/api.ts";
import { useEffect, useRef, useState } from "react";
import { RequestError } from "./api";
import { tr } from "./language";

/** Explicit user action only. A failed write never becomes an automatic retry. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [uncertain, block] = useState(false);
  const [message, set] = useState<{ text: string; error: boolean }>();
  const lock = useRef(false);
  const lifetime = useRef(new AbortController());
  useEffect(() => () => lifetime.current.abort(), []);
  const reset = () => { block(false); set(undefined); };
  async function run(action: (signal: AbortSignal) => Promise<string | void>, mutation = true) {
    if (lock.current || (uncertain && mutation)) return;
    const signal = lifetime.current.signal;
    lock.current = true; setBusy(true); set(undefined);
    try {
      const status = await action(signal);
      if (!signal.aborted && status) set({ text: status, error: false });
    } catch (e) {
      if (signal.aborted) return;
      const unknown = mutation && e instanceof RequestError && e.code === "OUTCOME_UNKNOWN";
      if (unknown) block(true);
      set({ text: (e as Error).message || tr(apiText.requestFailed), error: true });
    } finally {
      lock.current = false;
      if (!signal.aborted) setBusy(false);
    }
  }
  const notice = message && <div role={message.error ? "alert" : "status"} className={message.error ? "feedback" : "notice good"}>
    {message.text}</div>;
  return { busy, uncertain, disabled: busy || uncertain, notice, reset, run };
}
export function download(value: string | Blob, filename: string) {
  const url = URL.createObjectURL(value instanceof Blob ? value : new Blob([value], { type: "application/octet-stream" }));
  const link = document.createElement("a");
  link.href = url; link.download = filename.replace(/[^a-zA-Z0-9_.-]/g, "_");
  link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 30000);
}
export function fileFrom(data: FormData, name: string, limit: number, allowed: RegExp) {
  const selected = data.getAll(name);
  const file = selected[0];
  if (selected.length !== 1 || !(file instanceof File) || !file.size || file.size > limit ||
      !allowed.test(file.name) || /[\/\\\x00-\x1f]/.test(file.name) || file.name.includes("..") || file.name.length > 200)
    throw new Error(tr(apiText.unexpectedFileNameTypeOrSize));
  return file;
}
export const completed = () => tr(apiText.requestProcessedCheckTheRefreshedData);
