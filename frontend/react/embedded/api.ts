// SPDX-License-Identifier: EPL-2.0
import { apiText } from "./i18n/api.ts";
import type { ChannelFile } from "./ChannelFile";
import { tr } from "./language";
import { DetailPages } from "./DetailPages";
import { useEffect, useState } from "react";

export type Item = {
  pid: string;
  name: string;
  factory: string;
  driver: string;
  kind: "driver" | "asset" | "wire" | "missing";
};
export type Page = { page: number; size: number; total: number };
export type Directory = Page & {
  items: Item[];
  counts: Record<string, number>;
  drivers: number;
  assets: number;
};
export type Field = {
  id: string;
  name: string;
  value?: string;
  options: string[];
  optionLabels?: Record<string, string>;
  description?: string;
  type: string;
  writable: boolean;
};
export type Detail = Page & {
  pointWrite?: boolean;
  item: Item;
  revision?: string;
  fields: Field[];
  channels: Record<string, Field[]>;
};
export type Point = { x: number; y: number };
export type Vertex = Point &
  Pick<Item, "pid" | "name" | "kind"> & { inputs: number; outputs: number };
export type Edge = {
  emitter: string;
  receiver: string;
  emitterPort: number;
  receiverPort: number;
};
export type Graph = { nodes: Vertex[]; edges: Edge[]; layoutDelta?: boolean; revision?: string };

export type Reading = {
  name: string;
  value?: unknown;
  timestamp: number;
  unit?: string;
  channelStatus?: { channelFlag: string };
};
export type PointWriter = (body: {pid:string;driver:string;revision:string;
  entries:{channel:string;type:string;value:string}[]}, signal: AbortSignal) =>
    Promise<{pid:string;results:{name:string;status:"SUCCESS"|"FAILURE"|"UNKNOWN"}[]}>;
export type ExchangeClient = Pick<LocalSession, "request" | "clearDetails"> & {
  receiptKey?: string;
  confirmTarget?: (operation: string) => void;
};
export interface Workspace {
  legacy?: ExchangeClient;
  writePoints?: PointWriter;
  activity?(signal: AbortSignal, resumeId?: string): Promise<Response>;
  readOnlyReason?: string;
  sample?(
    pid: string,
    channels: string[],
    signal: AbortSignal,
  ): Promise<Reading[]>;
  directory(
    driver: string | undefined,
    page: number,
    q: string,
    signal: AbortSignal,
  ): Promise<Directory>;
  detail(
    pid: string,
    page: number,
    q: string,
    signal: AbortSignal,
  ): Promise<Detail>;
  cachedDetail?(pid: string, page: number, q: string): Detail | undefined;
  prefetchDetail?(pid: string, page: number, q: string): void;
  refreshDetail?(): void;
  exportChannels?(pid: string, signal: AbortSignal): Promise<ChannelFile>;
  exportGraph?(signal: AbortSignal): Promise<Graph>;
  topology(signal: AbortSignal): Promise<Graph>;
  properties(
    pid: string,
    revision: string,
    changes: Record<string, string>,
  ): Promise<void>;
  layoutDelta?(
    revision: string,
    moves: (Point & { pid: string })[],
    added: Edge[],
    removed: Edge[],
  ): Promise<void>;
  layout(
    revision: string,
    moves: (Point & { pid: string })[],
    edges: Edge[],
  ): Promise<void>;
}

export type Identity = {
  name: string;
  permissions: string[];
  passwordChangeNeeded: boolean;
  message?: string;
};
export type LoginPolicy = {
  httpBlocked?: boolean;
  passwordAuthenticationEnabled: boolean;
  certificateAuthenticationEnabled: boolean;
  certificateAuthenticationPorts?: number[];
  message?: string;
};
export type Capabilities = { web2: boolean; features: string[] };
export type RequestOptions = {
  signal?: AbortSignal;
  body?: unknown;
  method?: "GET" | "PUT" | "POST" | "DELETE" | "PATCH";
  mutation?: boolean;
  timeout?: number;
  response?: "text" | "blob";
  onHeaders?: (headers: Headers) => void;
  review?: { operationId: string; fingerprint: string };
  selection?: string;
};

function messages(): Record<string, string> {
  return {
    AUTH: tr(apiText.signInAgainInvalidCredentialsOrExpiredSession),
    FORBIDDEN: tr(apiText.yourAccountDoesNotHavePermissionToDo),
    CONFLICT: tr(apiText.configurationChangedReloadBeforeEditing),
    UNSUPPORTED: tr(apiText.thisGatewayDoesNotSupportThatOperation),
    INVALID_ARGUMENT: tr(apiText.invalidParametersCheckYourInput),
    NOT_FOUND: tr(apiText.objectOrServiceNotFound),
    OUTCOME_UNKNOWN: tr(apiText.outcomeUnknownVerifyTheOriginalRecordDoNot),
    READ_FAILED: tr(apiText.configurationCouldNotBeRead),
    UNAVAILABLE: tr(apiText.theRequiredServiceIsUnavailable),
    RESOURCE_EXHAUSTED: tr(apiText.requestTooLargeReduceItsScope),
    LOG_CHANGED: tr(apiText.theLogRotatedOrEarlierEntriesExpiredReload),
    LOG_SOURCE: tr(apiText.sourceChangedRefreshTheLogList),
    LOG_ARCHIVE_SIZE: tr(apiText.over256MibOr2048FilesArchive),
    LOG_UNAVAILABLE: tr(apiText.deviceLogsAreUnavailable),
    SCRIPT_SIZE: tr(apiText.scriptExceeds256Kib),
    UNSUPPORTED_LANGUAGE: tr(apiText.noValidatorForThisLanguageOnThisGateway),
    VALIDATION_UNAVAILABLE: tr(apiText.validationServiceUnavailableTryAgainLater),
    KEYSTORE_UNAVAILABLE: tr(apiText.keystoreUnavailableRefreshAndChooseAgain),
    CIPHER_PROTOCOL_MISMATCH: tr(apiText.noSelectedSuiteIsEnabledForThisProtocol),
    INVALID_CIPHER: tr(apiText.duplicateOrUnsupportedCipherSuite),
    UNSUPPORTED_PROTOCOL: tr(apiText.unsupportedTlsProtocol),
    NOT_SSL_INSTANCE: tr(apiText.sslInstanceUnavailableRefreshTheList),
    BUSY: tr(apiText.serviceIsBusyTryAgainLater),
    NETWORK: tr(apiText.connectionLostOrRequestTimedOut),
    INVALID_PID: tr(apiText.enterAValidUnusedComponentPid),
    PID_EXISTS: tr(apiText.thisPidAlreadyExistsChooseADifferentOne),
    IN_USE: tr(apiText.thisInstanceIsReferencedOrProtectedByThe),
    INVALID_STORE_PATH: tr(apiText.chooseAnUnusedFileNameInTheSecurity),
    PROTECTED_STORE: tr(apiText.theBuiltInStoreLocationAndCredentialsAre),
    UNAPPROVED_LIBRARY: tr(apiText.thisPkcs11LibraryIsNotApprovedOn),
    PASSWORD_REQUIRED: tr(apiText.provideAPasswordOrEnableAutomaticGeneration),
    DETACH_FIRST: tr(apiText.removeTheNodeFromWiresBeforeDeletingThe),
    ALREADY_PLACED: tr(apiText.thisInstanceIsAlreadyOnTheCanvas),
    NOT_PLACED: tr(apiText.thisNodeWasRemovedRefreshTheCanvas),
    NOT_FACTORY_INSTANCE: tr(apiText.onlyFactoryInstancesCanBeDeleted),
    FACTORY_UNAVAILABLE: tr(apiText.factoryUnavailableOrRestricted),
    FACTORY_MISMATCH: tr(apiText.theFileAndInstanceUseDifferentFactories),
    MISSING_DRIVER: tr(apiText.createTheRequiredDriverFirst),
    DRIVER_MISMATCH: tr(apiText.theAssetUsesADifferentDriver),
    INVALID_FILE: tr(apiText.invalidLegacySnapshotContentOrType),
    INVALID_CSV: tr(apiText.checkCsvQuotingColumnCountAndUtf8),
    CSV_EMPTY: tr(apiText.atLeastOneChannelIsRequired),
    CSV_COLUMNS: tr(apiText.columnNamesDoNotMatchTheCurrentDriver),
    CSV_REQUIRED: tr(apiText.requiredCsvValueMissing),
    CSV_VALUE: tr(apiText.aChannelValueViolatesDriverConstraints),
    CSV_DUPLICATE: tr(apiText.duplicateChannelIdentifier),
    CSV_AMBIGUOUS: tr(apiText.cannotDistinguishDuplicateChannelNamesCheckAddressesOr),
    UNSAFE_SPREADSHEET: tr(apiText.possibleSpreadsheetFormulaUseTheVersionedCsv),
    DUPLICATE_PID: tr(apiText.duplicatePidInTheFile),
    DUPLICATE_PROPERTY: tr(apiText.duplicatePropertyInTheFile),
    SCHEMA_UNAVAILABLE: tr(apiText.channelMetadataUnavailableIfThisDriverTypeIs),
    SCHEMA_MISMATCH: tr(apiText.fileFieldsDoNotMatchTheInstalledComponent),
    INVALID_VALUE: tr(apiText.aValueViolatesTheComponentSchema),
    INCOMPLETE_GRAPH: tr(apiText.includeTheGraphAllItsNodesAndReferenced),
    PROTECTED_PROPERTY: tr(apiText.aProtectedFieldCannotBeChangedHere),
    NOT_ASSET: tr(apiText.selectAnAsset),
    NOT_WIRE_COMPONENT: tr(apiText.thisComponentIsNotAWireComponent),
    GRAPH_UNAVAILABLE: tr(apiText.theWiresServiceIsNotReady),
    INVALID_SELECTION: tr(apiText.selectTheComponentsAgain),
    PLACEMENT_REQUIRED: tr(apiText.createThisComponentFromWires),
    INVALID_POSITION: tr(apiText.theNodePositionIsOutsideTheAcceptedRange),
    INVALID_GRAPH: tr(apiText.invalidGraphOrDuplicateNode),
    INVALID_EDGE: tr(apiText.duplicateWireOrInvalidEndpoint),
    INVALID_PORT: tr(apiText.portCountIsOutsideTheComponentLimits),
    GRAPH_TOO_LARGE: tr(apiText.theGraphExceedsThisSitesSizeLimit),
    PROTOCOL_MISMATCH: tr(apiText.unexpectedResponseFromTheGateway),
  };
}

export class RequestError extends Error {
  constructor(public code: string, message: string, public status = 0) { super(message); }
}

export function failure(code: string, status = 0) {
  const labels = messages();
  return new RequestError(code, Object.hasOwn(labels, code) ? labels[code] :
    tr(apiText.requestFailed) + " (HTTP " + status + ")", status);
}
function statusCode(status: number) {
  const states: Record<number, string> = { 400: "INVALID_ARGUMENT", 401: "AUTH", 403: "FORBIDDEN",
    404: "NOT_FOUND", 409: "CONFLICT", 413: "RESOURCE_EXHAUSTED", 422: "UNSUPPORTED", 429: "BUSY", 503: "UNAVAILABLE" };
  return states[status] ?? "HTTP";
}

export class LocalSession implements Workspace {
  private token = "";
  private clock?: { server: number; at: number };

  // The deadline comes from the gateway. A workstation or a previously
  // suspended VM may have a different clock. Never extend the server lease.
  gatewayTime() {
    return this.clock ? this.clock.server + performance.now() - this.clock.at : Date.now();
  }
  private lifetime = new AbortController();
  private forceRead = false;
  private readonly pages = new DetailPages((pid, page, q, signal, fresh, locale) => {
    const params = new URLSearchParams({ pid, page: String(page), q, locale });
    if (fresh) params.set("fresh", "true");
    return this.call<Detail>("workspace/v1/detail?" + params, undefined, signal);
  });

  evictDetails() {
    this.pages.evict();
  }

  clearDetails() {
    this.pages.clear();
    this.forceRead = false;
  }

  refreshDetail() {
    this.clearDetails();
    this.forceRead = true;
  }

  cachedDetail(pid: string, page: number, q: string) {
    return this.pages.peek(pid, page, q);
  }

  prefetchDetail(pid: string, page: number, q: string) {
    if (this.token && !this.forceRead && !this.pages.peek(pid, page, q))
      void this.pages.read(pid, page, q).catch(() => {});
  }

  constructor(private onExpired: () => void) {}

  forget() {
    this.lifetime.abort();
    this.lifetime = new AbortController();
    this.token = "";
    this.clock = undefined;
    this.clearDetails();
  }

  // Core's XSRF filter can return 403 before the session filter sees an expired
  // cookie. Probe the existing session without the stale header. Never adopt the
  // token of a new session and never replay the denied request.
  private async checkDenial(status: number, lifetime: AbortSignal) {
    if (!this.token || (status !== 403 && status !== 401)) return;
    this.clearDetails();
    if (status === 403) {
      try {
        const probe = await this.send<{ xsrfToken: string }>("session/v1/xsrfToken", { timeout: 5000 }, true);
        if (probe?.xsrfToken === this.token) return;
      } catch { /* a session that cannot be verified must not keep its data on screen */ }
    }
    lifetime.throwIfAborted();
    this.forget();
    this.onExpired();
    throw failure("AUTH", 401);
  }

  private async send<T>(path: string, opts: RequestOptions, authentication = false): Promise<T> {
    if (!authentication && !this.token) throw failure("AUTH", 401);
    const url = new URL("/services/" + path, location.origin);
    if (!["http:", "https:"].includes(url.protocol) || url.origin !== location.origin || !url.pathname.startsWith("/services/")
        || url.hash || path.includes("\\") || /(^|\/)(\.|\.\.)(\/|$)/.test(path.split("?")[0])) {
      throw failure("INVALID_ARGUMENT", 400);
    }
    const method = opts.method ?? (opts.body === undefined ? "GET" : "POST");
    const mutation = opts.mutation ?? method !== "GET";
    const lifetime = this.lifetime.signal;
    const signal = AbortSignal.any([lifetime, AbortSignal.timeout(opts.timeout ?? (mutation ? 90000 : 30000)),
      ...(opts.signal ? [opts.signal] : [])]);
    const headers = new Headers({ Accept: opts.response ? "*/*" : "application/json" });
    const publicPolicy = path === "session/v1/authenticationInfo";
    if (this.token && !publicPolicy && path !== "session/v1/xsrfToken") headers.set("X-XSRF-Token", this.token);
    if (opts.review) {
      headers.set("X-Operation-Id", opts.review.operationId);
      headers.set("X-Preview", opts.review.fingerprint);
    }
    if (opts.selection) headers.set("X-Selection", opts.selection);
    let body: BodyInit | undefined;
    if (opts.body instanceof FormData || opts.body instanceof Blob) body = opts.body;
    else if (opts.body !== undefined) {
      headers.set("Content-Type", "application/json");
      body = JSON.stringify(opts.body);
    }
    try {
      const response = await fetch(url, {
        signal, method, headers, body, mode: "same-origin", credentials: publicPolicy ? "omit" : "same-origin",
        cache: "no-store", redirect: "error", referrerPolicy: "no-referrer",
      });
      signal.throwIfAborted();
      const status = response.status;
      const server = Date.parse(response.headers.get("Date") ?? "");
      if (Number.isFinite(server)) this.clock = { server: server + 1000, at: performance.now() };
      if (!authentication && (status === 401 || status === 403)) await this.checkDenial(status, lifetime);
      if (!response.ok) {
        const error = await response.json().catch(() => null);
        const code = typeof error?.error === "string" && Object.hasOwn(messages(), error.error)
          ? error.error : statusCode(status);
        if (mutation && (status >= 500 || status === 408)) throw failure("OUTCOME_UNKNOWN", status);
        throw failure(code, status);
      }
      opts.onHeaders?.(response.headers);
      const raw = opts.response === "blob" ? await response.blob() : await response.text();
      signal.throwIfAborted();
      return (opts.response ? raw : raw ? JSON.parse(raw as string) : undefined) as T;
    } catch (e) {
      if (e instanceof RequestError || lifetime.aborted || opts.signal?.aborted) throw e;
      throw failure(mutation ? "OUTCOME_UNKNOWN" : e instanceof SyntaxError ? "PROTOCOL_MISMATCH" : "NETWORK");
    }
  }

  request<T>(path: string, options: RequestOptions = {}) {
    return this.send<T>(path, options);
  }

  private call<T>(path: string, body?: unknown, signal?: AbortSignal) {
    return this.request<T>(path, { body, signal, mutation: body !== undefined && path.startsWith("workspace/") });
  }

  async policy(signal?: AbortSignal): Promise<LoginPolicy> {
    const http = location.protocol === "http:";
    let allowed = !http;
    try {
      const policy = await this.send<LoginPolicy>("session/v1/authenticationInfo", {
        signal, onHeaders(headers) {
          // A 200 from an older Core with an unrestricted port list is not an explicit grant.
          if (http) allowed = headers.get("X-Kura-HTTP-Session") === "allowed";
        },
      }, true);
      if (allowed) return policy;
    } catch (e) {
      if (!http || !(e instanceof RequestError) || ![403, 404].includes(e.status)) throw e;
    }
    return { httpBlocked: true, passwordAuthenticationEnabled: false, certificateAuthenticationEnabled: false };
  }

  capabilities(signal: AbortSignal) {
    return this.request<Capabilities>("local/v1/features", { signal }).then(data => {
      if (!Array.isArray(data?.features) || data.features.some(s => typeof s !== "string") || typeof data.web2 !== "boolean")
        throw failure("PROTOCOL_MISMATCH");
      return data;
    });
  }

  async identity(signal?: AbortSignal) {
    const me = await this.request<Identity>("session/v1/currentIdentity", { signal });
    if (!me?.name || typeof me.name !== "string" || typeof me.passwordChangeNeeded !== "boolean"
        || !Array.isArray(me.permissions) || me.permissions.some(p => typeof p !== "string")) {
      throw failure("PROTOCOL_MISMATCH");
    }
    return me;
  }

  async restore(lockedName?: string): Promise<Identity> {
    this.forget();
    const result = await this.send<{ xsrfToken: string }>("session/v1/xsrfToken", {}, true);
    if (!result?.xsrfToken || typeof result.xsrfToken !== "string") throw failure("PROTOCOL_MISMATCH");
    this.token = result.xsrfToken;
    if (lockedName !== undefined) return { name: lockedName, passwordChangeNeeded: true, permissions: [] };
    return this.identity();
  }

  async login(username?: string, password?: string) {
    this.forget();
    const certificate = username === undefined;
    // The operator may have removed the port while the sign-in form was open.
    if (location.protocol === "http:") {
      if (certificate) throw failure("FORBIDDEN", 403);
      const current = await this.policy();
      if (current.httpBlocked) throw new RequestError("HTTP_BLOCKED", tr(apiText.yourAccountDoesNotHavePermissionToDo), 403);
      if (!current.passwordAuthenticationEnabled) throw failure("FORBIDDEN", 403);
    }
    const auth = await this.send<{ passwordChangeNeeded: boolean; message?: string }>(
      "session/v1/login/" + (certificate ? "certificate" : "password"),
      { method: "POST", body: certificate ? undefined : { username, password }, mutation: false }, true);
    if (typeof auth?.passwordChangeNeeded !== "boolean") throw failure("PROTOCOL_MISMATCH");
    const me = await this.restore(auth.passwordChangeNeeded ? username ?? "" : undefined);
    return { ...me, message: typeof auth.message === "string" ? auth.message : undefined };
  }

  async changePassword(currentPassword: string, newPassword: string) {
    try {
      await this.send("session/v1/changePassword", { body: { currentPassword, newPassword } }, true);
      return await this.restore();
    } catch (e) {
      this.forget();
      throw e;
    }
  }

  async logout() {
    try { await this.send("session/v1/logout", { method: "POST" }, true); }
    finally { this.forget(); }
  }

  directory(
    driver: string | undefined,
    page: number,
    q: string,
    signal: AbortSignal,
  ) {
    const params = new URLSearchParams({ page: String(page), q });
    if (driver !== undefined) params.set("driver", driver);
    return this.call<Directory>(
      "workspace/v1/directory?" + params,
      undefined,
      signal,
    );
  }
  detail(pid: string, page: number, q: string, signal: AbortSignal) {
    signal.throwIfAborted();
    const fresh = this.forceRead;
    this.forceRead = false;
    // A click can join an in-flight prefetch. useResource ignores abandoned reads.
    return this.pages.read(pid, page, q, fresh);
  }
  async activity(signal: AbortSignal, resumeId?: string) {
    const lifetime = this.lifetime.signal;
    const r = await fetch("/services/workspace/v1/activity", {
      redirect: "error", mode: "same-origin",
      credentials: "same-origin",
      headers: {
        Accept: "text/event-stream",
        "X-XSRF-Token": this.token,
        ...(resumeId ? { "Last-Event-ID": resumeId } : {}),
      },
      cache: "no-store",
      signal: AbortSignal.any([signal, lifetime]),
    });
    lifetime.throwIfAborted();
    if (!signal.aborted) await this.checkDenial(r.status, lifetime);
    return r;
  }
  exportChannels(pid: string, signal: AbortSignal) {
    return this.call<ChannelFile>("workspace/v1/channels?" + new URLSearchParams({ pid }), undefined, signal);
  }
  exportGraph(signal: AbortSignal) {
    return this.call<Graph>("workspace/v1/topology/export", undefined, signal);
  }
  topology(signal: AbortSignal) {
    return this.call<Graph>("workspace/v1/topology", undefined, signal);
  }
  sample(pid: string, channels: string[], signal: AbortSignal) {
    if (
      !pid ||
      pid === "." ||
      pid === ".." ||
      pid.includes("/") ||
      pid.includes("\\")
    )
      throw new Error(tr(apiText.realTimeReadsDoNotSupportThisAsset));
    return this.call<Reading[]>(
      "assets/" + encodeURIComponent(pid) + "/_read",
      { channels },
      signal,
    );
  }
  async properties(
    pid: string,
    revision: string,
    changes: Record<string, string>,
  ) {
    try {
      await this.call("workspace/v1/properties", { pid, revision, changes });
    } finally {
      this.refreshDetail();
    }
  }
  async layoutDelta(
    revision: string,
    moves: (Point & { pid: string })[],
    added: Edge[],
    removed: Edge[],
  ) {
    try { await this.call("workspace/v1/layout/delta", { revision, moves, added, removed }); }
    finally { this.refreshDetail(); }
  }
  async layout(
    revision: string,
    moves: (Point & { pid: string })[],
    edges: Edge[],
  ) {
    try {
      await this.call("workspace/v1/layout", { revision, moves, edges });
    } finally {
      this.refreshDetail();
    }
  }
}

export function useResource<T>(
  key: string,
  load: (signal: AbortSignal) => Promise<T>,
) {
  const [retry, refresh] = useState(0);
  const current = JSON.stringify([key, retry]);
  const [state, update] = useState<{
    current: string;
    data?: T;
    error?: string;
  }>();
  useEffect(() => {
    const controller = new AbortController();
    const signal = controller.signal;
    load(signal)
      .then((data) => {
        if (!signal.aborted) update({ current, data });
      })
      .catch((e) => {
        if (!signal.aborted) update({ current, error: e.message });
      });
    return () => controller.abort();
  }, [current]);
  return {
    ...(state?.current === current ? state : {}),
    reload: () => refresh((n) => n + 1),
  };
}
