// SPDX-License-Identifier: EPL-2.0
import { accountText } from "./i18n/account.ts";
import { commonText } from "./i18n/common.ts";
import { useState, type FormEvent } from "react";
import { RequestError, useResource, type Identity, type LocalSession, type LoginPolicy } from "./api";
import { tr, type Language } from "./language";
import { Brand, Details, Feedback, Icon, Page } from "./ui";
import { Hardware } from "./Hardware";

type Preference = { language: Language; toggle: () => void };
export function Languages({ language, toggle }: Preference) {
  return <button type="button" className="with-icon language" aria-label="语言 / Language" onClick={toggle}>
    <Icon name="globe" size={16}/>{language === "zh-CN" ? "English" : "简体中文"}</button>;
}
type Actions = {
  api: LocalSession;
  signedIn: (account: Identity) => void;
  signedOut: (message?: string) => void;
};
export function SignIn({ api, language, toggle, signedIn, signedOut, locked, message, initialPolicy }: Actions & Preference & {
  locked?: Identity; message: string; initialPolicy?: LoginPolicy;
}) {
  const http = location.protocol === "http:";
  const policy = useResource("login", signal => initialPolicy ? Promise.resolve(initialPolicy) : api.policy(signal));
  const [revoked, setRevoked] = useState(false);
  const blocked = revoked || policy.data?.httpBlocked;
  const [error, report] = useState("");
  const [busy, pending] = useState(false);
  const ports = (policy.data?.certificateAuthenticationPorts ?? [])
    .filter(port => Number.isInteger(port) && port >= 1 && port <= 65535);
  const certificate = policy.data?.certificateAuthenticationEnabled && (!http || ports.length > 0);
  const password = policy.data?.passwordAuthenticationEnabled;

  async function login(form?: HTMLFormElement) {
    if (busy) return;
    const fields = form && new FormData(form);
    pending(true); report("");
    try {
      const account = fields ? await api.login(String(fields.get("username")), String(fields.get("password")))
        : await api.login();
      signedIn(account);
    } catch (e) {
      if (e instanceof RequestError && e.code === "HTTP_BLOCKED") setRevoked(true);
      report(e instanceof RequestError && e.status === 401 ?
        tr(accountText.signInFailedCheckYourCredentialsOrClient) :
        (e as Error).message);
      if (form) (form.elements.namedItem("password") as HTMLInputElement).value = "";
    } finally { pending(false); }
  }
  return <main className="signin"><section className="identity-panel">
    <Brand />
    <div className="signin-device">
      <Hardware/>
      <h2>{tr(accountText.localGateway)}</h2>
      <div className="endpoint"><Icon name={http ? "device" : "lock"} size={15}/>{location.host}</div>
    </div>
    <span className="powered">Eclipse Kura</span>
  </section>
  <section className="signin-content">
    <Languages language={language} toggle={toggle}/>
    <div className="signin-form">
      <div className="compact-brand"><Brand/></div>
      {blocked ? <>
        <h1>{tr(accountText.httpUnavailable)}</h1>
        <p role="status">{tr(accountText.httpPortPolicy, { port: location.port || "80" })}</p>
        <button type="button" className="primary" onClick={() => location.reload()}>{tr(commonText.readAgain)}</button>
      </> : <>
      <h1>{locked ? tr(accountText.setANewPassword) : tr(accountText.signIn)}</h1>
      <p>{locked ? tr(accountText.changeYourPasswordToContinue) :
        tr(accountText.useThisGatewaysKuraAccount)}</p>
      {http && (locked || password) && <div className="notice" role="status">{tr(accountText.httpWarning)}</div>}
      {message && !error && <div className="notice" role="status">{message}</div>}
      {locked ? <ChangePassword {...{ api, signedIn, signedOut }} forced/> : <>
        <Feedback {...policy}/>
        {policy.data?.message && <p className="notice">{policy.data.message}</p>}
        {error && <p role="alert">{error}</p>}
        {password && <form onSubmit={e => { e.preventDefault(); void login(e.currentTarget); }}>
          <label>{tr(commonText.username)}
            <input id="login-user" name="username" autoComplete="username" required autoFocus disabled={busy}/></label>
          <label>{tr(accountText.password)}
            <input id="login-password" type="password" name="password" autoComplete="current-password" required disabled={busy}/></label>
          <button className="primary" disabled={busy}>{busy ? tr(accountText.signingIn) : tr(accountText.signInAction)}</button>
        </form>}
        {certificate && <div className="certificate-login">
          {!http && (!ports.length || ports.includes(Number(location.port || 443))) ?
            <button type="button" className="with-icon" disabled={busy} onClick={() => void login()}>
              <Icon name="certificates"/>{tr(accountText.signInWithAClientCertificate)}</button> :
            ports.map(port => {
              const link = new URL("/console/", location.origin);
              link.protocol = "https:";
              link.port = String(port);
              link.hash = location.hash;
              return <a key={port} className="with-icon" href={link.href}>
                <Icon name="certificates"/>{tr(accountText.clientCertificateSignIn)} · {port}<Icon name="launch" size={15}/></a>;
            })}
        </div>}
        {policy.data && !password && !certificate && <p role="alert">
          {tr(accountText.theGatewayHasNoEnabledSignInMethod)}</p>}
      </>}
      </>}
    </div>
    <div className="mobile-host"><Icon name={http ? "device" : "lock"} size={14}/>{location.host}</div>
  </section></main>;
}

function ChangePassword({ api, signedIn, signedOut, forced }: Actions & { forced?: boolean }) {
  const [busy, pending] = useState(false);
  const [error, report] = useState("");
  const [dirty, change] = useState(false);
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const data = new FormData(e.currentTarget);
    const current = String(data.get("current"));
    const password = String(data.get("password"));
    if (password !== data.get("confirm")) {
      report(tr(accountText.thePasswordsDoNotMatch)); return;
    }
    if (current === password) {
      report(tr(accountText.chooseADifferentPassword)); return;
    }
    pending(true); report("");
    try {
      const identity = await api.changePassword(current, password);
      signedIn({ ...identity, message: tr(accountText.passwordChanged) });
    } catch (e) {
      signedOut(e instanceof RequestError && e.status === 400 ?
        tr(accountText.theNewPasswordDidNotMeetTheGateway) :
        (e as Error).message);
    } finally { pending(false); }
  }
  return <form className="password-form" onSubmit={save} onChange={() => change(true)} data-dirty={busy || dirty}>
    <label>{tr(accountText.currentPassword)}
      <input type="password" name="current" required autoComplete="current-password"/></label>
    <label>{tr(accountText.newPassword)}
      <input type="password" name="password" required autoComplete="new-password"/></label>
    <label>{tr(accountText.confirmPassword)}
      <input type="password" name="confirm" required autoComplete="new-password"/></label>
    {error && <p role="alert">{error}</p>}
    <button className="primary" disabled={busy}>{tr(accountText.changePassword)}</button>
    {forced && <button type="button" disabled={busy} className="quiet" onClick={() => { api.forget(); signedOut(); }}>
      {tr(accountText.backToSignIn)}</button>}
  </form>;
}

export function Account({ account, ...actions }: Actions & { account: Identity }) {
  return <Page title={tr(commonText.myAccount)}>
    <div className="split">
      <section className="surface"><h2>{tr(accountText.currentSession)}</h2>
        <Details rows={[[tr(commonText.username), account.name], [tr(accountText.gateway), location.host],
          [tr(accountText.permissions), account.permissions.join(", ") || "—"]]}/>
      </section>
      <section className="surface"><h2>{tr(accountText.changePassword)}</h2><ChangePassword {...actions}/></section>
    </div>
  </Page>;
}
