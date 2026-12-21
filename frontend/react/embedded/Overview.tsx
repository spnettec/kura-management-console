// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { overviewText } from "./i18n/overview.ts";
import { useState, type ReactNode } from "react";
import { useResource, type LocalSession } from "./api";
import { amount, dateTime, tr } from "./language";
import { Details, Feedback, Icon, Page, Refresh, type Glyph } from "./ui";
import { Hardware } from "./Hardware";

type Device = Record<string, string | number | boolean>;
export function Overview({ api, available }: { api: LocalSession; available: (id: string) => boolean }) {
  const [version, refresh] = useState(0);
  const stats = useResource("stats" + version, async signal => {
    const [device, directory, history] = await Promise.allSettled([
      available("device") ? api.request<Device>("system/v1/properties/framework", { signal }) : undefined,
      available("wires") ? api.directory(undefined, 0, "", signal) : undefined,
      available("snapshots") ? api.request<{ ids: number[] }>("configuration/v2/snapshots", { signal }) : undefined,
    ]);
    return {
      device: device.status === "fulfilled" ? device.value : undefined,
      directory: directory.status === "fulfilled" ? directory.value : undefined,
      history: history.status === "fulfilled" ? history.value?.ids : undefined,
      failed: [device, directory, history].some(res => res.status === "rejected"),
      time: new Date().toLocaleTimeString(document.documentElement.lang, { hourCycle: "h23" }),
    };
  });
  const { device, directory, history } = stats.data ?? {};
  const server = String(device?.deviceName || location.hostname);
  const hardware: [string, ReactNode][] = [
    [tr(commonText.deviceName), server],
    [tr(commonText.os), String(device?.osName ?? "—") + " " + String(device?.osVersion || "").split(" ")[0]],
    [tr(overviewText.architecture), device?.osArch],
    [tr(overviewText.processors), device?.numberOfProcessors],
    [tr(overviewText.primaryInterface), device?.primaryNetworkInterfaceName],
    [tr(overviewText.firmware), device?.firmwareVersion],
  ];
  const platform: [string, ReactNode][] = [
    [tr(overviewText.kuraVersion), String(device?.kuraVersion ?? "—").replace("YOFC SMART IOT EDGE GATEWAY ", "")],
    ["Eclipse Equinox", device?.osgiFirmwareVersion],
    [tr(overviewText.javaVersion), device?.javaVersion],
    [tr(overviewText.javaVm), device?.javaVmName],
    [tr(overviewText.javaVendor), device?.javaVendor],
    [tr(overviewText.kuraHome), device?.kuraHomeDirectory],
  ];
  const tiles: Array<[Glyph, string, number | undefined, string]> = [];
  if (available("wires")) {
    tiles.push(["drivers", tr(commonText.drivers), directory?.drivers, "drivers"],
      ["wires", tr(commonText.assets), directory?.assets, "drivers"]);
  }
  if (available("snapshots")) tiles.push(["snapshots", tr(commonText.snapshots), history?.length, "snapshots"]);
  const go = (id: string, icon: Glyph, label: string) => <a className="shortcut" key={id} href={"#/" + id}>
    <Icon name={icon} size={19}/><span>{label}</span><Icon name="next" size={15}/></a>;
  return <Page title={tr(commonText.overview)} tools={<>
    {stats.data && <small>{tr(overviewText.updated)} {stats.data.time}</small>}
    <Refresh reload={() => refresh(v => v + 1)} busy={!stats.data && !stats.error}/></>}>
    <Feedback {...stats}/>
    {stats.data?.failed && <p className="notice">
      {tr(overviewText.someServicesAreUnavailableRefreshOrCheckTheir)}</p>}
    {stats.data && <><div className="overview-top">
      <section className="appliance"><div>
        <div className="console-status"><i/>{tr(overviewText.sessionConnected)}</div>
        <h2>{server}</h2><span className="endpoint"><Icon name="lock" size={15}/>{location.host}</span>
      </div><Hardware/></section>
      <div className="surface shortcuts"><h2>{tr(overviewText.shortcuts)}</h2>
        {available("wires") && go("wires", "wires", tr(overviewText.openWires))}
        {available("configuration") && go("configuration", "configuration", tr(overviewText.browseConfiguration))}
        {available("inventory") && go("inventory", "inventory", tr(overviewText.inspectOsgiBundles))}
        {!available("configuration") && !available("inventory") && go("account", "account", tr(overviewText.myPermissions))}
      </div>
    </div>
    {!!tiles.length && <section className="summary-row">
      {tiles.map(([icon, label, value, link]) => <a className="surface summary-tile" href={"#/"+link} key={icon}>
        <span className={"tile-icon " + icon}><Icon name={icon} size={24}/></span>
        <div><span>{label}</span><strong>{amount(value)}</strong></div><Icon name="next" size={16}/>
      </a>)}
    </section>}
    {device && <div className="split">
      <section className="surface"><h2 className="with-icon"><Icon name="device"/>{tr(overviewText.deviceInformation)}</h2>
        <Details rows={hardware}/></section>
      <section className="surface"><h2 className="with-icon"><Icon name="inventory"/>{tr(overviewText.runtime)}</h2>
        <Details rows={platform}/></section>
    </div>}
    {history && history.length > 0 && <a className="latest-history" href="#/snapshots">
      <Icon name="clock" size={17}/>{tr(overviewText.mostRecentSnapshot)}
      <b>{dateTime(Math.max(...history))}</b><Icon name="next" size={14}/></a>}
    </>}
  </Page>;
}
