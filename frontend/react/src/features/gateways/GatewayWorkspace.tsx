// SPDX-License-Identifier: EPL-2.0
import { useEffect, useState, type ReactNode } from "react";

export type GatewayTool = { id: string; title: string; content: ReactNode };
export type GatewaySection<I extends string = string> = {
  title: string;
  icon: I;
  tools: GatewayTool[];
};
type Selection<I extends string> = {
  groups: GatewaySection<I>[];
  group: GatewaySection<I>;
  current: GatewayTool;
};

/** Both entries feed this component an already-authorized menu.
 * A deep link never bypasses that list. The router, credentials and capabilities
 * belong to the caller. Only explicitly retained tools stay mounted off-screen.
 */
export function GatewayWorkspace<I extends string>({
  groups, view, layout, retain, render, unavailable,
}: {
  groups: GatewaySection<I>[];
  view: string;
  layout: (state: Selection<I>, content: ReactNode) => ReactNode;
  retain?: (tool: GatewayTool) => boolean;
  render?: (tool: GatewayTool) => ReactNode;
  unavailable?: ReactNode;
}) {
  const visible = groups.filter(group => group.tools.length);
  const tools = visible.flatMap(group => group.tools);
  const match = tools.find(tool => tool.id === view);
  if (!tools.length || (!match && unavailable !== undefined)) return unavailable ?? null;
  const current = match ?? tools[0];
  const group = visible.find(section => section.tools.includes(current))!;
  const content = tools.map(tool => {
    const active = current === tool;
    const keep = retain?.(tool) === true;
    if (!active && !keep) return null;
    return <ToolPage key={tool.id} active={active} keep={keep}>
      {render ? render(tool) : tool.content}
    </ToolPage>;
  });
  return layout({ groups: visible, group, current }, content);
}

function ToolPage({ active, keep, children }: { active: boolean; keep: boolean; children: ReactNode }) {
  const [visited, setVisited] = useState(active);
  useEffect(() => {
    if (active && keep) setVisited(true);
  }, [active, keep]);
  if (!keep) return active ? children : null;
  if (!active && !visited) return null;
  return <div hidden={!active}>{children}</div>;
}
