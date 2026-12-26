// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { shellText } from "./i18n/shell.ts";
import { type ComponentType, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { GatewayWorkspace, type GatewaySection, type GatewayTool } from "../src/features/gateways/GatewayWorkspace";
import { LocalSession, RequestError, type Identity, type LoginPolicy, useResource } from "./api";
import { chooseLanguage, initLanguage, tr, type Language } from "./language";
import { Account, Languages, SignIn } from "./Account";
import { Overview } from "./Overview";
import {ThemeProvider,useBranding} from "./operations/Theme";
import { Brand, Feedback, Icon, Page, PageError, type Glyph } from "./ui";
import "./style.css";
import "./shell.css";
import "./changes.css";
import "./maintenance/maintenance.css";
import "./operations/operations.css";

// Switch routes immediately, including away from dirty forms and live streams.
// A new Suspense boundary per route can keep its fallback for ~300 ms even
// after a tiny local chunk is available. Cache code only, never session data.
function pageModule<P extends object>(load: () => Promise<{ default: ComponentType<P> }>) {
  let cached: ComponentType<P> | undefined;
  return function Module(props: P) {
    const [Page, setPage] = useState(() => cached);
    const [failure, setFailure] = useState<Error>();
    useEffect(() => {
      if (Page) return;
      let active = true;
      load().then(module => {
        cached = module.default;
        if (active) setPage(() => module.default);
      }, error => {
        if (active) setFailure(error instanceof Error ? error : new Error(String(error)));
      });
      return () => { active = false; };
    }, [Page]);
    if (failure) throw failure;
    return Page ? <Page {...props}/> : <Feedback/>;
  };
}

const Drivers = pageModule(async () => ({ default: (await import("./Drivers")).Drivers }));
const Wires = pageModule(async () => ({ default: (await import("./Wires")).Wires }));
const Services = pageModule(async () => ({ default: (await import("./Configuration")).Services }));
const Configuration = pageModule(() => import("./Configuration"));
const Snapshots = pageModule(() => import("./Snapshots"));
const Inventory = pageModule(() => import("./Inventory"));
const Security = pageModule(() => import("./Security"));
const Ssl = pageModule(() => import("./maintenance/Ssl"));
const Logs = pageModule(() => import("./maintenance/Logs"));
const Scripts = pageModule(() => import("./maintenance/Scripts"));
const Diagnostics = pageModule(() => import("./operations/Diagnostics"));
const Protection = pageModule(() => import("./operations/Protection"));
const Remote = pageModule(() => import("./operations/Remote"));
const Events = pageModule(() => import("./operations/Events"));
const Keys = pageModule(() => import("./Keys"));
const Extensions = pageModule(() => import("./Extensions"));

const dirty = () => Boolean(document.querySelector("[data-dirty=true]"));
function allow() {
  return !dirty() || window.confirm(tr(shellText.leaveAndDiscardUnsavedChanges));
}
function route() {
  return !location.hash || location.hash === "#/" ? "home" :
    /^#\/[a-z-]+$/.test(location.hash) ? location.hash.slice(2) : "missing";
}
function useRoute() {
  const [view, set] = useState(route);
  useEffect(() => {
    function changed() {
      const next = route();
      if (next === view) return;
      if (!allow()) { history.replaceState(null, "", "#/" + view); return; }
      set(next); window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", changed);
    return () => window.removeEventListener("hashchange", changed);
  }, [view]);
  return view;
}

function App() {
  const [language, setLanguage] = useState(initLanguage);
  const [account, setAccount] = useState<Identity>();
  const [initialPolicy, setInitialPolicy] = useState<LoginPolicy>();
  const [loading, setLoading] = useState(true);
  const [message, report] = useState("");
  const [session, next] = useState(0);
  const api = useMemo(() => new LocalSession(() => {
    setAccount(undefined);
    report(tr(shellText.sessionExpiredSignInAgain));
  }), []);
  function signedIn(account: Identity) {
    report(""); setInitialPolicy(undefined); setAccount(account); next(n => n + 1);
  }
  function signedOut(message = "") {
    setAccount(undefined); report(message);
    history.replaceState(null, "", location.pathname);
  }
  const shared = { api, signedIn, signedOut, language,
    toggle: () => setLanguage(chooseLanguage(language === "zh-CN" ? "en-US" : "zh-CN")) };
  const {brand,title}=useBranding();
  useEffect(() => { document.title = brand + " · " + title; }, [brand,title,language]);
  useEffect(() => {
    async function enter() {
      if (location.protocol === "http:") {
        const policy = await api.policy();
        setInitialPolicy(policy);
        if (policy.httpBlocked) return;
      }
      signedIn(await api.restore());
    }
    enter().catch(e => {
      if (!(e instanceof RequestError && e.status === 401)) report(e.message);
      api.forget();
    }).finally(() => setLoading(false));
    const check = (event: BeforeUnloadEvent) => {
      if (dirty()) { event.preventDefault(); event.returnValue = true; }
    };
    const page = (event: PageTransitionEvent) => { if (event.persisted) location.reload(); };
    window.addEventListener("beforeunload", check);
    window.addEventListener("pageshow", page);
    return () => {
      window.removeEventListener("beforeunload", check);
      window.removeEventListener("pageshow", page);
      api.forget();
    };
  }, [api]);
  if (loading) return <main className="splash"><Brand/><Feedback/></main>;
  if (!account || account.passwordChangeNeeded)
    return <SignIn key={session} {...shared} initialPolicy={initialPolicy} locked={account} message={account?.message ?? message}/>;
  return <Console key={session} account={account} {...shared}/>;
}

function Console({ api, account, language, signedIn, signedOut, toggle }: {
  api: LocalSession; account: Identity; language: Language; signedIn: (value: Identity) => void;
  signedOut: (message?: string) => void; toggle: () => void;
}) {
  const view = useRoute();
  const [message, setMessage] = useState(account.message);
  const [compact, collapse] = useState(false);
  const [open, menu] = useState(false);
  const [exiting, setExiting] = useState(false);
  const focusTarget = useRef<HTMLDivElement>(null);
  const capabilities = useResource("features", signal => api.capabilities(signal));
  const available = (name: string) => capabilities.data?.features.includes(name) ?? false;
  const admin = account.permissions.includes("kura.admin");

  useEffect(() => {
    menu(false);
    focusTarget.current?.focus({ preventScroll: true });
  }, [view]);
  useEffect(() => {
    const controller = new AbortController();
    const check = async () => {
      if (document.hidden) { api.evictDetails(); return; }
      try {
        const live = await api.identity(controller.signal);
        if (controller.signal.aborted) return;
        if (live.name !== account.name || live.passwordChangeNeeded ||
            JSON.stringify([...live.permissions].sort()) !== JSON.stringify([...account.permissions].sort())) {
          api.forget();
          signedOut(tr(shellText.identityOrPermissionsChangedSignInAgain));
        }
      } catch (e) {
        if (!controller.signal.aborted && e instanceof RequestError && e.status !== 401) setMessage(e.message);
      }
    };
    const clear = () => api.evictDetails();
    const escape = (event: KeyboardEvent) => { if (event.key === "Escape") menu(false); };
    document.addEventListener("visibilitychange", check);
    window.addEventListener("focus", clear);
    window.addEventListener("keydown", escape);
    return () => {
      controller.abort();
      document.removeEventListener("visibilitychange", check);
      window.removeEventListener("focus", clear);
      window.removeEventListener("keydown", escape);
    };
  }, [api, account]);

  async function logout() {
    if (!allow() || exiting) return;
    setExiting(true);
    try { await api.logout(); signedOut(); }
    catch { signedOut(tr(shellText.signOutNotConfirmedCloseYourBrowserTo)); }
  }
  const scripts = admin && available("scripts");
  const logs = available("logs");
  const access = admin && available("components") ? {api, exchange: available("exchange"), points: available("points"), icons:available("icons"), scripts, logs} : undefined;
  const parts = { api, admin, language, access, files: admin && available("snapshotFiles") };
  function tool(id: Glyph, title: string, content: ReactNode, enabled = available(id)): GatewayTool[] {
    return enabled ? [{ id, title, content }] : [];
  }
  const groups: GatewaySection[] = [
    { title: tr(commonText.gateway), icon: "home", tools: [
      ...tool("home", tr(commonText.overview), <Overview api={api} available={available}/>, true),
      ...tool("services", tr(commonText.services), <Services {...parts} scripts={scripts} logs={logs} deployment={available("deployment")}/>, !!access && available("configuration")),
      ...tool("configuration", tr(commonText.configuration), <Configuration {...parts} scripts={scripts} logs={logs}/>),
      ...tool("snapshots", tr(commonText.snapshots), <Snapshots {...parts}/>),
      ...tool("logs", tr(commonText.deviceLogs), <Logs api={api}/>),
      ...tool("diagnostics", tr(commonText.diagnostics), <Diagnostics {...parts} inventory={available("inventory")} properties={available("device")}/>),
      ...tool("events", tr(commonText.systemEvents), <Events api={api}/>),
      ...tool("inventory", tr(commonText.osgiInventory), <Inventory api={api} admin={admin} events={available("events")}/>),
      ...tool("deployment", tr(shellText.deployment), <Extensions {...parts} id="deployment" inventory={available("inventory")}/>),
    ]},
    { title: tr(shellText.dataConnectivity), icon: "wires", tools: [
      ...tool("drivers", tr(commonText.driversAssets), <Drivers api={api} access={access}/>, available("wires")),
      ...tool("wires", tr(commonText.wiresCanvas), <Wires api={api} access={access}/>),
      ...tool("scripts", tr(commonText.scriptValidation), <Scripts api={api}/>, scripts),
      ...tool("cloud", tr(commonText.cloudConnections), <Extensions {...parts} id="cloud" cloudSettings={available("cloudSettings")}/>),
      ...tool("network", tr(commonText.networkFirewall),
        <Extensions {...parts} id="network" available={available} firewall={admin && available("firewall")} transactions={available("network")} interfaces={available("interfaces")}/>,
        ["network","interfaces","networkTools","networkManager","legacyIpv4","legacyIpv6"].some(available) || (admin && available("firewall"))),
    ]},
    { title: tr(shellText.security), icon: "certificates", tools: [
      ...tool("users", tr(commonText.usersPermissions), <Security {...parts} self={account.name} section="users"/>),
      ...tool("certificates", tr(commonText.keystoresCertificates), <Security {...parts} self={account.name} section="certificates" stores={available("stores")}/>),
      ...tool("ssl", tr(commonText.sslManagement), <Ssl api={api} logs={logs}/>, admin && available("ssl")),
      ...tool("remote", tr(commonText.remoteManagement), <Remote api={api} self={account.name}/>, admin && available("remote")),
      ...tool("protection", tr(commonText.securityMaintenance), <Protection api={api}/>),
      ...tool("keys", tr(shellText.gatewayKeys), <Keys api={api}/>, admin && available("keys")),
      ...tool("account", tr(commonText.myAccount), <Account {...{ api, account, signedIn, signedOut }}/>, true),
    ]},
  ];
  const pending = !capabilities.data && !capabilities.error;
  const fallback: GatewayTool = { id: "unavailable", title: tr(shellText.featureUnavailable),
    content: <Page title={tr(shellText.cannotOpen)}>
      <div className="surface"><p>{tr(shellText.checkInstalledModulesServiceReadinessAndYourPermissions)}</p>
        <a className="with-icon" href="#/home"><Icon name="back"/>{tr(shellText.backToOverview)}</a></div></Page> };
  if (!groups.some(g => g.tools.some(t => t.id === view))) groups.push({ title: "", icon: "", tools: [fallback] });
  const expand = () => window.matchMedia("(max-width: 880px)").matches ? menu(v => !v) : collapse(v => !v);
  const toggleLabel = tr(shellText.toggleNavigation);
  return <div className={"console-shell" + (compact ? " compact" : "") + (open ? " nav-open" : "")}>
    <header className="topbar">
      <button type="button" aria-label={toggleLabel} title={toggleLabel} className="menu-icon" onClick={expand}><Icon name={open ? "close" : "menu"} size={20}/></button>
      <Brand/><span className="host"><Icon name="device" size={16}/>{location.host}</span>
      <div className="account-tools"><Languages language={language} toggle={toggle}/>
        <a className="with-icon who" href="#/account"><Icon name="account" size={17}/>{account.name}</a>
        <button className="with-icon signout" disabled={exiting} onClick={() => void logout()}><Icon name="logout" size={16}/>{tr(shellText.signOut)}</button>
      </div>
    </header>
    {pending ? <Feedback/> : <GatewayWorkspace groups={groups} view={view === "unavailable" ? view :
        groups.some(g => g.tools[0] === fallback) ? "unavailable" : view}
      layout={({ groups: sections, current }, content) => <>
        {open && <button aria-label={tr(shellText.closeMenu)} className="menu-backdrop" onClick={() => menu(false)}/>}
        <aside className="sidenav">
          <nav aria-label={tr(shellText.gatewayFeatures)}>
            {sections.filter(s => s.title).map(section => <div className="nav-block" key={section.icon}>
              <h2>{section.title}</h2>{section.tools.map(item =>
                <a key={item.id} href={"#/" + item.id} data-nav={item.id} title={item.title} aria-label={item.title}
                  onClick={() => menu(false)} aria-current={item === current ? "page" : undefined}>
                  <Icon name={item.id as Glyph} size={19}/><span>{item.title}</span></a>)}
            </div>)}
          </nav>
          <div className="nav-tail">
            {capabilities.data?.web2 && <a title={tr(shellText.legacyConsole)} href="/admin/auth" target="_blank" rel="noreferrer">
              <Icon name="launch"/><span>{tr(shellText.legacyConsole)}</span></a>}
            <button title={tr(shellText.refreshAvailableFeatures)} onClick={() => { if (allow()) capabilities.reload(); }}>
              <Icon name="refresh" size={17}/><span>{tr(shellText.refreshFeatures)}</span></button>
          </div>
        </aside>
        <div className="workspace" ref={focusTarget} tabIndex={-1}>
          {message && <div role="status" className="notice session-message">{message}
            <button onClick={() => setMessage(undefined)} aria-label={tr(commonText.close)}><Icon name="close" size={16}/></button></div>}
          {capabilities.error && <div role="alert" className="feedback">
            {tr(shellText.localManagementUnavailableCheckServicesAndPermissions)}
            <button onClick={capabilities.reload}>{tr(commonText.readAgain)}</button></div>}
          <PageError key={current.id}>{content}</PageError>
        </div>
      </>}/>}
  </div>;
}

createRoot(document.getElementById("root")!).render(<PageError><ThemeProvider><App/></ThemeProvider></PageError>);
