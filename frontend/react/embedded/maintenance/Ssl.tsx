// SPDX-License-Identifier: EPL-2.0
import { certificatesText } from "../i18n/certificates.ts";
import { commonText } from "../i18n/common.ts";
import { useState } from "react";
import { type LocalSession, useResource } from "../api";
import { ChangeReview, Launch, ReceiptLookup, type ChangeRequest } from "../ChangeReview";
import { tr } from "../language";
import { Empty, Feedback, Icon, Page, Refresh, Search } from "../ui";

const KEY = "KeystoreService.target", TRUST = "TruststoreKeystoreService.target";
const PROTOCOL = "ssl.default.protocol", CIPHERS = "ssl.default.cipherSuites", HOST = "ssl.hostname.verification";
const CHECK = "ssl.revocation.check.enabled", MODE = "ssl.revocation.mode", SOFT = "ssl.revocation.soft.fail";
const unbound = "(kura.service.pid=changeme)";
type Settings = Record<typeof KEY | typeof TRUST | typeof PROTOCOL | typeof CIPHERS | typeof MODE, string> &
  Record<typeof HOST | typeof CHECK | typeof SOFT, boolean>;
type Catalog = { defaults: Settings; choices: {
  factories: string[]; instances: string[]; stores: Record<string,string>; protocols: string[]; ciphers: string[]; enabled?: Record<string,string[]>;
} };
type Instance = { pid: string; factory: string; revision: string; values: Settings };
type Props = { api: LocalSession; logs: boolean; data: Catalog; reload: (pid?: string) => void; select: (pid: string | null) => void };
const names = () => ({
  [KEY]: tr(certificatesText.clientKeystore), [TRUST]: tr(certificatesText.truststore),
  [PROTOCOL]: tr(certificatesText.defaultProtocol), [CIPHERS]: tr(certificatesText.cipherSuites),
  [HOST]: tr(certificatesText.verifyHostname), [CHECK]: tr(certificatesText.checkCertificateRevocation),
  [MODE]: tr(certificatesText.method), [SOFT]: tr(certificatesText.tolerateTemporaryCheckFailures),
});
const discard = () => !document.querySelector("[data-ssl][data-dirty=true]") ||
  window.confirm(tr(certificatesText.discardUnsavedSslChanges));
const suites = (value: string) => value.split(",").map(v => v.trim()).filter(Boolean);
const sameStore = () => tr(certificatesText.useClientKeystore);
const systemSuites = () => tr(certificatesText.useJvmDefaults);

function Form({ api, logs, data, current, reload, select }: Props & { current?: Instance }) {
  const { choices, defaults } = data;
  const [pid, rename] = useState(current?.pid ?? "");
  const [factory, choose] = useState(current?.factory ?? choices.factories[0]);
  const initial = current?.values ?? { ...defaults, [KEY]: Object.keys(choices.stores)
    .find(id => choices.stores[id] === "SSLKeystore") ?? "" };
  const [values, set] = useState(initial);
  const [query, search] = useState("");
  const [request, review] = useState<ChangeRequest>();
  const [waiting, wait] = useState(false);
  const labels = names();
  const fields = Object.keys(labels) as (keyof Settings)[];
  const changed = fields.filter(field => !current || current.values[field] !== values[field]);
  const dirty = current ? changed.length > 0 : !!pid || fields.some(field => initial[field] !== values[field]);
  const modify = (key: keyof Settings, value: string | boolean) => set(previous => ({ ...previous, [key]: value }));
  const selected = suites(values[CIPHERS]);
  const available = Array.from(new Set([...selected,...choices.ciphers]));
  const enabled = choices.enabled?.[values[PROTOCOL]];
  const incompatible = enabled && selected.length > 0 && !selected.some(s => enabled.includes(s))
    && (changed.includes(CIPHERS) || changed.includes(PROTOCOL));
  const ready = current || pid.trim() && factory && choices.stores[values[KEY]] && !choices.instances.includes(pid.trim());
  const deleting = (request?.body as { action: string } | undefined)?.action === "delete";
  const modes: Record<string, string> = {
    PREFER_OCSP: tr(certificatesText.preferOcsp), PREFER_CRL: tr(certificatesText.preferCrl), CRL_ONLY: tr(certificatesText.crlOnly),
  };
  function present(key: keyof Settings, value: string | boolean) {
    if (typeof value === "boolean") return value ? tr(certificatesText.on) : tr(certificatesText.off);
    if (key === TRUST && value === unbound) return sameStore();
    if (key === KEY || key === TRUST) return choices.stores[value] ?? value;
    if (key === MODE) return modes[value] ?? value;
    if (key === CIPHERS) return suites(value).join(", ") || systemSuites();
    return value || "—";
  }
  function preview(remove = false) {
    const label = remove ? tr(certificatesText.deleteSslInstance) : current ?
      tr(certificatesText.editSslSettings) : tr(certificatesText.createSslInstance);
    review({ path:"local/v1/ssl/change", label: label + " · " + pid.trim(), body: {
      action: remove ? "delete" : current ? "update" : "create", pid: pid.trim(), factory,
      revision: current?.revision, values: remove ? undefined : values,
    } });
  }
  const menu = (key: typeof KEY | typeof TRUST | typeof PROTOCOL | typeof MODE, options: string[], disabled = false) =>
    <label className="maint-field">{labels[key]}
      <select disabled={disabled} value={values[key]} onChange={e => modify(key,e.target.value)}>
        {!options.includes(values[key]) && <option value={values[key]} disabled>
          {values[key] ? present(key,values[key]) : tr(certificatesText.select)}</option>}
        {options.map(s => <option key={s} value={s}>{present(key,s)}</option>)}
      </select>
    </label>;
  const check = (key: typeof HOST | typeof CHECK | typeof SOFT, disabled = false) =>
    <label className="maint-check"><input type="checkbox" disabled={disabled} checked={values[key]}
      onChange={e => modify(key,e.target.checked)}/>{labels[key]}</label>;
  return <section data-ssl="" data-dirty={dirty} className="surface ssl-form">
    <div className="maint-heading">
      <h2><Icon name="ssl" size={21}/>{current?.pid ?? tr(certificatesText.createSslInstance)}</h2>
      {current && choices.factories.includes(factory) &&
        <button type="button" className="with-icon quiet ssl-delete" disabled={dirty} onClick={() => preview(true)}>
          <Icon name="remove" size={16}/>{tr(commonText.deleteInstance)}</button>}
    </div>
    {!current && <div className="maint-grid">
      <label className="maint-field">{tr(commonText.instancePid)}
        <input value={pid} maxLength={128} placeholder="Factory-TLS" onChange={e => rename(e.target.value)}/>
        {choices.instances.includes(pid.trim()) && <small role="alert">{tr(certificatesText.pidAlreadyExists)}</small>}
      </label>
      <label className="maint-field">{tr(certificatesText.serviceFactory)}
        <select value={factory} onChange={e => choose(e.target.value)} disabled={choices.factories.length < 2}>
          {choices.factories.map(f => <option key={f}>{f}</option>)}</select>
      </label>
    </div>}
    <div className="maint-grid">
      {menu(KEY,Object.keys(choices.stores))}
      {menu(TRUST,[unbound,...Object.keys(choices.stores).filter(s => s !== unbound)])}
      {menu(PROTOCOL,choices.protocols)}
      {check(HOST)}
    </div>
    {!values[HOST] && <p className="maint-warning">{tr(certificatesText.withoutHostnameVerificationACertificateForADifferent)}</p>}
    <div className="ssl-revocation">
      {check(CHECK)}
      <div className="maint-grid">
        {menu(MODE,Object.keys(modes),!values[CHECK])}
        {check(SOFT,!values[CHECK])}
      </div>
      {values[CHECK] && values[SOFT] && <p className="maint-warning">{tr(certificatesText.theConnectionMayProceedIfRevocationInformationCannot)}</p>}
    </div>
    {incompatible && <div role="alert" className="maint-warning">{tr(certificatesText.noSelectedSuiteIsEnabledForThisProtocol)}</div>}
    <details className="ssl-ciphers">
      <summary>{labels[CIPHERS]} <span>{selected.length ? tr(certificatesText.selected) + selected.length : systemSuites()}</span></summary>
      <div className="controls">
        <Search label={tr(certificatesText.searchCipherSuites)} value={query} onChange={search}/>
        <button type="button" disabled={!selected.length} onClick={() => modify(CIPHERS,"")}>{tr(certificatesText.useDefaults)}</button>
      </div>
      <div className="ssl-options">
        {available.filter(s => s.toLowerCase().includes(query.toLowerCase().trim())).map(s =>
          <label key={s} className="maint-check">
            <input type="checkbox" checked={selected.includes(s)} onChange={e =>
              modify(CIPHERS,(e.target.checked ? [...selected,s] : selected.filter(c => c !== s)).join(","))}/>
            {s}{!choices.ciphers.includes(s) ? tr(certificatesText.legacy) :
              enabled && !enabled.includes(s) && tr(certificatesText.notEnabledForThisProtocol)}</label>)}
      </div>
    </details>
    <div className="maint-submit">
      <span>{current ? dirty ? tr(certificatesText.changed) + changed.length + tr(certificatesText.fields) :
        tr(certificatesText.matchesGatewaySettings) : tr(certificatesText.chooseAUniqueInstancePid)}</span>
      <button type="button" disabled={current && !dirty} onClick={() => {
        if (current) set(current.values); else select(choices.instances[0] ?? "");
      }}>{current ? tr(certificatesText.revert) : tr(commonText.cancel)}</button>
      <button type="button" className="primary" disabled={!ready || !changed.length || waiting || incompatible} onClick={() => preview()}>
        {tr(commonText.previewChanges)}</button>
    </div>
    {request && <ChangeReview api={api} logs={logs} initial={request} title={request.label} close={() => review(undefined)}
      reload={id => { wait(true); reload(deleting ? undefined : id); }}
      selection={() => <>
        <div className="maint-warning">{deleting ?
          tr(certificatesText.deletingThisInstanceMayInterruptConnectionsCheckIts) :
          tr(certificatesText.connectionsUsingThisConfigurationMayReconnect)}</div>
        {!deleting && <dl className="ssl-diff">
          {changed.map(key => <div key={key}><dt>{labels[key]}</dt><dd>
            {current && <><del>{present(key,current.values[key])}</del>{" → "}</>}
            <strong>{present(key,values[key])}</strong></dd></div>)}
        </dl>}
      </>}>{task => !task.busy && <button type="button" onClick={task.close}>{tr(commonText.back)}</button>}</ChangeReview>}
  </section>;
}

function Existing({ pid, ...props }: Props & { pid: string }) {
  const result = useResource(pid,signal => props.api.request<Instance>(
    "local/v1/ssl/configuration?pid=" + encodeURIComponent(pid), { signal }));
  return result.data ? <Form {...props} current={result.data}/> : <Feedback {...result}/>;
}

export default function Ssl({ api, logs }: { api: LocalSession; logs: boolean }) {
  const [pick, set] = useState<string | null>();
  const [pending, waitFor] = useState<string>();
  const result = useResource("ssl:" + pending,async signal => {
    const read = () => api.request<Catalog>("local/v1/ssl/catalog",{ signal });
    let data = await read();
    for (let i = 0; i < 5 && pending && !data.choices.instances.includes(pending); i++) {
      await new Promise(resolve => setTimeout(resolve,400));
      signal.throwIfAborted();
      data = await read();
    }
    return data;
  });
  const choices = result.data?.choices;
  const instances = choices?.instances ?? [];
  const pid = pick === null ? null : pick && instances.includes(pick) ? pick : instances[0];
  function select(id: string | null) { if (discard()) { waitFor(undefined); set(id || (id === null ? null : undefined)); } }
  function reload(id?: string) { set(id); waitFor(id); result.reload(); }
  const props = result.data && { api, logs, data:result.data, reload, select };
  return <Page title={tr(commonText.sslManagement)}
    description={tr(certificatesText.manageKeystoresTlsProtocolsAndCertificateChecksFor)}
    tools={<>
      <Launch icon="clock" label={tr(commonText.operationReceipt)}>{close => <ReceiptLookup api={api} close={close}/>}</Launch>
      <Refresh reload={() => { if (discard()) result.reload(); }}/>
      <button className="primary with-icon" disabled={!choices?.factories.length || pid === null} onClick={() => select(null)}>
        <Icon name="plus"/>{tr(certificatesText.newInstance)}</button>
    </>}>
    <Feedback {...result}/>
    {props && <>
      {pending && !instances.includes(pending) && <p className="maint-warning" role="status">
        {tr(certificatesText.settingsCommittedRefreshOnceTheServiceRegisters)} {pending}</p>}
      <div className="ssl-layout">
        <div className="surface ssl-list">
          <h2>{tr(certificatesText.sslInstances)} <span>{instances.length}</span></h2>
          {instances.map(id => <button key={id} type="button" aria-pressed={id === pid} onClick={() => { if (id !== pid) select(id); }}>
            <Icon name="lock" size={16}/><span title={id}>{id === "org.eclipse.kura.ssl.SslManagerService"
              ? tr(certificatesText.defaultSslInstance) : id}</span></button>)}
          {!instances.length && <Empty>{tr(certificatesText.noInstances)}</Empty>}
        </div>
        {pid === null ? <Form {...props}/> : pid && <Existing key={pid} pid={pid} {...props}/>}
      </div>
    </>}
  </Page>;
}
