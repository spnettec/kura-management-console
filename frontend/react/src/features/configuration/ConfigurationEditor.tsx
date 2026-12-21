import { Alert, Button, Checkbox, Input, Modal, Select, Space } from "antd";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { ApiError } from "../../api/errors";
import { canWriteComponent, dedicated, type ComponentReader, type Receipt } from "./ComponentReader";
import { errorText, useI18n } from "../../i18n/I18n";
import { configurationPatch, isArrayProperty, type Configuration, type Property } from "./model";

export type ApplyObserver = {
  option: (busy: boolean) => ReactNode;
  start: (pid: string, signal: AbortSignal) => Promise<boolean>;
};
export type TextEditor = (field: Property, value: string, change: (value: string) => void, disabled: boolean,
  read: (key: string) => string | undefined, pid: string) => ReactNode;

export function ConfigurationEditor({ view, reader, onBusy, onReadback, textEditor, observer }: {
  view: Configuration;
  reader: ComponentReader;
  onBusy: (busy: boolean) => void;
  onReadback: (receipt: Receipt) => void;
  textEditor?: TextEditor;
  observer?: ApplyObserver;
}) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [values, setValues] = useState<Record<string, string>>({});
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [blocked, setBlocked] = useState(false);
  const [error, setError] = useState<unknown>();
  const [imported, setImported] = useState<ReadonlySet<string>>(new Set());
  const [matched, setMatched] = useState(false);
  const [receipt, setReceipt] = useState<Receipt>();
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  const allowed = canWriteComponent(reader, view);
  const fields = view.properties.filter(field => field.editable === true && !field.deferred && field.type !== "UNKNOWN");
  const selected = Object.keys(values);
  const isArray = isArrayProperty;
  function initial(field: Property): string {
    if (field.redacted || !field.present) return isArray(field) ? "[]" : field.type === "BOOLEAN" ? "false" : "";
    return isArray(field) ? JSON.stringify(field.value) : String(field.value ?? "");
  }
  function read(key: string) {
    const field = view.properties.find(p => p.id === key);
    if (!field || field.deferred || field.redacted || field.type === "PASSWORD" || isArray(field)) return;
    return Object.hasOwn(values,key) ? values[key] : initial(field);
  }
  function change(id: string, value: string) { setConfirmed(false); setValues(previous => ({ ...previous, [id]: value })); }
  const taskId = receipt?.id;
  const unknown = receipt?.state === "unknown";
  const pending = receipt?.state === "accepted";
  const succeeded = receipt?.state === "submitted" || receipt?.state === "verified";
  async function check() {
    if (!taskId || !reader.check || busy || !view.revision) return;
    const controller = new AbortController();
    request.current = controller;
    setBusy(true); onBusy(true); setError(undefined);
    try {
      const result = await reader.check(taskId, view.pid, view.revision, controller.signal);
      if (!controller.signal.aborted) setReceipt(result);
    } catch (e) {
      if (!controller.signal.aborted) setError(e);
    } finally {
      if (!controller.signal.aborted) { setBusy(false); onBusy(false); }
    }
  }
  async function preview(file: File) {
    if (!reader.preview || !allowed || busy || blocked || open) return;
    const controller = new AbortController();
    request.current?.abort();
    request.current = controller;
    setBusy(true); onBusy(true); setError(undefined); setMatched(false);
    try {
      const other = await reader.preview(file, view, controller.signal);
      controller.signal.throwIfAborted();
      if (other.pid !== view.pid || other.locale !== view.locale || other.writable || other.updateEnabled)
        throw new ApiError("PROTOCOL_MISMATCH", 0);
      const byId = new Map(other.properties.map(field => [field.id, field]));
      const edits: Record<string, string> = Object.create(null);
      for (const field of fields) {
        const source = byId.get(field.id);
        if (!source?.present || source.redacted || source.deferred || source.editable !== true ||
            field.redacted || field.type === "PASSWORD" || source.type !== field.type ||
            source.valueShape !== field.valueShape || field.cardinality !== source.cardinality || source.value == null) continue;
        const updated = initial(source);
        if (!field.present || updated !== initial(field)) edits[field.id] = updated;
      }
      if (!Object.keys(edits).length) { setMatched(true); return; }
      configurationPatch(view, edits);
      setImported(new Set(Object.keys(edits)));
      setValues(edits); setConfirmed(false); setOpen(true);
    } catch (e) {
      if (!controller.signal.aborted) setError(e);
    } finally {
      if (!controller.signal.aborted) { setBusy(false); onBusy(false); request.current = null; }
    }
  }
  async function save() {
    if (!allowed || busy || blocked || !confirmed || request.current && !request.current.signal.aborted) return;
    let patch;
    try { patch = configurationPatch(view, values); } catch (e) { setError(e); return; }
    const controller = new AbortController(); request.current = controller;
    setBusy(true); onBusy(true); setError(undefined);
    let acceptedId: string | undefined;
    function observe(next: Receipt) {
      if (controller.signal.aborted) return;
      acceptedId = next.id;
      setReceipt(next);
      setBlocked(true); setValues({}); setOpen(false); setConfirmed(false);
    }
    try {
      if (observer && !await observer.start(view.pid,controller.signal)) return;
      if (controller.signal.aborted) return;
      const result = await reader.submit(patch, view.locale, controller.signal, observe, view.fieldPage);
      observe(result);
      if (!controller.signal.aborted && result.view) onReadback(result);
    } catch (e) {
      if (controller.signal.aborted) return;
      if (acceptedId || !(e instanceof ApiError) || e.status >= 500 || e.status === 0) {
        observe({ id: acceptedId, state: "unknown" });
      } else if (e.status === 409 || e.code === "CONFLICT") {
        observe({ state: "conflict" });
      } else {
        setError(e);
        request.current = null;
        setConfirmed(false);
      }
    } finally {
      if (!controller.signal.aborted) { setBusy(false); onBusy(false); }
    }
  }
  return <div className="configuration-editor" data-dirty={busy || (open && selected.length > 0)}>
    <p className="muted">{allowed ? t("configuration.writeScope") : dedicated(view.pid)
      ? t("configuration.special") : !reader.canEdit ? t("configuration.writeDisabled")
      : !view.revision || !view.writable ? t("configuration.noRevision") : t("configuration.noGrant")}</p>
    {view.componentKind === "SELF_CONFIGURING" && <p className="muted">{t("configuration.writeSelf")}</p>}
    {!open && error != null && <Alert type="error" showIcon title={errorText(error, t)} />}
    {receipt && <Alert showIcon type={unknown || pending ? "warning" : succeeded ? "success" : "error"}
      title={unknown ? t("configuration.writeUnknown") : pending ? t("configuration.writePending")
        : receipt.state === "verified" ? t("configuration.verified")
        : succeeded ? t("configuration.writeSubmitted") : receipt.state === "conflict" ? t("configuration.conflict")
        : errorText(new ApiError(receipt.error ?? "INTERNAL", 0), t)}
      description={<Space orientation="vertical">
        <span>{t("configuration.writeReadAgain")}</span>
        {taskId && <span>{t("configuration.taskId")}: {taskId}</span>}
        {taskId && reader.check && <Button loading={busy} disabled={busy} onClick={() => void check()}>{t("configuration.checkSubmission")}</Button>}
      </Space>} />}
    <Button disabled={!allowed || blocked || busy || fields.length === 0} onClick={() => { setImported(new Set()); setOpen(true); }}>{t("configuration.edit")}</Button>
    {allowed && reader.preview && !blocked && (view.fieldCount ?? view.properties.length) <= 512 &&
      <details className="configuration-import">
        <summary>{t("configuration.previewFile")}</summary>
        <p className="muted">{t("configuration.previewScope")}</p>
        <input type="file" accept=".xml,.json" aria-label={t("configuration.previewFile")} disabled={busy || open}
          onChange={e => {
            const file = e.target.files?.[0]; e.target.value = "";
            if (file) void preview(file);
          }}/>
        {matched && <p role="status">{t("configuration.previewUnchanged")}</p>}
      </details>}
    <Modal destroyOnHidden open={open} title={t("configuration.edit")} onCancel={() => { if (!busy) { setOpen(false); setValues({}); setConfirmed(false); } }}
      footer={<Space><Button disabled={busy} onClick={() => { setOpen(false); setValues({}); setConfirmed(false); }}>{t("configuration.cancel")}</Button>
        <Button type="primary" loading={busy} disabled={!allowed || !confirmed || selected.length === 0 || blocked || busy} onClick={() => void save()}>{t("configuration.submit")}</Button></Space>}>
      <p>{t("configuration.writeKeep")}</p>
      <p className="muted">{t("configuration.writeValues")}</p>
      {error != null && <Alert type="error" showIcon title={errorText(error, t)} />}
      <div style={{ maxHeight: "48vh", overflowY: "auto" }}>
        {fields.sort((a, b) => Number(imported.has(b.id)) - Number(imported.has(a.id))).map(field => <div key={field.id} style={{ marginBlock: 12 }}>
          <Checkbox disabled={busy} checked={Object.hasOwn(values, field.id)} onChange={e => {
            setConfirmed(false); setValues(previous => { if (e.target.checked) return { ...previous, [field.id]: initial(field) }; const next = { ...previous }; delete next[field.id]; return next; });
          }}>{field.name || field.id} · {field.id} · {t("configuration.setValue")}</Checkbox>
          {Object.hasOwn(values, field.id) && (isArray(field)
            ? <Input.TextArea aria-label={field.id} disabled={busy} value={values[field.id]} onChange={e => change(field.id, e.target.value)} />
            : field.options?.length ? <Select aria-label={field.id} disabled={busy} value={values[field.id]} style={{ width: "100%" }}
              options={field.options.map(option => ({ value: option.value, label: option.label || option.value }))} onChange={value => change(field.id, value)} />
            : field.type === "BOOLEAN" ? <Select aria-label={field.id} disabled={busy} value={values[field.id]} style={{ width: "100%" }}
              options={[{ value: "true", label: "true" }, { value: "false", label: "false" }]} onChange={value => change(field.id, value)} />
              : field.redacted ? <Input.Password aria-label={field.id} autoComplete="new-password" disabled={busy} value={values[field.id]} onChange={e => change(field.id, e.target.value)} />
                : (field.type === "STRING" ? textEditor?.(field, values[field.id], value => change(field.id, value), busy, read, view.pid) : null)
                  ?? (field.type === "STRING" && (imported.has(field.id) || initial(field).includes("\n") || initial(field).length > 140) ? <Input.TextArea aria-label={field.id} autoSize={{minRows: 3, maxRows: 12}} disabled={busy} value={values[field.id]} onChange={e => change(field.id, e.target.value)} />
                : <Input aria-label={field.id} disabled={busy} value={values[field.id]} onChange={e => change(field.id, e.target.value)} />))}
          {(field.min || field.max) && <p className="muted">{t("configuration.bounds", { min: field.min ?? "", max: field.max ?? "" })}</p>}
        </div>)}
      </div>
      {observer?.option(busy)}
      <Checkbox checked={confirmed} disabled={busy || selected.length === 0} onChange={e => setConfirmed(e.target.checked)}>
        {t("configuration.confirmWrite", { pid: view.pid, count: selected.length })}
      </Checkbox>
    </Modal>
  </div>;
}
