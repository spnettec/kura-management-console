// SPDX-License-Identifier: EPL-2.0
import { Alert, Button, Checkbox, Modal, Pagination, Space, Tag } from "antd";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { ApiError } from "../../api/errors";
import { errorText, useI18n } from "../../i18n/I18n";
import "./snapshots.css";

type Action = "save" | "rollback";
type Result = { id: string; state: "accepted" | "completed" };
export type SnapshotReader = {
  canList: boolean;
  canEdit: boolean;
  autoList?: boolean;
  list(signal: AbortSignal): Promise<string[]>;
  submit(action: Action, latest: string, target: string | undefined, signal: AbortSignal): Promise<Result>;
};

export function SnapshotPanel({ reader, details }: { reader: SnapshotReader; details?: (id: string) => ReactNode }) {
  const { t, dateTime } = useI18n();
  const [ids, setIds] = useState<string[]>();
  const [page, changePage] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [result, setResult] = useState<Result>();
  const [confirmed, setConfirmed] = useState(false);
  const [action, setAction] = useState<Action>();
  const [target, setTarget] = useState<string>();
  const [selected, inspect] = useState<string>();
  const active = useRef<AbortController | null>(null);
  const latest = ids?.[0] ?? "0";
  const allowed = reader.canEdit && !busy && !!ids;
  useEffect(() => {
    if (reader.canList && reader.autoList) void load();
    return () => { active.current?.abort(); active.current = null; };
  }, [reader.canList, reader.autoList]);

  async function load() {
    if (active.current || !reader.canList) return;
    const operation = new AbortController();
    active.current = operation;
    setBusy(true); setError(undefined); setIds(undefined); inspect(undefined); changePage(1);
    try {
      const values = await reader.list(operation.signal);
      if (values.some(value => !/^(0|[1-9][0-9]{0,17})$/.test(value))) throw new ApiError("PROTOCOL_MISMATCH", 0);
      if (!operation.signal.aborted) setIds([...new Set(values)].sort((a,b) => BigInt(a) < BigInt(b) ? 1 : -1));
    } catch (e) { if (!operation.signal.aborted) setError(e); }
    finally { if (!operation.signal.aborted) { active.current = null; setBusy(false); } }
  }
  async function submit() {
    if (!allowed || !confirmed || !action || active.current) return;
    const operation = new AbortController();
    active.current = operation;
    setBusy(true); setError(undefined); setResult(undefined);
    try {
      const receipt = await reader.submit(action, latest, target, operation.signal);
      if (!operation.signal.aborted) setResult(receipt);
    } catch (e) {
      if (!operation.signal.aborted) setError(e instanceof ApiError && e.status > 0 && e.status < 500
        ? e : new ApiError("OUTCOME_UNKNOWN", 0));
    } finally {
      if (!operation.signal.aborted) {
        setAction(undefined); setConfirmed(false); setIds(undefined); inspect(undefined);
        setBusy(false); active.current = null;
      }
    }
  }
  if (selected && details) return <section className="snapshots">
    <div className="component-title">
      <Button onClick={() => inspect(undefined)}>← {t("snapshot.back")}</Button>
      <strong>{t("snapshot.title")} · {selected}</strong>
    </div>
    {details(selected)}
  </section>;
  return <section className="snapshots" aria-label={t("snapshot.region")} data-dirty={busy && !!action}>
    <div className="component-title">
      <div><h3>{t("snapshot.title")}</h3><p className="muted">{t(details ? "snapshot.localScope" : "snapshot.scope")}</p></div>
      <Space wrap>
        <Button disabled={!reader.canList || busy} loading={busy} onClick={() => void load()}>{t("snapshot.list")}</Button>
        <Button disabled={!allowed} type="primary" onClick={() => { setTarget(undefined); setAction("save"); setConfirmed(false); }}>{t("snapshot.save")}</Button>
      </Space>
    </div>
    {error != null && <Alert type="error" showIcon title={error instanceof ApiError && error.code === "OUTCOME_UNKNOWN" ?
      t("configuration.writeUnknown") : error instanceof ApiError && error.status === 409 ? t("configuration.conflict") : errorText(error, t)} />}
    {result && <Alert type={result.state === "completed" ? "success" : "info"} showIcon
      title={t(result.state === "completed" ? "snapshot.completed" : "snapshot.accepted", { id: result.id })}/>}
    {ids?.length === 0 && <p>{t("snapshot.empty")}</p>}
    {ids && <ul>{ids.slice((page-1)*10,page*10).map(id => <li key={id}>
      <div><strong>{id}</strong>{id === latest && <Tag color="green">{t("snapshot.latest")}</Tag>}
        {id.length === 13 && <span>{dateTime(new Date(Number(id)).toISOString())}</span>}</div>
      <Space wrap>
        {details && <Button type="link" disabled={busy} onClick={() => inspect(id)}>{t("snapshot.browse")}</Button>}
        <Button disabled={!allowed || id === latest} onClick={() => { setTarget(id); setAction("rollback"); setConfirmed(false); }}>{t("snapshot.rollback")}</Button>
      </Space>
    </li>)}</ul>}
    {ids && ids.length > 10 && <Pagination total={ids.length} current={page} pageSize={10} onChange={changePage} showSizeChanger={false}/>}
    <Modal open={!!action} title={action === "save" ? t("snapshot.save") : t("snapshot.rollback")}
      onCancel={() => { if (!busy) { setAction(undefined); setConfirmed(false); } }}
      footer={<Space>
        <Button disabled={busy} onClick={() => { setAction(undefined); setConfirmed(false); }}>{t("configuration.cancel")}</Button>
        <Button type="primary" danger={action === "rollback"} disabled={!confirmed || !allowed} loading={busy} onClick={() => void submit()}>{t("configuration.submit")}</Button>
      </Space>}>
      <p>{action === "save" ? t("snapshot.saveWarning") : t("snapshot.rollbackWarning")}</p>
      <div className="snapshot-ids"><strong>{latest}</strong>{target && <> → <strong>{target}</strong></>}</div>
      <Checkbox checked={confirmed} disabled={busy} onChange={e => setConfirmed(e.target.checked)}>{t("snapshot.confirm")}</Checkbox>
    </Modal>
  </section>;
}
