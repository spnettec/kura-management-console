import { Alert, Button, Input, Popconfirm, Space, Table, Tabs, Tag } from "antd";
import { useEffect, useRef, useState } from "react";
import { ApiError, api, type Gateway, type Session, type Task } from "../../api/client";
import { errorText, useI18n } from "../../i18n/I18n";
import { packageTaskError, readPackageSignature, RejectedRelease } from "../gateways/packageSignature";

import { InventoryList, inventoryRows, bundleAction, type Item } from "../device/InventoryList";
import { DeviceFacts } from "../device/DeviceFacts";
import { ServiceBrowser } from "./ServiceBrowser";
import { centerReader } from "../configuration/centerReader";

const mismatch = () => new ApiError("PROTOCOL_MISMATCH", 0);
export async function pollTask(taskId: string, gatewayId: string, operation: number, signal: AbortSignal, timeoutMs = 45000): Promise<unknown> {
  if (typeof taskId !== "string" || !taskId) throw mismatch();
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const task = await api<Task>(`/tasks/${encodeURIComponent(taskId)}`, "GET", undefined, undefined, signal);
    signal.throwIfAborted();
    if (task.id !== taskId || task.gatewayId !== gatewayId || task.operation !== operation) throw mismatch();
    if (!["QUEUED", "RUNNING"].includes(task.state)) {
      if (task.state !== "SUCCEEDED") {
        if (task.operation === 54 && task.state === "FAILED") throw packageTaskError(task, "install-deb");
        throw new ApiError(task.error ?? task.state, 0);
      }
      return task.result;
    }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new ApiError("TASK_PENDING", 0);
}

export function CatalogPanel({ gateway, user, stale, services = false }: { gateway: Gateway; user: Session; stale: boolean; services?: boolean }) {
  const { t, locale } = useI18n();
  const zh = locale === "zh-CN";
  const lifetime = useRef(new AbortController());
  useEffect(() => {
    const owner = new AbortController();
    lifetime.current = owner;
    return () => owner.abort();
  }, []);
  const ready = !stale && gateway.online && gateway.enabled !== false;
  const invalid = () => setError(mismatch());
  const canRead = ready && gateway.kuraAvailable && ["admin","operator"].includes(user.role) && gateway.capabilities.includes("kura.catalog.read.v1");
  const canDeploy =
    user.role === "admin" &&
    ready && gateway.kuraAvailable &&
    gateway.capabilities.includes("kura.deployment.write.v1");
  const canAdmin =
    user.role === "admin" &&
    ready && gateway.kuraAvailable &&
    gateway.capabilities.includes("kura.admin.write.v1");
  const canUpgrade =
    user.role === "admin" &&
    ready &&
    gateway.capabilities.includes("system.package.upgrade.v1") &&
    !gateway.capabilities.includes("system.package.manage.v1");

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [uncertain, setUncertain] = useState("");
  const [notice, setNotice] = useState<string>();

  const [dpList, setDpList] = useState<Item[]>();
  const [bundleList, setBundleList] = useState<Item[]>();
  const [sysPkgList, setSysPkgList] = useState<Item[]>();
  const [summaryData, setSummaryData] = useState<unknown>();
  const [propRows, setPropRows] = useState<Array<{ key: string; value: string }>>([]);
  const [framework, setFramework] = useState<Record<string, unknown>>();
  const [snapshotData, setSnapshotData] = useState<unknown>();
  const [tamperList, setTamperList] = useState<Array<Record<string, unknown>>>([]);
  const [keystoreList, setKeystoreList] = useState<Array<Record<string, unknown>>>([]);
  const [keystoreEntries, setKeystoreEntries] = useState<Array<Record<string, unknown>>>([]);

  const [installUrl, setInstallUrl] = useState("");
  const [snapshotId, setSnapshotId] = useState("");
  const fileRef = useRef<HTMLInputElement | null>(null);
  const debFileRef = useRef<HTMLInputElement | null>(null);
  const signatureRef = useRef<HTMLInputElement | null>(null);

  async function runCatalog(
    method: string,
    extra: { target?: string; locale?: string; snapshotId?: string } = {},
    afterWrite = false,
  ): Promise<unknown> {
    if (!canRead || busy || lifetime.current.signal.aborted) return;
    setBusy(true);
    setError(undefined);
    if (!afterWrite) setNotice(undefined);
    try {
      const accepted = await api<{ id: string }>(
        `/gateways/${encodeURIComponent(gateway.id)}/tasks`,
        "POST",
        {
          operation: "kura.catalog.read",
          idempotencyKey: crypto.randomUUID(),
          kuraCatalogRead: { method, ...extra },
        },
        user.csrf,
      );
      return await pollTask(accepted.id, gateway.id, 49, lifetime.current.signal);
    } catch (e) {
      setError(e);
      return undefined;
    } finally {
      setBusy(false);
    }
  }

  async function runAdmin(action: Record<string, unknown>, detail: string): Promise<unknown> {
    if (!canAdmin || busy || uncertain || lifetime.current.signal.aborted) return undefined;
    let taskId = "";
    setBusy(true);
    setError(undefined);
    setNotice(undefined);
    try {
      const accepted = await api<{ id: string }>(
        `/gateways/${encodeURIComponent(gateway.id)}/tasks`,
        "POST",
        {
          operation: "kura.admin.action",
          idempotencyKey: crypto.randomUUID(),
          kuraAdminAction: action,
        },
        user.csrf,
      );
      taskId = accepted.id;
      const outcome = await pollTask(accepted.id, gateway.id, 53, lifetime.current.signal);
      const result = outcome as Record<string,unknown> | null;
      if (action.method === "kura.factory.create" && (result?.created !== true || result.pid !== action.target || result.factoryPid !== action.pid)
        || action.method === "kura.factory.delete" && (result?.deleted !== true || result.pid !== action.pid)
        || (action.method === "kura.bundle.start" || action.method === "kura.bundle.stop") &&
          (result?.name !== action.target || result?.version !== action.version ||
            result?.action !== (action.method === "kura.bundle.start" ? "STARTED" : "STOPPED"))) throw mismatch();
      setNotice(t("catalog.success", { detail }));
      return outcome;
    } catch (e) {
      if (!(e instanceof ApiError) || ["TASK_PENDING","PROTOCOL_MISMATCH","OUTCOME_UNKNOWN","UNKNOWN"].includes(e.code)
          || e.status >= 500) setUncertain(taskId || detail);
      setError(e);
      return undefined;
    } finally {
      setBusy(false);
    }
  }

  async function inventory(kind: "bundles" | "systemPackages" | "deploymentPackages", set: (rows?: Item[]) => void, afterWrite = false) {
    set(undefined);
    const result = await runCatalog("kura.inventory." + kind, {}, afterWrite);
    if (result === undefined) return;
    const rows = inventoryRows(result, kind);
    if (rows) set(rows); else invalid();
  }

  async function toggle(item: Item) {
    const action = bundleAction(item, bundleList ?? []);
    if (!action || !canAdmin || !canRead || busy) return;
    const result = await runAdmin({ method: "kura.bundle." + action, target: item.name, version: item.version }, item.name);
    if (result !== undefined) await inventory("bundles", setBundleList, true);
  }

  async function loadSummary() {
    const res = await runCatalog("kura.inventory.summary");
    if (res !== undefined) setSummaryData(res);
  }

  async function loadProps(method: string) {
    setFramework(undefined); setPropRows([]);
    const res = await runCatalog(method);
    if (res && typeof res === "object" && !Array.isArray(res)) {
      if (method === "kura.system.frameworkProperties") setFramework(res as Record<string,unknown>);
      setPropRows(
        Object.entries(res as Record<string, unknown>).map(([key, val]) => ({
          key,
          value: typeof val === "object" && val !== null ? JSON.stringify(val) : String(val ?? ""),
        })),
      );
    }
  }

  async function uploadAndInstall() {
    const file = fileRef.current?.files?.[0];
    if (!file || !canDeploy || busy) return;
    setBusy(true);
    setError(undefined);
    setNotice(undefined);
    try {
      const uploadRes = await fetch(
        `/api/v1/gateways/${encodeURIComponent(gateway.id)}/deployment-packages/upload`,
        {
          method: "POST",
          credentials: "same-origin",
          headers: {
            "X-CSRF-Token": user.csrf,
            "X-Filename": encodeURIComponent(file.name),
          },
          body: file,
        },
      );
      const staged = await uploadRes.json().catch(() => ({}));
      if (!uploadRes.ok) {
        throw new ApiError(staged.error ?? "INVALID_ARGUMENT", uploadRes.status);
      }
      const accepted = await api<{ id: string }>(
        `/gateways/${encodeURIComponent(gateway.id)}/tasks`,
        "POST",
        {
          operation: "kura.deployment.install.upload",
          idempotencyKey: crypto.randomUUID(),
          kuraDeploymentInstallUpload: {
            artifactId: staged.artifactId,
            filename: staged.filename,
            sizeBytes: staged.sizeBytes,
            sha256: staged.sha256,
          },
        },
        user.csrf,
      );
      const outcome = await pollTask(accepted.id, gateway.id, 50, lifetime.current.signal, 180000);
      setNotice(
        t("catalog.success", {
          detail: `${file.name} (${String((outcome as Record<string, unknown>)?.status ?? "REQUEST_RECEIVED")})`,
        }),
      );
      if (fileRef.current) fileRef.current.value = "";
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  async function uploadAndUpgradeDeb() {
    const file = debFileRef.current?.files?.[0];
    if (!file || !canUpgrade || !gateway.capabilities.includes("system.package.signed.v1") || busy) return;
    setBusy(true);
    setError(undefined);
    setNotice(undefined);
    try {
      const releaseSignature = await readPackageSignature(file, signatureRef.current?.files?.[0]);
      const uploadRes = await fetch(
        `/api/v1/gateways/${encodeURIComponent(gateway.id)}/packages/upload`,
        {
          method: "POST",
          credentials: "same-origin",
          headers: {
            "X-CSRF-Token": user.csrf,
            "X-Filename": encodeURIComponent(file.name),
          },
          body: file,
        },
      );
      const staged = await uploadRes.json().catch(() => ({}));
      if (!uploadRes.ok) {
        throw new ApiError(staged.error ?? "INVALID_ARGUMENT", uploadRes.status);
      }
      const accepted = await api<{ id: string }>(
        `/gateways/${encodeURIComponent(gateway.id)}/tasks`,
        "POST",
        {
          operation: "system.package.upgrade",
          idempotencyKey: crypto.randomUUID(),
          kuraPackageUpgrade: {
            artifactId: staged.artifactId,
            filename: staged.filename,
            sizeBytes: staged.sizeBytes,
            sha256: staged.sha256,
            releaseSignature,
          },
        },
        user.csrf,
      );
      const outcome = (await pollTask(accepted.id, gateway.id, 54, lifetime.current.signal, 300000)) as Record<string, unknown>;
      setNotice(
        t("catalog.success", {
          detail: `${String(outcome?.package ?? file.name)} ${String(outcome?.version ?? "")}`.trim(),
        }),
      );
      if (debFileRef.current) debFileRef.current.value = "";
      if (signatureRef.current) signatureRef.current.value = "";
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  async function submitInstallUrl() {
    if (!installUrl.trim() || !canDeploy || busy) return;
    setBusy(true);
    setError(undefined);
    setNotice(undefined);
    try {
      const accepted = await api<{ id: string }>(
        `/gateways/${encodeURIComponent(gateway.id)}/tasks`,
        "POST",
        {
          operation: "kura.deployment.install.url",
          idempotencyKey: crypto.randomUUID(),
          kuraDeploymentInstallUrl: { url: installUrl.trim() },
        },
        user.csrf,
      );
      const outcome = await pollTask(accepted.id, gateway.id, 51, lifetime.current.signal);
      setNotice(
        t("catalog.success", {
          detail: `${installUrl.trim()} (${String((outcome as Record<string, unknown>)?.status ?? "REQUEST_RECEIVED")})`,
        }),
      );
      setInstallUrl("");
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  async function submitUninstall(name: string) {
    if (!canDeploy || busy) return;
    setBusy(true);
    setError(undefined);
    setNotice(undefined);
    try {
      const accepted = await api<{ id: string }>(
        `/gateways/${encodeURIComponent(gateway.id)}/tasks`,
        "POST",
        {
          operation: "kura.deployment.uninstall",
          idempotencyKey: crypto.randomUUID(),
          kuraDeploymentUninstall: { name },
        },
        user.csrf,
      );
      const outcome = await pollTask(accepted.id, gateway.id, 52, lifetime.current.signal);
      setNotice(
        t("catalog.success", {
          detail: `${name} (${String((outcome as Record<string, unknown>)?.status ?? "REQUEST_RECEIVED")})`,
        }),
      );
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  const title = t(services ? "catalog.tab.factories" : "catalog.title");
  return (
    <section aria-label={title}>
      <h3>{title}</h3>
      <p className="muted">{t(services ? "catalog.servicesHint" : "catalog.scope")}</p>
      {!gateway.kuraAvailable && <Alert type="warning" showIcon title={zh ? "Kura 桥接未连接" : "Kura bridge disconnected"}/>}
      {error != null && (
        <Alert
          type="error"
          showIcon
          title={
            error instanceof RejectedRelease
              ? t("pkg.refused")
              : error instanceof Error && error.message === "signature"
                ? t("pkg.invalidSignature")
                : errorText(error, t)
          }
          description={error instanceof RejectedRelease ? t("pkg.checkRelease") : undefined}
          style={{ marginBottom: 8 }}
        />
      )}
      {uncertain && <Alert type="warning" showIcon title={zh ? "操作结果待核对，请先查看任务记录" : "Check the task history before another change"} description={uncertain}/>}
      {notice != null && <Alert type="success" showIcon title={notice} style={{ marginBottom: 8 }} />}
      {services ? <ServiceBrowser reader={centerReader(gateway,user,stale || !canRead)}
        gatewayName={gateway.name} canRead={canRead} canAdmin={canAdmin && !uncertain} busy={busy}
        read={runCatalog} write={runAdmin} invalid={invalid}/> : <Tabs
        size="small"
        items={[
          {
            key: "dp",
            label: t("catalog.tab.dp"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Space wrap>
                  <Button disabled={!canRead || busy} loading={busy} onClick={() => void inventory("deploymentPackages", setDpList)}>
                    {t("catalog.refresh")}
                  </Button>
                </Space>
                {canDeploy && (
                  <Space direction="vertical" style={{ width: "100%" }}>
                    <Space wrap>
                      <input ref={fileRef} type="file" accept=".dp" aria-label={t("catalog.uploadLabel")} />
                      <Button type="primary" disabled={busy} loading={busy} onClick={() => void uploadAndInstall()}>
                        {t("catalog.uploadButton")}
                      </Button>
                    </Space>
                    <Space.Compact style={{ width: "100%" }}>
                      <Input
                        value={installUrl}
                        placeholder={t("catalog.urlPlaceholder")}
                        onChange={(e) => setInstallUrl(e.target.value)}
                      />
                      <Button disabled={!installUrl.trim() || busy} onClick={() => void submitInstallUrl()}>
                        {t("catalog.installUrl")}
                      </Button>
                    </Space.Compact>
                  </Space>
                )}
                {dpList && <InventoryList items={dpList} kind="deploymentPackages" zh={zh}
                  action={!canDeploy ? undefined : row => <Popconfirm title={t("catalog.uninstallConfirm")}
                    description={gateway.name+" · "+row.name} onConfirm={() => void submitUninstall(row.name)}>
                    <Button size="small" danger disabled={busy || !row.name}>{t("catalog.uninstall")}</Button>
                  </Popconfirm>}/>}
              </Space>
            ),
          },
          {
            key: "bundles",
            label: t("catalog.tab.bundles"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Button disabled={!canRead || busy} loading={busy} onClick={() => void inventory("bundles", setBundleList)}>
                  {t("catalog.refresh")}
                </Button>
                {bundleList && <InventoryList items={bundleList} kind="bundles" zh={zh}
                  action={!canAdmin || !canRead || uncertain ? undefined : row => {
                    const action = bundleAction(row,bundleList);
                    if (!action) return;
                    const label = t(action === "start" ? "catalog.bundle.start" : "catalog.bundle.stop");
                    return <Popconfirm title={action === "start" ? label : t("catalog.bundle.stopConfirm")}
                      description={gateway.name+" · "+row.name+" "+row.version}
                      onConfirm={() => void toggle(row)}>
                      <Button size="small" disabled={busy} danger={action==="stop"}>{label}</Button>
                    </Popconfirm>;
                  }}/>}
              </Space>
            ),
          },
          {
            key: "syspkg",
            label: t("catalog.tab.syspkg"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Button disabled={!canRead || busy} loading={busy} onClick={() => void inventory("systemPackages", setSysPkgList)}>
                  {t("catalog.refresh")}
                </Button>
                {canUpgrade && !gateway.capabilities.includes("system.package.signed.v1") && (
                  <Alert type="warning" showIcon title={t("pkg.agentUpgrade")} />
                )}
                {canUpgrade && gateway.capabilities.includes("system.package.signed.v1") && (
                  <Space wrap>
                    <span>{t("pkg.signed")}</span>
                    <input ref={debFileRef} disabled={busy} type="file" accept=".deb" aria-label={t("catalog.upgrade.label")} />
                    <label>{t("pkg.signature")} <input ref={signatureRef} disabled={busy} type="file" accept=".sig" /></label>
                    <Button type="primary" disabled={busy} loading={busy} onClick={() => void uploadAndUpgradeDeb()}>
                      {t("catalog.upgrade.button")}
                    </Button>
                  </Space>
                )}
                {sysPkgList && <InventoryList items={sysPkgList} zh={zh} kind="systemPackages"/>}
              </Space>
            ),
          },
          {
            key: "summary",
            label: t("catalog.tab.summary"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Button disabled={!canRead || busy} loading={busy} onClick={() => void loadSummary()}>
                  {t("catalog.refresh")}
                </Button>
                {summaryData !== undefined && (
                  <pre style={{ maxHeight: 320, overflow: "auto", fontSize: 12 }}>
                    {JSON.stringify(summaryData, null, 2)}
                  </pre>
                )}
              </Space>
            ),
          },
          {
            key: "props",
            label: t("catalog.tab.props"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Space wrap>
                  <Button disabled={!canRead || busy} onClick={() => void loadProps("kura.system.frameworkProperties")}>
                    {t("catalog.prop.framework")}
                  </Button>
                  <Button disabled={!canRead || busy} onClick={() => void loadProps("kura.system.kuraProperties")}>
                    {t("catalog.prop.kura")}
                  </Button>
                  <Button disabled={!canRead || busy} onClick={() => void loadProps("kura.system.extendedProperties")}>
                    {t("catalog.prop.extended")}
                  </Button>
                </Space>
                {framework && <DeviceFacts data={framework} zh={zh}/>}
                <Table
                  size="small"
                  pagination={{ pageSize: 10 }}
                  rowKey="key"
                  dataSource={propRows}
                  columns={[
                    { title: t("catalog.col.key"), dataIndex: "key", key: "key" },
                    { title: t("catalog.col.value"), dataIndex: "value", key: "value", ellipsis: true },
                  ]}
                />
              </Space>
            ),
          },
          {
            key: "snapshot",
            label: t("catalog.tab.snapshot"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Space.Compact style={{ width: "100%" }}>
                  <Input
                    value={snapshotId}
                    placeholder={t("catalog.snapshot.idPlaceholder")}
                    onChange={(e) => setSnapshotId(e.target.value)}
                  />
                  <Button
                    disabled={!canRead || !snapshotId.trim() || busy}
                    onClick={async () => {
                      const res = await runCatalog("kura.snapshot.get", {
                        snapshotId: snapshotId.trim(),
                      });
                      if (res !== undefined) setSnapshotData(res);
                    }}
                  >
                    {t("catalog.snapshot.read")}
                  </Button>
                </Space.Compact>
                {snapshotData !== undefined && (
                  <pre style={{ maxHeight: 320, overflow: "auto", fontSize: 12 }}>
                    {JSON.stringify(snapshotData, null, 2)}
                  </pre>
                )}
              </Space>
            ),
          },
          {
            key: "tamper",
            label: t("catalog.tab.tamper"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Button
                  disabled={!canRead || busy}
                  loading={busy}
                  onClick={async () => {
                    const res = await runCatalog("kura.tamper.list");
                    if (Array.isArray(res)) setTamperList(res as Array<Record<string, unknown>>);
                  }}
                >
                  {t("catalog.refresh")}
                </Button>
                <Table
                  size="small"
                  pagination={{ pageSize: 8 }}
                  rowKey={(r) => String(r.pid ?? "")}
                  dataSource={tamperList}
                  columns={[
                    { title: "PID", dataIndex: "pid", key: "pid" },
                    { title: t("catalog.col.name"), dataIndex: "displayName", key: "displayName" },
                    {
                      title: t("catalog.col.state"),
                      dataIndex: "tampered",
                      key: "tampered",
                      render: (v: unknown) => (
                        <Tag color={v ? "red" : "green"}>
                          {v ? t("catalog.tamper.tampered") : t("catalog.tamper.clear")}
                        </Tag>
                      ),
                    },
                    ...(canAdmin && !uncertain
                      ? [
                          {
                            title: t("catalog.col.actions"),
                            key: "actions",
                            render: (_: unknown, row: Record<string, unknown>) => (
                              <Popconfirm
                                title={t("catalog.tamper.resetConfirm")}
                                onConfirm={() =>
                                  void runAdmin(
                                    { method: "kura.tamper.reset", pid: String(row.pid ?? "") },
                                    String(row.pid ?? ""),
                                  )
                                }
                              >
                                <Button size="small" danger disabled={busy}>
                                  {t("catalog.tamper.reset")}
                                </Button>
                              </Popconfirm>
                            ),
                          },
                        ]
                      : []),
                  ]}
                />
              </Space>
            ),
          },
          {
            key: "keystores",
            label: t("catalog.tab.keystores"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Space wrap>
                  <Button
                    disabled={!canRead || busy}
                    loading={busy}
                    onClick={async () => {
                      const res = await runCatalog("kura.keystore.list");
                      if (Array.isArray(res)) setKeystoreList(res as Array<Record<string, unknown>>);
                    }}
                  >
                    {t("catalog.refresh")}
                  </Button>
                  <Button
                    disabled={!canRead || busy}
                    onClick={async () => {
                      const res = await runCatalog("kura.keystore.entries");
                      if (Array.isArray(res)) setKeystoreEntries(res as Array<Record<string, unknown>>);
                    }}
                  >
                    {t("catalog.keystore.entries")}
                  </Button>
                </Space>
                <Table
                  size="small"
                  pagination={{ pageSize: 6 }}
                  rowKey={(r) => String(r.keystoreServicePid ?? "")}
                  dataSource={keystoreList}
                  columns={[
                    { title: "PID", dataIndex: "keystoreServicePid", key: "keystoreServicePid" },
                    { title: t("catalog.col.type"), dataIndex: "type", key: "type" },
                    { title: "Size", dataIndex: "size", key: "size" },
                    {
                      title: t("catalog.col.actions"),
                      key: "actions",
                      render: (_: unknown, row: Record<string, unknown>) => (
                        <Button
                          size="small"
                          disabled={!canRead || busy}
                          onClick={async () => {
                            const res = await runCatalog("kura.keystore.entries", {
                              target: String(row.keystoreServicePid ?? ""),
                            });
                            if (Array.isArray(res)) setKeystoreEntries(res as Array<Record<string, unknown>>);
                          }}
                        >
                          {t("catalog.keystore.entries")}
                        </Button>
                      ),
                    },
                  ]}
                />
                {keystoreEntries.length > 0 && (
                  <Table
                    size="small"
                    pagination={{ pageSize: 8 }}
                    rowKey={(r) => `${String(r.keystoreServicePid ?? "")}:${String(r.alias ?? "")}`}
                    dataSource={keystoreEntries}
                    columns={[
                      { title: "PID", dataIndex: "keystoreServicePid", key: "keystoreServicePid" },
                      { title: t("catalog.col.alias"), dataIndex: "alias", key: "alias" },
                      { title: t("catalog.col.type"), dataIndex: "type", key: "type" },
                      { title: t("catalog.col.subject"), dataIndex: "subjectDN", key: "subjectDN", ellipsis: true },
                      { title: t("catalog.col.expires"), dataIndex: "expirationDate", key: "expirationDate" },
                      ...(canAdmin && !uncertain
                        ? [
                            {
                              title: t("catalog.col.actions"),
                              key: "actions",
                              render: (_: unknown, row: Record<string, unknown>) => (
                                <Popconfirm
                                  title={t("catalog.keystore.deleteConfirm")}
                                  onConfirm={() =>
                                    void runAdmin(
                                      {
                                        method: "kura.keystore.entry.delete",
                                        pid: String(row.keystoreServicePid ?? ""),
                                        target: String(row.alias ?? ""),
                                      },
                                      `${String(row.keystoreServicePid ?? "")}:${String(row.alias ?? "")}`,
                                    )
                                  }
                                >
                                  <Button size="small" danger disabled={busy}>
                                    {t("catalog.keystore.deleteEntry")}
                                  </Button>
                                </Popconfirm>
                              ),
                            },
                          ]
                        : []),
                    ]}
                  />
                )}
              </Space>
            ),
          },
        ]}
      />}
    </section>
  );
}
