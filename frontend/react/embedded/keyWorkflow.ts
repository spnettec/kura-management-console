// SPDX-License-Identifier: EPL-2.0
import { identityText } from "./i18n/identity.ts";
import type { LocalSession } from "./api";
import { tr } from "./language.ts";

export const intentKey = "yofc.kura.gateway-key.intent.v1";
export const workflowKey = "yofc.kura.gateway-key-generation.workflow.v1";
export const steps = ["preparationId", "verificationId", "handoffId", "publicationId", "startOperationId"] as const;
export type Ids = Record<typeof steps[number], string>;
export type Intent = {
  schema: string; operationId: string; action: "restore" | "backup-create"; expectedKeySha256: string;
};
type Attempt = Ids & { step: string; resultSource?: string };
export type Workflow = Ids & {
  schema: string; sourceKeySha256: string; sourceRingSha256: string | null;
  preparationSent: boolean; verificationSent: boolean; issuanceSent: boolean; closedAttempts?: Attempt[];
};
export type KeyRecord = Partial<Ids> & {
  state: string; action?: string; resultSource?: string; operationId?: string; sourceKeySha256?: string;
  keyReady?: boolean; keySha256?: string; backupOperationId?: string; backupJson?: string; error?: string;
  keyChanged?: boolean; sameDeviceKey?: boolean; restoreAllowed?: boolean; createdAt?: string;
  sourceRingSha256?: string | null; ringSha256?: string; backupSha256?: string; cohortSha256?: string;
  startupAuthorized?: boolean; mutationWindowOpen?: boolean; scope?: string; token?: string;
  kind?: string; closeAllowed?: boolean; reviewSha256?: string; archiveAllowed?: boolean; continueAllowed?: boolean;
  archived?: boolean;
};
export const uuid = (value: unknown): value is string =>
  typeof value === "string" && /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(value);
export const hash = (value: unknown): value is string => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
export function invalid(): never { throw new Error(tr(identityText.unexpectedRecordCheckTheOriginalOperationId)); }
export function storageFault(): never {
  throw new Error(tr(identityText.theOperationRecordChangedOrCouldNotBe));
}
export function passphrase(data: FormData, confirm = false) {
  const value = String(data.get("passphrase") ?? "");
  if (Array.from(value).length < 12 || Array.from(value).length > 256 || value.includes("\0") ||
    (confirm && value !== data.get("repeat"))) throw new Error(tr(identityText.use12256CharactersAndCheckThePassphrase));
  return value;
}
export function backupId(raw: string, generation = false): string {
  if (!raw || new TextEncoder().encode(raw).length > 49152) invalid();
  let value;
  try { value = JSON.parse(raw); } catch { invalid(); }
  if (!value || Object.keys(value).length !== 3 || !uuid(value.operationId)
    || value.format !== (generation ? "yofc-kura-gateway-key-generations-v1" : "yofc-kura-gateway-master-key-v1")
    || typeof value.encrypted !== "string" || value.encrypted.length < 4 || value.encrypted.length > 32768
    || value.encrypted.length % 4 || !/^[A-Za-z0-9+/]*={0,2}$/.test(value.encrypted)) invalid();
  return value.operationId;
}

function validIds(value: Ids) {
  return steps.every(key => uuid(value[key])) && new Set(steps.map(key => value[key])).size === steps.length;
}
export function parseFlow(raw: string): Workflow {
  if (raw.length > 16384) storageFault();
  const value: Workflow = JSON.parse(raw);
  if (!value || value.schema !== workflowKey || !validIds(value)
    || !hash(value.sourceKeySha256) || !(value.sourceRingSha256 === null || hash(value.sourceRingSha256))
    || [value.preparationSent,value.verificationSent,value.issuanceSent].some(flag => typeof flag !== "boolean")
    || (value.issuanceSent && !value.verificationSent) || (value.verificationSent && !value.preparationSent)
    || Object.keys(value).length !== (value.closedAttempts !== undefined ? 12 : 11)) storageFault();
  if (value.closedAttempts !== undefined && (!Array.isArray(value.closedAttempts) || value.closedAttempts.length > 32 ||
    value.closedAttempts.some(attempt => !validIds(attempt) || !["preparationId","verificationId","handoffId","revokedHandoff","closedHandoff"].includes(attempt.step) ||
      Object.keys(attempt).length !== (attempt.resultSource === "ROOT_ADMISSION_CLOSED" ? 7 : 6)))) storageFault();
  return value;
}
export function parseIntent(raw: string): Intent {
  if (raw.length > 1024) storageFault();
  const value: Intent = JSON.parse(raw);
  if (!value || value.schema !== intentKey || Object.keys(value).length !== 4 || !uuid(value.operationId)
    || !(value.action === "backup-create" && value.expectedKeySha256 === "" ||
        value.action === "restore" && hash(value.expectedKeySha256))) storageFault();
  return value;
}
export function publicRecord<T>(key: string, parse: (raw:string) => T) {
  try {
    const raw = localStorage.getItem(key);
    return { raw, data: raw === null ? undefined : parse(raw), fault: false };
  } catch { return { raw: null, data: undefined, fault: true }; }
}
export async function persist(key: string, previous: string | null, next: Workflow | Intent | null) {
  if (!navigator.locks) storageFault();
  await navigator.locks.request(key === workflowKey ? "yofc-kura-key-generation-workflow" : intentKey,
    { ifAvailable: true }, lock => {
      if (!lock || localStorage.getItem(key) !== previous) storageFault();
      const raw = next && JSON.stringify(next);
      if (raw === null) localStorage.removeItem(key);
      else {
        if (key === workflowKey) parseFlow(raw); else parseIntent(raw);
        localStorage.setItem(key, raw);
      }
      if (localStorage.getItem(key) !== raw) storageFault();
    });
}

export function keyCall<T = KeyRecord>(api: LocalSession, signal: AbortSignal, action: string, body: object = {}) {
  return api.request<T>("local/v1/keys/" + action, { signal, body,
    mutation: ["create","restore","prepare","verify","issue","archive-record","close"].includes(action) });
}

export function succeeded(record: KeyRecord | undefined, id: string, action: string) {
  return record?.operationId === id && record.action === action && record.state === "SUCCEEDED" &&
    record.resultSource === "ROOT_ORIGINAL";
}
export function terminal(intent: Intent, record?: KeyRecord) {
  if (record?.operationId !== intent.operationId || record.action !== intent.action) return false;
  if (succeeded(record,intent.operationId,intent.action)) {
    if (intent.action === "restore") return intent.expectedKeySha256 === record.keySha256;
    try { return !!record.backupJson && backupId(record.backupJson) === intent.operationId; } catch { return false; }
  }
  if (unsent(record)) return intent.action === "backup-create" || record.keySha256 === intent.expectedKeySha256;
  return record.state === "REJECTED" && record.resultSource === "SERVER_PREFLIGHT" &&
    Boolean(record.error && record.error !== "UNKNOWN");
}
export function unsent(row: KeyRecord) {
  return row.state === "NOT_DISPATCHED" && row.resultSource === "SERVER_NO_DISPATCH" && row.error === "ADMISSION_BLOCKED"
    || row.state === "NOT_ADMITTED" && row.resultSource === "ROOT_ADMISSION_CLOSED" && row.error === "ORIGINAL_ADMISSION_CLOSED";
}
