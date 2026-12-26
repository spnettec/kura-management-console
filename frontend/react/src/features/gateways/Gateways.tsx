import { Button, Empty } from "antd";
import { lazy, Suspense, useEffect, useRef, type ReactNode } from "react";
import type { Gateway, Session } from "../../api/client";
import { useI18n } from "../../i18n/I18n";
import { centerReader } from "../configuration/centerReader";
import { ConfigurationPanel } from "../configuration/ConfigurationPanel";
import { centerSnapshots } from "../snapshots/centerSnapshots";
import { SnapshotPanel } from "../snapshots/SnapshotPanel";
import { CatalogPanel } from "../catalog/CatalogPanel";
import { BootPanel } from "./BootPanel";
import { HandoffPanel } from "./HandoffPanel";
import { FirewallPanel } from "./FirewallPanel";
import { NmPanel } from "./NmPanel";
import { ImportedFirewallPanel } from "./ImportedFirewallPanel";
import { SystemControlPanel } from "./SystemControlPanel";
import { NetworkPanel } from "./NetworkPanel";
import { TransferPanel } from "./TransferPanel";
import { HealthBoard, Icon, VitalDetails, GatewayIp, GatewayStatus } from "./HealthBoard";
import { AgentVersion } from "./AgentVersion";
import { GatewayLogs } from "./GatewayLogs";
import { RenameGateway } from "./JoinKeys";
import { Packages } from "./Packages";
import { RotateCertificate } from "./RotateCertificate";
import { GatewayWorkspace, type GatewaySection, type GatewayTool as Tool } from "./GatewayWorkspace";
import { gatewayUrl, type GatewayRoute } from "./gatewayRoute";

const WorkspaceEditor = lazy(() => import("./WorkspaceEditor"));
const workspaceTool = (tool: Tool) => tool.id === "drivers" || tool.id === "wires";

type Props = {
  stale: boolean;
  user: Session;
  route: GatewayRoute;
  live: ReactNode;
  refresh: ReactNode;
  onRenamed: () => void;
  onCommand: (id: string, op: string) => void;
};

export function Gateways({ items, ...props }: Props & { items: Gateway[] }) {
  const { t } = useI18n();
  const { stale, route } = props;
  const selected = items.find((g) => g.id === route.id);
  return (
    <>
      {/* Retain the search, sort, page and original focus target while drilling down. */}
      <div hidden={!!route.id}>
        <HealthBoard user={props.user} refresh={props.onRenamed} items={items} stale={stale} follow={route.follow} />
      </div>
      {route.id &&
        (selected ? (
          <GatewayPage key={JSON.stringify([selected.id, selected.bindingGeneration, props.user.id, props.user.role])} gateway={selected} {...props} />
        ) : (
          <Empty className="gateway-empty" description={t("detail.missing")}>
            <a className="back-link" href="/gateways" onClick={route.follow}>
              <Icon name="back" />
              {t("detail.back")}
            </a>
          </Empty>
        ))}
    </>
  );
}

type Group = GatewaySection<Parameters<typeof Icon>[0]["name"]>;

function GatewayPage({
  gateway: g,
  user,
  route,
  stale,
  live,
  refresh,
  onCommand,
  onRenamed,
}: Props & { gateway: Gateway }) {
  const { t } = useI18n();
  const heading = useRef<HTMLHeadingElement>(null);
  const admin = user.role === "admin";
  const canOperate =
    !stale &&
    g.enabled !== false &&
    g.online &&
    (admin || user.role === "operator");
  const has = (capability: string) => g.capabilities.includes(capability);
  const panel = { gateway: g, user };
  const groups: Group[] = [
    {
      title: t("health.usage"),
      icon: "pulse",
      tools: [
        {
          id: "resources",
          title: t("health.usage"),
          content: <VitalDetails gateway={g} stale={stale} />,
        },
      ],
    },
  ];
  if (admin && has("system.package.manage.v1")) {
    groups.push({
      title: t("pkg.title"),
      icon: "box",
      tools: [
        {
          id: "packages",
          title: t("pkg.title"),
          content: (
            <Packages
              key={g.bindingGeneration}
              gateway={stale ? { ...g, online: false } : g}
              user={user}
            />
          ),
        },
      ],
    });
  }
  if (admin && has("kura.workspace.v1") && has("kura.catalog.read.v1")) {
    for (const id of ["drivers", "wires"] as const) {
      const title = t(id === "drivers" ? "workspace.drivers" : "workspace.wires");
      groups.push({ title, icon: id === "drivers" ? "device" : "network",
        tools: [{ id, title, content: <Suspense fallback={<p>{title}…</p>}>
          <WorkspaceEditor {...panel} stale={stale} view={id}/>
        </Suspense> }] });
    }
  }
  const config: Tool[] = [];
  if (has("kura.configuration.list"))
    config.push({
      id: "configuration",
      title: t("configuration.title"),
      content: <ConfigurationPanel reader={centerReader(g, user, stale)} />,
    });
  if (has("kura.catalog.read.v1") || has("kura.deployment.write.v1"))
    config.push({
      id: "catalog",
      title: t("catalog.title"),
      content: <CatalogPanel {...panel} stale={stale} />,
    });
  if (has("kura.catalog.read.v1") && (admin || user.role === "operator"))
    config.push({
      id: "services",
      title: t("catalog.tab.factories"),
      content: <CatalogPanel {...panel} stale={stale} services />,
    });
  if (has("kura.snapshot.write") || has("kura.snapshot.list"))
    config.push({
      id: "snapshots",
      title: t("snapshot.title"),
      content: has("kura.snapshot.write") ? (
        <SnapshotPanel reader={centerSnapshots(g, user, stale)} />
      ) : (
        <section>
          <h3>{t("snapshot.title")}</h3>
          <Button
            disabled={!canOperate}
            onClick={() => onCommand(g.id, "kura.snapshot.list")}
          >
            {t("gateway.snapshots")}
          </Button>
        </section>
      ),
    });
  if (config.length)
    groups.push({ title: t("health.config"), icon: "settings", tools: config });

  const network: Tool[] = [];
  if (has("network.inspect"))
    network.push({
      id: "network",
      title: t("network.title"),
      content: <NetworkPanel gatewayId={g.id} user={user} />,
    });
  if (admin) {
    if (has("nm.remote.v1"))
      network.push({
        id: "nm",
        title: t("nm.title"),
        content: <NmPanel key={g.bindingGeneration} {...panel} />,
      });
    if (has("firewall.remote.v1"))
      network.push({
        id: "firewall",
        title: t("firewall.title"),
        content: <FirewallPanel key={g.bindingGeneration} {...panel} />,
      });
    if (has("firewall.imported.original.v1"))
      network.push({
        id: "imported",
        title: t("imported.title"),
        content: <ImportedFirewallPanel key={g.bindingGeneration} {...panel} />,
      });
    if (has("system.control.v1"))
      network.push({
        id: "system",
        title: t("system.title"),
        content: <SystemControlPanel {...panel} />,
      });
    if (has("ordinary.boot.v1"))
      network.push({
        id: "boot",
        title: t("boot.title"),
        content: <BootPanel {...panel} />,
      });
    if (has("recovery.ordinary.v1"))
      network.push({
        id: "handoff",
        title: t("handoff.title"),
        content: <HandoffPanel {...panel} />,
      });
  }
  if (network.length)
    groups.push({
      title: t("health.network"),
      icon: "network",
      tools: network,
    });
  if (admin)
    groups.push({
      title: t("health.identity"),
      icon: "shield",
      tools: [
        {
          id: "certificate",
          title: t("detail.certificate"),
          content: (
            <section>
              <h3>{t("detail.certificate")}</h3>
              <p className="muted">{t("rotation.description")}</p>
              <p>{t("rotation.current")}</p>
              <code className="fingerprint">{g.certificateSha256 || "—"}</code>
              <RotateCertificate {...panel} />
            </section>
          ),
        },
        {
          id: "transfer",
          title: t("transfer.title"),
          content: <TransferPanel {...panel} />,
        },
      ],
    });

  const logTools: Tool[] = [
    {
      id: "logs",
      title: t("logs.center"),
      content: <GatewayLogs {...panel} service={false} stale={stale} />,
    },
  ];
  if (admin)
    logTools.push({
      id: "serviceLogs",
      title: t("logs.services"),
      content: (
        <GatewayLogs
          key={g.bindingGeneration}
          {...panel}
          service
          stale={stale}
        />
      ),
    });
  groups.push({ title: t("logs.title"), icon: "tasks", tools: logTools });

  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);
  return <GatewayWorkspace groups={groups} view={route.view}
    retain={tool => !logTools.includes(tool) && !workspaceTool(tool)}
    render={tool => logTools.includes(tool) ? tool.content : <>
      <h2 className="sr-only">{tool.title}</h2>
      {tool.id === "resources" || tool.id === "packages" || workspaceTool(tool) ? tool.content :
        <div className="tool-card" inert={stale}>{tool.content}</div>}
    </>}
    layout={({ groups, group, current }, content) => {
      const menu = group.tools.length > 1;
      return (
    <article className="gateway-page" aria-labelledby="gateway-heading">
      <div className="gateway-top">
        <a className="back-link" href="/gateways" onClick={route.follow}>
          <Icon name="back" />
          {t("detail.back")}
        </a>
        {live}
      </div>
      <div className="gateway-heading">
        <span className="gateway-symbol">
          <Icon name="device" />
        </span>
        <div className="gateway-name">
          <div>
            <h1 id="gateway-heading" tabIndex={-1} ref={heading}>
              {g.name}
            </h1>
            <GatewayStatus gateway={g} stale={stale} />
            {admin && <RenameGateway gateway={g} user={user} onRenamed={onRenamed} />}
          </div>
          <div className="gateway-identity">
            <code>{g.id}</code>
            <span>{t("gateway.ip")} <GatewayIp gateway={g} stale={stale} /></span>
          </div>
          <AgentVersion gateway={g} user={user} stale={stale} refresh={onRenamed} />
        </div>
        {group.tools !== logTools && (
          <div className="page-buttons">{refresh}</div>
        )}
      </div>
      <nav className="gateway-nav" aria-label={t("health.details")}>
        {groups.map((item) => (
          <a
            key={item.tools[0].id}
            href={gatewayUrl(
              g.id,
              item === group ? current.id : item.tools[0].id,
            )}
            aria-current={item === group ? "page" : undefined}
            onClick={route.follow}
          >
            <Icon name={item.icon} />
            {item.title}
          </a>
        ))}
      </nav>
      <div className={menu ? "gateway-layout has-menu" : "gateway-layout"}>
        {menu && (
          <nav className="tool-nav" aria-label={group.title}>
            {group.tools.map((tool) => (
              <a
                key={tool.id}
                href={gatewayUrl(g.id, tool.id)}
                aria-current={tool === current ? "page" : undefined}
                onClick={route.follow}
              >
                {tool.title}
                <Icon name="next" />
              </a>
            ))}
          </nav>
        )}
        <div className="gateway-tools">{content}</div>
      </div>
    </article>
      );
    }} />;
}
