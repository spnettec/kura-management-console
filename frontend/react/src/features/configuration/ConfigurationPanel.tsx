// SPDX-License-Identifier: EPL-2.0
import { Alert, Button, Empty, Input, Pagination, Select, Space, Spin, Table, Tag } from "antd";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { errorText, useI18n } from "../../i18n/I18n";
import type { Configuration, Property } from "./model";
import { displayDescription } from "./display";
import { canWriteComponent, type ComponentReader, type ReadOptions, type Receipt } from "./ComponentReader";
import { ConfigurationEditor, type ApplyObserver, type TextEditor } from "./ConfigurationEditor";
import "./configuration.css";

export function ConfigurationPanel({ reader, detailActions, textEditor, observer, selectedPid, renderPid, onWriting }: {
  /** A local service directory can select the PID. Remount for a different target. */
  selectedPid?: string;
  renderPid?: (pid: string) => ReactNode;
  onWriting?: (active: boolean) => void;
  reader: ComponentReader;
  detailActions?: (view: Configuration) => ReactNode;
  textEditor?: TextEditor;
  observer?: ApplyObserver;
}) {
  const { t, locale } = useI18n();
  const [pids, setPids] = useState<string[]>();
  const [pid, setPid] = useState<string | undefined>(selectedPid);
  const [view, setView] = useState<Configuration>();
  const [readback, setReadback] = useState<Receipt>();
  const [filter, setFilter] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(false);
  const [writing, setWriting] = useState(false);
  const busy = loading || writing;
  useEffect(() => {
    onWriting?.(writing);
    return () => onWriting?.(false);
  }, [writing, onWriting]);
  const pending = useRef<AbortController | null>(null);
  const options = useMemo(() => pids?.map(value => ({ value, label: value })), [pids]);
  const fields = view?.properties.filter(field =>
    [field.name, field.id].some(s => s?.toLowerCase().includes(filter.trim().toLowerCase())));
  useEffect(() => {
    if (selectedPid && reader.canRead) void read(false);
    else if (!reader.canList) {
      setLoading(false);
      setPids(undefined); setPid(undefined); setView(undefined); setError(null); setReadback(undefined);
    } else if (reader.autoList) void read(true);
    return () => pending.current?.abort();
    // The entry point remounts this page when the target or session changes.
  }, [reader.autoList, reader.canList, selectedPid]);

  const language = locale === "zh-CN" ? "zh" : "en";
  useEffect(() => {
    if (!reader.relabel || busy || !view || view.locale === language) return;
    const controller = new AbortController();
    reader.relabel(view, language, controller.signal)
      .then(translated => {
        if (!controller.signal.aborted) setView(current => current === view ? translated : current);
      })
      .catch(cause => { if (!controller.signal.aborted) setError(cause); });
    return () => controller.abort();
    // A target/session change remounts the panel. A new wrapper on every render does not.
  }, [language, view, busy, !!reader.relabel]);

  async function read(list: boolean, opts?: ReadOptions) {
    if (writing) return;
    const controller = new AbortController();
    pending.current?.abort();
    pending.current = controller;
    setLoading(true); setError(null); setReadback(undefined);
    if (!opts?.field) { setView(undefined); setFilter(""); }
    if (list) setPids(undefined);
    try {
      if (list) {
        const values = await reader.listPids(controller.signal);
        controller.signal.throwIfAborted();
        setPids(values);
        setPid(previous => previous && values.includes(previous) ? previous : values[0]);
      } else if (pid) {
        const detail = await reader.read(pid, opts ? view!.locale : language, controller.signal, opts);
        controller.signal.throwIfAborted();
        if (opts?.field && view) {
          setView({ ...view, properties: view.properties.map(p => p.id === opts.field ? detail.properties[0] : p) });
        } else setView(detail);
      }
    } catch (e) {
      if (!controller.signal.aborted) setError(e);
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }
  return (
    <section className="configuration-panel" aria-label={t(reader.historical ? "snapshot.components" : "configuration.region")}>
      {selectedPid ? <div className="component-title">
        {renderPid ? renderPid(selectedPid) : <strong>{selectedPid}</strong>}
        {loading && <Spin size="small" aria-label={t("app.loading")}/>}
      </div> : <div className="component-title">
        <div><h3>{t(reader.historical ? "snapshot.components" : "configuration.title")}</h3><p className="muted">{t(reader.historical ? "snapshot.componentNote" : "configuration.note")}</p></div>
        <Button disabled={!reader.canList || busy} loading={loading && !pids} onClick={() => void read(true)}>
          {t(reader.autoList ? "configuration.refresh" : "gateway.configurations")}
        </Button>
      </div>}
      {error != null && <Alert type="error" showIcon title={errorText(error, t)} />}
      {pids?.length === 0 && <Empty description={t("configuration.empty")} />}
      {!!pids?.length && <div className="component-picker">
        <label htmlFor="configuration-pid">{t("configuration.pid")}</label>
        <Select id="configuration-pid" aria-label={t("configuration.pid")} showSearch
          placeholder={t("configuration.choose")} value={pid} disabled={busy} options={options}
          popupMatchSelectWidth onChange={value => { setPid(value); setView(undefined); setError(null); setReadback(undefined); }} />
        <span className="muted">{t("configuration.count", { count: pids.length })}</span>
        <Button type="primary" disabled={!reader.canRead || busy || !pid}
          loading={loading && !!pids} onClick={() => void read(false)}>{t("configuration.read")}</Button>
      </div>}
      {view && <>
        <div className="component-title">
          <div>{!selectedPid && <h4>{view.name || view.pid}</h4>}
            {view.description && <p className="muted">{displayDescription(view.description)}</p>}
            <p className="muted">{t(reader.relabel ? "configuration.currentMetadata" : "configuration.metadata", { language: t(view.locale === "zh" ? "configuration.zh" : "configuration.en") })}
              {" · "}{t("configuration.fieldCount", { count: view.fieldCount ?? view.properties.length })}</p>
          </div>
          <Input allowClear placeholder={t("configuration.filter")} aria-label={t("configuration.filter")}
            value={filter} onChange={e => setFilter(e.target.value)} />
        </div>
        {detailActions?.(view)}
        {readback && <Alert type="success" showIcon title={t(readback.state === "verified" ?
          "configuration.verified" : "configuration.writeSubmitted")} />}
        {!reader.historical && <ConfigurationEditor observer={observer} textEditor={textEditor} key={JSON.stringify([view.pid, view.revision, view.fieldPage])} view={view} reader={reader} onBusy={setWriting}
          onReadback={receipt => { setView(receipt.view); setReadback(receipt); }} />}
        <Table<Property> rowKey="id" size="small" dataSource={fields} pagination={{ pageSize: 20, hideOnSinglePage: true, showSizeChanger: false }}
          scroll={{ x: 640 }} locale={{ emptyText: t("configuration.noProperties") }} columns={[
            { title: t("configuration.field"), key: "field", width: "32%", render: (_, field) => <div>
              <strong>{field.name || field.id}</strong><div className="muted">{field.id}</div><div>{displayDescription(field.description)}</div>
            </div> },
            { title: t("configuration.type"), dataIndex: "type", width: 108 },
            { title: t("configuration.applicability"), key: "applicability", width: "20%", render: (_, field) =>
              field.readOnlyReason ? <span className="muted">{t(`configuration.readOnly.${field.readOnlyReason}`)}</span>
                : <span>{t(field.editable === true && canWriteComponent(reader, view)
                  ? "configuration.fieldSupported" : "configuration.fieldReadOnly")}</span> },
            { title: t("configuration.value"), key: "value", render: (_, field) => <>
              {selectedPid && <span className="compact-field-label">{t("configuration.value")}</span>}
              {field.deferred && (view.revision || reader.historical)
              ? <Button disabled={busy} onClick={() => void read(false, { field: field.id, revision: view.revision })}>
                {t("configuration.loadValue", { bytes: field.bytes! })}</Button>
              : field.redacted ? <Tag>{t(field.redaction === "SECRET" ? "configuration.redacted" : "configuration.unsupported")}</Tag>
              : !field.present ? <span className="muted">{t("configuration.absent")}</span>
              : <pre className="configuration-value">{JSON.stringify(field.value, null, 2)}</pre>}
            </> },
          ]} />
        {view.fieldCount && view.fieldPageSize && view.fieldCount > view.fieldPageSize ?
          <Space><Pagination current={1 + (view.fieldPage ?? 0)} pageSize={view.fieldPageSize} disabled={busy}
            onChange={page => void read(false, { page: page - 1, revision: view.revision })}
            total={view.fieldCount} showSizeChanger={false} /></Space> : null}
      </>}
    </section>
  );
}
