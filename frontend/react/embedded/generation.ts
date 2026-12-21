// SPDX-License-Identifier: EPL-2.0
import { backupId, hash, invalid, steps, succeeded, unsent, workflowKey, type Ids, type KeyRecord, type Workflow } from "./keyWorkflow.ts";

export type Evidence = { prepared?: KeyRecord; verified?: KeyRecord; grant?: KeyRecord };
type Step = "preparationId" | "verificationId" | "handoffId" | "revokedHandoff" | "closedHandoff";
export function ids(flow?: Workflow) {
  return Object.fromEntries(steps.map(key => [key, flow ? flow[key] : crypto.randomUUID()])) as Ids;
}
export function preparing(source: KeyRecord, previous?: Workflow): Workflow {
  if (previous?.preparationSent || source.state !== "SOURCE_RECORDED" || source.resultSource !== "ROOT_READ" ||
    !hash(source.sourceKeySha256) || (source.sourceRingSha256 != null && !hash(source.sourceRingSha256))) invalid();
  return { ...previous, schema: workflowKey, ...ids(previous), sourceKeySha256: source.sourceKeySha256,
    sourceRingSha256: source.sourceRingSha256 ?? null, preparationSent: true, verificationSent: false, issuanceSent: false };
}
export function inspect(flow: Workflow, {prepared: p, verified: v, grant: g}: Evidence, plan?: KeyRecord) {
  const original = !!p && p.operationId === flow.preparationId && p.action === "generation-prepare"
    && p.sourceKeySha256 === flow.sourceKeySha256 && (p.sourceRingSha256 ?? null) === flow.sourceRingSha256;
  let prepared = false;
  if (original && succeeded(p,flow.preparationId,"generation-prepare") && hash(p.ringSha256) &&
      hash(p.backupSha256) && p.backupJson) {
    try { prepared = backupId(p.backupJson,true) === flow.preparationId; } catch { /* fail closed */ }
  }
  const linked = prepared && !!v && v.operationId === flow.verificationId && v.action === "generation-backup-verify" &&
    v.preparationId === flow.preparationId && v.ringSha256 === p!.ringSha256 && v.backupSha256 === p!.backupSha256;
  const verified = linked && succeeded(v,flow.verificationId,"generation-backup-verify");
  const planned = verified && plan?.state === "PUBLICATION_PLAN" && plan.preparationId === flow.preparationId &&
    plan.verificationId === flow.verificationId && plan.ringSha256 === p!.ringSha256 && hash(plan.cohortSha256);
  const bound = verified && !!g && steps.every(name => g[name] === flow[name]) && g.ringSha256 === p!.ringSha256 &&
    hash(g.cohortSha256) && g.scope === "ORIGINAL_AUTHORIZATION_ONLY" && g.startupAuthorized === false &&
    (!plan || (planned && g.cohortSha256 === plan.cohortSha256));
  const signed = bound && g!.resultSource === "ROOT_ORIGINAL" && g!.state === "GRANT_RECORDED";
  let replace: Step | undefined;
  if (flow.issuanceSent) {
    if (bound && !g!.token) {
      if (g!.resultSource === "ROOT_ORIGINAL" && g!.state === "GRANT_REVOKED" && g!.mutationWindowOpen === false)
        replace = "revokedHandoff";
      else if (unsent(g!)) replace = g!.resultSource === "ROOT_ADMISSION_CLOSED" ? "closedHandoff" : "handoffId";
    }
  } else if (flow.verificationSent) {
    if (linked && unsent(v!)) replace = "verificationId";
  } else if (flow.preparationSent && original && unsent(p)) replace = "preparationId";
  return { prepared, verified, planned, signed, replace };
}

/** Replace only a proved closed step. A timeout, an empty search or UNKNOWN is never proof. */
export function reopen(flow: Workflow, evidence: Evidence, step: Step): Workflow {
  if (inspect(flow,evidence).replace !== step) invalid();
  const rootClosed = step === "closedHandoff" || (step === "preparationId" ? evidence.prepared :
    step === "verificationId" ? evidence.verified : undefined)?.resultSource === "ROOT_ADMISSION_CLOSED";
  const attempt = { ...ids(flow), step, ...(rootClosed ? { resultSource: "ROOT_ADMISSION_CLOSED" } : {}) };
  const next = { ...flow, closedAttempts: [...(flow.closedAttempts ?? []).slice(-31), attempt], issuanceSent: false };
  if (step === "preparationId") return { ...next, ...ids(), preparationSent: false, verificationSent: false };
  if (step === "verificationId") return { ...next, verificationId: crypto.randomUUID(), verificationSent: false };
  next.handoffId = crypto.randomUUID();
  if (step !== "handoffId") {
    next.publicationId = crypto.randomUUID();
    next.startOperationId = crypto.randomUUID();
  }
  return next;
}
