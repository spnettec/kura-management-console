// SPDX-License-Identifier: EPL-2.0
import { wiresText } from "./i18n/wires.ts";
import type { Edge, Graph, Point } from "./api";
import { edgeKey } from "./Activity.ts";
import { edgeChanges } from "./Layout.ts";
import { tr } from "./language.ts";

const format = "kura.layout.v1";
const bytes = (value: string) => new TextEncoder().encode(value).length;
const invalid = () => new Error(tr(wiresText.invalidLayoutNodesPortsOrCoordinates));
const limit = () => new Error(tr(wiresText.limitTo2MibPerFile512Kib));
function exact(row: unknown, columns: string[]) {
  return row && typeof row === "object" && !Array.isArray(row) &&
    Object.keys(row).length === columns.length && columns.every(k => Object.hasOwn(row, k));
}
export function graphFile(graph: Graph) {
  // Only the drawing. Never serialize component properties or the native wire snapshot.
  const value = JSON.stringify({ format, revision: graph.revision, nodes: graph.nodes.map(
    ({ pid, x, y }) => ({ pid, x, y })), edges: graph.edges.map(
    ({ emitter, emitterPort, receiver, receiverPort }) => ({ emitter, emitterPort, receiver, receiverPort })) }, null, 2);
  if (bytes(value) > 2 * 1024 * 1024 || graph.nodes.length > 4096 || graph.edges.length > 4096) throw limit();
  return value;
}
export function layoutDraft(graph: Graph, text: string) {
  if (bytes(text) > 2 * 1024 * 1024) throw limit();
  let file;
  try { file = JSON.parse(text); } catch { throw invalid(); }
  if (!exact(file, ["format", "revision", "nodes", "edges"]) || file.format !== format ||
      !Array.isArray(file.nodes) || file.nodes.length !== graph.nodes.length || !Array.isArray(file.edges)) throw invalid();
  if (!graph.revision || file.revision !== graph.revision) {
    throw new Error(tr(wiresText.layoutChangedReloadAndExportItAgain));
  }
  if (file.nodes.length > 4096 || file.edges.length > 4096) throw limit();
  const nodes = new Map(graph.nodes.map(n => [n.pid, n]));
  const seen = new Set<string>();
  const moves = new Map<string, Point>();
  for (const node of file.nodes) {
    if (!exact(node, ["pid", "x", "y"])) throw invalid();
    const { pid, x, y } = node;
    const before = nodes.get(pid);
    if (!before || seen.has(pid) || !Number.isFinite(x) || !Number.isFinite(y) ||
        Math.abs(x) > 1e6 || Math.abs(y) > 1e6) throw invalid();
    seen.add(pid);
    if (Math.fround(x) !== Math.fround(before.x) || Math.fround(y) !== Math.fround(before.y)) moves.set(pid, { x, y });
  }
  const links = new Set<string>();
  const edges: Edge[] = [];
  for (const row of file.edges) {
    if (!exact(row, ["emitter", "receiver", "emitterPort", "receiverPort"])) throw invalid();
    const { emitter, receiver, emitterPort, receiverPort } = row;
    const source = nodes.get(emitter), target = nodes.get(receiver);
    const key = edgeKey(row);
    if (!source || !target || emitter === receiver || links.has(key) ||
        !Number.isInteger(emitterPort) || emitterPort < 0 || emitterPort >= source.outputs ||
        !Number.isInteger(receiverPort) || receiverPort < 0 || receiverPort >= target.inputs) throw invalid();
    links.add(key); edges.push({ emitter, receiver, emitterPort, receiverPort });
  }
  const { added, removed } = edgeChanges(graph.edges, edges);
  const change = { revision: graph.revision, moves: [...moves].map(([pid, p]) => ({ pid, ...p })),
    ...(graph.layoutDelta ? { added, removed } : { edges }) };
  if ((!graph.layoutDelta && graph.nodes.length > 511) || bytes(JSON.stringify(change)) > 512 * 1024) throw limit();
  return { moves, edges };
}
