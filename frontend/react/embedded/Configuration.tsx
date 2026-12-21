// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { configurationText } from "./i18n/configuration.ts";
import { useEffect, useState } from "react";
import type { Configuration as View } from "../src/features/configuration/model";
import { Launch, ReceiptLookup, Popup, type Management } from "./ChangeReview";
import { InstanceButton } from "./InstanceControls";
import { useResource, type LocalSession } from "./api";
import { I18nProvider } from "../src/i18n/I18n";
import { ConfigurationPanel } from "../src/features/configuration/ConfigurationPanel";
import { localReader } from "./localReader";
import { metadataLocale, tr, type Language } from "./language";
import { useLogWatch } from "./maintenance/LogWatch";
import { ScriptEditor, scriptMode } from "./maintenance/Scripts";
import { TargetField, TargetLookup } from "./operations/Targets";
import {ComponentIcon} from "./operations/Theme";
import { Empty, Feedback, Icon, Page, Refresh } from "./ui";

function ScriptCopy({ api, name, language, source, close }: {
  api: LocalSession; name: string; language: string; source: string; close: () => void;
}) {
  const [value, change] = useState(source);
  const done = () => {
    if (value === source || window.confirm(tr(configurationText.discardChangesToThisCopy))) close();
  };
  return <Popup title={tr(configurationText.checkAScriptCopy) + " · " + name} close={done}>
    <p>{tr(configurationText.changesHereAreForValidationOnlyAndWill)}</p>
    <div data-dirty={value !== source}>
      <ScriptEditor {...{api,name,language,value,change}}/>
    </div>
  </Popup>;
}

function Copies({ view, api }: { view: View; api: LocalSession }) {
  const text = (id: string) => {
    const field = view.properties.find(p => p.id === id);
    return field?.type === "STRING" && !field.deferred && !field.redacted && typeof field.value === "string" ?
      field.value : undefined;
  };
  return <div className="script-copies">{view.properties.map(field => {
    const source = text(field.id);
    if (source === undefined) return null;
    const language = scriptMode(field.id,field.description,text);
    if (language === undefined) return null;
    const name = field.name || field.id;
    return <Launch key={field.id} icon="scripts" label={tr(configurationText.checkACopy) + " · " + name}>
      {close => <ScriptCopy {...{api,language,source,name,close}}/>}
    </Launch>;
  })}</div>;
}

type Options = {
  api: LocalSession; admin: boolean; language: Language; files: boolean;
  access?: Management; scripts?: boolean; logs?: boolean;
};

export default function Configuration(props: Options) {
  const { access, api } = props;
  const [generation, bump] = useState(0);
  return <Page title={tr(commonText.configuration)} tools={access && <>
    <Launch icon="clock" label={tr(commonText.operationReceipt)}>
      {close => <ReceiptLookup api={api} close={close}/>}
    </Launch>
    <InstanceButton access={access} target={{ kind:"component" }} reload={() => bump(n => n+1)}/>
  </>}>
    <div className="surface"><Settings {...props} key={generation}/></div>
  </Page>;
}

function ServicePid({ pid }: { pid: string }) {
  const [status, setStatus] = useState<"copied" | "manual">();
  useEffect(() => {
    if (!status) return;
    const timer = window.setTimeout(() => setStatus(undefined), 3000);
    return () => window.clearTimeout(timer);
  }, [status]);
  async function copy() {
    try {
      await navigator.clipboard.writeText(pid);
      setStatus("copied");
    } catch {
      setStatus("manual");
    }
  }
  return <div className="service-pid">
    <span>{tr(commonText.instancePid)}</span>
    <code dir="ltr">{pid}</code>
    <button type="button" onClick={copy} aria-label={tr(configurationText.copyPid)}>
      <Icon name={status === "copied" ? "check" : "copy"} size={15}/>
      {tr(configurationText.copyPid)}
    </button>
    <span role="status">{status && tr(status === "copied" ? configurationText.pidCopied : configurationText.copyManually)}</span>
  </div>;
}

function Settings({ api, admin, language, files, access, scripts, logs, pid, onWriting }: Options & {
  pid?: string; onWriting?: (active: boolean) => void;
}) {
  const log = useLogWatch(logs && admin ? api : undefined);
  return <I18nProvider embeddedLocale={language}>
        {log.panel}
        <ConfigurationPanel observer={logs && admin ? log : undefined} selectedPid={pid} onWriting={onWriting}
          renderPid={value => <ServicePid key={value} pid={value}/>}
          reader={localReader(api, admin, undefined, files)}
          detailActions={view => <>
            {access?.icons && <ComponentIcon api={api} pid={view.pid}/>}
            {admin && <TargetLookup key={view.pid} api={api} view={view}/>}
            {scripts && <Copies view={view} api={api}/>}
          </>}
          textEditor={(field,value,change,disabled,read,pid) => {
            if (admin && field.id.endsWith(".target")) return <TargetField {...{api,pid,value,change,disabled}} field={field.id}/>;
            if (!scripts) return null;
            const language = scriptMode(field.id,field.description,read);
            return language === undefined ? null :
              <ScriptEditor {...{ api,value,change,disabled,language }} name={field.id}/>;
          }}/>
      </I18nProvider>;
}

type Service = { pid: string; name: string; factory?: string | null; removable: boolean };

export function Services(props: Options & { deployment?: boolean }) {
  const { api, access, language } = props;
  const locale = metadataLocale();
  const path = "local/v1/components/services?locale=" + locale;
  const result = useResource(path, signal =>
    api.request<{ items: Service[]; locale: string }>(path, { signal }));
  const [search, filter] = useState("");
  const [selected, select] = useState<Service>();
  const [created, setCreated] = useState<string>();
  const [generation, bump] = useState(0);
  const [writing, setWriting] = useState(false);
  const items = result.data?.items;
  const query = search.trim().toLowerCase();
  const matches = items?.filter(item => [item.name, item.pid, item.factory].some(value =>
    value?.toLowerCase().includes(query)))
    .sort((a, b) => a.name.localeCompare(b.name, language, { numeric: true }));
  useEffect(() => {
    if (!items) return;
    const item = items.find(service => service.pid === (created || selected?.pid));
    if (item && created) setCreated(undefined);
    select(item ?? (created ? undefined : matches?.[0] ?? items[0]));
    // Filtering the list must not navigate away from the selected settings.
  }, [items]);
  const refresh = (pid?: string) => {
    if (pid) { filter(""); setCreated(pid); select(undefined); }
    else bump(value => value + 1);
    result.reload();
  };

  if (!access) return null;
  return <Page title={tr(commonText.services)} description={<>
    {tr(configurationText.serviceNote)}
    {props.deployment && <> <a className="deployment-link" href="#/deployment">{tr(configurationText.installPackage)}</a></>}
  </>} tools={<>
    <Launch icon="clock" label={tr(commonText.operationReceipt)}>
      {close => <ReceiptLookup api={api} close={close}/>}
    </Launch>
    <Refresh reload={() => refresh()} busy={writing || (!items && !result.error)}/>
    <InstanceButton access={access} target={{kind:"component", newService:true}} disabled={writing} reload={refresh}/>
  </>}>
    <div className="services-grid">
      <section className="surface service-list" aria-label={tr(configurationText.serviceList)}>
        <h2>{tr(configurationText.serviceList)}
          {items && <small>{tr(configurationText.serviceCount, { count: matches?.length ?? 0 })}</small>}
        </h2>
        <input type="search" value={search} onChange={e => filter(e.target.value)}
          placeholder={tr(configurationText.filterServices)} aria-label={tr(configurationText.filterServices)}/>
        <Feedback {...result}/>
        <div className="service-items">
          {matches?.map(item => <button type="button" key={item.pid} data-service={item.pid}
              aria-pressed={selected?.pid === item.pid} disabled={writing}
              onClick={() => { setCreated(undefined); select(item); }}>
            <Icon name="services" size={17}/>
            <span><strong>{item.name}</strong><small dir="ltr">{item.pid}</small></span>
          </button>)}
        </div>
        {items && !matches?.length && <Empty>{items.length ? tr(commonText.noMatches) : tr(configurationText.noServices)}</Empty>}
      </section>
      <section className="surface service-detail" aria-label={tr(configurationText.serviceSettings)}>
        {selected ? <>
          <header>
            <h2>{selected.name}</h2>
            {selected.removable && <InstanceButton access={access} target={{kind:"component", pid:selected.pid}}
              disabled={writing} reload={() => { setCreated(undefined); select(undefined); result.reload(); }}/>}
          </header>
          <Settings key={JSON.stringify([selected.pid, generation])} {...props} pid={selected.pid} onWriting={setWriting}/>
        </> : created && items ? <><div className="feedback" role="status">{tr(configurationText.notRegistered)}</div>
          <ServicePid key={created} pid={created}/></> :
          items && !items.length ? <Empty>{tr(configurationText.noServices)}</Empty> : <Feedback {...result}/>}
      </section>
    </div>
  </Page>;
}
