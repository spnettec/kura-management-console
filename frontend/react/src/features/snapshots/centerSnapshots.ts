// SPDX-License-Identifier: EPL-2.0
import { ApiError, api, type Gateway, type Session, type Task } from "../../api/client";
import type { SnapshotReader } from "./SnapshotPanel";

export function centerSnapshots(gateway: Gateway, user: Session, stale: boolean): SnapshotReader {
  const canList = !stale && gateway.enabled !== false && gateway.online && user.role !== "viewer"
    && gateway.capabilities.includes("kura.snapshot.list");
  const canEdit = canList && user.role === "admin" && gateway.capabilities.includes("kura.snapshot.write");
  const path = "/gateways/" + encodeURIComponent(gateway.id) + "/tasks";
  return {
    canList, canEdit,
    async list(signal) {
      if (!canList) throw new ApiError("FORBIDDEN", 403);
      const accepted = await api<{ id: string }>(path, "POST",
        { operation: "kura.snapshot.list", idempotencyKey: crypto.randomUUID() }, user.csrf, signal);
      const deadline = Date.now() + 35000;
      while (Date.now() < deadline) {
        signal.throwIfAborted();
        const task = await api<Task>("/tasks/" + encodeURIComponent(accepted.id), "GET", undefined, undefined, signal);
        if (!accepted.id || task.id !== accepted.id || task.gatewayId !== gateway.id) throw new ApiError("PROTOCOL_MISMATCH", 0);
        if (!["QUEUED", "RUNNING"].includes(task.state)) {
          if (task.state !== "SUCCEEDED" || !Array.isArray(task.result)) throw new ApiError(task.error ?? task.state, 0);
          return task.result.map(String);
        }
        await new Promise(resolve => setTimeout(resolve, 500));
      }
      throw new ApiError("TASK_PENDING", 0);
    },
    async submit(action, latest, target, signal) {
      if (!canEdit) throw new ApiError("FORBIDDEN", 403);
      const accepted = await api<{id: string}>(path, "POST", {
        operation: action === "save" ? "kura.snapshot.save" : "kura.snapshot.rollback",
        idempotencyKey: crypto.randomUUID(),
        ...(action === "save" ? { kuraSnapshotSave: { expectedLatestId: latest } }
          : { kuraSnapshotRollback: { snapshotId: target, expectedLatestId: latest } }),
      }, user.csrf, signal);
      if (!accepted?.id) throw new ApiError("PROTOCOL_MISMATCH", 0);
      return { id: accepted.id, state: "accepted" };
    },
  };
}
