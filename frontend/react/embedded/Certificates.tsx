// SPDX-License-Identifier: EPL-2.0
import { certificatesText } from "./i18n/certificates.ts";
import { commonText } from "./i18n/common.ts";
import { StoreSettings } from "./operations/StoreSettings";
import { useState, type FormEvent } from "react";
import { type LocalSession, useResource } from "./api";
import { dateTime, tr } from "./language";
import { completed, download, fileFrom, useAction } from "./actions";
import { Details, Empty, Feedback, List, Page, Refresh } from "./ui";

type Store = { keystoreServicePid: string; type: string; size: number };
type Entry = {
  keystoreServicePid: string; alias: string; type: string; algorithm: string; size: number;
  certificate?: string; certificateChain?: string[]; subjectDN?: string; issuer?: string; startDate?: number; expirationDate?: number;
};
type Kind = "certificate" | "privatekey" | "keypair" | "csr" | "chain";
type Form = { kind: Kind; existing?: Entry };
const storesPath = "keystores/v2";
const entries = storesPath + "/entries";
function certificates(text: string, cap: number) {
  const pattern = /-----BEGIN CERTIFICATE-----[A-Za-z0-9+/=\s]+?-----END CERTIFICATE-----/g;
  const list = text.match(pattern) ?? [];
  if (list.length === 0 || list.length > cap || text.replace(pattern, "").trim())
    throw new Error(tr(certificatesText.selectAValidPemCertificateFile));
  return list;
}

export function Certificates({ api, admin, configure }: { api: LocalSession; admin: boolean; configure?: boolean }) {
  const [settings, showSettings] = useState(false);
  const canConfigure = admin && configure;
  const switchTo = (on: boolean) => {
    if (on === settings || (document.querySelector("[data-dirty=true]") &&
      !confirm(tr(certificatesText.discardUnsavedEditsAndSwitchViews)))) return;
    showSettings(on);
  };
  return <Page title={tr(commonText.keystoresCertificates)}>
    {canConfigure && <div className="local-tabs ops-tabs">
      <button aria-pressed={!settings} onClick={()=>switchTo(false)}>{tr(certificatesText.certificatesKeys)}</button>
      <button aria-pressed={settings} onClick={()=>switchTo(true)}>{tr(commonText.keystoreServices)}</button>
    </div>}
    {canConfigure && settings ? <StoreSettings api={api}/> : <StoreList api={api} admin={admin}/>}
  </Page>;
}

function StoreList({api,admin}:{api:LocalSession;admin:boolean}) {
  const stores = useResource("stores", signal => api.request<Store[]>(storesPath, { signal }));
  const [pid, select] = useState("");
  const id = stores.data?.find(store => store.keystoreServicePid === pid)?.keystoreServicePid ??
    stores.data?.[0]?.keystoreServicePid;
  const store = stores.data?.find(item => item.keystoreServicePid === id);
  return <>
    <Feedback {...stores}/>
    {stores.data?.length === 0 && <Empty>{tr(certificatesText.noRegisteredKeystores)}</Empty>}
    {id && <section className="surface stack">
      <div className="controls">
        <label>{tr(certificatesText.keystore)}　<select value={id} onChange={e => {
          if (!document.querySelector("[data-dirty=true]") || confirm(tr(certificatesText.discardTheseChanges)))
            select(e.target.value);
        }}>{stores.data?.map(k => <option key={k.keystoreServicePid}>{k.keystoreServicePid}</option>)}</select></label>
        <span className="tag">{store?.type}</span>
      </div>
      <StoreEntries key={id} api={api} id={id} admin={admin}/>
    </section>}
  </>;
}

function StoreEntries({ api, id, admin }: { api: LocalSession; id: string; admin: boolean }) {
  const list = useResource(id, signal => api.request<Entry[]>(entries + "?" +
    new URLSearchParams({ keystoreServicePid: id }), { signal }));
  const [form, edit] = useState<Form>();
  const [detail, inspect] = useState<Entry>();
  const [dirty, mark] = useState(false);
  const action = useAction();
  const titles = {
    certificate: tr(certificatesText.importTrustedCertificate),
    keypair: tr(certificatesText.generateKeyPair),
    privatekey: tr(certificatesText.importPrivateKeyChain),
    csr: tr(certificatesText.downloadCsr),
    chain: tr(certificatesText.updateCertificateChain),
  };
  const creating: Kind[] = ["certificate","keypair","privatekey"];
  const change = (value?: Form) => { edit(value); mark(false); inspect(undefined); };
  const refresh = () => { action.reset(); change(); list.reload(); };
  function remove(entry: Entry) {
    if (!admin || entry.keystoreServicePid !== id || prompt(
      tr(certificatesText.connectionsMayBeInterruptedEnterTheAliasTo) +
      "\n" + id + " / " + entry.alias) !== entry.alias) return;
    void action.run(async signal => {
      await api.request(entries, { signal, method: "DELETE", body: { keystoreServicePid: id, alias: entry.alias } });
      refresh(); return completed();
    });
  }
  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!form || !admin) return;
    const data = new FormData(e.currentTarget);
    const { kind, existing } = form;
    const alias = existing?.alias ?? String(data.get("alias")).trim();
    const base = { keystoreServicePid: id, alias };
    const attributes = String(data.get("attributes") ?? "").trim();
    const signatureAlgorithm = String(data.get("signatureAlgorithm") ?? "");
    void action.run(async signal => {
      if (existing ? existing.keystoreServicePid !== id : !alias ||
        list.data?.some(row => row.alias.toLowerCase() === alias.toLowerCase())) {
        throw new Error(tr(certificatesText.duplicateAliasOrKeystoreMismatch));
      }
      if (kind === "csr") {
        const { signingRequest } = await api.request<{ signingRequest: string }>(entries + "/csr",
          { body: { ...base, attributes, signatureAlgorithm }, signal, mutation: false });
        if (!signingRequest?.includes("CERTIFICATE REQUEST")) throw new Error(tr(certificatesText.csrUnavailable));
        download(signingRequest, alias + ".csr"); change(); return;
      }
      let body: unknown;
      if (kind === "keypair") {
        body = { ...base, algorithm: "RSA", size: Number(data.get("size")), signatureAlgorithm, attributes };
      } else {
        const file = fileFrom(data, "pem", 128 * 1024, /\.(pem|crt|cer)$/i);
        const chain = certificates(await file.text(), kind === "certificate" ? 1 : 12);
        if (kind === "certificate") body = { ...base, certificate: chain[0] };
        else if (kind === "privatekey") {
          const privateKey = (await fileFrom(data, "key", 64 * 1024, /\.(pem|key)$/i).text()).trim();
          if (!/^-----BEGIN PRIVATE KEY-----[A-Za-z0-9+/=\s]+-----END PRIVATE KEY-----$/.test(privateKey))
            throw new Error(tr(certificatesText.expectedAPkcs8PemFile));
          body = { ...base, certificateChain: chain, privateKey };
        } else body = { ...base, certificateChain: chain };
      }
      signal.throwIfAborted();
      if (!confirm(titles[kind] + "?\n" + id + " / " + alias)) return;
      await api.request(entries + "/" + (kind === "chain" ? "privatekey" : kind), { signal, body });
      refresh(); return completed();
    }, kind !== "csr");
  }
  return <div className="stack" data-dirty={dirty || action.busy}>
    {action.notice}
    {!form && <div className="controls">
      <Refresh reload={refresh} busy={action.busy}/>
      {admin && creating.map(kind => <button key={kind} disabled={!list.data || action.disabled}
        onClick={() => change({ kind })}>{titles[kind]}</button>)}
    </div>}
    <Feedback {...list}/>
    {form && <form className="local-form" onSubmit={save} onChange={() => mark(true)}>
      <h2>{titles[form.kind]}</h2>
      <label>{tr(certificatesText.alias)}<input name="alias" defaultValue={form.existing?.alias} readOnly={!!form.existing} required maxLength={160}/></label>
      {form.kind === "keypair" || form.kind === "csr" ? <>
        <label>{tr(certificatesText.subjectDn)}<input name="attributes" required placeholder="CN=gateway, O=YOFC" maxLength={512}/></label>
        {form.kind === "keypair" && <label>{tr(certificatesText.rsaSize)}<select name="size"><option>3072</option><option>4096</option></select></label>}
        <label>{tr(certificatesText.signatureAlgorithm)}
          <select name="signatureAlgorithm">{(form.existing?.algorithm === "EC" ?
            ["SHA256withECDSA", "SHA384withECDSA"] : ["SHA256withRSA","SHA384withRSA","SHA512withRSA"]).map(a => <option key={a}>{a}</option>)}</select></label>
      </> : <>
        <label>{form.kind === "certificate" ? tr(certificatesText.certificate) : tr(certificatesText.certificateChain)} · PEM ≤ 128 KiB
          <input name="pem" type="file" required accept=".pem,.crt,.cer"/></label>
        {form.kind === "privatekey" && <label>{tr(certificatesText.privateKey)} · PKCS#8 PEM ≤ 64 KiB
          <input name="key" type="file" required accept=".pem,.key"/></label>}
      </>}
      <div className="controls">
        <button type="button" disabled={action.busy} onClick={refresh}>{tr(commonText.cancel)}</button>
        <button className="primary" disabled={action.disabled}>{titles[form.kind]}</button>
      </div>
    </form>}
    {!form && list.data && <List name={id} itemKey={entry => entry.alias} items={list.data}
      columns={[tr(certificatesText.alias),tr(commonText.type),tr(certificatesText.algorithm),tr(commonText.actions)]}
      row={entry => [<strong>{entry.alias}</strong>, entry.type, entry.algorithm + " · " + entry.size,
        <div className="controls">
          <button disabled={action.busy} className="quiet" onClick={() => inspect(entry)}>{tr(certificatesText.details)}</button>
          {admin && entry.type === "PRIVATE_KEY" && <>{(["csr","chain"] as const).map(kind =>
            <button key={kind} className="quiet" disabled={action.disabled} onClick={() => change({ kind, existing: entry })}>
              {titles[kind]}</button>)}</>}
          {admin && <button className="danger" disabled={action.disabled} onClick={() => remove(entry)}>{tr(commonText.delete)}</button>}
        </div>]}/>}
    {detail && <div className="stack">
      <h3>{detail.alias}</h3>
      <Details rows={[[tr(certificatesText.subject),detail.subjectDN],[tr(certificatesText.issuer),detail.issuer],
        [tr(certificatesText.validFrom),dateTime(detail.startDate)],[tr(certificatesText.validUntil),dateTime(detail.expirationDate)]]}/>
      <div className="controls">{(detail.certificate ? [detail.certificate] : detail.certificateChain ?? []).map((pem,i) =>
        <button key={i} onClick={() => download(pem, detail.alias + "-" + (i+1) + ".pem")}>
          {tr(certificatesText.downloadPublicCertificate)} {i+1}</button>)}
      <button className="quiet" onClick={() => inspect(undefined)}>{tr(certificatesText.close)}</button></div>
    </div>}
  </div>;
}
