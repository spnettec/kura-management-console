# Kura 内置 React 控制台设计建议

2026-12-19 · 设计与分阶段验证

> 2026-12-21 发行更新。默认发行版仅包含本机管理服务与 React，原 GWT 及其 RPC 由 `KURA_UI_MODE=dual` 兼容版提供。下文双入口图描述兼容架构。当前构建与安装方法见工作空间 `kura-management-ui/docs/react-console-20261220/deployment.md`。

> **2026-12-21 · 本机功能核对（+react7）**　按 40 个旧注册点对照，30 项有本机入口，5 项共用服务或按入口路由，5 项仅承载 GWT 页面、资源和原路径保护。远程管理身份与续期共用 `management.local.remote`。React 已接入设备与线程诊断、系统事件、安全维护、通道写入、选装网络、云连接、容器和部署等操作。新前端可以脱离 Web2 运行。要求旧 RPC、旧页面样式或 GWT 客户端的站点仍需兼容入口。组件与硬件可用性要按网关核对。最新范围见同一工作空间 `kura-management-ui/docs/react-console-20261220/compatibility.md` 和 `operations.md`，下文更早的阶段结论只作历史参考。

> **实施进度（2026-12-21）**　本机 React 已接入组件工厂、驱动和资产增删、画布节点管理及 Web2 配置、Wires 和通道文件。批量保存通过本机配置服务核对版本和操作 ID。SSL 管理、设备日志和脚本校验使用本机管理服务，无需 Web2。Kura 停机后仍由独立 Agent 读取服务日志。未扩展中心任务协议。验证范围及兼容边界见 `kura-management-ui/docs/react-console-20261220/compatibility.md`、`migration.md` 和 `services.md`。

> **实施进度（2026-12-20）**　本文保留设计时的路径和判断。双入口版已部署在 Parallels 测试网关。中心和本机共用工具页、配置和快照表单。默认首页已切到 React，旧书签和 GWT 兼容入口保留。详见[前端实现](../frontend/react/embedded/README.md)。同一工作空间下的 `kura-management-ui/docs/react-console-20261220/` 包含操作手册、实测、功能差异和回退步骤。纯 React 包不具备全部旧操作。

> 设计基线（2026-12-19）　Wires、驱动与资产首版的历史结果见 `kura-management-ui/docs/wires-react-20261219/README.md`。

## 推荐方案

在现有 `kura-management-console/frontend/react` 里保留中心入口，增加一个本机入口。两者共用单网关功能页面，各自提供登录、导航和数据访问。将本机入口构建出的静态文件装进 `kura-management-ui` 中一个独立的 OSGi bundle，随现有 UI 软件包交付。

中心断网、网关未注册、没有安装 Agent 时，现场人员也能登录本机并管理 Kura。仅安装内置版时，网关不必运行管理中心、中心数据库或 Node.js。浏览器执行 React，Kura 负责提供静态资源和受权限保护的服务。

```mermaid
flowchart TB
    P["共享的 React 单网关页面与表单"]
    P --> C["中心入口及中心适配器"]
    P --> L["本机入口及本机适配器"]
    C --> R["中心 HTTPS API、任务和审计"]
    R -->|"mTLS"| A["网关 Agent"]
    A -->|"本机桥接"| K["Kura OSGi 服务"]
    L -->|"同源 HTTPS"| J["Kura 会话及各模块 REST 接口"]
    J --> K
    A --> H["系统监控、服务日志和 deb 维护"]
```

图中的两条路径按构建入口选择。中心浏览器无须直连网关，本机浏览器也无需知道中心地址。两边不自动切换，避免一次写操作在另一条路径上重复执行。

## 保留 Web2，提取共享的本机管理服务

建议先在 `kura-management-ui` 子仓库里用三个独立的 OSGi bundle 实现。继续使用现有 Core 和各业务模块的服务，避免把 UI 特有的编排和文件处理加入 Core 的必装依赖。Web2 保留为兼容入口，React 成熟后可作为默认入口。停止 GWT 新功能开发、默认关闭 GWT 和删除 Web2 源码是三项独立决定。

```mermaid
flowchart LR
    G["原 Web2 页面"] -->|"GWT RPC"| B["web2 中的兼容处理器"]
    B -->|"进程内 OSGi 服务调用"| S["共享的 Java 管理服务"]
    R["内置 React 页面"] -->|"同源 HTTPS"| J["共享 Bundle 的 REST 入口"]
    J --> S
    R -->|"现有会话、配置等 REST"| K["Core 和已安装业务模块"]
    S --> K
    S -->|"原有本机受控通道"| H["独立密钥服务"]
```

| Bundle | 角色 | 依赖边界 |
| --- | --- | --- |
| `org.eclipse.kura.web2`（已有） | 保留 GWT 页面、旧 URL、RPC 签名及旧数据模型，按功能委托给共享服务 | 后端适配类做旧模型转换。浏览器端的 GWT 代码不引用 OSGi 接口 |
| `org.eclipse.kura.management.local`（建议新增） | 共享本机业务逻辑，并为缺失的能力提供受保护的 REST 资源 | 仅导出版本化的 Java 接口和普通数据对象。内部实现、REST 适配器和操作记录私有。禁止引用 Web2、GWT 或 React |
| `org.eclipse.kura.web.react`（建议新增） | 只提供本机 React 静态资源和页面入口 | 浏览器按同源 REST 访问数据。页面资源无需导入 Java 服务实现或 Web2 的包 |

**第一条迁移路径。** 以 `GwtGatewayKeyServiceImpl.getStatus` 为例，先保留原 RPC 方法和检查，将状态读取移入共享服务。Web2 将结果转回原 `GwtGatewayKeyResult`。同一共享 Bundle 内的 Jakarta REST 资源调用相同服务，返回 JSON。本机 React 只消费 JSON。两个入口分别从各自受信任的会话取得身份、完成 HTTPS 和 XSRF 校验，共享服务统一校验业务权限和操作前提。不要相信来自请求正文的操作人或角色。

**发布和依赖。** 参照现有 DS XML 和手写 MANIFEST 方式注册与引用服务。先在共享 Bundle 内分 Java 包，无需再拆 API 制品。将可选模块依赖放在相应的服务组件内，避免缺少 Wires 时密钥和会话也不可用。沿用 Core 现有 REST 的入口与认证机制，缺少的资源才增加 Jakarta REST Whiteboard 注册。不要为 GWT 和 React 各实现一套写入逻辑。

**与中心的关系。** 共享 Bundle 服务本机的两个界面。中心与内置 React 共享前端页面，中心仍走 Rust 后端、Agent 和桥接。未来桥接如需复用共享实现，再单独评估服务依赖和发行包归属。保持无 UI 包的网关仍能由 Agent 管理。

| 能力 | 目标归属 | 迁移要求 |
| --- | --- | --- |
| 登录、注销、改密、身份与会话 | Core 现有 `org.eclipse.kura.rest.provider` 和身份服务 | 复用 `/services/session/v1`，逐项对照旧版强制改密、锁定、会话超时、证书登录、XSRF 和审计。新 REST 沿用 Core 会话。旧 GWT 在兼容期保留原有会话入口，不假设两套令牌可互用 |
| 网关加密密钥备份、恢复和交接 | 保留 Core 发行包已有的系统密钥服务和独立恢复服务。将 Web2 中通用的操作编排、请求校验和回执读取提取到独立 Java 服务 | 保留原有权限、操作人、请求 ID、文件路径、锁和回执格式。使用窄接口暴露允许的业务动作。密钥库与证书管理继续使用对应的 Keystore 服务，不能把两种密钥操作混为一谈 |
| 文件上传下载 | 配置快照由 Core 配置服务处理，部署包由 Deployment 处理，资产 CSV 和 Wires 图由 Wires 处理 | 复用现有 REST 端点，缺口由归属模块补齐。统一处理大小和数量限制、路径校验、临时文件清理及审计。分别校验权限，不提供按任意路径上传下载的通用接口 |
| 网关操作系统维护 | 独立 Agent 及受限的本机服务 | 不将 deb 安装、系统日志和 Agent 自升级的特权放进 Kura JVM |

**为什么不能只删前端资源。** Web2 的 `OsgiRemoteServiceServlet` 会读取 GWT 生成的 `.gwt.rpc` 序列化策略。`GwtGatewayKeyServiceImpl` 和 `GwtSessionServiceImpl` 继承该类。`FileServlet` 本身使用 Servlet，但校验仍调用 `KuraRemoteServiceServlet` 并使用 `GwtXSRFToken`。密钥客户端和操作记录中也引用了 GWT 命名的共享模型，迁移时要分清普通 Java 数据类和真正依赖 GWT 的类型。

**迁移方式。** 先用一个低风险的只读功能验证分层，例如查询密钥操作状态。旧 RPC 与新 REST 调用同一份 Java 实现，写操作始终只有一个执行者。服务端从已认证的会话获取操作人，保留原安全通道、角色和防跨站请求校验。迁移前创建的操作须能在新界面按原 ID 核对，结果不明时禁止重发。独立恢复入口必须在 JVM 无法启动时仍能使用。

**独立启停测试。** 分别验证“Web2 + 共享服务”“React + 共享服务”“两个 UI + 共享服务”。停用任一 UI 后，另一入口仍可登录并读取相同业务状态。共享服务不可用时，依赖它的操作明确拒绝，禁止回退到第二套执行器。卸载整个 UI 软件包后，Core、独立密钥恢复和既有 Agent 通道仍可用，保留原始密钥与回执。移除 Wires 或 Deployment 后，基础登录和配置读取仍然可用。

## React 静态资源和本机入口的交付

1. 在现有 React 项目中增加 `embedded.html` 和 `src/embedded.tsx`。保留原中心构建，增加 `build:embedded`。本机使用独立的 Vite 入口、资源基址和输出目录，按功能拆包。首版建议部署在 `/console/`，使用 `/console/#/configuration` 一类路由，避免刷新后由服务器查找不存在的文件。先核对现有站点是否已占用该路径。
2. 由前端构建产出一个带版本和摘要的静态资源包，包含首页、脚本、样式、字体、图标和中英文资源。入口最终命名为 `index.html`。两个仓库通过该制品交接，可以使用现有 Maven 制品库。构建不得临时读取另一个工作树中不明版本的 `dist`。
3. 在 `kura-management-ui/bundles/` 新增 `org.eclipse.kura.web.react`（建议名）。在 Maven 打包阶段将上述文件放入 JAR 的 `www/`。用 OSGi HTTP Whiteboard 注册独立的资源映射和首页入口，停用时注销。只发布资源目录，首页避免长期缓存，带内容哈希的资源允许长期缓存。不要依赖旧 web2 类或抢占根路径。
4. 本机入口直接使用同源的 Kura 会话、清单和配置 REST。Web2 独有的能力通过共享服务补齐。部署时检查会话认证、允许端口和各 provider 是否就绪。缺少本机能力时给出可读提示。页面入口能加载不等于有权限读取设备数据。
5. 沿用 `kura-management-ui.deb`，第一版同时携带共享服务和两个 UI bundle。验证期间保留原 `/admin/auth`、`/admin/console` 和默认入口。最终切换时只由一个组件负责根路径和旧书签跳转。

## 哪些代码需要先改

| 现有位置 | 已有耦合 | 建议 |
| --- | --- | --- |
| `frontend/react/src/main.tsx`、`features/gateways/gatewayRoute.ts` | 中心登录、网关列表、事件流、URL 包含网关 ID | 留在中心入口。本机入口只有当前网关，不需要生成虚拟 ID |
| `features/gateways/Gateways.tsx` | `GatewayPage` 同时组装页面、判断角色和在线状态，并处理中心导航 | 提取共享页面骨架和按能力显示的功能区。返回列表、改显示名归中心 |
| `features/configuration/ConfigurationPanel.tsx`、`model.ts` | 通过 `readTask` 新建和轮询中心任务 | 将读操作改为调用注入的配置接口，保留表单和类型展示逻辑 |
| `features/configuration/ConfigurationEditor.tsx` | 直接提交任务、处理回执、版本冲突和不确定结果 | 拆出编辑表单。适配器处理提交与核对，保留确认、字段类型和密码保留语义 |
| `features/gateways/Packages.tsx`、`GatewayLogs.tsx`、`AgentVersion.tsx` | 依赖中心发布包、会话、审计和 Agent 能力 | 首版只在中心装配。将来可以复用展示层，按本机授权能力接入 |

先围绕配置列表和详情定义两个方法，避免提前改完所有页面。示意中的 `ComponentView` 是前端归一化后的配置视图，不能直接假设两套服务返回相同 JSON。

```ts
interface ComponentReader {
  listPids(signal: AbortSignal): Promise<string[]>
  read(pid: string, signal: AbortSignal): Promise<ComponentView>
}
```

中心实现绑定选中的网关和当前中心会话，沿用 `kura.configuration.list/get` 任务与回执解析。本机实现绑定当前 Kura 会话，使用 `/services/configuration/v2` 下的组件查询接口，映射字段、类型、可见性和权限。共享页面只取得当前目标的 `ComponentReader`，不接收中心令牌或 Agent 证书，也不选择网络地址。

读取统一为异步返回值。写入要区分“已受理”“已生效”“冲突”“结果待核实”。中心的任务 ID 和本机的即时响应可以不同。版本冲突、断线和超时后只核对原操作，不能自动再提交。换网关、退出或重登时清除旧会话的敏感数据和页面缓存。

## 大配置下的目录、详情和快照

### 现有实现

按 Core `a533ae7d66` 和 Web2 `1c07e13` 的源码核对。以下描述调用路径，尚未在大配置网关上测量耗时。

| 操作 | 当前路径 | 对性能的影响 |
|---|---|---|
| 管理员登录 Web2 或刷新服务菜单 | `EntryClassUi.fetchAvailableServices` 调用带过滤条件的 `findComponentConfigurations`。服务端获取匹配组件的配置，再逐个调用 `createEditableGwtComponentConfiguration`，尝试读取修订值并构造编辑模型 | 看菜单也需要处理匹配服务的表单数据。选中服务时还有一次单独的详情读取 |
| 查看当前配置 | 中心桥接的 `kura.configuration.list` 只列 PID，`get` 按 PID 取值。Core 从 Configuration Admin、组件自身或外部配置提供方读取 | 当前配置可能与历史快照不同。读取单个普通组件无需解析快照 |
| 浏览某份历史快照的组件目录 | `GwtSnapshotServiceImpl.getSnapshotConfigurationFromSid` 调用 `getSnapshot(sid)`，遍历完整配置列表提取 PID | 即使只看名称，也会读取整份快照 |
| 普通启动与保存快照 | `ConfigurationServiceImpl.buildCurrentConfiguration` 合并运行配置和上次快照，补入尚未激活的组件。合并时对每个快照 PID 线性查找结果列表 | 数据量大时要分别测解析、合并和实际应用配置的成本。合并可用 PID 集合判重并保持原有顺序 |

YOFC 于 2019-02-27 在 `c00cfef5bd` 引入 StAX。旧实现逐个解析组件，最后仍返回完整列表。对比 `d953ea4fbd^1` 与 2025-03-06 的合并结果，`XmlMarshallUnmarshallImpl.unmarshal(InputStream, …)` 中的 StAX 入口被移除。当前普通读取经 `doUnmarshal` 调用 `parser.parse(inputStream)` 建立 DOM，再由 `XmlJavaComponentConfigurationsMapper.unmarshal(Document)` 创建配置列表。文件流、解密流和 XML 解析分别核对。

### 建议的改造顺序

1. **目录只提供导航信息。** 本机先用 `GET /services/configuration/v2/configurableComponents` 取有权限查看的 PID。需要与 Web2 菜单一致时，由本机服务根据注册信息补齐名称、分类和可见性过滤。避免调用当前会读取所有配置的 `pidsWithFactory`。选择后才用 `POST /services/configuration/v2/configurableComponents/configurations/byPid` 读取单个组件。编辑时由服务端同时提供对应值和修订号。保存后只刷新受影响的组件，创建和删除时同步目录。
2. **大字段按需取值。** 单个组件包含很长的路由脚本或 XML 时，按 PID 查询仍可能有大响应。若测量证实有必要，增加按字段读取的能力，详情先提供字段类型、大小和加载状态。编辑器展开时取对应版本的内容，未加载字段不参与覆盖。权限与版本检查在服务端完成。
3. **改进 XML 读取。** 保持现有快照格式，单独评估恢复 StAX。只列快照 PID 时跳过属性值，完整恢复时仍需校验整个输入并保留全部应恢复的组件。保留现有命名空间、密码编码、数组、CDATA 和损坏快照处理语义。验证通过前不得将部分解析结果应用到运行配置。
4. **按测量结果决定是否引入网关 SQLite。** 若频繁查历史版本中的单个组件仍慢，在 Core 的快照存储接口下试用可重建的 SQLite 索引。以 `(snapshot_id, pid)` 定位带类型的单组件内容，目录查询只取元数据。索引绑定快照内容版本，事务提交后才可见，缺失或失配时回读 XML。若原快照启用加密，索引中的配置内容也要受同等保护。第一阶段以 XML 为准，管理中心数据库不参与网关恢复。若瓶颈在整份快照重写，需另行评审主存储迁移与旧版恢复路径，增加只读索引无法避免整份重写。

### 验证方式

分别用大量小组件与单个超大组件，在相同 JVM 堆限制下记录冷启动、菜单首屏、选中组件、保存单项和浏览历史快照的耗时、峰值堆占用、响应字节数及组件读取次数。验收时确认目录请求不构造逐项编辑模型，选中一个 PID 不读取其他组件详情。另测加密及明文旧快照、未安装模块配置的保留、异常中断恢复与回滚一致性。

## Wires、驱动和资产的加载性能

优先让用户尽快看到可操作的画布和目录。浏览时只读导航和拓扑信息，打开编辑器时按对象读取配置和修订号。此处按 Web2 `1c07e13`、Wires `36b6aff`、Core `a533ae7d66` 核对。下表记录改造前的开销和候选方案，具体实现与计时以实测报告为准。

### 已定位的开销

| 操作 | 当前实现 | 建议 |
|---|---|---|
| 打开 Wires | `GwtWireGraphServiceImpl.getWireGraph` 同时取静态定义和整图编辑数据。先读驱动和 WireAsset 配置收集 PID，随后又随图成员读修订视图。图外驱动和资产也可能进入响应 | 首屏只取图版本、节点标识、类型、名称、坐标、端口和连线。展开组件库再加载类型，点选节点再取配置 |
| 加载连线 | `WiresPanelUi.loadGraph` 清空画布，逐个添加节点和连线，随后逐个校验节点。`wires_composer.js` 的 `addWire` 为每条边遍历所有节点 | 按 PID 建立节点索引并在增删、清空时维护。批量绘制，拖动时只更新相关节点及连线。大图优先绘制可视区域，缩略视图简化标签和端口 |
| 打开驱动与资产页 | `GwtDriverAndAssetServiceImpl.getDriverAndAssetInfo` 一起返回驱动定义、通道描述、驱动与资产配置和活动 PID。`DriversAndAssetsListUi.refresh` 用 `setVisibleRange(0, size)` 绘制整张表 | 驱动目录分页和搜索，展开驱动才取关联资产。长列表虚拟滚动，只渲染可见行。详情和描述按所选 PID 读取 |
| 编辑资产 | `AssetModelImpl` 先为全部通道建模和排序，`AssetConfigurationUi` 再按每页 15 行显示 | 通道按资产和页读取，保留跨页编辑草稿。若后端仍需从整份资产配置提取通道，分别计量服务端建模和响应体大小 |
| 写入成功后读回 | `DriversAndAssetsRPC.readCurrentConfiguration` 为取得单个 PID 重读整份驱动资产数据，目标尚不可用时最多额外重读 10 次 | 只核对目标 PID 的值和修订号。修改拓扑后按图版本刷新，保留未提交内容。不得因读回超时而重发写入 |

**现有 REST 接口也需要核对读取范围。** `/wire/v1/drivers/pids` 和 `/wire/v1/assets/pids` 从服务注册信息取标识，可用于目录原型。`/wire/v1/graph/topology` 目前调用 `WireGraphServiceImpl.get()`，会取组件配置并用嵌套循环匹配 PID。应在 Wires 服务中提供直接读取拓扑的能力，避免先构造完整图再裁剪响应。保留专用权限检查。

**区分性能问题和请求被拒绝。** 现有 `WireGraphServiceImpl.getForEditing` 合并图自身 PID、图成员和附加 PID 后调用 Core 的 `readRevisionViews`。去重后超过 512 项会被拒绝。这个数不等于画布节点数。先让纯浏览脱离整图编辑读取。保存时保留原子校验和并发冲突保护，按实际修改及依赖范围设计变更请求。超限时明确提示，禁止把多次独立写入当成一次原子提交。

### 验证结果和后续测试

在 Node.js 中运行原版 `addWire`，用内存节点和连线替代画布，统计节点 PID 的读取次数。对照实现一次建立索引，逐条检查两端节点和端口。四组结果均一致。该实验只验证查找工作量，不含 JointJS 绘制、网络和网关处理。

| 节点 | 连线 | 原代码读取节点 PID 次数 | 建索引读取 PID 次数 | 索引查询次数 |
|---:|---:|---:|---:|---:|
| 50 | 80 | 8,000 | 50 | 160 |
| 200 | 320 | 128,000 | 200 | 640 |
| 400 | 640 | 512,000 | 400 | 1,280 |
| 1,000 | 1,600 | 3,200,000 | 1,000 | 3,200 |

端到端测试应分别增加节点与边、图外驱动与资产、单个资产的通道数。比较首次打开、再次进入、点选、拖动和保存读回，记录网关处理时间、传输字节数、浏览器主线程长任务、首屏可交互时间和内存峰值。另测合并后 511、512、513 个 PID 的读写边界、并发修改、切换目标和断线重连。

## 功能边界和迁移次序

| 功能 | 本机入口 | 中心入口 |
| --- | --- | --- |
| 登录和用户 | Kura 自身账号、证书、会话和权限 | 中心账号、会话和网关访问权限 |
| 设备信息、组件配置、快照、OSGi 清单 | 优先复用 Kura REST | 复用已有 Agent 和 Kura 桥接能力 |
| Wires、驱动、资产、云连接 | 按已安装模块提供。图形编辑、导入导出和实时状态分别验收 | 只有相应远程能力就绪后才开放 |
| 网络、防火墙 | 使用支持校验、确认和回退的专用接口 | 保留远程事务、断连保护和回执 |
| CPU、内存、JVM、系统日志、系统 deb | 本机首版不依赖 Agent。后续如需提供，逐项接入已有本机授权服务或受限新接口 | 仍由独立 Agent 负责，保留 Kura 停机时的诊断能力 |
| 网关列表、注册密钥、中心审计、Agent 发布 | 不引入。网关自主注销和换中心仍由本机掌控 | 中心专属功能 |

本机入口随 Kura 进程运行。Kura 停机时，本机网页也会中断。安装或卸载 Kura、升级当前 UI 软件包、故障恢复等可能中断自身的操作，一期保留在中心和已有独立维护通道。Kura 的 OSGi 部署包与系统 deb 分开处理。

### 权限和写入

- 本机使用 `/services/session/v1` 下的登录、当前身份、XSRF、改密、注销等接口。保留密码过期、强制改密、锁定、会话失效和证书登录要求。不要开放跨域或重新启用 Basic 认证来解决集成问题。
- 页面能用哪些操作取决于已安装模块、服务就绪状态、登录身份授权和操作前提。后端逐次鉴权。中心的管理员角色、网关在线状态、Agent 远程开关与 Kura 本机登录分别处理。
- 当前中心配置写入带预期修订值。现有本机通用配置更新接口不能直接视为等价。先只读，再核对服务端原子条件更新、密码保留、类型转换、部分失败与读回。缺少的语义由最接近业务服务的一层补齐。两个入口并发修改时，旧版本提交应被拒绝并提示重新读取。
- 网络与防火墙禁止从通用配置编辑器直接写入。对照现有网络事务接口逐项验证预检、超时恢复和回读。不要将任意文件路径、命令或 Agent 的 Unix socket 直接交给浏览器。

### 如何切换默认入口并保留 Web2

1. **先验证独立可用。** 在未安装 Agent、无法连接中心的环境中，打开新入口，登录、读取设备信息和组件配置、注销、刷新深链接。浏览器无中心请求、无外部静态资源依赖。新 bundle 停止后旧入口仍可用。
2. **让同一个页面走通两条路径。** 用同一份 React 组件在中心与本机读取同一 PID，检查字段类型、数组、敏感值、无权限和空值。验证本机登录失效不影响中心会话。随后选择一个低风险 PID 验证受控写入和并发冲突。
3. **逐项清点旧入口。** 以 web2 的 Servlet、资源、事件注册和实际用户操作为清单。特别保留用户与证书、密钥交接与恢复、文件上传下载、快照、驱动和资产、Wires 编辑及实时状态、云连接、网络事务和可选模块。逐项标明替代路径、验收证据或经确认的下线决定。
4. **保留可回退的 Web2。** 验证重点功能后将默认入口切至 React。允许按部署配置启用旧入口，既有书签和回退方案均要测试。将探活、登录和自动化从 GWT 页面解耦，给纯 React 构建提供跳过 GWT 编译和打包的选项。兼容构建保留旧代码与运行依赖。若决定彻底下线 GWT，再单独评审，不以删除 Web2 为本次迁移的前提。

## 源码核对入口

以下均为工作空间相对路径。本轮仅在隔离运行集验证了首阶段使用的路径。

- `kura-management-console/frontend/react/src/api/client.ts`、`features` 所在的 `frontend/react/src/`，以及 `crates/console/src/http.rs`。
- `kura-management-ui/bundles/org.eclipse.kura.web2/src/main/java/org/eclipse/kura/web/Console.java` 的 `initResourcesAndServlets`、`registerResources`、`registerServlet` 与 `kura-management-ui/distrib/pom.xml`。
- 同一 Web2 模块的 `server/OsgiRemoteServiceServlet.java`、`server/GwtGatewayKeyServiceImpl.java`、`server/keybackup/GatewayKeyRootTransport.java`、`server/servlet/FileServlet.java` 和 `server/GwtSessionServiceImpl.java`。
- `kura/kura/distrib/src/main/resources/unfiltered/pkg/install/` 的 `kura-key-service.socket`、`kura-key-service.service`、`kura-key-recovery.service` 及 `kura/kura/distrib/src/main/resources/filtered/pkg/install/kura.service`。
- `kura/kura/org.eclipse.kura.rest.provider` 中的 `SessionRestService`、`RestServiceOptions` 和 `IncomingPortCheckFilter`。另见 `kura/kura/org.eclipse.kura.rest.configuration.provider` 与 `kura/kura/org.eclipse.kura.rest.inventory.provider`。
- `kura-networking/bundles/org.eclipse.kura.rest.network.configuration.provider` 中的 `NetworkTransactionRestService`，以及 `kura-wires/bundles/org.eclipse.kura.rest.wire.provider` 中的 `WireRestService`。
