import { Alert, Button, Modal } from "antd";
import { useState } from "react";
import { api, ApiError, type Gateway, type Session } from "../../api/client";
import { errorText, useI18n } from "../../i18n/I18n";

type Offer = { expectedVersion: string; targetVersion: string; sha256: string };

export function AgentVersion({ gateway: g, user, stale, refresh, compact }: {
  gateway: Gateway; user: Session; stale: boolean; refresh: () => void; compact?: boolean;
}) {
  const { t } = useI18n();
  const [offer, setOffer] = useState<Offer>();
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const update = g.agentUpdate;
  const online = !stale && g.online && g.enabled !== false;
  const available = update?.availableVersion;
  const allowed = online && update?.canUpgrade && user.role === "admin";
  // Freeze exactly the release shown to the administrator. An SSE refresh
  // must never silently change the package under a confirmation dialog.
  const unchanged = allowed && offer && offer.expectedVersion === g.agentVersion &&
    offer.targetVersion === available && offer.sha256 === update?.sha256;
  async function submit() {
    if (!unchanged || sending) return;
    setSending(true);
    try {
      await api("/gateways/" + encodeURIComponent(g.id) + "/agent-upgrade", "POST", offer, user.csrf);
      setOffer(undefined);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 409 ? t("agent.changed") : errorText(e, t));
    } finally {
      setSending(false);
      refresh();
    }
  }

  function status() {
    if (!update) return null;
    if (update.state === "QUEUED" || update.state === "RUNNING")
      return <span className="updating">{t("agent.busy", { version: update.targetVersion ?? "" })}</span>;
    if (update.state === "UNKNOWN") return <span className="warn">{t("agent.unknown")}</span>;
    if (!online) return null;
    if (update.state === "FAILED")
      return <span className="warn">{t("agent.failed")} {update.error}</span>;
    if (update.reason === "AVAILABLE" && available)
      return compact && allowed ? null : <span>{t("agent.available", { version: available })}</span>;
    if (update.state === "SUCCEEDED" && update.targetVersion === g.agentVersion)
      return <span className="verified">{t("agent.success")}</span>;
    if (compact) return null;
    return t(update.reason === "CURRENT" ? "agent.current" : update.reason === "LEGACY" ?
      "agent.legacy" : update.reason === "ARCHITECTURE" ? "agent.arch" : "agent.none");
  }

  return <div className="agent-version">
    <span>{!online && g.agentVersion && t("agent.last") + " "}Agent <bdi>{g.agentVersion || "—"}</bdi></span>
    <span role="status">{status()}</span>
    {allowed && available && g.agentVersion && update.sha256 &&
      <Button type={compact ? "link" : "primary"} size="small" title={t("agent.available", {version: available})}
        onClick={() => {
          setError("");
          setOffer({ expectedVersion: g.agentVersion!, targetVersion: available, sha256: update.sha256! });
        }}>{t("agent.upgrade")}</Button>}
    {offer && <Modal open title={t("agent.upgrade")} okText={t("agent.confirm")} cancelText={t("agent.cancel")}
      onCancel={() => !sending && setOffer(undefined)} onOk={submit} confirmLoading={sending}
      okButtonProps={{ disabled: !unchanged || !!error }}>
      <p><strong>{g.name}</strong> · {g.id}</p>
      <p className="agent-transition"><code>{offer.expectedVersion}</code> → <code>{offer.targetVersion}</code></p>
      <Alert type="warning" showIcon title={t("agent.impact")} />
      {!sending && (error || !unchanged) && <Alert type="error" title={error || t("agent.changed")} />}
    </Modal>}
  </div>;
}
