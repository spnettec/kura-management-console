// SPDX-License-Identifier: EPL-2.0
import { api, ApiError, type Gateway, type Session, type Task } from "../../api/client";
import type { components } from "../../api/schema";
import { configuration, configurationPids } from "./model";
import { dedicated, type ComponentReader, type Receipt } from "./ComponentReader";

const invalid = () => new ApiError("PROTOCOL_MISMATCH", 0);
const object = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);

export function configurationSubmission(task: Task, gateway: string, pid: string, revision: string): boolean {
  if (task.gatewayId !== gateway) throw invalid();
  if (task.state !== "SUCCEEDED") return false;
  const value: unknown = task.result;
  if (!object(value) || value.pid !== pid || value.submitted !== true || value.previousRevision !== revision) throw invalid();
  return true;
}

async function readTask(gatewayId: string, user: Session, operation: "kura.configuration.list" | "kura.configuration.get",
  target: components["schemas"]["KuraConfigurationTarget"] | undefined, signal: AbortSignal): Promise<unknown> {
  const accepted = await api<{ id: string }>(`/gateways/${encodeURIComponent(gatewayId)}/tasks`, "POST",
    { operation, idempotencyKey: crypto.randomUUID(), ...(target ? { kuraConfiguration: target } : {}) }, user.csrf, signal);
  const deadline = Date.now() + 35000;
  while (Date.now() < deadline) {
    signal.throwIfAborted();
    const task = await api<Task>(`/tasks/${encodeURIComponent(accepted.id)}`, "GET", undefined, undefined, signal);
    if (task.id !== accepted.id || task.gatewayId !== gatewayId) throw invalid();
    if (!["QUEUED", "RUNNING"].includes(task.state)) {
      if (task.state !== "SUCCEEDED") throw new ApiError(task.error ?? task.state, 0);
      return task.result;
    }
    await new Promise(resolve => setTimeout(resolve, 500));
  }
  throw new ApiError("TASK_PENDING", 0);
}

export function centerReader(gateway: Gateway, user: Session, stale: boolean): ComponentReader {
  const canList = !stale && gateway.enabled !== false && gateway.online && ["operator", "admin"].includes(user.role)
    && gateway.capabilities.includes("kura.configuration.list");
  const canRead = canList && gateway.capabilities.includes("kura.configuration.get");
  const canEdit = canRead && user.role === "admin" && gateway.capabilities.includes("kura.configuration.update");
  async function check(id: string, pid: string, revision: string, signal: AbortSignal): Promise<Receipt> {
    const task = await api<Task>("/tasks/" + encodeURIComponent(id), "GET", undefined, undefined, signal);
    signal.throwIfAborted();
    if (task.id !== id) throw invalid();
    if (configurationSubmission(task, gateway.id, pid, revision)) return { id, state: "submitted" };
    if (task.state === "UNKNOWN") return { id, state: "unknown" };
    if (["QUEUED", "RUNNING"].includes(task.state)) return { id, state: "accepted" };
    return { id, state: task.error === "CONFLICT" ? "conflict" : "failed", error: task.error ?? task.state };
  }
  return {
    canList, canRead, canEdit, check,
    async listPids(signal) {
      if (!canList) throw new ApiError("FORBIDDEN", 403);
      return configurationPids(await readTask(gateway.id, user, "kura.configuration.list", undefined, signal));
    },
    async read(pid, locale, signal) {
      if (!canRead) throw new ApiError("FORBIDDEN", 403);
      return configuration(await readTask(gateway.id, user, "kura.configuration.get", { pid, locale }, signal), pid);
    },
    async submit(patch, _language, signal, observe) {
      if (!canEdit || dedicated(patch.pid)) throw new ApiError("FORBIDDEN", 403);
      const { id } = await api<{ id: string }>("/gateways/" + encodeURIComponent(gateway.id) + "/tasks", "POST",
        { operation: "kura.configuration.update", idempotencyKey: crypto.randomUUID(), kuraConfigurationUpdate: patch }, user.csrf, signal);
      if (typeof id !== "string" || !id) throw invalid();
      const deadline = Date.now() + 35000;
      let receipt: Receipt = { id, state: "accepted" };
      observe(receipt);
      while (Date.now() < deadline) {
        signal.throwIfAborted();
        receipt = await check(id, patch.pid, patch.expectedRevision, signal);
        if (receipt.state !== "accepted") break;
        await new Promise(resolve => setTimeout(resolve, 500));
      }
      return receipt;
    },
  };
}
