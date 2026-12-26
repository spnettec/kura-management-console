// SPDX-License-Identifier: EPL-2.0
import { commonText } from "./i18n/common.ts";
import { configurationText } from "./i18n/configuration.ts";
import { useState } from "react";
import { useResource, type Graph, type LocalSession, type Point } from "./api";
import { metadataLocale, tr } from "./language";
import { operationId } from "./operationId";
import { Feedback } from "./ui";
import { ChangeReview, Launch, type Management, type DialogTask } from "./ChangeReview";

type Kind = "component" | "driver" | "asset" | "wire";
type Factory = {
  factory: string; kind: Kind; wire: boolean;
  inputs: number; minInputs: number; maxInputs: number;
  outputs: number; minOutputs: number; maxOutputs: number;
};
type Catalog = { labels?: Record<string,{ name:string; description?:string }>; factories: Factory[]; drivers: string[]; instances: Record<string,string> };
type Target = { kind: Kind; driver?: string; graph?: Graph; pid?: string; point?: Point; newService?: boolean };
const short = (name: string) => name.split(".").pop() || name;
const command = "local/v1/components/change";

function InstanceForm({ data, target, task }: { data: Catalog; target: Target; task: DialogTask }) {
  const { kind, driver, graph, pid } = target;
  const wire = kind === "wire";
  const newService = kind === "component" && target.newService;
  const [generatedPid] = useState(() => newService ? "service-" + operationId() : undefined);
  const [mode, choose] = useState(pid ? (wire ? "detach" : "delete") : "create");
  const [factoryQuery, filterFactories] = useState("");
  const [factoryId, changeType] = useState("");
  const [existing, select] = useState("");
  const [query, search] = useState("");
  const [driverQuery, filterDrivers] = useState("");
  const [linked, link] = useState(driver ?? "");
  const types = data.factories.filter(t => wire ? t.wire : t.kind === kind);
  const placed = new Set(graph?.nodes.map(n => n.pid));
  const options = Object.keys(data.instances).filter(p => !placed.has(p) &&
      types.some(t => t.factory === data.instances[p]) && p.toLowerCase().includes(query.toLowerCase()));
  const selected = pid ?? (options.includes(existing) ? existing : "");
  const create = mode === "create";
  const type = types.find(t => t.factory === (create ? factoryId : data.instances[selected])) ??
    (create && !newService ? types[0] : undefined);
  const label = (factory: string) => data.labels?.[factory]?.name || short(factory);
  const description = type && data.labels?.[type.factory]?.description;
  const drivers = data.drivers.filter(p => p.toLowerCase().includes(driverQuery.toLowerCase()));
  const activeDriver = drivers.includes(linked) ? linked : "";
  function send(form: FormData) {
    const field = (name: string) => form.get(name)?.toString().trim() || undefined;
    const id = create ? field("pid") || generatedPid : selected;
    const action = create && wire ? "createPlaced" : mode;
    const body = {
      action, pid: id, factory: type?.factory, name: field("name"), description: field("description"),
      driver: type?.kind === "asset" ? activeDriver : undefined,
      graphRevision: graph?.revision,
      ...(wire && (create || mode === "place") ? { inputs: Number(field("inputs")), outputs: Number(field("outputs")),
        x: Number(field("x")), y: Number(field("y")) } : {}),
    };
    const verb = create ? tr(commonText.create) : mode === "place" ? tr(configurationText.place) :
      mode === "detach" ? tr(configurationText.removeFromCanvas) : tr(commonText.deleteInstance);
    task.preview({ path: command, body, label: verb + " · " + id });
  }
  return <form className="local-form instance-form" onSubmit={e => { e.preventDefault(); send(new FormData(e.currentTarget)); }}>
    <div className="instance-fields">
    {!pid && !newService && (kind === "component" || wire) && <div className="change-tabs">
      <button type="button" aria-pressed={create} onClick={() => choose("create")}>{tr(configurationText.createInstance)}</button>
      {wire && <button type="button" aria-pressed={mode === "place"} onClick={() => choose("place")}>
        {tr(configurationText.placeExisting)}</button>}
      <button type="button" aria-pressed={mode === "delete"} onClick={() => choose("delete")}>
        {wire ? tr(configurationText.deleteUnplaced) : tr(commonText.deleteInstance)}</button>
    </div>}
    {create ? <>
      {types.length > 6 && <label>{tr(configurationText.filterFactories)}
        <input type="search" value={factoryQuery} onChange={e => filterFactories(e.target.value)}/>
      </label>}
      <label>{tr(configurationText.componentFactory)}
        <select className="factory-options" size={Math.max(2, Math.min(types.length + Number(newService), 6))} required name="factory" value={type?.factory ?? ""} onChange={e => changeType(e.target.value)}>
          {newService && <option value="">{tr(configurationText.selectFactory)}</option>}
          {types.filter(t => t.factory === type?.factory ||
            (label(t.factory) + " " + t.factory).toLowerCase().includes(factoryQuery.trim().toLowerCase())).map(t => <option key={t.factory} value={t.factory}>{label(t.factory)}</option>)}
        </select>
        {type && <small>{type.factory}</small>}
        {!types.length && <small>{tr(configurationText.noAvailableFactory)}</small>}
      </label>
      {description && <p className="factory-description">{description}</p>}
      {newService ? <>
        <label>{tr(configurationText.instanceName)}<input name="name" maxLength={256} placeholder={tr(configurationText.defaultsToPid)}/></label>
        <label>{tr(configurationText.descriptionOptional)}<textarea rows={3} name="description" maxLength={1024}/></label>
        <label>{tr(commonText.instancePid)}<input name="pid" maxLength={128} placeholder={tr(configurationText.generatedPid)}/>
          <small>{tr(configurationText.pidHelp)}</small>
        </label>
      </> : <div className="change-grid">
        <label>{tr(commonText.instancePid)}<input required name="pid" maxLength={128} placeholder={tr(configurationText.uniqueIdentifier)}/></label>
        <label>{tr(configurationText.displayName)}<input name="name" maxLength={256} placeholder={tr(configurationText.defaultsToPid)}/></label>
      </div>}
      {type?.kind === "asset" && <div className="change-grid">
        <label>{tr(configurationText.findDriver)}<input type="search" value={driverQuery} onChange={e => filterDrivers(e.target.value)}
          placeholder={tr(configurationText.searchDriverPid)}/></label>
        <label>{tr(configurationText.linkedDriver)}
          <select name="driver" required value={activeDriver} onChange={e => link(e.target.value)}>
            <option value="">{tr(configurationText.selectADriver)}</option>
            {drivers.map(d => <option key={d}>{d}</option>)}
          </select>
        </label>
      </div>}
      {!newService && <label>{tr(configurationText.descriptionOptional)}<input name="description" maxLength={1024}/></label>}
    </> : pid ? <div className="change-id"><span>{tr(configurationText.selectedInstance)}</span><b>{pid}</b><small>{type?.factory}</small></div> :
      <>
        <label>{tr(configurationText.findInstance)}<input type="search" value={query}
          placeholder={tr(configurationText.filterByPid)} onChange={e => search(e.target.value)}/></label>
        <label>{tr(commonText.instancePid)}<select required name="existing" value={selected} onChange={e => select(e.target.value)}>
          <option value="">{options.length ? tr(configurationText.selectAnInstance) : tr(configurationText.noMatchingInstances)}</option>
          {options.map(id => <option key={id} value={id}>{id} · {short(data.instances[id])}</option>)}
        </select></label>
      </>}
    {wire && (create || mode === "place") && type && <div className="change-grid" key={type.factory}>
      <label>{tr(configurationText.inputPorts)}<input name="inputs" type="number" required min={type.minInputs}
        max={type.maxInputs} defaultValue={type.inputs}/></label>
      <label>{tr(configurationText.outputPorts)}<input name="outputs" type="number" required min={type.minOutputs}
        max={type.maxOutputs} defaultValue={type.outputs}/></label>
      <label>{tr(configurationText.positionX)}<input name="x" required type="number" defaultValue={target.point?.x ?? 40}/></label>
      <label>{tr(configurationText.positionY)}<input name="y" required type="number" defaultValue={target.point?.y ?? 40}/></label>
    </div>}
    {mode === "delete" && <p className="change-warning">{tr(configurationText.deletingRemovesTheInstanceAndItsConfigurationRemove)}</p>}
    {mode === "detach" && <p className="change-warning">{tr(configurationText.removesTheNodeAndIncidentWiresTheInstance)}</p>}
    </div>
    <div className="change-foot">
      <button type="button" disabled={task.busy} onClick={task.close}>{tr(commonText.cancel)}</button>
      <button type="submit" className="primary" disabled={task.busy || (create ? !type : !selected)}>
        {tr(commonText.previewChanges)}</button>
    </div>
  </form>;
}

function InstanceEditor({ api, task, target }: { api: LocalSession; task: DialogTask; target: Target }) {
  const servicesOnly = target.newService || (target.kind === "component" && target.pid);
  const path = "local/v1/components/catalog?locale=" + metadataLocale() + (servicesOnly ? "&scope=services" : "");
  const { data, error, reload } = useResource(path, signal => api.request<Catalog>(path, { signal }));
  return data ? <InstanceForm data={data} target={target} task={task}/> : <Feedback error={error} reload={reload}/>;
}

export function InstanceButton({ access, target, reload, disabled }: {
  access: Management; target: Target; reload: (pid?: string) => void; disabled?: boolean;
}) {
  const label = target.newService ? tr(configurationText.newComponent) : target.pid ? target.kind === "wire" ? tr(configurationText.removeFromCanvas) : tr(commonText.deleteInstance) :
    { component: tr(configurationText.manageInstances), driver: tr(configurationText.newDriver),
      asset: tr(configurationText.newAsset), wire: tr(configurationText.manageNodes) }[target.kind];
  return <Launch label={label} disabled={disabled} icon={target.pid ? "remove" : target.kind === "wire" ? "wires" : "plus"}
    className={target.pid ? "remove-button" : target.newService ? "primary" : ""}>
    {close => <ChangeReview title={label} api={access.api} close={close} reload={reload}>
      {task => <InstanceEditor task={task} api={access.api} target={target}/>}
    </ChangeReview>}
  </Launch>;
}
