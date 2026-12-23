import { Alert, Button, Input, Popconfirm, Space, Table, Tabs, Tag } from "antd";
import { useRef, useState } from "react";
import { ApiError, api, type Gateway, type Session, type Task } from "../../api/client";
import { errorText, useI18n } from "../../i18n/I18n";
import { packageTaskError, readPackageSignature, RejectedRelease } from "../gateways/packageSignature";

async function pollTask(taskId: string, timeoutMs = 45000): Promise<unknown> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const task = await api<Task>(`/tasks/${encodeURIComponent(taskId)}`);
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

export function CatalogPanel({ gateway, user }: { gateway: Gateway; user: Session }) {
  const { t, locale } = useI18n();
  const kuraLocale = locale === "zh-CN" ? "zh" : "en";
  const canRead = gateway.online && gateway.capabilities.includes("kura.catalog.read.v1");
  const canDeploy =
    user.role === "admin" &&
    gateway.online &&
    gateway.capabilities.includes("kura.deployment.write.v1");
  const canAdmin =
    user.role === "admin" &&
    gateway.online &&
    gateway.capabilities.includes("kura.admin.write.v1");
  const canUpgrade =
    user.role === "admin" &&
    gateway.online &&
    gateway.capabilities.includes("system.package.upgrade.v1") &&
    !gateway.capabilities.includes("system.package.manage.v1");

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [notice, setNotice] = useState<string>();

  const [dpList, setDpList] = useState<Array<Record<string, unknown>>>([]);
  const [bundleList, setBundleList] = useState<Array<Record<string, unknown>>>([]);
  const [sysPkgList, setSysPkgList] = useState<Array<Record<string, unknown>>>([]);
  const [summaryData, setSummaryData] = useState<unknown>();
  const [propRows, setPropRows] = useState<Array<{ key: string; value: string }>>([]);
  const [factoryData, setFactoryData] = useState<unknown>();
  const [snapshotData, setSnapshotData] = useState<unknown>();
  const [tamperList, setTamperList] = useState<Array<Record<string, unknown>>>([]);
  const [keystoreList, setKeystoreList] = useState<Array<Record<string, unknown>>>([]);
  const [keystoreEntries, setKeystoreEntries] = useState<Array<Record<string, unknown>>>([]);

  const [installUrl, setInstallUrl] = useState("");
  const [targetPid, setTargetPid] = useState("");
  const [newInstancePid, setNewInstancePid] = useState("");
  const [snapshotId, setSnapshotId] = useState("");
  const fileRef = useRef<HTMLInputElement | null>(null);
  const debFileRef = useRef<HTMLInputElement | null>(null);
  const signatureRef = useRef<HTMLInputElement | null>(null);

  async function runCatalog(
    method: string,
    extra: { target?: string; locale?: string; snapshotId?: string } = {},
  ): Promise<unknown> {
    setBusy(true);
    setError(undefined);
    setNotice(undefined);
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
      return await pollTask(accepted.id);
    } catch (e) {
      setError(e);
      return undefined;
    } finally {
      setBusy(false);
    }
  }

  async function runAdmin(action: Record<string, unknown>, detail: string): Promise<unknown> {
    if (!canAdmin || busy) return undefined;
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
      const outcome = await pollTask(accepted.id);
      setNotice(t("catalog.success", { detail }));
      return outcome;
    } catch (e) {
      setError(e);
      return undefined;
    } finally {
      setBusy(false);
    }
  }

  async function loadDeploymentPackages() {
    const res = await runCatalog("kura.inventory.deploymentPackages");
    if (res && typeof res === "object" && Array.isArray((res as Record<string, unknown>).deploymentPackages)) {
      setDpList((res as { deploymentPackages: Array<Record<string, unknown>> }).deploymentPackages);
    } else if (Array.isArray(res)) {
      setDpList(res as Array<Record<string, unknown>>);
    }
  }

  async function loadBundles() {
    const res = await runCatalog("kura.inventory.bundles");
    if (res && typeof res === "object" && Array.isArray((res as Record<string, unknown>).bundles)) {
      setBundleList((res as { bundles: Array<Record<string, unknown>> }).bundles);
    } else if (Array.isArray(res)) {
      setBundleList(res as Array<Record<string, unknown>>);
    }
  }

  async function loadSystemPackages() {
    const res = await runCatalog("kura.inventory.systemPackages");
    if (res && typeof res === "object" && Array.isArray((res as Record<string, unknown>).systemPackages)) {
      setSysPkgList((res as { systemPackages: Array<Record<string, unknown>> }).systemPackages);
    } else if (Array.isArray(res)) {
      setSysPkgList(res as Array<Record<string, unknown>>);
    }
  }

  async function loadSummary() {
    const res = await runCatalog("kura.inventory.summary");
    if (res !== undefined) setSummaryData(res);
  }

  async function loadProps(method: string) {
    const res = await runCatalog(method);
    if (res && typeof res === "object" && !Array.isArray(res)) {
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
      const outcome = await pollTask(accepted.id, 180000);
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
      const outcome = (await pollTask(accepted.id, 300000)) as Record<string, unknown>;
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
      const outcome = await pollTask(accepted.id);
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
      const outcome = await pollTask(accepted.id);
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

  return (
    <section aria-label={t("catalog.title")} style={{ marginTop: 16 }}>
      <h3>{t("catalog.title")}</h3>
      <p className="muted">{t("catalog.scope")}</p>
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
      {notice != null && <Alert type="success" showIcon message={notice} style={{ marginBottom: 8 }} />}
      <Tabs
        size="small"
        items={[
          {
            key: "dp",
            label: t("catalog.tab.dp"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Space wrap>
                  <Button disabled={!canRead || busy} loading={busy} onClick={() => void loadDeploymentPackages()}>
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
                <Table
                  size="small"
                  pagination={{ pageSize: 8 }}
                  rowKey={(r) => `${String(r.name ?? "")}@${String(r.version ?? "")}`}
                  dataSource={dpList}
                  columns={[
                    { title: t("catalog.col.name"), dataIndex: "name", key: "name" },
                    { title: t("catalog.col.version"), dataIndex: "version", key: "version" },
                    ...(canDeploy
                      ? [
                          {
                            title: t("catalog.col.actions"),
                            key: "actions",
                            render: (_: unknown, row: Record<string, unknown>) => (
                              <Popconfirm
                                title={t("catalog.uninstallConfirm")}
                                onConfirm={() => void submitUninstall(String(row.name ?? ""))}
                              >
                                <Button size="small" danger disabled={busy}>
                                  {t("catalog.uninstall")}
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
            key: "bundles",
            label: t("catalog.tab.bundles"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Button disabled={!canRead || busy} loading={busy} onClick={() => void loadBundles()}>
                  {t("catalog.refresh")}
                </Button>
                <Table
                  size="small"
                  pagination={{ pageSize: 10 }}
                  rowKey={(r) => String(r.id ?? r.name ?? Math.random())}
                  dataSource={bundleList}
                  columns={[
                    { title: t("catalog.col.name"), dataIndex: "name", key: "name" },
                    { title: t("catalog.col.version"), dataIndex: "version", key: "version" },
                    {
                      title: t("catalog.col.state"),
                      dataIndex: "state",
                      key: "state",
                      render: (v: unknown) => <Tag>{String(v ?? "")}</Tag>,
                    },
                    ...(canAdmin
                      ? [
                          {
                            title: t("catalog.col.actions"),
                            key: "actions",
                            render: (_: unknown, row: Record<string, unknown>) => (
                              <Space size="small">
                                <Button
                                  size="small"
                                  disabled={busy}
                                  onClick={() =>
                                    void runAdmin(
                                      {
                                        method: "kura.bundle.start",
                                        target: String(row.name ?? ""),
                                        version: String(row.version ?? ""),
                                      },
                                      `${String(row.name ?? "")} start`,
                                    )
                                  }
                                >
                                  {t("catalog.bundle.start")}
                                </Button>
                                <Popconfirm
                                  title={t("catalog.bundle.stopConfirm")}
                                  onConfirm={() =>
                                    void runAdmin(
                                      {
                                        method: "kura.bundle.stop",
                                        target: String(row.name ?? ""),
                                        version: String(row.version ?? ""),
                                      },
                                      `${String(row.name ?? "")} stop`,
                                    )
                                  }
                                >
                                  <Button size="small" danger disabled={busy}>
                                    {t("catalog.bundle.stop")}
                                  </Button>
                                </Popconfirm>
                              </Space>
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
            key: "syspkg",
            label: t("catalog.tab.syspkg"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Button disabled={!canRead || busy} loading={busy} onClick={() => void loadSystemPackages()}>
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
                <Table
                  size="small"
                  pagination={{ pageSize: 10 }}
                  rowKey={(r) => `${String(r.name ?? "")}@${String(r.version ?? "")}`}
                  dataSource={sysPkgList}
                  columns={[
                    { title: t("catalog.col.name"), dataIndex: "name", key: "name" },
                    { title: t("catalog.col.version"), dataIndex: "version", key: "version" },
                    { title: t("catalog.col.type"), dataIndex: "type", key: "type" },
                  ]}
                />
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
            key: "factories",
            label: t("catalog.tab.factories"),
            children: (
              <Space direction="vertical" style={{ width: "100%" }}>
                <Space wrap>
                  <Button
                    disabled={!canRead || busy}
                    onClick={async () => {
                      const res = await runCatalog("kura.configuration.factoryPids");
                      if (res !== undefined) setFactoryData(res);
                    }}
                  >
                    {t("catalog.factory.pids")}
                  </Button>
                  <Button
                    disabled={!canRead || busy}
                    onClick={async () => {
                      const res = await runCatalog("kura.factory.list");
                      if (res !== undefined) setFactoryData(res);
                    }}
                  >
                    {t("catalog.factory.list")}
                  </Button>
                </Space>
                <Space.Compact style={{ width: "100%" }}>
                  <Input
                    value={targetPid}
                    placeholder={t("catalog.factory.pidPlaceholder")}
                    onChange={(e) => setTargetPid(e.target.value)}
                  />
                  <Button
                    disabled={!canRead || !targetPid.trim() || busy}
                    onClick={async () => {
                      const res = await runCatalog("kura.factory.definition", {
                        target: targetPid.trim(),
                        locale: kuraLocale,
                      });
                      if (res !== undefined) setFactoryData(res);
                    }}
                  >
                    {t("catalog.factory.defBtn")}
                  </Button>
                  <Button
                    disabled={!canRead || !targetPid.trim() || busy}
                    onClick={async () => {
                      const res = await runCatalog("kura.configuration.default", {
                        target: targetPid.trim(),
                        locale: kuraLocale,
                      });
                      if (res !== undefined) setFactoryData(res);
                    }}
                  >
                    {t("catalog.factory.defaultBtn")}
                  </Button>
                </Space.Compact>
                {canAdmin && (
                  <Space.Compact style={{ width: "100%" }}>
                    <Input
                      value={newInstancePid}
                      placeholder={t("catalog.factory.createPidPlaceholder")}
                      onChange={(e) => setNewInstancePid(e.target.value)}
                    />
                    <Button
                      type="primary"
                      disabled={!targetPid.trim() || !newInstancePid.trim() || busy}
                      onClick={() =>
                        void runAdmin(
                          {
                            method: "kura.factory.create",
                            pid: targetPid.trim(),
                            target: newInstancePid.trim(),
                            takeSnapshot: true,
                          },
                          `${targetPid.trim()} -> ${newInstancePid.trim()}`,
                        )
                      }
                    >
                      {t("catalog.factory.create")}
                    </Button>
                    <Popconfirm
                      title={t("catalog.factory.deleteConfirm")}
                      onConfirm={() =>
                        void runAdmin(
                          {
                            method: "kura.factory.delete",
                            pid: targetPid.trim(),
                            takeSnapshot: true,
                          },
                          targetPid.trim(),
                        )
                      }
                    >
                      <Button danger disabled={!targetPid.trim() || busy}>
                        {t("catalog.factory.delete")}
                      </Button>
                    </Popconfirm>
                  </Space.Compact>
                )}
                {factoryData !== undefined && (
                  <pre style={{ maxHeight: 320, overflow: "auto", fontSize: 12 }}>
                    {JSON.stringify(factoryData, null, 2)}
                  </pre>
                )}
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
                    ...(canAdmin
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
                      ...(canAdmin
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
      />
    </section>
  );
}
