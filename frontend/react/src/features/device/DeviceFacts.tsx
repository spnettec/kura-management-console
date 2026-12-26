// SPDX-License-Identifier: EPL-2.0
import "./device.css";

type Fields = Record<string, unknown>;
type Row = [string, string, ...string[]];
const groups: [string, string, Row[]][] = [
  ["设备信息", "Device information", [
    ["设备名称", "Device name", "deviceName"], ["主机名", "Hostname", "hostname", "hostName"],
    ["平台", "Platform", "platform"], ["型号", "Model", "modelName", "modelId"],
    ["序列号", "Serial number", "serialNumber"], ["固件版本", "Firmware", "firmwareVersion"],
    ["操作系统", "Operating system", "osName", "osVersion"], ["发行版", "Distribution", "osDistro", "osDistroVersion"],
    ["处理器架构", "Architecture", "osArch"], ["处理器数量", "Processors", "numberOfProcessors"],
  ]],
  ["运行环境", "Runtime", [
    ["Kura 版本", "Kura version", "kuraVersion"], ["OSGi 框架", "OSGi framework", "osgiFirmwareName", "osgiFirmwareVersion"],
    ["Java 版本", "Java version", "javaVersion"], ["Java 供应商", "Java vendor", "javaVendor"],
    ["虚拟机", "Java VM", "javaVmName", "javaVmVersion"], ["Kura 目录", "Kura home", "kuraHomeDirectory"],
    ["数据目录", "Data directory", "kuraDataDirectory"], ["快照目录", "Snapshot directory", "kuraSnapshotsDirectory"],
    ["主网络接口", "Primary interface", "primaryNetworkInterfaceName"], ["MAC", "MAC", "primaryMacAddress"],
  ]],
];

export function DeviceFacts({ data, zh }: { data: Fields; zh: boolean }) {
  return <div className="gw-facts">{groups.map(([cn, en, rows]) =>
    <section key={en}><h2>{zh ? cn : en}</h2><dl>{rows.map(([label, title, ...keys]) => {
      const values = keys.map(k => data[k]).filter(v => typeof v === "number" || (typeof v === "string" && v.trim()));
      if (!values.length) return null;
      return <div key={title}><dt>{zh ? label : title}</dt><dd>{[...new Set(values)].join(" ")}</dd></div>;
    })}</dl></section>
  )}</div>;
}

export function NetworkFacts({ interfaces, zh }: {
  zh: boolean; interfaces: { name: string; up: boolean; addresses: string[] }[];
}) {
  return <section className="gw-interfaces"><h2>{zh ? "网络状态" : "Network status"}</h2>
    <dl>{interfaces.map(item => <div key={item.name}>
      <dt>{item.name} <span data-up={item.up}>{item.up ? (zh ? "已启用" : "Up") : (zh ? "已停用" : "Down")}</span></dt>
      <dd>{item.addresses.join(" · ") || "—"}</dd>
    </div>)}</dl></section>;
}
