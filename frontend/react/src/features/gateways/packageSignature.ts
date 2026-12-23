import { ApiError, type Task } from "../../api/client";

// Only an accepted archive task can report a gateway refusal. An HTTP
// permission error at the center still needs the ordinary account advice.
export class RejectedRelease extends ApiError {}

export function packageTaskError(task: Task, action: string) {
  if (
    task.state === "FAILED" &&
    task.error === "FORBIDDEN" &&
    ["install", "upgrade", "reinstall", "install-deb"].includes(action)
  )
    return new RejectedRelease(task.error, 0);
  return new ApiError(task.error ?? "INTERNAL", 0);
}

// The browser only checks the pair and encodes the detached signature.
// Trust is established by the root helper against its local release key.
export async function readPackageSignature(deb: File, signature?: File) {
  if (
    !signature ||
    signature.name !== deb.name + ".sig" ||
    signature.size < 8 ||
    signature.size > 512
  )
    throw new Error("signature");
  const bytes = new Uint8Array(await signature.arrayBuffer());
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}
