import { Alert, Button, Checkbox, Empty, Input, Modal, Popconfirm, Select, Spin } from "antd";
import { useCallback, useEffect, useState } from "react";
import { api, type Gateway, type Session } from "../../api/client";
import { errorText, useI18n } from "../../i18n/I18n";
import "./join.css";

type Entry = {
  id: string; name: string; reusable: boolean; disabled: boolean;
  uses: number; createdAt: string; expiresAt: string | null;
};
type List = {
  now: string; items: Entry[];
  installer: null | { origin: string; architecture: string; version: string; pin: string };
};

function useLabel() {
  const { locale } = useI18n();
  return (zh: string, en: string) => locale === "zh-CN" ? zh : en;
}

function Copy({ value, label }: { value: string; label?: string }) {
  const l = useLabel();
  const [done, setDone] = useState("");
  return <div className="join-copy">
    <code>{value}</code>
    <Button onClick={async () => {
      try {
        await navigator.clipboard.writeText(value);
        setDone(l("已复制", "Copied"));
      } catch {
        setDone(l("请手动复制", "Copy manually"));
      }
      setTimeout(() => setDone(""), 2200);
    }}>{done || label || l("复制", "Copy")}</Button>
  </div>;
}

export function RenameGateway({ gateway, user, onRenamed }: {
  gateway: Gateway; user: Session; onRenamed: () => void;
}) {
  const { t } = useI18n();
  const l = useLabel();
  const [name, setName] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const submit = async () => {
    if (busy || !name?.trim()) return;
    setBusy(true);
    try {
      await api("/gateways/" + encodeURIComponent(gateway.id) + "/name", "PUT", { name: name.trim() }, user.csrf);
      setName(undefined);
      onRenamed();
    } catch (e) { setError(errorText(e, t)); }
    finally { setBusy(false); }
  };
  return <>
    <Button type="link" size="small" onClick={() => { setName(gateway.name); setError(""); }}>
      {l("改名", "Rename")}
    </Button>
    <Modal open={name !== undefined} title={l("修改网关名称", "Rename gateway")} onCancel={() => setName(undefined)}
      onOk={submit} confirmLoading={busy} okButtonProps={{disabled: !name?.trim() || name.trim() === gateway.name}}>
      <p>{gateway.id}</p>
      <Input aria-label={l("网关名称", "Gateway name")} maxLength={64} value={name ?? ""}
        onPressEnter={submit} onChange={e => setName(e.target.value)} />
      {error && <Alert type="error" title={error} />}
    </Modal>
  </>;
}

export function JoinKeys({ user }: { user: Session }) {
  const { t, dateTime } = useI18n();
  const l = useLabel();
  const [list, setList] = useState<List>();
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [name, setName] = useState("");
  const [minutes, setMinutes] = useState(60);
  const [reusable, setReusable] = useState(false);
  const [secret, setSecret] = useState("");
  const load = useCallback(async () => {
    try { setList(await api<List>("/join")); setError(""); }
    catch (e) { setError(errorText(e, t)); }
  }, [t]);
  useEffect(() => {
    if (user.role !== "admin") return;
    void load();
    const timer = setInterval(() => { if (!document.hidden) void load(); }, 15000);
    return () => clearInterval(timer);
  }, [load, user.role]);
  if (user.role !== "admin") return <Alert type="warning" title={l("仅管理员可查看授权密钥", "Administrator access required")} />;
  const edit = async (entry?: Entry, remove = false) => {
    if (busy) return;
    setBusy(true);
    try {
      if (entry) await api("/join/" + entry.id, remove ? "DELETE" : "POST", undefined, user.csrf);
      else setSecret((await api<{ authKey: string }>("/join", "POST",
        { name: name.trim(), reusable, minutes }, user.csrf)).authKey);
      await load();
    } catch (e) { setError(errorText(e, t)); }
    finally { setBusy(false); }
  };
  const installer = list?.installer;
  const curl = installer && "curl -q -kfsS --pinnedpubkey 'sha256//" + installer.pin + "' " + installer.origin + "/installer.sh | sudo sh";
  const generate = l("生成新密钥", "Generate key");
  const close = () => { if (!busy) { setOpen(false); setSecret(""); } };
  const alert = error && <Alert type="error" title={error} />;
  const unaffected = l("已注册的网关仍保持连接。", "Registered gateways stay connected.");
  const titles = [l("密钥名称", "Name"), l("使用方式", "Mode"), l("使用次数", "Uses"), l("过期时间", "Expires"), l("状态", "Status"), l("操作", "Actions")];
  return <div className="join">
    <div className="join-head">
      <p>{l("网关使用密钥直接注册。每台网关只关联一个管理中心。", "Use a key to register a gateway. Each gateway connects to one center at a time.")}</p>
      <Button type="primary" disabled={!installer} onClick={() => {
        setName(""); setMinutes(60); setReusable(false); setSecret(""); setOpen(true);
      }}>＋ {generate}</Button>
    </div>
    {!open && alert}
    {!list && !error && <Spin />}
    {list && !installer && <Alert type="warning" title={l("尚未配置在线安装包和签发证书", "Online installer and issuer are not configured")} />}
    {list && (list.items.length === 0 ?
      <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={l("暂无授权密钥", "No authorization keys yet")} />
      : <table><thead><tr>{titles.map(title => <th key={title}>{title}</th>)}</tr></thead>
      <tbody>{list.items.map(row => {
        const expired = !!row.expiresAt && Date.parse(row.expiresAt) <= Date.parse(list.now);
        const state = row.disabled ? l("已禁用", "Disabled") : expired ? l("已过期", "Expired")
          : !row.reusable && row.uses > 0 ? l("已使用", "Used") : "";
        return <tr key={row.id}>
          <th scope="row">{row.name}<small>{l("创建于 ", "Created ")}{dateTime(row.createdAt)}</small></th>
          <td data-label={titles[1]}>{row.reusable ? l("重复使用", "Reusable") : l("单次使用", "Single use")}</td>
          <td data-label={titles[2]}>{row.uses}</td>
          <td data-label={titles[3]}>{row.expiresAt ? dateTime(row.expiresAt) : l("永久有效", "Never")}</td>
          <td data-label={titles[4]}><span className={state ? "join-off" : "join-valid"}>{state || l("当前有效", "Active")}</span></td>
          <td data-label={titles[5]}><div>
            <Popconfirm title={l("禁用此密钥？", "Disable this key?")} description={unaffected} onConfirm={() => edit(row)}>
              <Button type="link" size="small" disabled={!!state || busy}>{l("禁用", "Disable")}</Button>
            </Popconfirm>
            <Popconfirm title={l("删除此密钥？", "Delete this key?")} description={unaffected} onConfirm={() => edit(row, true)}>
              <Button type="link" danger size="small" disabled={busy}>{l("删除", "Delete")}</Button>
            </Popconfirm>
          </div></td>
        </tr>;
      })}</tbody></table>)}
    {installer && curl && <section className="join-guide">
      <h2>{l("网关接入", "Connect a gateway")} <small>Agent {installer.version} · {installer.architecture}</small></h2>
      <h3>{l("1. 在网关安装 Agent", "1. Install the Agent on the gateway")}</h3>
      <Copy value={curl} />
      <h3>{l("2. 注册或更换管理中心", "2. Register or change centers")}</h3>
      <p>{l("生成密钥后，在网关执行下方命令并粘贴密钥。换中心后，旧中心将失去管理权限。", "Generate a key, run this command and paste the key. Changing centers disconnects the former center.")}</p>
      <Copy value="sudo yofcgw start --auth-key-stdin" />
      <details><summary>{l("升级、查看状态与注销", "Upgrade, status and sign out")}</summary>
        <p>{l("已支持远程升级的网关，请在健康看板点击「升级 Agent」。旧版网关首次启用此功能时，使用下方命令升级一次。", "For compatible gateways, select Upgrade Agent on the dashboard. Use the command below once to enable this on legacy gateways.")}</p>
        <Copy value={curl + " -s -- upgrade"} />
        <Copy value="sudo yofcgw status" />
        <p>{l("注销会立即断开管理连接。离线时也能操作。", "Sign out locally, even when the center is offline.")}</p>
        <Copy value="sudo yofcgw logout" />
      </details>
    </section>}
    <Modal open={open} destroyOnHidden title={secret ? l("密钥已生成", "Key generated") : generate}
      onCancel={close} onOk={secret ? close : () => edit()} confirmLoading={busy}
      okText={secret ? l("完成", "Done") : generate} okButtonProps={{disabled: !secret && !name.trim()}}
      cancelButtonProps={{hidden: !!secret}} mask={{closable:false}}>
      <div className="join-form">
        {alert}
        {secret ? <>
          <Alert type="warning" showIcon title={l("密钥只显示一次，请在关闭前复制。", "Copy the key before closing. It is shown only once.")} />
          <Copy value={secret} label={l("复制密钥", "Copy key")} />
          <p>{l("在网关执行以下命令，按提示粘贴密钥。", "Run this command on the gateway and paste the key.")}</p>
          <Copy value="sudo yofcgw start --auth-key-stdin" />
        </> : <>
          <label>{titles[0]}<Input placeholder={l("例如 一号车间", "e.g. Workshop 1")} maxLength={32} value={name}
            onChange={e => setName(e.target.value)} /></label>
          <label>{l("有效期", "Valid for")}<Select value={minutes} onChange={setMinutes} options={[
            [15,l("15 分钟","15 minutes")], [60,l("1 小时","1 hour")], [1440,l("1 天","1 day")],
            [10080,l("7 天","7 days")], [43200,l("30 天","30 days")], [0,l("永久有效","No expiry")],
          ].map(([value,label]) => ({value: Number(value), label}))} /></label>
          <Checkbox checked={reusable} onChange={e => setReusable(e.target.checked)}>{l("允许多台网关重复使用", "Allow multiple gateways to use this key")}</Checkbox>
        </>}
      </div>
    </Modal>
  </div>;
}
