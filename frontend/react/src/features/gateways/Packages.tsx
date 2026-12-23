import { Alert, Button, Checkbox, Space, Spin } from "antd";
import { useState } from "react";
import {
  api,
  ApiError,
  type Gateway,
  type Session,
  type Task,
} from "../../api/client";
import { errorText, useI18n } from "../../i18n/I18n";
import { Icon } from "./HealthBoard";
import { bytes } from "./health";
import {
  packageTaskError,
  readPackageSignature,
  RejectedRelease,
} from "./packageSignature";
import type { components } from "../../api/schema";

const modules = [
  "kura-core",
  "kura-networking",
  "kura-management-ui",
  "kura-deployment",
  "kura-wires",
  "kura-artemis",
  "kura-camel",
  "kura-cloud",
  "kura-container",
  "kura-opcua",
  "kura-position",
  "kura-triton",
  "kura-yofc-runtime",
  "kura-firewall-only",
];
type Installed = { package: string; version: string; state: string };
type FileReceipt = components["schemas"]["GatewayPackageArtifact"] & {
  releaseSignature: string;
};
type Action = "install" | "upgrade" | "reinstall" | "remove";
type Outcome = {
  installed?: boolean;
  removed?: boolean;
  package: string;
  version: string;
  serviceActive?: boolean;
  sha256?: string;
  action: Action;
};

type Pending = {
  key: string;
  name: string;
  action: Action;
  version?: string;
  digest?: string;
};

function checkedOutcome(task: Task, original: Pending) {
  const result = task.result as Outcome;
  if (
    result?.package !== original.name ||
    !modules.includes(result.package) ||
    result.action !== original.action ||
    !result.version ||
    (original.action === "remove"
      ? result.removed !== true || result.version !== original.version
      : result.installed !== true ||
        !original.digest ||
        result.sha256 !== original.digest)
  )
    throw new Error("receipt");
  return result;
}

export function Packages({
  gateway: g,
  user,
}: {
  gateway: Gateway;
  user: Session;
}) {
  const { t } = useI18n();
  const [items, setItems] = useState<Installed[]>();
  const [name, setName] = useState("kura-core");
  const [action, setAction] = useState<Action>("install");
  const [file, setFile] = useState<File>();
  const [signature, setSignature] = useState<File>();
  const [staged, setStaged] = useState<FileReceipt>();
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [taskId, setTaskId] = useState("");
  const intentKey = JSON.stringify([
    "yofc.package.v1",
    user.tenantId,
    user.id,
    g.id,
    g.bindingGeneration,
  ]);
  const [requestId, setRequestId] = useState(() => {
    try {
      return (
        (JSON.parse(sessionStorage.getItem(intentKey) || "null")
          ?.key as string) || ""
      );
    } catch {
      return "";
    }
  });
  const [uncertain, setUncertain] = useState(!!requestId);
  const [outcome, setOutcome] = useState<Outcome>();
  const [error, setError] = useState<unknown>();
  const [fileKey, setFileKey] = useState(0);
  const current = items?.find((p) => p.package === name);
  const allowed =
    user.role === "admin" &&
    g.enabled &&
    g.online &&
    g.capabilities.includes("system.package.manage.v1");
  const disabled = !allowed || busy || uncertain;
  const supportsSigned = g.capabilities.includes("system.package.signed.v1");
  const ready = action === "remove" || (supportsSigned && !!staged);
  const path = "/gateways/" + encodeURIComponent(g.id);
  function clearReview() {
    setFile(undefined);
    setSignature(undefined);
    setStaged(undefined);
    setConfirmed(false);
    setFileKey((n) => n + 1);
    setError(undefined);
    setOutcome(undefined);
    setTaskId("");
    setRequestId("");
  }
  function select(next: string, list = items) {
    clearReview();
    setName(next);
    setAction(list?.some((p) => p.package === next) ? "upgrade" : "install");
  }
  async function upload() {
    if (!file || disabled || !supportsSigned) return;
    setBusy(true);
    setError(undefined);
    try {
      if (
        !file.name.endsWith(".deb") ||
        file.size < 8 ||
        file.size > 256 * 1024 * 1024
      )
        throw new Error("file");
      const releaseSignature = await readPackageSignature(file, signature);
      const response = await fetch("/api/v1" + path + "/packages/upload", {
        method: "POST",
        credentials: "same-origin",
        signal: AbortSignal.timeout(300000),
        headers: {
          "X-CSRF-Token": user.csrf,
          "X-Filename": encodeURIComponent(file.name),
        },
        body: file,
      });
      const result = await response.json();
      if (!response.ok)
        throw new ApiError(
          result.error?.code ?? "INVALID_ARGUMENT",
          response.status,
        );
      if (
        result.filename !== file.name ||
        result.sizeBytes !== file.size ||
        !result.artifactId ||
        !/^[0-9a-f]{64}$/.test(result.sha256)
      )
        throw new ApiError("INVALID_ARGUMENT", 400);
      setStaged({
        filename: result.filename,
        sizeBytes: result.sizeBytes,
        sha256: result.sha256,
        artifactId: result.artifactId,
        releaseSignature,
      });
      setConfirmed(false);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  // Retain only the original intent and public package identifiers. A lost POST
  // response can be resolved by authenticated reads even after a page refresh.
  function forget(key: string) {
    try {
      const original = JSON.parse(sessionStorage.getItem(intentKey) || "null");
      if (original?.key === key) sessionStorage.removeItem(intentKey);
    } catch {
      /* Keep any surviving intent for a subsequent read. */
    }
  }
  async function reconcile() {
    if (busy || !uncertain || !requestId) return;
    setBusy(true);
    setError(undefined);
    try {
      const original: Pending = JSON.parse(
        sessionStorage.getItem(intentKey) || "null",
      );
      if (original?.key !== requestId) throw new Error("intent");
      const ticket = await api<{ id: string }>(
        path + "/task-intents/" + encodeURIComponent(requestId),
        "GET",
        undefined,
        undefined,
        AbortSignal.timeout(15000),
      );
      if (!ticket.id || (taskId && ticket.id !== taskId))
        throw new Error("receipt");
      setTaskId(ticket.id);
      const task = await api<Task>(
        "/tasks/" + encodeURIComponent(ticket.id),
        "GET",
        undefined,
        undefined,
        AbortSignal.timeout(15000),
      );
      if (
        task.id !== ticket.id ||
        task.gatewayId !== g.id ||
        task.operation !== 54
      )
        throw new Error("receipt");
      if (task.state === "SUCCEEDED")
        setOutcome(checkedOutcome(task, original));
      else if (task.state === "FAILED" || task.state === "EXPIRED")
        setError(packageTaskError(task, original.action));
      else return;
      setItems(undefined);
      setStaged(undefined);
      setConfirmed(false);
      forget(requestId);
      setUncertain(false);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  async function submit(operation: Action | "inventory") {
    if (
      disabled ||
      (operation !== "inventory" && (!confirmed || !ready || !items))
    )
      return;
    const inventory = operation === "inventory";
    const key = crypto.randomUUID();
    setBusy(true);
    setError(undefined);
    setConfirmed(false);
    setOutcome(undefined);
    setRequestId(key);
    setTaskId("");
    const original = {
      key,
      name,
      action: operation,
      version: current?.version,
      digest: staged?.sha256,
    };
    let sent = false,
      accepted = false,
      finished = false;
    try {
      if (!inventory) {
        const serialized = JSON.stringify(original);
        if (sessionStorage.getItem(intentKey)) throw new Error("intent");
        sessionStorage.setItem(intentKey, serialized);
        if (sessionStorage.getItem(intentKey) !== serialized)
          throw new Error("intent");
      }
      sent = true;
      const ticket = await api<{ id: string }>(
        path + "/tasks",
        "POST",
        {
          operation: "system.package.upgrade",
          idempotencyKey: key,
          kuraPackageUpgrade: {
            action: operation,
            packageName: inventory ? "" : name,
            expectedVersion: inventory ? "" : (current?.version ?? ""),
            ...(!inventory && operation !== "remove" ? staged : {}),
          },
        },
        user.csrf,
        AbortSignal.timeout(20000),
      );
      accepted = true;
      if (!ticket.id) throw new Error("receipt");
      setTaskId(ticket.id);
      const deadline = Date.now() + 310000;
      do {
        const task = await api<Task>(
          "/tasks/" + encodeURIComponent(ticket.id),
          "GET",
          undefined,
          undefined,
          AbortSignal.timeout(15000),
        );
        if (
          task.gatewayId !== g.id ||
          task.operation !== 54 ||
          task.id !== ticket.id
        )
          throw new Error("receipt");
        if (task.state === "UNKNOWN") throw new Error("unknown");
        if (task.state === "FAILED" || task.state === "EXPIRED") {
          finished = true;
          setItems(undefined);
          setStaged(undefined);
          throw packageTaskError(task, operation);
        }
        if (task.state === "SUCCEEDED") {
          if (inventory) {
            const list = (task.result as { packages: Installed[] })?.packages;
            if (
              !Array.isArray(list) ||
              list.some(
                (p) => !modules.includes(p.package) || !p.version || !p.state,
              )
            )
              throw new Error("receipt");
            setItems(list);
            select(name, list);
          } else {
            const result = checkedOutcome(task, {
              ...original,
              action: operation,
            });
            const list = (items ?? []).filter((p) => p.package !== name);
            if (operation !== "remove")
              list.push({
                package: name,
                version: result.version,
                state: "installed",
              });
            setItems(list);
            select(name, list);
            setOutcome(result);
            setTaskId(ticket.id);
          }
          finished = true;
          return;
        }
        await new Promise((resolve) => setTimeout(resolve, 1000));
      } while (Date.now() < deadline);
      throw new Error("timeout");
    } catch (e) {
      const refused =
        !accepted && e instanceof ApiError && e.status >= 400 && e.status < 500;
      if (!inventory && refused) forget(key);
      if (!inventory && sent && !finished && !refused) setUncertain(true);
      else setError(e);
    } finally {
      if (finished && !inventory) forget(key);
      setBusy(false);
    }
  }

  const packageRefused = error instanceof RejectedRelease;
  return (
    <section className="package-panel" aria-label={t("pkg.title")}>
      {!allowed && <Alert showIcon type="warning" title={t("pkg.trust")} />}
      <div className={items ? "package-layout" : "package-layout initial"}>
        <div className="package-inventory">
          <h3>
            <Icon name="box" />
            {t("pkg.inventoryTitle")}
          </h3>
          <p className="muted">{t("pkg.description")}</p>
          {!items && <p>{t("pkg.waitInventory")}</p>}
          <Button
            type={items ? "default" : "primary"}
            disabled={disabled}
            onClick={() => void submit("inventory")}
          >
            {t("pkg.inventory")}
          </Button>
          {items && (
            <fieldset disabled={disabled}>
              {items.length === 0 ? (
                <span className="muted">{t("pkg.noModules")}</span>
              ) : (
                <div className="installed">
                  {items.map((p) => (
                    <button
                      type="button"
                      key={p.package}
                      aria-pressed={p.package === name}
                      onClick={() => select(p.package)}
                    >
                      {p.package}
                      <code>{p.version}</code>
                    </button>
                  ))}
                </div>
              )}
            </fieldset>
          )}
        </div>
        {items && (
          <fieldset className="package-change" disabled={disabled}>
            <h3>
              <Icon name="settings" />
              {t("pkg.changeTitle")}
            </h3>
            <label>
              {t("pkg.module")}
              <select value={name} onChange={(e) => select(e.target.value)}>
                {modules.map((m) => (
                  <option key={m} value={m}>
                    {m} ·{" "}
                    {items.find((p) => p.package === m)?.version ??
                      t("pkg.idle")}
                  </option>
                ))}
              </select>
            </label>
            {current && current.state !== "installed" ? (
              <Alert type="warning" title={t("pkg.incomplete")} />
            ) : (
              <>
                <label>
                  {t("pkg.action")}
                  <select
                    value={action}
                    onChange={(e) => {
                      clearReview();
                      setAction(e.target.value as Action);
                    }}
                  >
                    {(current
                      ? (["upgrade", "reinstall", "remove"] as const)
                      : (["install"] as const)
                    ).map((k) => (
                      <option key={k} value={k}>
                        {t(`pkg.${k}`)}
                      </option>
                    ))}
                  </select>
                </label>
                {action !== "remove" && !supportsSigned && (
                  <Alert type="warning" showIcon title={t("pkg.agentUpgrade")} />
                )}
                {action !== "remove" && supportsSigned && (
                  <>
                    <p>{t("pkg.signed")}</p>
                    <label>
                      {t("pkg.file")}
                      <input
                        type="file"
                        accept=".deb"
                        key={fileKey}
                        onChange={(e) => {
                          setFile(e.target.files?.[0]);
                          setStaged(undefined);
                          setConfirmed(false);
                          setError(undefined);
                        }}
                      />
                    </label>
                    <label>
                      {t("pkg.signature")}
                      <input
                        type="file"
                        accept=".sig"
                        key={"sig-" + fileKey}
                        onChange={(e) => {
                          setSignature(e.target.files?.[0]);
                          setStaged(undefined);
                          setConfirmed(false);
                          setError(undefined);
                        }}
                      />
                    </label>
                    <div>
                      <Button
                        disabled={disabled || !file || !signature || !!staged}
                        onClick={() => void upload()}
                      >
                        {t("pkg.check")}
                      </Button>
                    </div>
                  </>
                )}
                {ready && (
                  <div className="package-review">
                    <strong>
                      {t("pkg.review")} · {t(`pkg.${action}`)}
                    </strong>
                    <p>
                      {g.id} / {name} {current?.version}
                    </p>
                    {staged && (
                      <p>
                        {staged.filename} · {bytes(staged.sizeBytes)}
                        <br />
                        <code>SHA-256 {staged.sha256}</code>
                      </p>
                    )}
                    <Alert
                      type="warning"
                      title={t(
                        action === "remove" ? "pkg.removeHint" : "pkg.verify",
                      )}
                    />
                    <Checkbox
                      checked={confirmed}
                      disabled={disabled}
                      onChange={(e) => setConfirmed(e.target.checked)}
                    >
                      {t("pkg.consent")}
                    </Checkbox>
                    <Button
                      danger={action === "remove"}
                      type="primary"
                      disabled={disabled || !confirmed}
                      onClick={() => void submit(action)}
                    >
                      {t("pkg.confirm", { action: t(`pkg.${action}`), name })}
                    </Button>
                  </div>
                )}
              </>
            )}
          </fieldset>
        )}
      </div>
      {busy && (
        <div role="status">
          <Space>
            <Spin size="small" />
            {taskId ? t("pkg.pending") : t("app.loading")}
          </Space>
        </div>
      )}
      {error != null && (
        <Alert
          type="error"
          showIcon
          title={
            error instanceof Error && error.message === "intent"
              ? t("pkg.storage")
              : error instanceof Error && error.message === "file"
                ? t("pkg.invalid")
                : error instanceof Error && error.message === "signature"
                  ? t("pkg.invalidSignature")
                  : packageRefused
                    ? t("pkg.refused")
                    : errorText(error, t)
          }
          description={
            packageRefused
              ? t("pkg.checkRelease")
              : error instanceof ApiError && error.status === 0
                ? t("pkg.failed")
                : undefined
          }
        />
      )}
      {uncertain && (
        <Alert
          type="warning"
          showIcon
          title={t("pkg.unknown")}
          action={
            <Button disabled={busy} onClick={() => void reconcile()}>
              {t("pkg.original")}
            </Button>
          }
        />
      )}
      {outcome && (
        <Alert
          type={outcome.serviceActive === false ? "warning" : "success"}
          showIcon
          title={t("pkg.done", {
            name: outcome.package,
            version: outcome.version,
            action: t(`pkg.${outcome.action}`),
          })}
          description={
            outcome.serviceActive === undefined
              ? undefined
              : t(outcome.serviceActive ? "pkg.running" : "pkg.stopped")
          }
        />
      )}
      {(taskId || requestId) && (
        <p>
          <a href="/commands" target="_blank" rel="noreferrer">
            {t("app.tasks")}
          </a>{" "}
          · {taskId || t("pkg.request") + " " + requestId}
        </p>
      )}
    </section>
  );
}
