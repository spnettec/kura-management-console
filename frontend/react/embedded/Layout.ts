// SPDX-License-Identifier: EPL-2.0
import type { Edge, Graph, Vertex } from "./api";
import { edgeKey } from "./Activity.ts";

export function edgeChanges(before: Edge[], after: Edge[]) {
  if (before === after) return { added: [], removed: [] };
  const old = new Set(before.map(edgeKey));
  const next = new Set(after.map(edgeKey));
  return {
    added: after.filter((e) => !old.has(edgeKey(e))),
    removed: before.filter((e) => !next.has(edgeKey(e))),
  };
}

export function matchesLayout(saved: Graph, revision: string, nodes: Vertex[], edges: Edge[]) {
  if (!saved.revision || saved.revision === revision || saved.nodes.length !== nodes.length ||
      saved.edges.length !== edges.length) return false;
  const index = new Map(saved.nodes.map((node) => [node.pid, node]));
  const links = new Set(saved.edges.map(edgeKey));
  return links.size === edges.length && edges.every((e) => links.has(edgeKey(e))) &&
    nodes.every((n) => {
      const current = index.get(n.pid);
      return current && n.inputs === current.inputs && n.outputs === current.outputs &&
        Math.fround(n.x) === Math.fround(current.x) && Math.fround(n.y) === Math.fround(current.y);
    });
}
