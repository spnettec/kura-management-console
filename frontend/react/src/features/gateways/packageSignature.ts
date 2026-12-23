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
