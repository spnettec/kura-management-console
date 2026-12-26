// SPDX-License-Identifier: EPL-2.0
import { useState } from "react";
import { Button, Input, Popconfirm, Space, Table } from "antd";
import { useI18n } from "../../i18n/I18n";
import type { ComponentReader } from "../configuration/ComponentReader";
import { configuration, type Configuration, type Property } from "../configuration/model";
import { displayDescription } from "../configuration/display";
import { ConfigurationPanel } from "../configuration/ConfigurationPanel";
import { ServiceList, type ServiceItem } from "../configuration/ServiceList";

type Entry = ServiceItem & { factory?: string };
function entries(data: unknown, factories: boolean): Entry[] | undefined {
  if (!Array.isArray(data)) return;
  const result = new Map<string, Entry>();
  for (const row of data) {
    const pid = factories ? row : row?.pid;
    const factory = factories ? undefined : row?.factoryPid;
    if (typeof pid !== "string" || !pid.trim() || result.has(pid) ||
        (factory != null && typeof factory !== "string")) return;
    result.set(pid, {pid, factory});
  }
  return Array.from(result.values());
}

export function ServiceBrowser({ reader, canRead, canAdmin, busy, read, write, invalid, gatewayName }: {
  reader: ComponentReader; canRead: boolean; canAdmin: boolean; busy: boolean; gatewayName: string;
  read: (method: string, params?: {target: string; locale: string}, afterWrite?: boolean) => Promise<unknown>;
  write: (body: Record<string, unknown>, detail: string) => Promise<unknown>;
  invalid: () => void;
}) {
  const { t, locale } = useI18n();
  const zh = locale === "zh-CN";
  const [list, setList] = useState<Entry[]>();
  const [factories, switchMode] = useState(false);
  const [selected, select] = useState<Entry>();
  const [pid, setPid] = useState("");
  const [detail, setDetail] = useState<{ view: Configuration; factory: boolean }>();
  const [writing, setWriting] = useState(false);
  const disabled = busy || writing;
  function choose(entry?: Entry) {
    select(entry); setDetail(undefined); setPid("");
  }
  async function load(factory: boolean, focus?: string, afterWrite = false) {
    if (disabled || !canRead) return;
    choose(); setList(undefined); switchMode(factory);
    const value = await read(factory ? "kura.factory.list" : "kura.configuration.factoryPids", undefined, afterWrite);
    if (value === undefined) return;
    const rows = entries(value, factory);
    if (!rows) return invalid();
    // A new instance can sort after thousands of assets. Keep it in the first
    // batch of results without expanding the whole list or moving later selections.
    const created = focus && rows.find(row => row.pid === focus);
    if (created) {
      setList([created, ...rows.filter(row => row !== created)]);
      choose(created);
    } else {
      setList(rows);
    }
  }
  async function inspect(method: string, target: string) {
    setDetail(undefined);
    const value = await read(method, {target, locale:zh ? "zh" : "en"});
    if (value === undefined) return;
    try {
      const view = configuration(value,target);
      if (view.locale !== (zh ? "zh" : "en")) return invalid();
      setDetail({view, factory:method === "kura.factory.definition"});
    } catch { invalid(); }
  }
  async function apply(create: boolean) {
    if (!selected || disabled || !canAdmin || !canRead || create !== factories) return;
    const target = create ? pid.trim() : selected.pid;
    if (!target || (!create && !selected.factory)) return;
    const result = await write({method:create ? "kura.factory.create" : "kura.factory.delete",
      pid:selected.pid, ...(create ? {target} : {}), takeSnapshot:true}, target);
    if (result !== undefined) await load(false, create ? target : undefined, true);
  }
  const factory = factories ? selected?.pid : selected?.factory;
  return <div className="gw-catalog-services">
    <Space wrap>
      <Button disabled={!canRead || disabled} onClick={() => void load(false)}>{t("catalog.factory.pids")}</Button>
      <Button disabled={!canRead || disabled} onClick={() => void load(true)}>{t("catalog.factory.list")}</Button>
    </Space>
    {list && <div className="gw-service-browser">
      <ServiceList items={list} selected={selected?.pid} disabled={disabled || !canRead} select={choose} zh={zh}/>
      <section>
        {!selected ? <p className="muted">{zh ? "选择一项查看详情" : "Select an item to inspect"}</p> : <>
          <h3>{factories ? (zh ? "组件工厂" : "Factory") : (zh ? "组件实例" : "Instance")}</h3>
          {factory && <p>Factory PID · <code>{factory}</code></p>}
          {!factories && !reader.canRead && <p>PID · <code>{selected.pid}</code></p>}
          <Space wrap>
            {factory && <Button disabled={disabled || !canRead} onClick={() => void inspect("kura.factory.definition",factory)}>
              {t("catalog.factory.defBtn")}</Button>}
            <Button disabled={disabled || !canRead} onClick={() => void inspect("kura.configuration.default",selected.pid)}>
              {t("catalog.factory.defaultBtn")}</Button>
            {!factories && factory && canAdmin && <Popconfirm title={t("catalog.factory.deleteConfirm")}
              description={gatewayName+" · "+selected.pid} onConfirm={() => void apply(false)}>
              <Button disabled={disabled} danger>{t("catalog.factory.delete")}</Button>
            </Popconfirm>}
          </Space>
          {factories && canAdmin && <div className="gw-toolbar">
            <Input value={pid} aria-label={t("catalog.factory.createPidPlaceholder")} placeholder={t("catalog.factory.createPidPlaceholder")}
              disabled={disabled} onChange={e => setPid(e.target.value)}/>
            <Button disabled={disabled} onClick={() => setPid("service-"+crypto.randomUUID())}>{zh ? "生成 PID" : "Generate PID"}</Button>
            <Popconfirm title={t("catalog.factory.create")} description={gatewayName+" · "+selected.pid+" → "+pid.trim()}
              onConfirm={() => void apply(true)}>
              <Button type="primary" disabled={disabled || !pid.trim()}>{t("catalog.factory.create")}</Button>
            </Popconfirm>
          </div>}
          {detail && <section className="gw-definition">
            <h4>{detail.factory ? (zh ? "工厂定义" : "Factory definition") : (zh ? "默认配置" : "Default configuration")} · {detail.view.name || detail.view.pid}</h4>
            {detail.view.description && <p>{displayDescription(detail.view.description)}</p>}
            <Table<Property> rowKey="id" size="small" dataSource={detail.view.properties}
              pagination={{pageSize: 10, hideOnSinglePage:true}} columns={[
                {title:t("configuration.field"),render:(_,field) => <>{field.name || field.id}
                  <div className="muted">{field.id} · {field.type}</div>{displayDescription(field.description)}</>},
                {title:t("configuration.value"),render:(_,field) => field.redacted ? t("configuration.redacted") :
                  field.present ? <code>{JSON.stringify(field.value)}</code> : t("configuration.absent")},
              ]}/>
          </section>}
          {!factories && reader.canRead && <ConfigurationPanel key={selected.pid} selectedPid={selected.pid}
            onWriting={setWriting} reader={reader}/>}
        </>}
      </section>
    </div>}
  </div>;
}
