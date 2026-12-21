import { Button, Input, Empty } from "antd";
import { useCallback, useEffect, useRef, useState, type UIEvent } from "react";
import { api, ApiError, type Gateway, type Session } from "../../api/client";
import type { components } from "../../api/schema";
import { translatedCode } from "../../i18n/core";
import { errorText, useI18n } from "../../i18n/I18n";
import { Icon } from "./HealthBoard";

type Source = components["schemas"]["ReadServiceLogs"]["source"];
type Activity = components["schemas"]["GatewayLogEntry"];
type Tail = components["schemas"]["ServiceLogs"];
const sources = {
  application: "/var/log/kura.log",
  kura: "kura.service · systemd",
  agent: "kura-management-agent-v2.service · systemd",
} as const;
const events = {
  "gateway.register": "logs.register",
  "gateway.logs.agent": "logs.readAgent",
  "gateway.logs.kura": "logs.readKura",
  "gateway.logs.application": "logs.readApplication",
  online: "logs.online",
  offline: "logs.off",
  heartbeat: "logs.heartbeat",
  bridgeUp: "logs.bridgeUp",
  bridgeDown: "logs.bridgeDown",
} as const;

function ActivityTable({
  items,
  filter,
}: {
  items: Activity[];
  filter: string;
}) {
  const { t, dateTime } = useI18n();
  const rows = items
    .map((item) => {
      const event =
        item.kind === "task"
          ? translatedCode(t, "operation", item.operation ?? -1)
          : t(events[item.kind]);
      const category = t(
        item.kind === "task" || item.kind.startsWith("gateway.")
          ? "logs.action"
          : "logs.connection",
      );
      const time = dateTime(item.at);
      const state = item.state ? translatedCode(t, "state", item.state) : "—";
      return { item, event, time, state, category };
    })
    .filter(({ item, event, time, state, category }) =>
      [event, time, state, category, item.id]
        .join(" ")
        .toLowerCase()
        .includes(filter),
    );
  if (!rows.length)
    return <Empty description={t(filter ? "logs.noMatches" : "logs.empty")} />;
  return (
    <table className="activity-table">
      <thead>
        <tr>
          <th scope="col">{t("logs.time")}</th>
          <th scope="col">{t("logs.type")}</th>
          <th scope="col">{t("logs.event")}</th>
          <th scope="col">{t("logs.result")}</th>
        </tr>
      </thead>
      <tbody>
        {rows.map(({ item, event, time, state, category }, index) => (
          <tr key={item.id ?? index}>
            <td>
              <time dateTime={item.at}>{time}</time>
            </td>
            <td>
              <span
                className={item.state ? "activity-operation" : "activity-link"}
              >
                {category}
              </span>
            </td>
            <td>
              {event}
              {item.id && <code title={item.id}>{item.id.slice(0, 8)}</code>}
            </td>
            <td data-state={item.state}>{state}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

type History = Tail | components["schemas"]["GatewayLogs"];

// The transport sends chronological pages. Keep the existing viewport fixed
// while appending older records and preserve multiline journal messages.
function appendPage(previous: History | undefined, page: History): History {
  if ("items" in page)
    return {
      ...page,
      items:
        previous && "items" in previous
          ? [...previous.items, ...page.items]
          : page.items,
    };
  const earlier = [...page.lines].reverse();
  if (!previous || !("lines" in previous)) return { ...page, lines: earlier };
  return {
    ...page,
    lines: [...previous.lines, ...earlier],
    truncated: previous.truncated || page.truncated,
  };
}

function ServiceTail({
  data,
  filter,
  onScroll,
}: {
  data: Tail;
  filter: string;
  onScroll: (event: UIEvent<HTMLElement>) => void;
}) {
  const { t, dateTime } = useI18n();
  const content = useRef<HTMLPreElement>(null);
  const lines = data.lines.filter((line) =>
    line.toLowerCase().includes(filter),
  );
  useEffect(() => {
    const box = content.current;
    if (box) box.scrollTop = 0;
  }, [filter]);
  return (
    <>
      <div className="log-status" role="status">
        <span>{t("logs.readAt", { time: dateTime(data.at) })}</span>
        <span>{t("logs.lines", { count: lines.length })}</span>
        <span>{t("logs.order")}</span>
        {data.truncated && <span>{t("logs.truncated")}</span>}
      </div>
      {lines.length ? (
        <pre
          className="service-tail"
          tabIndex={0}
          ref={content}
          onScroll={onScroll}
          aria-label={t("logs.services")}
        >
          {lines.join("\n")}
        </pre>
      ) : (
        <Empty description={t(filter ? "logs.noMatches" : "logs.empty")} />
      )}
    </>
  );
}

export function GatewayLogs({
  gateway: g,
  user,
  service,
  stale,
}: {
  gateway: Gateway;
  user: Session;
  service: boolean;
  stale: boolean;
}) {
  const { t } = useI18n();
  const [source, setSource] = useState<Source>("application");
  const [search, setSearch] = useState("");
  const [revision, refresh] = useState(0);
  const [state, setState] = useState<{
    data?: History;
    error?: unknown;
    pending?: boolean;
  }>({});
  const active = useRef<AbortController | null>(null);
  const unavailable = service && (stale || !g.online || g.enabled === false);
  const filter = search.trim().toLowerCase();
  const fetchPage = useCallback(
    async (cursor?: string | null) => {
      if (unavailable || active.current) return;
      const controller = new AbortController();
      active.current = controller;
      const { signal } = controller;
      const path = "/gateways/" + encodeURIComponent(g.id);
      setState((previous) => ({
        data: cursor ? previous.data : undefined,
        pending: true,
      }));
      try {
        const page = service
          ? await api<Tail>(
              path + "/service-logs",
              "POST",
              { source, ...(cursor ? { cursor } : {}) },
              user.csrf,
              signal,
            )
          : await api<components["schemas"]["GatewayLogs"]>(
              path +
                "/logs" +
                (cursor ? "?" + new URLSearchParams({ cursor }) : ""),
              "GET",
              undefined,
              undefined,
              signal,
            );
        if (!signal.aborted)
          setState((previous) => ({
            data: appendPage(cursor ? previous.data : undefined, page),
          }));
      } catch (error) {
        if (!signal.aborted)
          setState((previous) => ({ data: previous.data, error }));
      } finally {
        if (active.current === controller) active.current = null;
      }
    },
    [service, g.id, user.csrf, source, unavailable],
  );
  useEffect(() => {
    setState({});
    const start = setTimeout(() => void fetchPage(), 0);
    return () => {
      clearTimeout(start);
      active.current?.abort();
      active.current = null;
    };
  }, [fetchPage, revision]);
  const next = state.data?.nextCursor;
  const expired =
    state.error instanceof ApiError &&
    state.error.code === "LOG_CURSOR_EXPIRED";
  function loadEarlier(event: UIEvent<HTMLElement>) {
    const box = event.currentTarget;
    if (
      next &&
      !state.pending &&
      !state.error &&
      box.scrollTop > 0 &&
      box.scrollHeight - box.scrollTop - box.clientHeight < 72
    )
      void fetchPage(next);
  }
  function failure(error: unknown) {
    if (expired) return t("logs.expired");
    if (service && error instanceof ApiError) {
      if (error.code === "UNSUPPORTED") return t("logs.missing");
      if (error.code === "OFFLINE") return t("logs.offline");
      if (error.code === "LOG_UNAVAILABLE")
        return t(source === "application" ? "logs.noFile" : "logs.unavailable");
    }
    return errorText(error, t);
  }
  const loading = !unavailable && !state.data && !state.error;
  return (
    <section className="gateway-logs tool-card" aria-labelledby="log-heading">
      <div className="log-head">
        <div>
          <h2 id="log-heading">
            {t(service ? "logs.services" : "logs.center")}
          </h2>
          <div className="muted">
            {service ? <code>{sources[source]}</code> : t("logs.recent")}
          </div>
        </div>
        <div className="log-actions">
          <Input
            type="search"
            prefix={<Icon name="search" />}
            allowClear
            aria-label={t("logs.search")}
            placeholder={t("logs.search")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Button
            disabled={unavailable}
            loading={loading}
            icon={<Icon name="refresh" />}
            onClick={() => refresh((r) => r + 1)}
          >
            {t("logs.refresh")}
          </Button>
        </div>
      </div>
      {service && (
        <div className="log-sources" role="group" aria-label={t("logs.where")}>
          {(Object.keys(sources) as Source[]).map((value) => (
            <button
              type="button"
              key={value}
              aria-pressed={value === source}
              onClick={() => {
                if (value !== source) {
                  setState({});
                  setSource(value);
                  setSearch("");
                }
              }}
            >
              {t(`logs.${value}`)}
            </button>
          ))}
        </div>
      )}
      {unavailable ? (
        <p role="status">{t("logs.offline")}</p>
      ) : (
        <>
          {state.data ? (
            "items" in state.data ? (
              <div
                className="activity-history"
                tabIndex={0}
                onScroll={loadEarlier}
                aria-label={t("logs.center")}
              >
                <ActivityTable items={state.data.items} filter={filter} />
              </div>
            ) : (
              <ServiceTail
                data={state.data}
                filter={filter}
                onScroll={loadEarlier}
              />
            )
          ) : (
            loading && <p role="status">{t("app.loading")}</p>
          )}
          {!!state.error && <p role="alert">{failure(state.error)}</p>}
          {state.data && !expired && (
            <div className="history-footer">
              <span role="status">
                {state.pending
                  ? t("logs.loadingOlder")
                  : next
                    ? t("logs.scroll")
                    : t("logs.end")}
              </span>
              {next && (
                <Button
                  loading={state.pending}
                  onClick={() => void fetchPage(next)}
                >
                  {t(state.error ? "logs.retry" : "logs.more")}
                </Button>
              )}
            </div>
          )}
        </>
      )}
    </section>
  );
}
