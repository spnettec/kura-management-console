import { gatewayUrl, type GatewayRoute } from "./gatewayRoute";
import { useEffect, useState } from "react";
import { capabilityLabel } from "../../i18n/core";
import { Alert, Button, Input, Popover, Empty } from "antd";
import { AgentVersion } from "./AgentVersion";
import type { Gateway, Session } from "../../api/client";
import { useI18n } from "../../i18n/I18n";
import {
  bytes,
  healthOf,
  metrics,
  pct,
  reading,
  thresholds,
  type Filter,
  type Metric,
} from "./health";

const paths = {
  back: "M20 12H4m7-7-7 7 7 7",
  box: "m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5",
  network: "M9 3h6v5H9zM3 16h6v5H3zM15 16h6v5h-6zM12 8v4m-6 4v-4h12v4",
  shield: "m12 2 8 3v6q0 7-8 11-8-4-8-11V5zM8 12l3 3 5-6",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 7v5l3 2",
  next: "m9 6 6 6-6 6",
  cpu: "M6 5h12a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1ZM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
  memory: "M2 6h20v12H2zM6 10v3m4-3v3m4-3v3m4-3v3M6 18v2m4-2v2m4-2v2m4-2v2",
  heap: "m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5",
  search: "M17 10A7 7 0 1 1 3 10a7 7 0 0 1 14 0ZM15 15l6 6",
  device: "M3 5h18v6H3zM3 14h18v5H3zM6 8h1m-1 8.5h1M17 8h1m-1 8.5h1",
  refresh: "M20 10a8 8 0 1 0-1 6M20 4v6h-6",
  pulse: "M2 12h5l3-8 4 16 3-8h5",
  tasks: "M9 6h12M9 12h12M9 18h12M3 6h1m-1 6h1m-1 6h1",
  settings: "M3 6h7m5 0h6M3 18h4m5 0h9M10 3h5v6h-5zM7 15h5v6H7z",
  info: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 11v5m0-9v.3",
};
export function Icon({ name }: { name: keyof typeof paths }) {
  return (
    <svg
      aria-hidden="true"
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name]} />
    </svg>
  );
}

function Heartbeat({ gateway: g }: { gateway: Gateway }) {
  const { t, dateTime } = useI18n();
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    if (!g.online) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [g.online]);
  if (!g.lastSeen) return <span className="muted">{t("gateway.waiting")}</span>;
  const seconds = Math.floor((now - Date.parse(g.lastSeen)) / 1000);
  return (
    <time dateTime={g.lastSeen} title={dateTime(g.lastSeen)}>
      {seconds >= 0 && seconds < 60
        ? t("health.recent", { value: seconds })
        : dateTime(g.lastSeen)}
    </time>
  );
}

function Meter({ metric, value }: { metric: Metric; value?: number }) {
  return (
    <div
      className={`meter ${metric} ${value != null && value >= thresholds[metric] ? "high" : ""}`}
    >
      <strong>{pct(value)}</strong>
      <div className="track" aria-hidden="true">
        <i style={{ width: (value ?? 0) + "%" }} />
      </div>
    </div>
  );
}

function Resource({ g, k }: { g: Gateway; k: Metric }) {
  const { t } = useI18n();
  const m = g.health?.memory;
  const j = g.health?.jvm;
  const h = j?.hotspot;
  const value = reading(g, k);
  if (!g.online || g.enabled === false) return <>—</>;
  if (k === "heap" && j && !h)
    return (
      <span className="muted">
        {j.processes ? t("health.noHeap") : t("health.noJvm")}
      </span>
    );
  const detail =
    k === "memory" && m
      ? bytes(m.totalBytes - m.availableBytes) + " / " + bytes(m.totalBytes)
      : k === "heap" && h
        ? bytes(h.heapUsedBytes) + " / " + bytes(h.heapCommittedBytes)
        : "";
  return (
    <div className="resource" title={detail}>
      <Meter metric={k} value={value} />
      {detail && <small>{detail}</small>}
    </div>
  );
}

function onlineIp(g: Gateway, stale: boolean) {
  return !stale && g.online && g.enabled !== false ? g.ipAddress || null : null;
}

export function GatewayIp({ gateway, stale }: { gateway: Gateway; stale: boolean }) {
  const { t } = useI18n();
  const ip = onlineIp(gateway, stale);
  const peer = ip && gateway.ipSource === "peer";
  return (
    <span className="gateway-ip" title={peer ? t("gateway.peerHint") : undefined}>
      <bdi>{ip ?? "---"}</bdi>
      {peer && <small>{t("gateway.peer")}</small>}
    </span>
  );
}

export function GatewayStatus({
  gateway: g,
  stale,
}: {
  gateway: Gateway;
  stale: boolean;
}) {
  const { t } = useI18n();
  return (
    <span className={`status ${stale ? "unknown" : healthOf(g)}`}>
      <i />
      {stale
        ? "—"
        : g.enabled === false
          ? t("health.disabled")
          : g.online
            ? t("gateway.online")
            : t("gateway.offline")}
    </span>
  );
}

function VitalCard({ g, k }: { g: Gateway; k: Metric }) {
  const { t } = useI18n();
  const m = g.health?.memory;
  const j = g.health?.jvm;
  const h = j?.hotspot;
  const value = reading(g, k);
  const high = value != null && value >= thresholds[k];
  const note =
    k === "memory" && m && value != null
      ? bytes(m.totalBytes - m.availableBytes) + " / " + bytes(m.totalBytes)
      : k === "heap" && h && value != null
        ? bytes(h.heapUsedBytes) + " / " + bytes(h.heapCommittedBytes)
        : k === "heap" && j && !h
          ? j.processes
            ? t("health.noHeap")
            : t("health.noJvm")
          : value == null
            ? t("health.unavailable")
            : t("detail.threshold", { value: thresholds[k] });
  return (
    <section className={`vital-card ${k}${high ? " high" : ""}`}>
      <div>
        <h3>{t(`health.${k}`)}</h3>
        <strong>{pct(value)}</strong>
        <small>{note}</small>
        {high && <span className="warn">{t("health.attention")}</span>}
      </div>
      <div className="gauge" aria-hidden="true">
        <svg viewBox="0 0 96 96">
          <circle cx="48" cy="48" r="42" />
          {value != null && value > 0 && (
            <circle
              cx="48"
              cy="48"
              r="42"
              pathLength="100"
              strokeDasharray={`${Math.min(100, value)} 100`}
            />
          )}
        </svg>
        <Icon name={k} />
      </div>
    </section>
  );
}

function bridgeLabel(g: Gateway) {
  if (g.kuraAvailable) return "gateway.connected";
  switch (g.health?.bridgeStatus) {
    case "NOT_INSTALLED": return "health.bridgeMissing";
    case "UNAUTHORIZED": return "health.bridgePending";
    case "DISCONNECTED": return "health.bridgeFault";
    default: return "health.notLinked";
  }
}

export function VitalDetails({
  gateway: g,
  stale,
}: {
  gateway: Gateway;
  stale: boolean;
}) {
  const { t, dateTime } = useI18n();
  const online = g.online && g.enabled !== false && !stale;
  const j = online ? g.health?.jvm : null;
  const h = j?.hotspot;
  const minutes = Math.floor(g.uptimeSeconds / 60);
  const uptime =
    minutes >= 60
      ? t("health.hours", {
          hours: Math.floor(minutes / 60),
          minutes: minutes % 60,
        })
      : minutes > 0
        ? t("health.minutes", { value: minutes })
        : t("health.seconds", { value: g.uptimeSeconds ?? 0 });
  const panels = [
    {
      title: t("detail.agent"),
      icon: "device",
      rows: [
        [t("detail.agentVersion"), g.agentVersion],
        [t("health.uptime"), online ? uptime : null],
        [t("gateway.heartbeat"), dateTime(g.lastSeen)],
        [t("gateway.revision"), g.revision],
        [
          t("health.bridge"),
          online ? t(bridgeLabel(g)) : null,
        ],
      ],
    },
    {
      title: t("detail.jvm"),
      icon: "heap",
      rows: [
        [t("health.jvm"), j?.processes],
        [t("health.rss"), bytes(j?.rssBytes)],
        [t("health.osThreads"), j?.osThreads],
        [t("health.threads"), h?.liveThreads],
        [t("health.gc"), h?.gcCollections],
      ],
    },
  ] as const;
  return (
    <div className="vitals">
      {online ? (
        <div className="vital-meters">
          {metrics.map((k) => (
            <VitalCard key={k} g={g} k={k} />
          ))}
        </div>
      ) : (
        !stale && (
          <Alert
            type="warning"
            showIcon
            title={
              g.enabled === false
                ? t("health.disabled")
                : t("health.offlineHint")
            }
          />
        )
      )}
      <div className="vital-panels">
        {panels.map((panel) => (
          <section key={panel.icon} className="vital-info">
            <h3>
              <Icon name={panel.icon} />
              {panel.title}
            </h3>
            <dl>
              {panel.rows.map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd>{value ?? "—"}</dd>
                </div>
              ))}
            </dl>
            {panel.icon === "heap" && j && j.processes > 0 && (
              <small>
                {h
                  ? t("health.heapHint", { seen: h.observed, all: j.processes })
                  : t("health.jvmHint")}
              </small>
            )}
          </section>
        ))}
      </div>
      <details className="caps">
        <summary>
          {t("gateway.capabilities")} ({g.capabilities.length})
        </summary>
        <div>
          {g.capabilities.map((c) => (
            <span key={c} title={c}>
              {capabilityLabel(t, c)}
            </span>
          ))}
        </div>
      </details>
    </div>
  );
}

export function HealthBoard({
  user, refresh,
  items,
  stale,
  follow,
}: {
  user: Session;
  refresh: () => void;
  items: Gateway[];
  stale: boolean;
  follow: GatewayRoute["follow"];
}) {
  const { t } = useI18n();
  const [filter, setFilter] = useState<Filter>("all");
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<Metric | "priority" | "name">("priority");
  const [page, setPage] = useState(0);
  const counts = {
    all: items.length,
    good: 0,
    attention: 0,
    unknown: 0,
    off: 0,
  };
  items.forEach((g) => counts[healthOf(g)]++);
  const online = counts.all - counts.off;
  const rate = counts.all ? (online / counts.all) * 100 : 0;
  const priority = { attention: 0, off: 1, unknown: 2, good: 3 };
  const term = search.trim().toLowerCase();
  const filtered = items
    .filter(
      (g) =>
        (filter === "all" || healthOf(g) === filter) &&
        [g.name, g.id, onlineIp(g, stale) ?? ""].some((v) => v.toLowerCase().includes(term)),
    )
    .sort((a, b) => {
      if (sort === "name") return a.name.localeCompare(b.name);
      const diff =
        sort === "priority"
          ? priority[healthOf(a)] - priority[healthOf(b)]
          : (reading(b, sort) ?? -1) - (reading(a, sort) ?? -1);
      return diff || a.id.localeCompare(b.id, undefined, { numeric: true });
    });
  const pages = Math.max(1, Math.ceil(filtered.length / 20));
  const current = Math.min(page, pages - 1);
  const visible = filtered.slice(current * 20, current * 20 + 20);
  const filters: Filter[] = ["all", "attention", "off", "unknown", "good"];
  function choose(k: Filter) {
    setFilter(k);
    setPage(0);
  }
  const labels = [
    t("gateway.name"),
    t("gateway.ip"),
    t("gateway.channel"),
    ...metrics.map((k) => t(`health.${k}`)),
    t("health.bridge"),
    t("gateway.heartbeat"),
    t("gateway.actions"),
  ];
  return (
    <>
      <section className="overview-grid" aria-label={t("health.summary")}>
        <div className="availability">
          <div className="ring">
            <svg aria-hidden="true" viewBox="0 0 100 100">
              <circle cx="50" cy="50" r="43" />
              <circle
                cx="50"
                cy="50"
                r="43"
                pathLength="100"
                strokeDasharray={`${stale ? 0 : rate} 100`}
              />
            </svg>
            <strong>
              {items.length && !stale ? Math.round(rate) + "%" : "—"}
            </strong>
            <small>{t("health.rate")}</small>
          </div>
          <div>
            <span>{t("health.agent")}</span>
            <div className="fraction">
              {stale ? "—" : online}
              <small> / {counts.all}</small>
            </div>
            <small>
              {t("health.bridge")} ·{" "}
              {stale
                ? "—"
                : items.filter((g) => g.online && g.kuraAvailable).length}
            </small>
          </div>
        </div>
        {metrics.map((k) => {
          const values = items
            .map((g) => reading(g, k))
            .filter((n): n is number => n != null);
          const avg =
            !stale && values.length
              ? values.reduce((a, b) => a + b, 0) / values.length
              : undefined;
          return (
            <button
              type="button"
              key={k}
              className={`metric-card ${k}`}
              aria-pressed={sort === k}
              onClick={() => {
                setSort(sort === k ? "priority" : k);
                setPage(0);
              }}
            >
              <span>
                <i>
                  <Icon name={k} />
                </i>
                {t(`health.${k}`)}
              </span>
              <Meter metric={k} value={avg} />
              <small>
                {stale || !values.length
                  ? t("health.unavailable")
                  : t("health.average", { count: values.length })}
              </small>
            </button>
          );
        })}
      </section>
      <section className="fleet" aria-labelledby="fleet-heading">
        <div className="fleet-toolbar">
          <div className="fleet-heading">
            <h2 id="fleet-heading">{t("health.fleet")}</h2>
            <Popover
              trigger="click"
              placement="bottomLeft"
              content={
                <div className="rules">
                  {t("health.explain")} {t("health.coverage")}
                </div>
              }
            >
              <button
                type="button"
                aria-label={t("health.rule")}
                className="icon-button"
              >
                <Icon name="info" />
              </button>
            </Popover>
          </div>
          <div className="fleet-search">
            <Input
              allowClear
              prefix={<Icon name="search" />}
              aria-label={t("health.search")}
              placeholder={t("health.search")}
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(0);
              }}
            />
            <select
              aria-label={t("health.sort")}
              value={sort}
              onChange={(e) => {
                setSort(e.target.value as typeof sort);
                setPage(0);
              }}
            >
              <option value="priority">{t("health.priority")}</option>
              <option value="name">{t("gateway.name")} A–Z</option>
              {metrics.map((k) => (
                <option key={k} value={k}>
                  {t(`health.${k}`)} ↓
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="filters" role="group" aria-label={t("health.filter")}>
          {filters.map((k) => (
            <button
              key={k}
              type="button"
              className={k}
              aria-pressed={k === filter}
              onClick={() => choose(k)}
            >
              {k !== "all" && <i />}
              {t(`health.${k}`)} <b>{counts[k]}</b>
            </button>
          ))}
        </div>
        {visible.length ? (
          <table className="fleet-table">
            <caption className="sr-only">{t("health.summary")}</caption>
            <thead>
              <tr>
                {labels.map((label, i) => (
                  <th key={i} scope="col">
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {visible.map((g) => {
                const high = metrics.filter(
                  (k) => (reading(g, k) ?? 0) >= thresholds[k],
                );
                return (
                  <tr key={g.id}>
                    <th scope="row">
                      <div className="device-cell">
                        <i>
                          <Icon name="device" />
                        </i>
                        <div className="device-details">
                        <a
                          href={gatewayUrl(g.id)}
                          className="gateway-link"
                          onClick={follow}
                        >
                          <strong>{g.name}</strong>
                          <span>{g.id}</span>
                        </a>
                        <AgentVersion compact gateway={g} user={user} stale={stale} refresh={refresh} />
                        </div>
                      </div>
                    </th>
                    <td data-label={labels[1]}>
                      <GatewayIp gateway={g} stale={stale} />
                    </td>
                    <td data-label={labels[2]}>
                      <GatewayStatus gateway={g} stale={stale} />
                      {!stale && high.length > 0 && (
                        <small className="warn">
                          {high
                            .map((k) =>
                              t("health.high", { label: t(`health.${k}`) }),
                            )
                            .join(" / ")}
                        </small>
                      )}
                    </td>
                    {metrics.map((k, i) => (
                      <td key={k} data-label={labels[i + 3]}>
                        {stale ? "—" : <Resource g={g} k={k} />}
                      </td>
                    ))}
                    <td data-label={labels[6]}>
                      {!stale && g.online ? (
                        <span className={g.kuraAvailable ? "linked" : "muted"}>
                          {t(bridgeLabel(g))}
                        </span>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td data-label={labels[7]}>
                      <Heartbeat gateway={g} />
                    </td>
                    <td className="row-actions">
                      <a href={gatewayUrl(g.id)} onClick={follow}>
                        {t("health.open")}
                      </a>
                      <a href={gatewayUrl(g.id, "logs")} onClick={follow}>
                        {t("logs.title")}
                      </a>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        ) : (
          <Empty
            description={items.length ? t("health.none") : t("gateway.empty")}
          >
            {!!items.length && (
              <Button
                onClick={() => {
                  choose("all");
                  setSearch("");
                }}
              >
                {t("health.clear")}
              </Button>
            )}
          </Empty>
        )}
        <div className="pagination">
          <span>
            {t("health.count", {
              shown: visible.length,
              total: filtered.length,
            })}
          </span>
          {pages > 1 && (
            <div>
              <Button disabled={!current} onClick={() => setPage(current - 1)}>
                {t("pagination.previous")}
              </Button>{" "}
              {t("health.page", { page: current + 1, count: pages })}{" "}
              <Button
                disabled={current + 1 === pages}
                onClick={() => setPage(current + 1)}
              >
                {t("pagination.next")}
              </Button>
            </div>
          )}
        </div>
      </section>
    </>
  );
}
