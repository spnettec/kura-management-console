// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { wiresText } from "./i18n/wires.ts";
import { InstanceButton } from "./InstanceControls";
import { LegacyFiles } from "./LegacyFiles";
import type { Management } from "./ChangeReview";
import { graphFile, layoutDraft } from "./GraphFile";
import { FileExchange } from "./FileExchange";
import { tr } from "./language.ts";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  type Graph,
  type Point,
  type Edge,
  type Workspace,
  type Vertex,
  RequestError,
  useResource,
} from "./api";
import { edgeKey, useActivity } from "./Activity";
import { edgeChanges, matchesLayout } from "./Layout";
import { Inspector, State, canLeave, Pager } from "./Drivers";

const W = 155,
  H = 56;
const clamp = (v: number, min: number, max: number) =>
  Math.max(min, Math.min(max, v));
const sameEdge = (a: Edge, b: Edge) =>
  a.emitter === b.emitter &&
  a.receiver === b.receiver &&
  a.emitterPort === b.emitterPort &&
  a.receiverPort === b.receiverPort;
type Camera = Point & { z: number };
type Drag = { pointer: number; start: Point; origin: Point; node?: Vertex };
function fit(nodes: Vertex[], width: number, height: number): Camera {
  if (!nodes.length) return { x: 0, y: 0, z: 1 };
  let l = Infinity,
    t = Infinity,
    r = -Infinity,
    b = -Infinity;
  for (const n of nodes) {
    l = Math.min(l, n.x);
    t = Math.min(t, n.y);
    r = Math.max(r, n.x + W);
    b = Math.max(b, n.y + H);
  }
  const z = clamp(
    Math.min((width - 64) / (r - l), (height - 60) / (b - t)),
    0.015,
    1.2,
  );
  return { x: (width - (r + l) * z) / 2, y: (height - (b + t) * z) / 2, z };
}

export function Wires({ api, access }: { api: Workspace; access?: Management }) {
  const [highlight, set] = useState<string>();
  const { data, error, reload } = useResource("topology", (s) =>
    api.topology(s),
  );
  return data ? (
    <Canvas access={access} api={api} graph={data} highlight={highlight}
      reload={pid => {set(pid); reload();}} />
  ) : (
    <main className="page">
      <State error={error} reload={reload} />
    </main>
  );
}

function Canvas({
  api,
  graph: initial,
  access,
  highlight,
  reload,
}: {
  api: Workspace;
  graph: Graph;
  highlight?: string;
  access?: Management;
  reload: (pid?: string) => void;
}) {
  const [graph, confirmGraph] = useState(initial);
  const canvas = useRef<HTMLCanvasElement>(null);
  const { layer, paths, enabled, status, toggle } = useActivity(api);
  const drag = useRef<Drag | null>(null);
  const [camera, look] = useState<Camera>({ x: 0, y: 0, z: 1 });
  const [size, resize] = useState({ width: 0, height: 0 });
  const [moves, move] = useState(new Map<string, Point>());
  const [edges, wire] = useState(graph.edges);
  const original = useMemo(() => new Set(graph.edges.map(edgeKey)), [graph.edges]);
  const [selected, select] = useState(highlight && initial.nodes.some(n => n.pid === highlight) ? highlight : "");
  const [inspecting, lock] = useState(false);
  const placement = useMemo(() => ({
    x: 40, y: Math.round(initial.nodes.reduce((y,n) => Math.max(y,n.y + 110),50))
  }), [initial]);
  const [query, find] = useState("");
  const [notice, say] = useState("");
  const [busy, working] = useState(false);
  const [blocked, block] = useState(false);
  const [filter, filterTargets] = useState("");
  const [target, targetPid] = useState("");
  const [from, outPort] = useState(0);
  const [to, inPort] = useState(0);
  const [ready, show] = useState(false);
  const [listPage, setListPage] = useState(0);
  const nodes = useMemo(
    () =>
      graph.nodes.map((n) =>
        moves.has(n.pid) ? { ...n, ...moves.get(n.pid) } : n,
      ),
    [graph.nodes, moves],
  );
  const index = useMemo(() => new Map(nodes.map((n) => [n.pid, n])), [nodes]);
  const active = index.get(selected);
  const delta = graph.layoutDelta && !!api.layoutDelta;
  const writable = !!graph.revision && (delta || nodes.length <= 511);
  const { added, removed } = useMemo(
    () => edgeChanges(graph.edges, edges), [graph.edges, edges],
  );
  const dirty = moves.size + added.length + removed.length > 0;
  const targets = useMemo(() => {
    const needle = filter.trim().toLowerCase();
    return graph.nodes.filter((node) => node.pid !== selected && node.inputs > 0 &&
      (!needle || (node.pid + " " + node.name).toLowerCase().includes(needle)));
  }, [graph.nodes, filter, selected]);
  const edit = writable && !blocked && !busy;
  const adjacent = useMemo(
    () =>
      edges.filter((e) => e.emitter === selected || e.receiver === selected),
    [edges, selected],
  );
  const matches = useMemo(
    () =>
      !query
        ? []
        : nodes.filter((n) =>
            (n.name + " " + n.pid).toLowerCase().includes(query.toLowerCase()),
          ),
    [nodes, query],
  );
  const canReset = () =>
    canLeave() && (!dirty || confirm(tr(wiresText.discardUnsavedCanvasChanges)));

  useLayoutEffect(() => {
    const element = canvas.current!;
    const observer = new ResizeObserver(() => {
      const { clientWidth: width, clientHeight: height } = element;
      if (!width || !height) return;
      resize({ width, height });
      const desired = initial.nodes.find(n => n.pid === highlight);
      look(desired ? { x:(width-W)/2-desired.x, y:(height-H)/2-desired.y, z:1 } : fit(initial.nodes, width, height));
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, [initial,highlight]);
  useEffect(() => {
    const el = canvas.current!;
    function wheel(e: WheelEvent) {
      e.preventDefault();
      const { offsetX: x, offsetY: y } = e;
      look((c) => {
        const z = clamp(c.z * Math.exp(-e.deltaY * 0.0015), 0.015, 3);
        return {
          x: x - ((x - c.x) * z) / c.z,
          y: y - ((y - c.y) * z) / c.z,
          z,
        };
      });
    }
    el.addEventListener("wheel", wheel, { passive: false });
    return () => el.removeEventListener("wheel", wheel);
  }, []);

  useLayoutEffect(() => {
    const { width, height } = size;
    if (!width || !height) return;
    const el = canvas.current!,
      dpr = devicePixelRatio;
    const ctx = el.getContext("2d")!;
    if (
      el.width !== Math.round(width * dpr) ||
      el.height !== Math.round(height * dpr)
    ) {
      el.width = Math.round(width * dpr);
      el.height = Math.round(height * dpr);
    }
    if (layer.current) {
      layer.current.width = el.width;
      layer.current.height = el.height;
    }
    paths.current.clear();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);
    const { x, y, z } = camera;
    ctx.translate(x, y);
    ctx.scale(z, z);
    const visible = (l: number, t: number, r: number, b: number) =>
      l * z + x < width &&
      r * z + x >= 0 &&
      t * z + y < height &&
      b * z + y >= 0;
    const port = (n: Vertex, i: number, count: number) =>
      n.y + (H * (i + 1)) / (Math.max(1, count) + 1);
    for (const edge of edges) {
      const a = index.get(edge.emitter),
        b = index.get(edge.receiver);
      if (!a || !b) continue;
      const x1 = a.x + W,
        y1 = port(a, edge.emitterPort, a.outputs),
        x2 = b.x,
        y2 = port(b, edge.receiverPort, b.inputs);
      const dx = Math.max(25, Math.abs(x2 - x1) * 0.4);
      if (
        !visible(
          Math.min(x1, x2 - dx),
          Math.min(y1, y2) - 5,
          Math.max(x1 + dx, x2),
          Math.max(y1, y2) + 5,
        )
      )
        continue;
      // Reuse the very same Bézier geometry for activity. Uncommitted links never blink.
      if (original.has(edgeKey(edge))) {
        const line = new Path2D();
        line.moveTo(x1, y1);
        line.bezierCurveTo(x1 + dx, y1, x2 - dx, y2, x2, y2);
        const pixels = new Path2D();
        pixels.addPath(line, new DOMMatrix([dpr*z, 0, 0, dpr*z, dpr*x, dpr*y]));
        paths.current.set(edgeKey(edge), pixels);
      }
      const highlight = a.pid === selected || b.pid === selected;
      ctx.lineWidth = (highlight ? 2 : 1.3) / z;
      ctx.strokeStyle = highlight ? "#008376" : "#849db3";
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.bezierCurveTo(x1 + dx, y1, x2 - dx, y2, x2, y2);
      ctx.stroke();
      ctx.fillStyle = ctx.strokeStyle;
      ctx.beginPath();
      ctx.moveTo(x2 - 2, y2);
      ctx.lineTo(x2 - 11, y2 - 5);
      ctx.lineTo(x2 - 11, y2 + 5);
      ctx.fill();
    }
    ctx.textBaseline = "middle";
    for (const node of nodes) {
      const { x, y, pid, kind, name } = node;
      if (!visible(x - 5, y - 5, x + W + 5, y + H + 5)) continue;
      const color =
        kind === "asset"
          ? "#007c71"
          : kind === "missing"
            ? "#ba4937"
            : "#396db9";
      const focus = pid === selected;
      ctx.fillStyle = focus ? "#dbf6ef" : "#ffffff";
      ctx.strokeStyle = focus ? "#00786b" : "#b7c9d6";
      ctx.lineWidth = (focus ? 2 : 1) / z;
      ctx.beginPath();
      ctx.roundRect(x, y, W, H, 8);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.roundRect(x + 10, y + 10, 4, H - 20, 2);
      ctx.fill();
      if (z >= 0.21) {
        ctx.fillStyle = "#19334a";
        ctx.font = "600 14px system-ui";
        ctx.fillText(name, x + 22, y + (z < 0.48 ? 28 : 19), W - 30);
        if (z >= 0.48) {
          ctx.fillStyle = color;
          ctx.font = "12px system-ui";
          ctx.fillText(
            kind === "asset"
              ? "Wire Asset"
              : kind === "missing"
                ? tr(wiresText.unregistered)
                : pid,
            x + 22,
            y + 39,
            W - 30,
          );
        }
      }
      if (z >= 0.32) {
        for (const [count, px] of [
          [node.inputs, x],
          [node.outputs, x + W],
        ]) {
          for (let i = 0; i < Math.min(count, 32); i++) {
            ctx.fillStyle = color;
            ctx.beginPath();
            ctx.arc(px, port(node, i, count), 3.3, 0, 2 * Math.PI);
            ctx.fill();
          }
        }
      }
    }
    show(true);
  }, [index, nodes, edges, camera, selected, size, original, layer, paths]);
  function point(e: React.PointerEvent) {
    const box = e.currentTarget.getBoundingClientRect();
    return { x: e.clientX - box.left, y: e.clientY - box.top };
  }
  function choose(pid: string) {
    if (pid !== selected && !canLeave()) return false;
    select(pid);
    targetPid("");
    filterTargets("");
    outPort(0);
    inPort(0);
    find("");
    return true;
  }
  function focus(n: Vertex) {
    if (choose(n.pid))
      look({
        x: (size.width - W) / 2 - n.x,
        y: (size.height - H) / 2 - n.y,
        z: 1,
      });
  }
  function down(e: React.PointerEvent<HTMLCanvasElement>) {
    if (!e.isPrimary || e.button !== 0) return;
    const p = point(e);
    const x = (p.x - camera.x) / camera.z,
      y = (p.y - camera.y) / camera.z;
    const node = nodes
      .slice()
      .reverse()
      .find((n) => x >= n.x && x <= n.x + W && y >= n.y && y <= n.y + H);
    if (node && !choose(node.pid)) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    drag.current = {
      pointer: e.pointerId,
      start: p,
      origin: node ?? camera,
      node,
    };
  }
  function pan(e: React.PointerEvent<HTMLCanvasElement>) {
    const d = drag.current;
    if (!d || d.pointer !== e.pointerId) return;
    const p = point(e),
      dx = p.x - d.start.x,
      dy = p.y - d.start.y;
    if (d.node) {
      if (edit && Math.abs(dx) + Math.abs(dy) > 2) {
        const pid = d.node.pid;
        const x = Math.round(d.origin.x + dx / camera.z);
        const y = Math.round(d.origin.y + dy / camera.z);
        move((old) => {
          const next = new Map(old);
          const start = graph.nodes.find((n) => n.pid === pid);
          if (start && start.x === x && start.y === y) next.delete(pid);
          else next.set(pid, { x, y });
          return next;
        });
      }
    } else look((c) => ({ ...c, x: d.origin.x + dx, y: d.origin.y + dy }));
  }
  function zoom(mult: number) {
    look((c) => {
      const z = clamp(c.z * mult, 0.015, 3);
      return {
        z,
        x: size.width / 2 - ((size.width / 2 - c.x) * z) / c.z,
        y: size.height / 2 - ((size.height / 2 - c.y) * z) / c.z,
      };
    });
  }
  async function save() {
    if (!edit || !dirty || !graph.revision || !canLeave()) return;
    working(true);
    say("");
    let submitted = false;
    try {
      const positions = [...moves].map(([pid, p]) => ({ pid, ...p }));
      if (delta && api.layoutDelta) {
        await api.layoutDelta(graph.revision, positions, added, removed);
      } else {
        await api.layout(graph.revision, positions, edges);
      }
      submitted = true;
      // Read once after dispatch. An uncertain outcome must never trigger a replay.
      const saved = await api.topology(new AbortController().signal);
      if (!matchesLayout(saved, graph.revision, nodes, edges))
        throw new Error(tr(wiresText.theSavedGraphDoesNotMatchThisChange));
      confirmGraph(saved);
      wire(saved.edges);
      move(new Map());
      say(tr(wiresText.savedAndVerified));
    } catch (e) {
      if (submitted || (e instanceof RequestError &&
        ["CONFLICT", "OUTCOME_UNKNOWN"].includes(e.code))) block(true);
      say(submitted ? tr(wiresText.submittedButNotVerifiedReloadTheCanvasDo) : (e as Error).message);
    } finally {
      working(false);
    }
  }
  const nextEdge = {
    emitter: selected,
    emitterPort: from,
    receiver: target,
    receiverPort: to,
  };
  return (
    <main className="page" data-dirty={dirty || busy}>
      <div className="title">
        <h1>{tr(commonText.wiresCanvas)}</h1>
        <span>
          {nodes.length} {tr(commonText.nodes)}　{edges.length} {tr(commonText.wires)}
        </span>
        <div className="actions">
          {api.activity && (
            <button type="button" className="activity-toggle" aria-label={tr(wiresText.wireActivity)}
              aria-pressed={enabled} onClick={toggle}
              title={tr(wiresText.orangeShowsDataInTransitClickToToggle)}>
              <i aria-hidden="true" />{tr(wiresText.activitySummary)} {enabled ? status : tr(commonText.off)}
            </button>
          )}
          <button
            disabled={busy}
            onClick={() => {
              if (canReset()) reload();
            }}
          >
            {tr(commonText.reload)}
          </button>
          {writable && (
            <span role="status" className="layout-status">
              {busy ? tr(wiresText.savingAndVerifying) : dirty
                ? [moves.size ? tr(wiresText.movedNodes, { count: moves.size }) : "",
                   added.length ? tr(wiresText.addedLinks, { count: added.length }) : "",
                   removed.length ? tr(wiresText.removedLinks, { count: removed.length }) : ""].filter(Boolean).join(" · ")
                : notice === tr(wiresText.savedAndVerified) ? notice : tr(wiresText.editable)}
            </span>
          )}
          <button disabled={!edit || !dirty} className="primary" onClick={save}>
            {tr(wiresText.saveCanvas)}
          </button>
        </div>
      </div>
      {notice && notice !== tr(wiresText.savedAndVerified) && <div role="alert">{notice}</div>}
      {!writable && (
        <div className="notice">
          {api.readOnlyReason ?? tr(wiresText.thisTopologyExceedsTheConditionalWriteLimitYou)}
        </div>
      )}
      <div className="wire-tools">
      {access && <InstanceButton access={access} target={{kind:"wire",graph,point:placement}}
        disabled={!writable || dirty || busy || blocked || inspecting} reload={reload}/>}
      {api.legacy && <LegacyFiles api={api.legacy} scope="wires" reload={reload}
        disabled={dirty || busy || blocked || inspecting}/>}
      {access?.exchange && <LegacyFiles api={access.api} scope="wires" reload={reload}
        disabled={dirty || busy || blocked || inspecting}/>}
      {api.exportGraph && <FileExchange format="JSON" filename="kura-layout.json"
        help={tr(wiresText.positionsAndWiresOnlyEditTheFileAnd)}
        disabled={dirty || busy || blocked} writable={writable}
        read={async signal => {
          const latest = await api.exportGraph!(signal);
          if (latest.revision !== graph.revision) throw new Error(tr(wiresText.layoutChangedReloadFirst));
          return graphFile(latest);
        }} preview={async text => {
          const next = layoutDraft(graph, text);
          return () => {
            if (drag.current || !canLeave()) throw new Error(tr(wiresText.finishTheCurrentEditFirst));
            const diff = edgeChanges(graph.edges, next.edges);
            move(next.moves); wire(next.edges); say("");
            return !!(next.moves.size + diff.added.length + diff.removed.length);
          };
        }} />}
      </div>
      <div className="graphgrid">
        <section className="board panel">
          <canvas
            ref={canvas}
            aria-label={tr(wiresText.wiresTopology)}
            data-graph-ready={
              ready ? nodes.length + "-" + edges.length : undefined
            }
            onPointerDown={down}
            onPointerMove={pan}
            onLostPointerCapture={() => (drag.current = null)}
          />
          <canvas className="activity-layer" ref={layer} aria-hidden="true" />
          <div className="finder">
            <input
              type="search"
              aria-label={tr(wiresText.findNode)}
              placeholder={tr(wiresText.searchNodesByNameOrPid)}
              value={query}
              onChange={(e) => find(e.target.value)}
            />
            {query && (
              <div>
                {matches.length
                  ? matches.map((n) => (
                      <button key={n.pid} onClick={() => focus(n)}>
                        {n.name} {n.pid !== n.name ? n.pid : ""}
                      </button>
                    ))
                  : tr(wiresText.noMatchingNodes)}
              </div>
            )}
          </div>
          {!nodes.length && <p className="noGraph">{tr(wiresText.noTopologyOnThisGateway)}</p>}
          <div className="zoom">
            <button onClick={() => zoom(0.8)}>−</button>
            {Math.round(camera.z * 100)}%
            <button onClick={() => zoom(1.25)}>＋</button>
            <button onClick={() => look(fit(nodes, size.width, size.height))}>
              {tr(wiresText.fitView)}
            </button>
          </div>
        </section>
        <section className="panel detail">
          {!active ? (
            <>
              <h2>{tr(wiresText.nodes)}</h2>
              <p>{tr(wiresText.selectANodeToInspectScrollToZoom)}</p>
              <div className="legend">
                <i className="asset" />
                {tr(commonText.assets)} <i className="wire" />
                {tr(wiresText.components)} <i className="missing" />
                {tr(wiresText.unregistered)}
              </div>
              <div className="subtitle">
                <h3>{tr(wiresText.nodeList)}</h3>
                <small>{tr(wiresText.clickToLocate)}</small>
              </div>
              <div className="list nodetable">
                {nodes.slice(listPage * 10, listPage * 10 + 10).map((n) => (
                  <button key={n.pid} onClick={() => focus(n)}>
                    <i className={n.kind} />
                    <div>
                      <b>{n.name}</b>
                      {n.name !== n.pid && <small>{n.pid}</small>}
                    </div>
                    <span>
                      {n.inputs} {tr(wiresText.in)}　{n.outputs} {tr(wiresText.out)}
                    </span>
                  </button>
                ))}
              </div>
              <Pager
                data={{ total: nodes.length, page: listPage, size: 10 }}
                go={setListPage}
              />
            </>
          ) : (
            <>
              <div className="subtitle">
                <h2>{tr(wiresText.nodeDetails)}</h2>
                <button className="quiet" onClick={() => choose("")}>
                  {tr(wiresText.close)}
                </button>
              </div>
              {access && <InstanceButton access={access} target={{kind:"wire",pid:selected,graph}}
                disabled={!writable || dirty || busy || blocked || inspecting} reload={reload}/>}
              <details>
                <summary>{tr(wiresText.relatedWires)} {adjacent.length}</summary>
                {adjacent.map((e, i) => (
                  <div className="connection" key={i}>
                    {e.emitter} [{e.emitterPort}] → {e.receiver} [
                    {e.receiverPort}]
                    <button
                      disabled={!edit}
                      onClick={() => wire(edges.filter((other) => e !== other))}
                    >
                      {tr(commonText.detach)}
                    </button>
                  </div>
                ))}
                {active.outputs > 0 && edit && (
                  <div className="connect">
                    {graph.nodes.length > 40 && (
                      <input className="target-search" type="search" value={filter}
                        aria-label={tr(wiresText.filterReceivers)} placeholder={tr(wiresText.filterReceiversByNameOrPid)}
                        onChange={(e) => { filterTargets(e.target.value); targetPid(""); inPort(0); }} />
                    )}
                    <select size={Math.min(6, Math.max(2, targets.length + 1))}
                      aria-label={tr(wiresText.targetNode)}
                      value={target}
                      onChange={(e) => {
                        targetPid(e.target.value);
                        inPort(0);
                      }}
                    >
                      <option value="">{tr(wiresText.selectReceiver)}</option>
                      {targets.map((n) => (
                          <option key={n.pid} value={n.pid}>
                            {n.pid}
                          </option>
                        ))}
                    </select>
                    <label>
                      {tr(wiresText.output)}
                      <input
                        type="number"
                        min={0}
                        max={active.outputs - 1}
                        value={from}
                        onChange={(e) => outPort(+e.target.value)}
                      />
                    </label>
                    <label>
                      {tr(wiresText.input)}
                      <input
                        type="number"
                        min={0}
                        max={(index.get(target)?.inputs || 1) - 1}
                        value={to}
                        onChange={(e) => inPort(+e.target.value)}
                      />
                    </label>
                    <button
                      disabled={
                        !target ||
                        !Number.isInteger(to) ||
                        !Number.isInteger(from) ||
                        from < 0 ||
                        from >= active.outputs ||
                        to < 0 ||
                        to >= (index.get(target)?.inputs || 0) ||
                        edges.some((e) => sameEdge(e, nextEdge))
                      }
                      onClick={() => wire([...edges, nextEdge])}
                    >
                      {tr(wiresText.addWire)}
                    </button>
                  </div>
                )}
              </details>
              <Inspector key={selected} api={api} access={access} pid={selected} onLock={lock}/>
            </>
          )}
        </section>
      </div>
    </main>
  );
}
