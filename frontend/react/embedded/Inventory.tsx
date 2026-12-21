// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { inventoryText } from "./i18n/inventory.ts";
import { useRef, useState } from "react";
import { RequestError, useResource, type LocalSession } from "./api";
import { Feedback, List, Page, Refresh, Search } from "./ui";
import { tr } from "./language";

type Bundle = { id: number; name: string; version: string; state: string; signed: boolean };
type Deployment = { name: string; version: string; signed?:boolean };
const stateText = (state: string) => ({
  ACTIVE: tr(inventoryText.active), INSTALLED: tr(inventoryText.installed),
  RESOLVED: tr(inventoryText.resolved), STARTING: tr(inventoryText.starting), STOPPING: tr(inventoryText.stopping),
}[state] ?? state);

export default function Inventory({ api, admin }: { api: LocalSession; admin: boolean }) {
  const [packages, show] = useState(false);
  const [query, search] = useState("");
  const [filter, select] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, report] = useState("");
  const [uncertain, block] = useState(false);
  const lock = useRef(false);
  const rows = useResource(packages ? "deployment" : "bundles", async signal => {
    if (packages) return { packages: (await api.request<{deploymentPackages: Deployment[]}>(
      "inventory/v1/deploymentPackages", {signal})).deploymentPackages };
    const { bundles } = await api.request<{bundles: Bundle[]}>("inventory/v1/bundles", {signal});
    return { bundles: [...bundles].sort((a,b) => a.id-b.id) };
  });
  const bundles = rows.data?.bundles ?? [];
  const items = rows.data?.packages ?? [];
  const match = (value: string) => value.toLowerCase().includes(query.toLowerCase().trim());
  const states = [...new Set(bundles.map(b => b.state))].sort();

  async function toggle(bundle: Bundle) {
    if (!admin || lock.current || uncertain) return;
    const start = bundle.state !== "ACTIVE";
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
  const refresh = () => { report(""); block(false); rows.reload(); };
  return <Page title={tr(commonText.osgiInventory)} tools={<Refresh busy={busy} reload={refresh}/>}>
    <div className="surface stack" data-dirty={busy}>
      <div className="local-tabs">
        {[tr(inventoryText.bundles), tr(inventoryText.deploymentPackages)].map((tab, i) =>
          <button key={i} disabled={busy} aria-pressed={packages === Boolean(i)}
            onClick={() => { search(""); select(""); show(Boolean(i)); }}>{tab}</button>)}
      </div>
      <div className="controls">
        <Search label={tr(inventoryText.searchNameOrVersion)} value={query} onChange={search}/>
        {!packages && <select aria-label={tr(inventoryText.bundleState)} value={filter} onChange={e => select(e.target.value)}>
          <option value="">{tr(inventoryText.allStates)} ({bundles.length})</option>
          {states.map(state => <option key={state} value={state}>{stateText(state)} ({bundles.filter(b => b.state===state).length})</option>)}
        </select>}
      </div>
      {message && <p className="notice" role="status">{message}</p>}
      <Feedback {...rows}/>
      {rows.data && (packages ? <List name={tr(inventoryText.deploymentPackages)} key={query}
        items={items.filter(b => match(b.name + " " + b.version))} itemKey={b => b.name + b.version}
        columns={[tr(commonText.name), tr(commonText.version), tr(commonText.signed)]} row={b => [b.name,b.version,b.signed===true?tr(commonText.present):b.signed===false?tr(commonText.absent):"—"]}/> :
        <List name={tr(inventoryText.bundles)} key={filter + ":" + query}
          items={bundles.filter(b => (!filter || b.state === filter) && match(b.id + " " + b.name + " " + b.version))}
          itemKey={b => String(b.id)}
          columns={["ID", tr(inventoryText.symbolicName), tr(commonText.version), tr(commonText.state),
            tr(commonText.signed), ...(admin ? [tr(commonText.actions)] : [])]}
          row={b => [b.id, <code>{b.name}</code>, b.version,
            <span title={b.state} className={"tag " + (b.state === "ACTIVE" ? "good" : "")}>{stateText(b.state)}</span>,
            b.signed ? tr(commonText.present) : tr(commonText.absent),
            ...(admin ? [b.id === 0 || /^(org\.eclipse\.(osgi|equinox|kura\.(web|management|rest|core|configuration|http|identity))|org\.apache\.felix)/.test(b.name)
              || !["ACTIVE", "RESOLVED"].includes(b.state) || bundles.some(x => x.id !== b.id && x.name === b.name && x.version === b.version)
              ? "—" : <button className="quiet" disabled={busy || uncertain} onClick={() => void toggle(b)}>
                  {b.state === "ACTIVE" ? tr(inventoryText.stop) : tr(inventoryText.start)}</button>] : [])]}/>)}
    </div>
  </Page>;
}
