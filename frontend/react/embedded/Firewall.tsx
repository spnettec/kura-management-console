// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { firewallText } from "./i18n/firewall.ts";
import { useEffect, useState, type FormEvent } from "react";
import { RequestError, useResource, type LocalSession } from "./api";
import { tr } from "./language";
import { useAction } from "./actions";
import { operationId } from "./operationId";
import { Details, Feedback, List, Refresh } from "./ui";

type Rules = "input" | "portForward" | "nat";
type Family = "ipv4" | "ipv6";
type Policy = { inputPolicy: string; forwardPolicy: string; outputPolicy?: string; allowIcmp: boolean };
type Range = { first: number; last: number };
type Rule = {
  family: Family; protocol?: string | number; automatic?: boolean; source?: string; sourceMac?: string;
  inputInterface?: string; excludedInterface?: string; outputInterface?: string; destination?: string;
  address?: string; ports?: Range; sourcePorts?: Range; inPort?: number; outPort?: number; masquerade?: boolean;
};
type Receipt = { requestId?: string; id?: string; state: string; remainingSeconds: number; confirm: boolean; rollback: boolean };
type View = {
  revision: string; projectable: boolean; editId?: string;
  candidate?: Record<Rules, Rule[]> & Record<Family, Policy> & { schemaVersion: number };
  transaction?: Receipt;
};
const base = "local/v1/firewall";
const active = (r?: Receipt) => !!r && !["COMMITTED", "ROLLED_BACK", "REJECTED"].includes(r.state);
const range = (r?: Range) => r ? r.first === r.last ? String(r.first) : r.first + "–" + r.last : "";
function invalid() {
  return new RequestError("OUTCOME_UNKNOWN", tr(firewallText.receiptMismatchVerifyTheOriginalRequestDoNot));
}
const actions = ["prepare", "outcome", "confirm", "rollback"] as const;

export function Firewall({ api }: { api: LocalSession }) {
  const view = useResource("firewall", signal => api.request<View>(base, { signal }));
  const action = useAction();
  const [editing, edit] = useState<Family | Rules>();
  const [request, identify] = useState<string>();
  const [receipt, result] = useState<Receipt>();
  const [time, remaining] = useState(0);
  const data = view.data;
  const rules = data?.candidate;
  const current = receipt ?? data?.transaction;
  const pending = active(current);
  const writable = data?.projectable === true && data.editId && !pending && !action.disabled && !request;
  useEffect(() => {
    const end = performance.now() + (current?.remainingSeconds ?? 0) * 1000;
    remaining(current?.remainingSeconds ?? 0);
    if (!pending || !current?.remainingSeconds) return;
    const timer = window.setInterval(() => remaining(Math.max(0, Math.ceil((end - performance.now()) / 1000))), 1000);
    return () => window.clearInterval(timer);
  }, [current, pending]);
  function refresh() {
    if (editing && !confirm(tr(commonText.discardThisDraft))) return;
    edit(undefined); result(undefined); view.reload();
  }
  function dispatch(op: typeof actions[number], params: Record<string,unknown>) {
    if (action.busy || op !== "outcome" && action.disabled) return;
    const requestId = String(params.requestId);
    void action.run(async signal => {
      identify(requestId);
      edit(undefined);
      const response = await api.request<Receipt>(base + "/" + op, { signal, body: params, mutation: op !== "outcome" });
      if (!response || response.requestId !== requestId || !response.state ||
          params.id && response.id !== params.id || !Number.isFinite(response.remainingSeconds)) throw invalid();
      result(response);
      if (!active(response)) { identify(undefined); action.reset(); view.reload(); }
      if (response.state === "UNKNOWN") throw invalid();
      if (response.state === "REJECTED") throw new Error(tr(firewallText.theGatewayRejectedTheRule));
      if (op === "outcome") action.reset();
    }, op !== "outcome");
  }
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!editing || !writable) return;
    const values = new FormData(e.currentTarget);
    const confirmSeconds = Number(values.get("seconds"));
    const row: Record<string, unknown> = {};
    for (const [key, value] of values.entries()) {
      if (key === "seconds") continue;
      row[key] = ["first","last","inPort","outPort"].includes(key) ? Number(value) : String(value).trim();
    }
    const policy = editing === "ipv4" || editing === "ipv6";
    if (policy) row.allowIcmp = values.has("allowIcmp");
    if (editing === "nat" || editing === "portForward") row.masquerade = values.has("masquerade");
    if (!confirm(tr(firewallText.thisTrialMayInterruptConnectivityVerifyAccessBefore)
      + "\n" + editing + " · " + confirmSeconds + " s\n" + JSON.stringify(row))) return;
    dispatch("prepare", { requestId: operationId(), editId: data.editId, confirmSeconds,
      operation: policy ? "policy" : "append", section: editing, row });
  }
  function finish(op: "confirm" | "rollback") {
    if (!current?.id || !current.requestId || !current[op] || op === "confirm" && time <= 0) return;
    if (!confirm(op === "confirm" ? tr(firewallText.verifiedReconnectionKeepTheChange)
      : tr(firewallText.rollBackThisFirewallChange))) return;
    dispatch(op, { requestId: current.requestId, id: current.id });
  }
  const check = request ?? current?.requestId;
  const label = { input: tr(firewallText.inboundPorts), portForward: tr(commonText.portForwarding), nat: "NAT" };
  const policies = { inputPolicy: tr(firewallText.input), forwardPolicy: tr(firewallText.forward), outputPolicy: tr(firewallText.output) };
  const families = ["ipv4", "ipv6"] as const;
  return <section className="surface stack" data-dirty={!!editing || action.busy || !!(pending && check)}>
    <div className="controls"><h2>{tr(firewallText.firewall)}</h2>
      {data && <span>{tr(commonText.revision)} {data.revision}</span>}
      <Refresh reload={refresh} busy={action.busy}/></div>
    <Feedback {...view}/>{action.notice}
    {(current || request) && <div className="notice stack">
      <Details rows={[[tr(firewallText.request), check], [tr(firewallText.transaction), current?.id],
        [tr(commonText.state), current?.state ?? "UNKNOWN"], [tr(firewallText.timeToConfirm), pending ? time + " s" : "—"]]}/>
      <div className="controls">
        {check && (pending || request) && <button disabled={action.busy} onClick={() => dispatch("outcome",{requestId:check})}>
          {tr(firewallText.verifyOriginalRequest)}</button>}
        {current?.rollback && <button disabled={action.disabled} onClick={() => finish("rollback")}>{tr(commonText.rollBackNow)}</button>}
        {current?.confirm && time > 0 && <button disabled={action.disabled} className="primary" onClick={() => finish("confirm")}>
          {tr(commonText.keepChanges)}</button>}
      </div>
      {pending && <span>{tr(firewallText.theGatewayAttemptsRollbackOnTimeoutVerifyThe)}</span>}
    </div>}
    {data && (!data.projectable || !rules) && <p>{tr(firewallText.theseRulesCannotBeProjectedSafelyUseThe)}</p>}
    {rules && <>
      <List name={tr(firewallText.defaultPolicies)} columns={["IP", ...Object.values(policies), "ICMP", tr(commonText.actions)]}
        items={[...families]} itemKey={f=>f} row={f=>[f.toUpperCase(), rules[f].inputPolicy, rules[f].forwardPolicy,
          rules[f].outputPolicy ?? "—", rules[f].allowIcmp ? "✓" : "—", writable && !editing &&
            <button onClick={()=>edit(f)}>{tr(firewallText.editPolicy)}</button>]}/>
      {editing && writable && <form className="local-form" onSubmit={submit} key={editing}>
        {editing === "ipv4" || editing === "ipv6" ? <>
          <h3>{editing.toUpperCase()}</h3>
          {(["inputPolicy","forwardPolicy","outputPolicy"] as const).map(k =>
            (k !== "outputPolicy" || rules.schemaVersion === 4) && <label key={k}>{policies[k]}
              <select name={k} defaultValue={rules[editing][k]}><option>drop</option><option>accept</option></select></label>)}
          <label><input type="checkbox" name="allowIcmp" defaultChecked={rules[editing].allowIcmp}/> ICMP</label>
        </> : <>
          <h3>{label[editing]}</h3>
          <label>IP<select name="family"><option value="ipv4">IPv4</option><option value="ipv6">IPv6</option></select></label>
          <label>{tr(commonText.protocol)}<select name="protocol"><option>tcp</option><option>udp</option></select></label>
          <label>{tr(firewallText.sourceNetwork)}<input name="source" maxLength={128} required placeholder="CIDR"/></label>
          {editing === "input" ? <>
            <label>{tr(firewallText.firstPort)}<input name="first" type="number" min="1" max="65535" required/></label>
            <label>{tr(firewallText.lastPort)}<input name="last" type="number" min="1" max="65535" required/></label>
          </> : <>
            <label>{tr(firewallText.inboundInterface)}<input name="inputInterface" required maxLength={64}/></label>
            <label>{tr(firewallText.outboundInterface)}<input name="outputInterface" required maxLength={64}/></label>
            {editing === "nat" ? <label>{tr(firewallText.destinationNetwork)}<input name="destination" required maxLength={128}/></label> : <>
              <label>{tr(firewallText.destinationAddress)}<input name="address" required maxLength={128}/></label>
              <label>{tr(firewallText.inboundPort)}<input name="inPort" type="number" min="1" max="65535" required/></label>
              <label>{tr(firewallText.outboundPort)}<input name="outPort" type="number" min="1" max="65535" required/></label>
            </>}
            <label><input type="checkbox" name="masquerade"/>{tr(commonText.masquerade)}</label>
          </>}
        </>}
        <label>{tr(commonText.confirmationWindowSeconds)}
          <input name="seconds" type="number" min="30" max="300" defaultValue={90} required/></label>
        <div className="controls">
          <button className="primary">{tr(commonText.validateAndApplyTemporarily)}</button>
          <button type="button" onClick={()=>edit(undefined)}>{tr(commonText.cancel)}</button>
        </div>
      </form>}
      {(["input","portForward","nat"] as const).map(section => <div className="stack" key={section}>
        <div className="controls"><h3>{label[section]} · {rules[section].length}</h3>
          {writable && !editing && <button onClick={()=>edit(section)}>{tr(firewallText.add)} {label[section]}</button>}</div>
        <List items={rules[section].map((rule,index)=>({rule,index}))} name={label[section]} itemKey={({index})=>String(index)}
          columns={["IP",tr(commonText.protocol),tr(commonText.source),tr(firewallText.destination),tr(commonText.interface),tr(commonText.actions)]}
          row={({rule:r,index})=>[r.family, r.protocol ?? "—", [r.source, r.sourceMac, range(r.sourcePorts)].filter(Boolean).join(" · ") || "—",
            [r.destination, range(r.ports), r.inPort && (r.inPort+" → "+r.address+" / "+r.outPort), r.masquerade && "MASQUERADE"].filter(Boolean).join(" · ") || "—",
            [r.inputInterface, r.excludedInterface && "!"+r.excludedInterface, r.outputInterface].filter(Boolean).join(" → ") || "—",
            r.automatic ? tr(firewallText.automatic) : writable && !editing && <button onClick={()=>{
              if (confirm(tr(firewallText.temporarilyRemoveFor90SecondsThisMayDisconnect)+"\n"+JSON.stringify(r)))
                dispatch("prepare",{requestId:operationId(),editId:data.editId,confirmSeconds:90,section,operation:"remove",index});
            }}>{tr(commonText.detach)}</button>]}/>
      </div>)}
    </>}
  </section>;
}
