import { useEffect, useId, useState, type FormEvent } from "react";
import { Alert, Button, Card, Space, Typography } from "antd";
import { ApiError } from "../../api/client";
import { errorText, LanguageSwitcher, useI18n } from "../../i18n/I18n";

type Recovery = { installationId: string; targetDatabase: string | null; maxArchiveBytes: number };
type Receipt = { operationId: string; state: "PENDING" | "APPLIED" | "UNKNOWN"; target?: { database: string } };
const path = "/api/database-recovery";

async function request(token: string, route: string, init?: RequestInit) {
  const response = await fetch(path + route, {
    ...init,
    headers: { ...init?.headers, Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new ApiError(error?.code ?? "INTERNAL", response.status);
  }
  return response;
}

export function DatabaseRecovery() {
  const { t } = useI18n();
  const tokenInput = useId(), fileInput = useId(), confirmInput = useId();
  const backupHeading = useId(), restoreHeading = useId();
  const [token, setToken] = useState("");
  const [scope, setScope] = useState<Recovery>();
  const [operationId, setOperationId] = useState<string>();
  const [receipt, setReceipt] = useState<Receipt>();
  const [observation, setObservation] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [backupDone, setBackupDone] = useState(false);
  const journal = scope ? `yofc.console.database-recovery.${scope.installationId}` : "";

  async function connect(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      const recovered: Recovery = await (await request(token, "/status")).json();
      const previous = localStorage.getItem(`yofc.console.database-recovery.${recovered.installationId}`);
      if (previous && /^[a-f0-9-]{36}$/i.test(previous)) setOperationId(previous);
      setScope(recovered);
    } catch (cause) { setError(cause); }
    finally { setBusy(false); }
  }

  useEffect(() => {
    if (!scope || !operationId || receipt?.state === "APPLIED") return;
    let running = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const inspect = async () => {
      try {
        const original: Receipt = await (await request(token, `/operations/${operationId}`)).json();
        if (!running) return;
        setReceipt(original);
        setError(undefined);
        if (original.state === "PENDING") timer = setTimeout(inspect, 700);
      } catch (cause) {
        if (running) setError(cause);
      }
    };
    timer = setTimeout(inspect, receipt ? 700 : 0);
    return () => { running = false; clearTimeout(timer); };
  }, [scope, operationId, observation, receipt?.state, token]);

  async function download(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(undefined);
    setBackupDone(false);
    try {
      const response = await request(token, "/backup", { method: "POST" });
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = "console-database.yofcdb";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
      setBackupDone(true);
    } catch (cause) { setError(cause); }
    finally { setBusy(false); }
  }

  async function restore(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!scope || operationId || busy) return;
    const file = new FormData(event.currentTarget).get("archive");
    if (!(file instanceof File) || !file.size || file.size > scope.maxArchiveBytes) {
      setError(new ApiError("DATABASE_ARCHIVE_INVALID", 400));
      return;
    }
    const id = crypto.randomUUID();
    setBusy(true);
    setError(undefined);
    try {
      localStorage.setItem(journal, id);
      try {
        const result: Receipt = await (await request(token, `/operations/${id}`, {
          method: "POST", body: file, headers: { "Content-Type": "application/octet-stream" },
        })).json();
        setOperationId(id);
        setReceipt(result);
      } catch (cause) {
        if (cause instanceof ApiError && (cause.status === 400 || cause.status === 409)) {
          localStorage.removeItem(journal);
        } else setOperationId(id);
        throw cause;
      }
    } catch (cause) { setError(cause); }
    finally { setBusy(false); }
  }

  return <main style={{ maxWidth: 800, margin: "32px auto", padding: 20 }}>
    <Space direction="vertical" size="large" style={{ width: "100%" }}>
      <LanguageSwitcher />
      <Typography.Title level={1}>{t("databaseRecovery.title")}</Typography.Title>
      {error != null && <div role="alert"><Alert type="error" title={errorText(error, t)} /></div>}
      {!scope ? <form action={path + "/status"} method="post" onSubmit={connect}>
        <Space direction="vertical">
          <label htmlFor={tokenInput}>{t("databaseRecovery.token")}</label>
          <input id={tokenInput} type="password" name="accessToken" autoComplete="current-password"
            required pattern="[a-f0-9]{64}" value={token} onChange={event => setToken(event.target.value)} />
          <Button htmlType="submit" type="primary" loading={busy}>{t("databaseRecovery.connect")}</Button>
        </Space>
      </form> : <>
        <Card title={<span id={backupHeading}>{t("databaseRecovery.backup")}</span>}>
          <form action={path + "/backup"} method="post" aria-labelledby={backupHeading} onSubmit={download}>
            <Space direction="vertical">
              <Typography.Paragraph>{t("databaseRecovery.keep")}</Typography.Paragraph>
              <Button htmlType="submit" loading={busy}>{t("databaseRecovery.download")}</Button>
              {backupDone && <div role="status">{t("databaseRecovery.downloaded")}</div>}
            </Space>
          </form>
        </Card>
        {scope.targetDatabase && <Card title={<span id={restoreHeading}>{t("databaseRecovery.restore")}</span>}>
          <Typography.Paragraph>{t("databaseRecovery.target", { name: scope.targetDatabase })}</Typography.Paragraph>
          {!operationId && <form action={path + "/operations"} method="post" aria-labelledby={restoreHeading} onSubmit={restore}>
            <Space direction="vertical">
              <label htmlFor={fileInput}>{t("databaseRecovery.archive")}</label>
              <input id={fileInput} name="archive" type="file" accept=".yofcdb" required />
              <div>
                <input id={confirmInput} name="confirm" type="checkbox" required />
                <label htmlFor={confirmInput}>{t("databaseRecovery.confirm")}</label>
              </div>
              <Button htmlType="submit" type="primary" loading={busy}>{t("databaseRecovery.restoreStart")}</Button>
            </Space>
          </form>}
          {operationId && <div role="status">
            <Typography.Paragraph><code>{operationId}</code></Typography.Paragraph>
            {(!receipt || receipt.state === "PENDING") && <Typography.Paragraph>{t("databaseRecovery.pending")}</Typography.Paragraph>}
            {receipt?.state === "UNKNOWN" && <Alert type="warning" title={t("databaseRecovery.unknown")} />}
            {receipt?.state === "APPLIED" && <Alert type="success" title={t("databaseRecovery.applied", { name: receipt.target?.database ?? scope.targetDatabase })} />}
          </div>}
          {operationId && receipt?.state !== "APPLIED" && <Button onClick={() => setObservation(value => value + 1)}>
            {t("databaseRecovery.observe")}
          </Button>}
        </Card>}
      </>}
    </Space>
  </main>;
}
