import React, { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Alert, Button, Space, Spin } from "antd";
import {
  I18nProvider,
  LanguageSwitcher,
  errorText,
  useI18n,
} from "./i18n/I18n";
import { translatedCode } from "./i18n/core";
import {
  api,
  ApiError,
  type Gateway,
  type Session,
  type Task,
} from "./api/client";
import { Login } from "./features/access/Login";
import { InitialSetup } from "./features/access/InitialSetup";
import { Settings } from "./features/settings/Settings";
import { DatabaseRecovery } from "./features/settings/DatabaseRecovery";
import { ChangePassword } from "./features/access/ChangePassword";
import { Icon } from "./features/gateways/HealthBoard";
import { RegisterGateway } from "./features/gateways/RegisterGateway";
import { useGatewayRoute } from "./features/gateways/gatewayRoute";
import { JoinKeys } from "./features/gateways/JoinKeys";
import { Gateways } from "./features/gateways/Gateways";
import { Commands } from "./features/commands/Commands";
import "./style.css";
import "./features/gateways/gatewayPage.css";
// Use the complete tenant roster, not just the first hundred devices.
async function roster(signal: AbortSignal) {
  const rows = new Map<string, Gateway>();
  for (let offset = 0; offset <= 100000; offset += 100) {
    const { items } = await api<{ items: Gateway[] }>(
      `/gateways?offset=${offset}`,
      "GET",
      undefined,
      undefined,
      signal,
    );
    for (const gateway of items) {
      if (rows.has(gateway.id)) throw new Error("Roster changed while paging");
      rows.set(gateway.id, gateway);
    }
    if (items.length < 100) return Array.from(rows.values());
  }
  throw new Error("Gateway limit exceeded");
}

function App() {
  const { t, locale } = useI18n();
  const [user, setUser] = useState<Session | null>();
  const [gateways, setGateways] = useState<Gateway[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [error, setError] = useState<unknown>(null);
  const [stream, setStream] = useState<
    "connecting" | "online" | "reconnecting"
  >("connecting");
  const [offset, setOffset] = useState(0);
  const [updated, setUpdated] = useState<number>();
  const [stale, setStale] = useState(false);
  const [loadError, setLoadError] = useState<unknown>();
  const [sent, setSent] = useState(false);
  const controller = useRef<AbortController | undefined>(undefined);
  const sessionGeneration = useRef(0);
  const refreshSequence = useRef(0);
  const clearSessionData = useCallback(() => {
    sessionGeneration.current++;
    controller.current?.abort();
    setUpdated(undefined);
    setStale(false);
    setLoadError(undefined);
    setSent(false);
    setStream("connecting");
    setGateways([]);
    setTasks([]);
    setOffset(0);
    setError(null);
  }, []);
  const route = useGatewayRoute();
  const commands = location.pathname === "/commands";
  const keys = location.pathname === "/keys";
  const settings = keys || location.pathname === "/settings";
  const loadSession = useCallback(async (afterLogin = false) => {
    clearSessionData();
    const generation = sessionGeneration.current;
    try {
      const session = await api<Session>("/session");
      if (generation === sessionGeneration.current) setUser(session);
    } catch (e) {
      if (generation !== sessionGeneration.current) return;
      if (afterLogin) throw e;
      if (e instanceof ApiError && e.status === 401) {
        setUser(null);
      } else {
        setError(e);
        setUser(null);
      }
    }
  }, [clearSessionData]);
  const refresh = useCallback(async () => {
    const generation = sessionGeneration.current;
    const sequence = ++refreshSequence.current;
    controller.current?.abort();
    const request = new AbortController();
    controller.current = request;
    const timer = setTimeout(() => request.abort(), 12000);
    try {
      if (commands) {
        const result = await api<{ items: Task[] }>(
          `/tasks?offset=${offset}`,
          "GET",
          undefined,
          undefined,
          request.signal,
        );
        if (
          generation !== sessionGeneration.current ||
          sequence !== refreshSequence.current
        )
          return;
        setTasks(result.items);
      } else if (!settings) {
        const result = await roster(request.signal);
        if (
          generation !== sessionGeneration.current ||
          sequence !== refreshSequence.current
        )
          return;
        setGateways(result);
      }
      setUpdated(Date.now());
      setStale(false);
      setLoadError(undefined);
    } catch (e) {
      if (
        generation !== sessionGeneration.current ||
        sequence !== refreshSequence.current
      )
        return;
      if (e instanceof ApiError && e.status === 401) {
        clearSessionData();
        setUser(null);
      } else {
        setStale(true);
        setLoadError(e);
      }
    } finally {
      clearTimeout(timer);
      if (controller.current === request) controller.current = undefined;
    }
  }, [offset, commands, settings, clearSessionData]);
  useEffect(() => {
    void loadSession();
  }, [loadSession]);
  useEffect(() => {
    if (!user || user.mustChangePassword) return;
    const source = new EventSource("/api/v1/events");
    let closed = false,
      dirty = false,
      running = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let lastRequest = 0;
    const schedule = () => {
      dirty = true;
      if (closed || running || timer) return;
      // One trailing read for bursts of simultaneous heartbeats.
      timer = setTimeout(
        async () => {
          timer = undefined;
          if (closed) return;
          dirty = false;
          running = true;
          lastRequest = Date.now();
          await refresh();
          running = false;
          if (dirty) schedule();
        },
        Math.max(100, 1000 - (Date.now() - lastRequest)),
      );
    };
    schedule();
    source.onopen = () => {
      setStream("online");
      schedule();
    };
    source.onerror = () => {
      setStream("reconnecting");
      schedule();
    };
    source.addEventListener(commands ? "task" : "gateway", schedule);
    source.addEventListener("resync", schedule);
    const interval = setInterval(() => {
      if (!document.hidden && Date.now() - lastRequest >= 7000) schedule();
    }, 2500);
    const visible = () => {
      if (!document.hidden) schedule();
    };
    document.addEventListener("visibilitychange", visible);
    return () => {
      closed = true;
      clearTimeout(timer);
      clearInterval(interval);
      document.removeEventListener("visibilitychange", visible);
      source.close();
      ++refreshSequence.current;
      controller.current?.abort();
    };
  }, [user?.id, user?.mustChangePassword, commands, refresh]);
  useEffect(() => {
    if (!updated || settings) return;
    const expire = setTimeout(
      () => setStale(true),
      Math.max(0, updated + 15000 - Date.now()),
    );
    return () => clearTimeout(expire);
  }, [updated, settings]);
  async function command(id: string, operation: string) {
    if (!user || stale) return;
    try {
      await api(
        `/gateways/${encodeURIComponent(id)}/tasks`,
        "POST",
        { operation, idempotencyKey: crypto.randomUUID() },
        user.csrf,
      );
      setError(null);
      setSent(true);
      await refresh();
    } catch (e) {
      setError(e);
    }
  }
  async function logout() {
    if (!user) return;
    try {
      await api("/auth/logout", "POST", undefined, user.csrf);
      clearSessionData();
      setUser(null);
    } catch (e) {
      setError(e);
    }
  }
  if (user === undefined)
    return (
      <div className="loading">
        <Spin size="large" aria-label={t("app.loading")} />
      </div>
    );
  if (!user) return <Login onLogin={() => loadSession(true)} />;
  if (user.mustChangePassword)
    return <ChangePassword user={user} onDone={loadSession} />;
  const title = keys ? t("join.title") : settings
    ? t("app.settings")
    : commands
      ? t("app.tasks")
      : t("app.gateways");
  const dashboard = !commands && !settings;
  const detail = dashboard && !!route.id;
  const live = (
    <div className="live-line" role="status">
      <span className={`stream ${stale ? "stale" : stream}`}>
        <i />
        {stale
          ? t("health.unavailable")
          : stream === "reconnecting"
            ? t("health.slow")
            : t(`stream.${stream}`)}
      </span>
      {updated && (
        <time dateTime={new Date(updated).toISOString()}>
          {t("health.sync", {
            time: new Date(updated).toLocaleTimeString(locale, {
              hour12: false,
            }),
          })}
        </time>
      )}
    </div>
  );
  const refreshButton = (
    <Button icon={<Icon name="refresh" />} onClick={() => void refresh()}>
      {t("app.refresh")}
    </Button>
  );
  const nav = [
    {
      href: "/gateways",
      label: t("health.title"),
      icon: "pulse" as const,
      active: dashboard,
    },
    {
      href: "/commands",
      label: t("app.tasks"),
      icon: "tasks" as const,
      active: commands,
    },
    ...(user.role === "admin"
      ? [
          {
            href: "/keys",
            label: t("join.title"),
            icon: "shield" as const,
            active: keys,
          },
          {
            href: "/settings",
            label: t("app.settings"),
            icon: "settings" as const,
            active: settings && !keys,
          },
        ]
      : []),
  ];
  return (
    <div className="app-shell">
      <header className="console-header">
        <div className="header-content">
          <a
            className="brand"
            href="/gateways"
            onClick={detail ? route.follow : undefined}
          >
            YOFC<span>{t("app.center")}</span>
          </a>
          <nav aria-label={t("app.workspace")}>
            {nav.map((n) => (
              <a
                key={n.href}
                aria-current={n.active ? "page" : undefined}
                href={n.href}
                onClick={detail && n.active ? route.follow : undefined}
              >
                <Icon name={n.icon} />
                {n.label}
              </a>
            ))}
          </nav>
          <div className="account">
            <LanguageSwitcher />
            <span className="username">{user.username}</span>
            <TagRole role={user.role} />
            <Button type="text" onClick={() => void logout()}>
              {t("app.logout")}
            </Button>
          </div>
        </div>
      </header>
      <main className="main-content">
        {!detail && (
          <div className="page-heading">
            <div>
              <h1>{title}</h1>
              {!settings && live}
            </div>
            {!settings && (
              <div className="page-buttons">
                {refreshButton}
                {dashboard && (
                  <RegisterGateway
                    key={user.id}
                    user={user}
                    onRegistered={() => void refresh()}
                  />
                )}
              </div>
            )}
          </div>
        )}
        {error != null && (
          <Alert
            type="error"
            closable
            title={errorText(error, t)}
            onClose={() => setError(null)}
          />
        )}
        {sent && (
          <Alert
            type="success"
            closable
            title={<a href="/commands">{t("health.sent")}</a>}
            onClose={() => setSent(false)}
          />
        )}
        {stale && (
          <Alert
            type="warning"
            showIcon
            title={updated ? t("health.stale") : errorText(loadError, t)}
          />
        )}
        {settings ? (
          <section className="data-card">
            {keys ? <JoinKeys key={user.id} user={user} /> : <Settings user={user} />}
          </section>
        ) : !updated ? (
          !stale && (
            <div className="load-box">
              <Spin />
              {dashboard ? t("health.loading") : t("app.loading")}
            </div>
          )
        ) : commands ? (
          <>
            <div className="metrics">
              <div>
                {t("metrics.pending")}{" "}
                <strong>
                  {tasks
                    .filter((task) =>
                      ["QUEUED", "RUNNING", "UNKNOWN"].includes(task.state),
                    )
                    .length.toString()
                    .padStart(2, "0")}
                </strong>
              </div>
            </div>
            <section className="data-card">
              <Commands items={tasks} />
              <div className="pagination">
                <span>{t("pagination.page", { page: offset / 100 + 1 })}</span>
                <Space>
                  <Button
                    disabled={offset === 0}
                    onClick={() => setOffset(offset - 100)}
                  >
                    {t("pagination.previous")}
                  </Button>
                  <Button
                    disabled={tasks.length < 100}
                    onClick={() => setOffset(offset + 100)}
                  >
                    {t("pagination.next")}
                  </Button>
                </Space>
              </div>
            </section>
          </>
        ) : (
          <Gateways
            key={user.id}
            onRenamed={() => void refresh()}
            items={gateways}
            route={route}
            live={live}
            refresh={refreshButton}
            stale={stale}
            user={user}
            onCommand={(id, op) => void command(id, op)}
          />
        )}
      </main>
    </div>
  );
}
function TagRole({ role }: { role: string }) {
  const { t } = useI18n();
  return <span className="role-label">{translatedCode(t, "role", role)}</span>;
}
createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <I18nProvider>
      {location.pathname === "/database-recovery" ? (
        <DatabaseRecovery />
      ) : location.pathname === "/setup" ? (
        <InitialSetup />
      ) : (
        <App />
      )}
    </I18nProvider>
  </React.StrictMode>,
);
