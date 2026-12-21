// SPDX-License-Identifier: EPL-2.0
import { commonText } from "../i18n/common.ts";
import { networkText } from "../i18n/network.ts";
import { useState, type FormEvent } from "react";
import { useAction } from "../actions";
import { type LocalSession, useResource } from "../api";
import { tr } from "../language";
import { Details, Feedback, List, Refresh, Search } from "../ui";

type Props = { api: LocalSession };
type Addresses = { addresses:string[]; gateway?:string; dns:string[] };
type Channel = { channel:number; frequency:number; disabled?:boolean; passive?:boolean; radar?:boolean; attenuation?:number };
type Ap = { ssid:string; mac:string; quality:number; strength:number; mode:string; channel?:Channel; wpa:string[]; rsn:string[]; flags:string[] };
type Lease = { address:string; hardware:string; hostname:string };
type Device = {
  id:string; name:string; mac:string; state:string; type:string; mtu:number; virtual:boolean; autoConnect:boolean; driver:string;
  driverVersion:string; firmware:string; administration:boolean; link?:boolean; parent?:string; vlan?:number;
  ipv4?:Addresses; ipv6?:Addresses; mode?:string; country?:string; capabilities?:string[]; accessPoints?:Ap[];
  active?:Ap; channels?:Channel[]; ac?:boolean; model?:string; manufacturer?:string; hardware?:string; software?:string;
  port?:string; power?:string; registered?:string; connection?:string; operator?:string; technologies?:string[]; bands?:string[];
  quality?:number; strength?:number; gps?:boolean; locked?:boolean;
  sims?:{ active:boolean; primary:boolean; operator:string; operatorId:string; type:string }[];
  bearers?:{ name:string; apn:string; connected:boolean; ipTypes:string[]; rx:number; tx:number }[];
};

const base = "local/v1/interfaces";
const yn = (value?:boolean) => value == null ? "—" : value ? tr(commonText.yes) : tr(commonText.no);
const list = (values?:string[]) => values?.join(" · ") || "—";

export default function InterfaceTools({api}:Props) {
  const devices = useResource(base,signal => api.request<string[]>(base,{signal}));
  const [current, select] = useState("");
  const id = devices.data?.includes(current) ? current : devices.data?.[0];
  return <section className="surface stack">
    <div className="controls">
      <h2>{tr(networkText.interfaceDetails)}</h2>
      {id && <select aria-label={tr(networkText.selectAdapter)} value={id} onChange={e=>select(e.target.value)}>
        {devices.data!.map(item=><option key={item}>{item}</option>)}
      </select>}
      <Refresh reload={devices.reload}/>
    </div>
    <Feedback {...devices}/>
    {devices.data && !id && <p>{tr(networkText.theNetworkServiceReportsNoInterfaces)}</p>}
    {id && <InterfaceView key={id} api={api} id={id}/>}
  </section>;
}

function InterfaceView({api,id}:Props & { id:string }) {
  const [scan,rescan] = useState(0);
  const view = useResource(id+":"+scan,signal => api.request<Device>(base+"/detail?id="+encodeURIComponent(id)+"&refresh="+(scan>0),{signal}));
  const d = view.data;
  const [show,leases] = useState(false);
  const action = useAction();
  function send(event?:FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    if (!d || !d.administration || action.disabled) return;
    const input = event && new FormData(event.currentTarget);
    if (!confirm(tr(networkText.thisCanInterruptConnectivityContinue)+"\n"+d.name)) return;
    const adapter = {id,name:d.name,mac:d.mac};
    event?.currentTarget.reset();
    void action.run(async signal=>{
      if (input) {
        const result = await api.request<{verified:boolean}>(base+"/verify",{signal,body:{...adapter,
          ssid:input.get("ssid"),security:input.get("security"),passphrase:input.get("passphrase")}});
        if (result.verified !== true) throw new Error(tr(networkText.credentialCheckFailed));
        return tr(networkText.credentialsVerified);
      }
      await api.request(base+"/renew",{signal,body:adapter});
      leases(false);
      rescan(n=>n+1);
      return tr(networkText.renewalRequestedCheckTheAddress);
    });
  }
  return <>
    <Feedback {...view}/>
    {action.notice}
    {d && <>
      <div className="controls"><h3>{d.name} · {d.type} · {d.state}</h3>
        <button onClick={()=>rescan(n=>n+1)} disabled={action.busy}>{tr(networkText.rescan)}</button>
        {d.administration && <>
          <button onClick={()=>leases(!show)} aria-expanded={show}>{tr(networkText.dhcpLeases)}</button>
          <button disabled={action.disabled} onClick={()=>send()}>{tr(networkText.renewDhcpLease)}</button>
        </>}
      </div>
      <Details rows={[
        ["MAC",d.mac],["MTU",d.mtu],[tr(networkText.driver),[d.driver,d.driverVersion].filter(v=>v&&v!=="N/A").join(" ")],
        [tr(commonText.firmware),d.firmware],[tr(networkText.autoConnect),yn(d.autoConnect)],[tr(networkText.virtual),yn(d.virtual)]
      ]}/>
      {d.link != null && <Details rows={[[tr(networkText.linkUp),yn(d.link)]]}/>}
      {d.vlan != null && <Details rows={[["VLAN",d.vlan],[tr(networkText.parent),d.parent]]}/>}
      {(["ipv4","ipv6"] as const).map(key=>d[key] && <Details key={key} rows={[
        [key==="ipv4"?"IPv4":"IPv6",list(d[key].addresses)],[tr(commonText.gateway),d[key].gateway],["DNS",list(d[key].dns)]
      ]}/>)}
      {show && d.administration && <Leases api={api} id={id}/>}
      {d.channels && <Wireless device={d}/>}
      {d.sims && <Mobile device={d}/>}
      {!d.administration && <small>{tr(networkText.thisBackendOffersNoStandaloneDhcpOrWi)}</small>}
      {d.channels && d.administration && <details>
        <summary>{tr(networkText.checkWiFiCredentials)}</summary>
        <form className="controls" autoComplete="off" onSubmit={send}>
          <label>SSID<input name="ssid" required maxLength={32}/></label>
          <label>{tr(networkText.security)}<select name="security"><option>WPA2</option><option>WPA3</option>
            <option value="WPA2_WPA3">WPA2 / WPA3</option></select></label>
          <label>{tr(networkText.wiFiPassphrase)}<input type="password" name="passphrase" autoComplete="new-password" required maxLength={64}/></label>
          <button disabled={action.disabled}>{tr(networkText.verify)}</button>
        </form>
      </details>}
    </>}
  </>;
}

function Leases({api,id}:Props & {id:string}) {
  const leases = useResource(id,signal=>api.request<Lease[]>(base+"/leases?id="+encodeURIComponent(id),{signal}));
  return <><Feedback {...leases}/>{leases.data && <List name="DHCP" items={leases.data} itemKey={l=>l.address+"-"+l.hardware}
    columns={["IP","MAC",tr(networkText.host)]} row={l=>[l.address,l.hardware,l.hostname]}/>}</>;
}

function Wireless({device:d}:{device:Device}) {
  const [filter,search] = useState("");
  const [band,select] = useState("");
  const visible = (f?:number) => !band || !f || band===(f<2501?"2":f<5925?"5":"6");
  return <>
    <h3>Wi-Fi · {d.mode}</h3>
    <Details rows={[[tr(networkText.country),d.country],["802.11ac",yn(d.ac)],
      [tr(networkText.connectedAp),d.active?.ssid],[tr(networkText.capabilities),list(d.capabilities)]]}/>
    <div className="controls">
      <Search label={tr(networkText.findAccessPoints)} value={filter} onChange={search}/>
      <select aria-label={tr(networkText.band)} value={band} onChange={e=>select(e.target.value)}>
        <option value="">{tr(networkText.allBands)}</option><option value="2">2.4 GHz</option><option value="5">5 GHz</option><option value="6">6 GHz</option>
      </select>
    </div>
    <List name={tr(networkText.accessPoints)} items={(d.accessPoints??[]).filter(a=>visible(a.channel?.frequency)
        && (a.ssid+" "+a.mac).toLowerCase().includes(filter.trim().toLowerCase()))} itemKey={a=>a.mac+"-"+a.ssid}
      columns={["SSID","BSSID",tr(networkText.channel),"MHz",tr(networkText.quality),"dBm","WPA / RSN"]}
      row={a=>[a.ssid||"—",a.mac,a.channel?.channel,a.channel?.frequency,a.quality+"%",a.strength,list([...new Set([...a.wpa,...a.rsn,...a.flags])])]}/>
    <details><summary>{tr(networkText.channelsAndFrequencies)}</summary>
      <List name={tr(networkText.supportedChannels)} items={d.channels!.filter(c=>visible(c.frequency))} itemKey={c=>c.channel+"-"+c.frequency}
        columns={[tr(networkText.channel),"MHz",tr(networkText.disabled),tr(networkText.passiveOnly),tr(networkText.radarDetection),tr(networkText.attenuation)]}
        row={c=>[c.channel,c.frequency,yn(c.disabled),yn(c.passive),yn(c.radar),c.attenuation??"—"]}/>
    </details>
  </>;
}

function Mobile({device:d}:{device:Device}) {
  return <>
    <h3>{tr(networkText.cellularNetwork)}</h3>
    <Details rows={[[tr(networkText.manufacturer),d.manufacturer],[tr(commonText.model),d.model],
      [tr(networkText.softwareHardware),[d.software,d.hardware].join(" / ")],[tr(networkText.primaryPort),d.port],
      [tr(networkText.power),d.power],[tr(commonText.connection),d.connection],[tr(networkText.operator),d.operator],
      [tr(networkText.registration),d.registered],[tr(networkText.technologies),list(d.technologies)],
      [tr(networkText.signal),d.quality+"% · "+d.strength+" dBm"],[tr(networkText.bands),list(d.bands)],["GPS",yn(d.gps)],
      [tr(networkText.simLocked),yn(d.locked)]]}/>
    {!!d.sims?.length && <List name="SIM" items={d.sims!.map((s,i)=>({...s,i}))} itemKey={s=>String(s.i)}
      columns={["SIM",tr(networkText.operator),"ID",tr(networkText.primary),tr(networkText.active)]}
      row={s=>[s.type,s.operator,s.operatorId,yn(s.primary),yn(s.active)]}/> }
    {!!d.bearers?.length && <List name={tr(networkText.bearers)} items={d.bearers??[]} itemKey={b=>b.name}
      columns={[tr(networkText.bearer),"APN",tr(networkText.connected),"IP","RX (B)","TX (B)"]}
      row={b=>[b.name,b.apn,yn(b.connected),list(b.ipTypes),b.rx,b.tx]}/> }
  </>;
}
