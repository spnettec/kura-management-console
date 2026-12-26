// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { inventoryText } from "./i18n/inventory.ts";
import { useEffect, useRef, useState } from "react";
import { RequestError, useResource, type LocalSession } from "./api";
import { Feedback, Page, Refresh } from "./ui";
import { metadataLocale, tr } from "./language";

import { InventoryList, bundleAction, inventoryRows, type Item } from "../src/features/device/InventoryList";

export default function Inventory({ api, admin, events }: { api: LocalSession; admin: boolean; events: boolean }) {
  const [packages, show] = useState(false);
  const [watchError, warn] = useState(false);
  const [retry, restart] = useState(0);
  const [busy, setBusy] = useState(false);
  const [message, report] = useState("");
  const [uncertain, block] = useState(false);
  const lock = useRef(false);
  const kind = packages ? "deploymentPackages" : "bundles";
  const rows = useResource(kind, async signal => {
    const data = inventoryRows(await api.request("inventory/v1/" + kind, {signal}), kind);
    if (!data) throw new Error(tr(inventoryText.unexpectedInventory));
    return data;
  });
  const zh = metadataLocale() === "zh";
  const reload = useRef(rows.reload);
  reload.current = rows.reload;
  useEffect(() => {
    if (!events) return;
    const controller = new AbortController();
    const { signal } = controller;
    let cursor = "", timer = 0, generation = "";
    async function watch() {
      if (!document.hidden) {
        try {
          const batch = await api.request<{generation:string; latest:number; gap:boolean; events:{topic:string}[]}>(
            "local/v1/events" + cursor, {signal});
          if (signal.aborted) return;
          if (cursor && (batch.gap || generation !== batch.generation ||
              batch.events.some(e => e.topic.includes("BundleEvent") || e.topic.includes("/agent/")))) reload.current();
          generation = batch.generation;
          cursor = "?generation=" + encodeURIComponent(generation) + "&after=" + batch.latest;
        } catch {
          if (!signal.aborted) warn(true);
          return;
        }
      }
      if (!signal.aborted) timer = window.setTimeout(watch, 2500);
    }
    void watch();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [api, events, retry]);

  async function toggle(bundle: Item) {
    const operation = bundleAction(bundle, rows.data ?? []);
    if (!admin || lock.current || uncertain || !operation) return;
    const start = operation === "start";
    const action = start ? tr(inventoryText.start) : tr(inventoryText.stop);
    if (!window.confirm(action + " " + bundle.name + " " + bundle.version + "?\n" +
          tr(inventoryText.dependentServicesMayBeInterrupted))) return;
    lock.current = true; setBusy(true); report("");
    try {
      await api.request("inventory/v1/bundles/_" + (start ? "start" : "stop"),
        { body: { name: bundle.name, version: bundle.version }, response: "text" });
      report(tr(inventoryText.requestSubmittedCheckTheRefreshedStatus));
      rows.reload();
    } catch (e) {
      report((e as Error).message);
      if (e instanceof RequestError && e.code === "OUTCOME_UNKNOWN") block(true);
    } finally { lock.current = false; setBusy(false); }
  }
  const refresh = () => { report(""); block(false); rows.reload(); if (watchError) { warn(false); restart(n => n+1); } };
  return <Page title={tr(commonText.osgiInventory)} tools={<Refresh busy={busy} reload={refresh}/>}>
    <div className="surface stack" data-dirty={busy}>
      <div className="local-tabs">
        {[tr(inventoryText.bundles), tr(inventoryText.deploymentPackages)].map((tab, i) =>
          <button key={i} disabled={busy} aria-pressed={packages === Boolean(i)}
            onClick={() => { show(Boolean(i)); }}>{tab}</button>)}
      </div>
      {watchError && <p className="notice" role="status">{zh ? "自动刷新已暂停，请手动刷新。" : "Automatic updates paused. Refresh to resume."}</p>}
      {message && <p className="notice" role="status">{message}</p>}
      <Feedback {...rows}/>
      <InventoryList key={kind} items={rows.data ?? []} kind={kind} zh={zh}
        action={!packages && admin ? b => {
          const action = bundleAction(b, rows.data ?? []);
          return action && <button disabled={busy || uncertain} onClick={() => void toggle(b)}>
            {action === "stop" ? tr(inventoryText.stop) : tr(inventoryText.start)}</button>;
        } : undefined}/>
    </div>
  </Page>;
}
