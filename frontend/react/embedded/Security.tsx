// SPDX-License-Identifier: EPL-2.0
import { accessText } from "./i18n/access.ts";
import { commonText } from "./i18n/common.ts";
import { useState, type FormEvent } from "react";
import { type LocalSession, useResource } from "./api";
import { tr } from "./language";
import { completed, useAction } from "./actions";
import { Feedback, List, Page, Refresh } from "./ui";
import { Certificates } from "./Certificates";

type Permission = { name: string };
type User = {
  identity: { name: string };
  permissionConfiguration?: { permissions: Permission[] };
  passwordConfiguration?: { passwordChangeNeeded: boolean; passwordAuthEnabled: boolean };
};
type Policy = { passwordMinimumLength: number; bothCasesRequired: boolean; specialCharactersRequired: boolean; digitsRequired: boolean };
const base = "identity/v2/";
const identities = base + "identities";

export default function Security({ api, admin, section, self, stores }: {
  api: LocalSession; admin: boolean; section: "users" | "certificates"; self: string; stores?: boolean;
}) {
  return section === "users" ? <Users api={api} admin={admin} self={self}/> : <Certificates api={api} admin={admin} configure={stores}/>;
}

function permissions(user: User) {
  return user.permissionConfiguration?.permissions?.map(v => v.name).sort() ?? [];
}

function Users({ api, admin, self }: { api: LocalSession; admin: boolean; self: string }) {
  const query = useResource("identities", async signal => {
    const users = await api.request<User[]>(identities, { signal });
    const [roles, policy] = admin ? await Promise.all([
      api.request<Permission[]>(base + "definedPermissions", { signal }),
      api.request<Policy>(base + "passwordStrenghtRequirements", { signal }),
    ]) : [[], undefined];
    return { users, roles: roles.map(v => v.name).sort(), policy };
  });
  const [selected, edit] = useState<User>();
  const [creating, create] = useState(false);
  const action = useAction();
  const [dirty, mark] = useState(false);
  function close() { edit(undefined); create(false); mark(false); }
  function reload() { close(); action.reset(); query.reload(); }
  const list = query.data?.users ?? [];
  const current = selected && permissions(selected);
  const policy = query.data?.policy;
  const applicable = selected && [...new Set([...(query.data?.roles ?? []), ...(current ?? [])])].sort();
  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!admin || action.disabled) return;
    const data = new FormData(event.currentTarget);
    const name = selected?.identity.name ?? String(data.get("name")).trim();
    if (name === self || !name) return;
    if (creating) {
      if (!confirm(tr(accessText.createAnEmptyAccountAndConfigurePermissions) + "\n" + name)) return;
      void action.run(async signal => {
        await api.request(identities, { body: { name }, signal });
        create(false); mark(false);
        edit({ identity: { name }, passwordConfiguration: { passwordAuthEnabled: true, passwordChangeNeeded: true } });
        return tr(accessText.accountCreatedConfigureAuthenticationAndPermissions);
      });
      return;
    }
    if (!selected) return;
    const password = String(data.get("password") ?? "");
    const payload = {
      identity: { name },
      permissionConfiguration: { permissions: data.getAll("permission").map(name => ({ name })) },
      passwordConfiguration: {
        passwordAuthEnabled: data.has("enabled"), passwordChangeNeeded: data.has("force"),
        ...(password && { password }),
      },
    };
    if (!confirm(tr(accessText.updateAuthenticationAndPermissionsForThisAccount) + "\n" + name)) return;
    void action.run(async signal => {
      await api.request(identities + "/validate", { body: payload, signal, mutation: false });
      await api.request(identities, { method: "PUT", body: payload, signal });
      close(); query.reload(); return completed();
    });
  }
  function remove(user: User) {
    if (!admin || user.identity.name === self || !confirm(tr(accessText.permanentlyDeleteThisAccount) + "\n" + user.identity.name)) return;
    void action.run(async signal => {
      await api.request(identities, { method: "DELETE", body: user.identity, signal });
      query.reload(); return completed();
    });
  }

  const editing = creating || !!selected;
  return <Page title={tr(commonText.usersPermissions)} tools={
    !editing && <><Refresh busy={action.busy} reload={reload}/>
      {admin && <button className="primary" disabled={action.disabled || !query.data} onClick={() => { action.reset(); create(true); }}>
        {tr(accessText.newUser)}</button>}</>}>
    {action.notice}<Feedback {...query}/>
    {editing && <section className="surface stack">
      <h2>{creating ? tr(accessText.newUser) : selected?.identity.name}</h2>
      <form key={selected?.identity.name ?? ""} className="local-form" onSubmit={save}
        data-dirty={dirty || action.busy} onChange={() => mark(true)}>
        {creating ? <label>{tr(commonText.username)}
          <input required name="name" autoComplete="off" maxLength={128} pattern="[a-zA-Z0-9]+([._][a-zA-Z0-9]+)*"/>
          <small>{tr(accessText.useAlphanumericSegmentsSeparatedByDotsOrUnderscores)}</small>
        </label> : <>
          <fieldset disabled={action.disabled}><legend>{tr(accessText.authentication)}</legend>
            <label className="check"><input name="enabled" type="checkbox" defaultChecked={selected?.passwordConfiguration?.passwordAuthEnabled}/>
              {tr(accessText.allowPasswordSignIn)}</label>
            <label className="check"><input name="force" type="checkbox" defaultChecked={selected?.passwordConfiguration?.passwordChangeNeeded}/>
              {tr(accessText.requireAPasswordChangeAtNextSignIn)}</label>
            <label>{tr(accessText.setPassword)}<input type="password" name="password" autoComplete="new-password"
              minLength={policy?.passwordMinimumLength} placeholder={tr(accessText.leaveBlankToKeepThePassword)}/></label>
            {policy && <small>{[tr(accessText.minimumLength) + policy.passwordMinimumLength,
              policy.bothCasesRequired && tr(accessText.upperAndLowerCase),
              policy.digitsRequired && tr(accessText.numbers), policy.specialCharactersRequired && tr(accessText.specialCharacters)].filter(Boolean).join(" · ")}</small>}
          </fieldset>
          <fieldset className="permissions" disabled={action.disabled}><legend>{tr(accessText.permissions)}</legend>
            {applicable?.map(role => <label className="check" key={role}>
              <input type="checkbox" name="permission" value={role} defaultChecked={current?.includes(role)}/>{role}</label>)}
          </fieldset>
        </>}
        <div className="controls">
          <button type="button" disabled={action.busy} onClick={() => { if (!dirty || confirm(tr(accessText.discardChanges))) reload(); }}>{tr(commonText.cancel)}</button>
          <button disabled={action.disabled || !dirty} className="primary">{creating ? tr(accessText.createAccount) : tr(accessText.validateAndSave)}</button>
        </div>
      </form>
    </section>}
    {!editing && query.data && <div className="surface" data-dirty={action.busy}>
      <List name={tr(accessText.gatewayAccounts)} items={list} itemKey={u => u.identity.name}
        columns={[tr(commonText.username), tr(accessText.passwordSignIn), tr(accessText.permissions), ...(admin ? [tr(commonText.actions)] : [])]}
        row={user => [<strong>{user.identity.name}</strong>,
          <>{user.passwordConfiguration?.passwordAuthEnabled ? tr(accessText.enabled) : tr(commonText.disabled)}
            {user.passwordConfiguration?.passwordChangeNeeded && <small>{tr(accessText.changeRequired)}</small>}</>,
          permissions(user).join(", ") || "—",
          ...(admin ? [user.identity.name === self ? tr(accessText.currentAccount) : <div className="controls">
            <button disabled={action.disabled} onClick={() => { action.reset(); edit(user); }}>{tr(commonText.edit)}</button>
            <button disabled={action.disabled} className="danger" onClick={() => remove(user)}>{tr(commonText.delete)}</button></div>] : [])]}/>
    </div>}
  </Page>;
}
