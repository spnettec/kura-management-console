// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { wiresText } from "./i18n/wires.ts";
import { tr } from "./language.ts";
import { useEffect, useRef, useState } from "react";
import type { Edge, Workspace } from "./api";

export type ActivityBatch = {
  pulses: { link: Edge; count: number }[];
  dropped: number;
};
export const edgeKey = (e: Edge) =>
  JSON.stringify([e.emitter, e.emitterPort, e.receiver, e.receiverPort]);

// Fetch carries the same session and XSRF header as the other workspace calls.
// The endpoint emits single-line JSON frames and comment heartbeats.
export async function readEvents(
  response: Response,
  onBatch: (batch: ActivityBatch) => void,
) {
  if (!response.body || !response.headers.get("content-type")?.startsWith("text/event-stream"))
    throw new Error(tr(wiresText.wireActivityUnavailable));
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending = "";
  let resumeId: string | undefined;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      pending += value;
      let i;
      while ((i = pending.indexOf("\n")) >= 0) {
        const line = pending.slice(0, i).trimEnd();
        pending = pending.slice(i + 1);
        if (/^id: [0-9a-f-]{36}$/.test(line)) resumeId = line.slice(4);
        if (line.startsWith("data:")) onBatch(JSON.parse(line.slice(5)));
      }
      if (pending.length > 4 * 1024 * 1024) throw new Error(tr(wiresText.activityFrameTooLarge));
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
  return resumeId;
}

export function useActivity(api: Workspace) {
  const layer = useRef<HTMLCanvasElement>(null);
  const paths = useRef(new Map<string, Path2D>());
  const [enabled, enable] = useState(!!api.activity);
  const [status, show] = useState(0);
  useEffect(() => {
    const canvas = layer.current;
    if (!enabled || !api.activity || !canvas) return;
    const pen = canvas.getContext("2d")!;
    const active = new Map<string, number>();
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0, retry = 0, received = 0, painted = 0, batches = 0, dropped = 0;
    let current: AbortController | undefined;
    const clear = () => pen.clearRect(0, 0, canvas.width, canvas.height);
    const draw = (t: number) => {
      clear();
      const dpr = devicePixelRatio;
      let lines = 0;
      for (const [key, start] of active) {
        const age = Math.max(0, t - start);
        if (age >= 420) { active.delete(key); continue; }
        const path = paths.current.get(key);
        if (!path) continue;
        pen.globalAlpha = reduced.matches ? 1 : Math.min(1, (420 - age) / 180);
        pen.lineWidth = 3.4 * dpr;
        pen.lineCap = "round";
        pen.strokeStyle = "#ec780c";
        pen.stroke(path);
        lines++;
      }
      canvas.dataset.lit = String(lines);
      if (lines) canvas.dataset.frames = String(++painted);
      frame = active.size ? requestAnimationFrame(draw) : 0;
    };
    function pulse(batch: ActivityBatch) {
      const t = performance.now();
      dropped += batch.dropped;
      for (const { link, count } of batch.pulses) {
        const key = edgeKey(link);
        received += count;
        if (paths.current.has(key)) active.set(key, t);
      }
      canvas!.dataset.events = String(received);
      canvas!.dataset.batches = String(++batches);
      canvas!.dataset.dropped = String(dropped);
      if (!frame && active.size) frame = requestAnimationFrame(draw);
    }
    let backoff = 500;
    const connect = async (resumeId?: string) => {
      if (document.hidden) return;
      const ctrl = new AbortController();
      current = ctrl;
      try {
        const response = await api.activity!(ctrl.signal, resumeId);
        if (ctrl.signal.aborted) return;
        if (response.status === 401 || response.status === 403) {
          show(3);
          return;
        }
        if (!response.ok) throw new Error();
        show(1);
        backoff = 500;
        const nextId = await readEvents(response, pulse);
        if (!ctrl.signal.aborted)
          retry = window.setTimeout(() => void connect(nextId), nextId ? 0 : 500);
      } catch {
        if (ctrl.signal.aborted) return;
        show(2);
        retry = window.setTimeout(connect, backoff);
        backoff = Math.min(10000, backoff * 2);
      }
    };
    const stop = () => {
      current?.abort();
      window.clearTimeout(retry);
      cancelAnimationFrame(frame);
      frame = 0;
      active.clear();
      clear();
      canvas.dataset.lit = "0";
    };
    const visibility = () => {
      stop();
      if (!document.hidden) { show(0); void connect(); }
    };
    document.addEventListener("visibilitychange", visibility);
    visibility();
    return () => {
      document.removeEventListener("visibilitychange", visibility);
      stop();
    };
  }, [api, enabled]);
  return { layer, paths, enabled, status: [tr(commonText.connecting), tr(commonText.connected), tr(wiresText.reconnecting), tr(wiresText.notAuthorized)][status], toggle: () => enable((v) => !v) };
}
