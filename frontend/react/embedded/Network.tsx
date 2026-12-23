// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { networkText } from "./i18n/network.ts";
import { useEffect, useState, type FormEvent } from "react";
import InterfaceTools from "./operations/Interfaces";
import NetworkSettings from "./operations/NetworkSettings";
import { Firewall } from "./Firewall";
import { RequestError, useResource, type LocalSession } from "./api";
import { tr, dateTime } from "./language";
import { useAction } from "./actions";
import { operationId } from "./operationId";
import { Details, Feedback, List, Page, Refresh } from "./ui";

type Props = { available?: (key:string) => boolean; api: LocalSession; admin: boolean; interfaces?: boolean; transactions?: boolean; firewall?: boolean };
type Interface = { id:string; interfaceName:string; hardwareAddress?:string; state:string; mtu:number; type:string };
type Config = { interface:string; addresses:string[]; nameservers:string[]; dhcp4:boolean; mtu:number;
  routes:{ to:string; via?:string; metric?:number }[] };
type Entry = { interface?:string; writable:boolean; config?:Config };
type Transaction = { id:string; state:string; deadlineUnixMs?:number; confirmationToken?:string };
type View = { schemaVersion:number; revision:number; sourceDigest:string; configurations:Entry[]; transaction?:Transaction; writeEnabled?:boolean };
const base = "networkConfiguration/v1/transactions";
const validReceipt = (r?: Transaction) => !!r && typeof r.id === "string" && /^[A-Za-z0-9_-]{1,128}$/.test(r.id)
  && ["PREPARED","APPLYING","WAIT_CONFIRM","CONFIRMING","COMMITTED","ROLLING_BACK","ROLLED_BACK","RECOVERY_REQUIRED"].includes(r.state)
  && (r.state !== "WAIT_CONFIRM" || Number.isSafeInteger(r.deadlineUnixMs));
const waiting = (row?:Transaction) => row && !["COMMITTED","ROLLED_BACK"].includes(row.state);
const split = (raw:string) => raw.trim().split(/[\s,]+/).filter(Boolean);

export function Network(props: Props) {
  return <Page title={tr(commonText.networkFirewall)}>
    {props.interfaces && <Interfaces api={props.api}/>}
    {props.available?.("networkTools") && <InterfaceTools api={props.api}/>}
    {props.available && <NetworkSettings api={props.api} available={props.available}/>}
    {props.transactions && <Transactions {...props}/>}
    {props.admin && props.firewall && <Firewall api={props.api}/>}
  </Page>;
}
function Interfaces({api}: { api: LocalSession }) {
  const data = useResource("interfaces",signal => api.request<{interfaces:Interface[]}>("networkStatus/v1/status",{signal}));
  return <section className="surface stack">
    <div className="controls"><h2>{tr(networkText.currentStatus)}</h2><Refresh reload={data.reload}/></div>
    <Feedback {...data}/>
    {data.data && <List name={tr(networkText.interfaces)} items={data.data.interfaces} itemKey={row => row.id}
      columns={[tr(commonText.interface),tr(commonText.type),"MAC","MTU",tr(commonText.state)]}
      row={row => [row.interfaceName || row.id,row.type,row.hardwareAddress ?? "—",row.mtu,row.state]}/>}
  </section>;
}

function Transactions({api,admin}:Props) {
  const view = useResource("view",signal => api.request<View>(base+"/view",{signal}));
  const [editing, select] = useState<Config>();
  const [request, identify] = useState<string>();
  const [receipt, store] = useState<Transaction>();
  const [now,tick] = useState(() => api.gatewayTime());
  const action = useAction();
  const data = view.data;
  const current = receipt ?? data?.transaction;
  const pending = waiting(current);
  const deadline = current?.deadlineUnixMs;
  const remaining = deadline ? Math.max(0,Math.ceil((deadline-now)/1000)) : 0;
  useEffect(() => {
    if (!pending || !deadline) return;
    tick(api.gatewayTime());
    const timer = window.setInterval(() => tick(api.gatewayTime()),1000);
    return () => window.clearInterval(timer);
  },[api,pending,deadline]);
  const writable = admin && data?.schemaVersion === 1 && data.writeEnabled !== false && Number.isSafeInteger(data.revision)
    && /^[0-9a-f]{64}$/.test(data.sourceDigest) && !pending && !waiting(data.transaction);
  const refresh = () => { if (!editing || confirm(tr(commonText.discardThisDraft))) { select(undefined); view.reload(); } };
  const mismatch = () => new RequestError("OUTCOME_UNKNOWN", tr(networkText.noMatchingReceiptCheckTheOriginalTransactionDo));
  async function check(signal:AbortSignal) {
    if (!current || !validReceipt(current)) throw mismatch();
    const row = await api.request<Transaction>(base+"/"+current.id,{signal});
    if (!validReceipt(row) || row.id !== current.id) throw mismatch();
    store({...row,confirmationToken:row.state === "WAIT_CONFIRM" ? receipt?.confirmationToken : undefined});
    if (!waiting(row)) { action.reset(); view.reload(); }
  }
  function prepare(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!data || !editing || !writable || action.disabled) return;
    const values = new FormData(event.currentTarget);
    const config = {...editing,dhcp4:values.has("dhcp4"),mtu:Number(values.get("mtu")),
      addresses:split(String(values.get("addresses"))),nameservers:split(String(values.get("nameservers")))};
    const confirmSeconds = Number(values.get("seconds"));
    if (!config.dhcp4 && !config.addresses.length) {
      void action.run(async () => { throw new Error(tr(networkText.setAStaticAddressOrEnableDhcp)); },false);
      return;
    }
    if (!confirm(tr(networkText.thisTrialMayDisconnectYouVerifyConnectivityAnd)+"\n"+
      config.interface+" · "+(config.dhcp4 ? "DHCP" : config.addresses.join(", "))+" · "+confirmSeconds+" s")) return;
    const requestId = operationId();
    void action.run(async signal => {
      identify(requestId); store(undefined); select(undefined);
      const result = await api.request<Transaction>(base,{signal,body:{requestId,change:{
        expectedRevision:data.revision,sourceDigest:data.sourceDigest,confirmSeconds,config
      }}});
      if (!validReceipt(result) || result.state === "WAIT_CONFIRM" && (typeof result.confirmationToken !== "string" || !result.confirmationToken)) throw mismatch();
      tick(api.gatewayTime()); store(result);
      view.reload();
    });
  }
  function finish(operation:"confirm"|"rollback") {
    if (!receipt || !receipt.confirmationToken || !validReceipt(receipt) || receipt.state !== "WAIT_CONFIRM"
        || !receipt.deadlineUnixMs || receipt.deadlineUnixMs <= api.gatewayTime()) return;
    if (!confirm(operation === "confirm" ? tr(networkText.connectivityVerifiedKeepTheChange) :
      tr(networkText.rollBackThisChangeNow))) return;
    void action.run(async signal => {
      const {id,confirmationToken} = receipt;
      store({...receipt,confirmationToken:undefined});
      const result = await api.request<Transaction>(base+"/"+id+"/"+operation,{signal,body:{confirmationToken}});
      if (!validReceipt(result) || result.id !== id || result.state === "WAIT_CONFIRM") throw mismatch();
      store({...result,confirmationToken:undefined}); view.reload();
    });
  }
  return <section className="surface stack" data-dirty={!!editing || action.busy || !!(pending && receipt?.confirmationToken)}>
    <div className="controls"><h2>{tr(networkText.networkTransactions)}</h2>
      <Refresh reload={refresh} busy={action.busy}/></div>
    {request && <p>{tr(networkText.requestId)} · <code>{request}</code></p>}
    {action.notice}
    {current && <div className="stack notice">
      <Details rows={[["ID",current.id],[tr(networkText.transactionState),current.state],
        [tr(networkText.confirmBy),pending && deadline ? dateTime(deadline)+" · "+remaining+" s" : "—"]]}/>
      <div className="controls"><button disabled={action.busy} onClick={() => action.run(check,false)}>{tr(networkText.checkTransaction)}</button>
        {admin && receipt?.confirmationToken && current.state === "WAIT_CONFIRM" && remaining > 0 &&
          <><button disabled={action.disabled} onClick={() => finish("rollback")}>{tr(commonText.rollBackNow)}</button>
          <button disabled={action.disabled} className="primary" onClick={() => finish("confirm")}>{tr(commonText.keepChanges)}</button></>}
      </div>
      {pending && <p>{tr(networkText.theTokenStaysOnThisPageOnlyIf)}</p>}
    </div>}
    <Feedback {...view}/>
    {data && <>
      <List items={data.configurations ?? []} name={tr(networkText.managedInterfaces)} itemKey={row => row.config?.interface || row.interface!}
        columns={[tr(commonText.interface),tr(commonText.addresses),"DNS","MTU",tr(commonText.actions)]}
        row={row => [row.config?.interface ?? row.interface,
          (row.config?.dhcp4 ? "DHCP " : "")+(row.config?.addresses?.join(", ") || ""),row.config?.nameservers?.join(", "),
          row.config?.mtu,writable && row.writable === true && row.config && <button disabled={!!editing || action.disabled}
            onClick={() => select(row.config)}>{tr(commonText.edit)}</button>]}/>
      {editing && writable && <form className="local-form" onSubmit={prepare}>
        <h3>{editing.interface} · {tr(commonText.revision)} {data.revision}</h3>
        <label><input name="dhcp4" type="checkbox" defaultChecked={editing.dhcp4}/> DHCPv4</label>
        <label>{tr(networkText.addressesWithPrefixCommaSeparated)}
          <input name="addresses" defaultValue={editing.addresses.join(", ")} maxLength={2048}/></label>
        <label>DNS<input name="nameservers" defaultValue={editing.nameservers.join(", ")} maxLength={512}/></label>
        <label>MTU<input name="mtu" type="number" defaultValue={editing.mtu} min={1} max={65535} required/></label>
        <label>{tr(commonText.confirmationWindowSeconds)}
          <input name="seconds" type="number" min={30} max={300} defaultValue={90} required/></label>
        <div className="controls"><button className="primary" disabled={action.disabled}>{tr(commonText.validateAndApplyTemporarily)}</button>
          <button type="button" onClick={() => select(undefined)}>{tr(commonText.cancel)}</button></div>
      </form>}
    </>}
  </section>;
}
