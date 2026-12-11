# R389 管理中心功能清单：对照 Kura 上游 REST 已实现的管理功能（2026-12-08，待你确认第一批）

## 为什么做这份清单

- 你 2026-12-08 的决定（台账“用户第三批决定”）：管理中心需要**复刻一部分 Kura 控制台的功能**（远程管理配置上传、DP 包上传、网络设置等），按集中管理的方式做，不是照抄；依赖不管——缺依赖、延迟加载是 Kura 本身的产品问题，和调 REST 一样只拿成功/失败。
- 你 2026-12-08 补充的原因：**Kura 自带的单机管理后台是 GWT，非常难用，也难开发**——这是需要复刻一份的另一个原因。
- 你的指令：“列出清单，先只做简单的，挑 REST 已经实现的 Kura 的管理功能。”
- 路径原则：浏览器 ↔ REST 是上游的；**管理中心 ↔ Agent ↔ UDS ↔ Kura** 是我们产品的路径。UDS 上加的是**与网络 REST 同名同参的方法，背后调同一个服务实现**，REST 不动——“只是加了一层 UDS 的壳，基本不会破坏上游的代码”（台账 R386 节）。

本清单只盘点、不定实现；每项的“中心现在”按仓库现状（console `crates/` 与 `frontend/react/src/features/`、agent `crates/`、桥 `kura-networking/bundles/org.eclipse.kura.management.bridge`）逐项检索，上游 REST 取自发行集里实际登记的 145 个端点（`/tmp/kura-rest-inventory.txt`，Core、Networking、Deployment、Wires、Cloud、Position）。

## 中心现在已经有的（经 Agent ↔ UDS，不经 Kura 的 REST）

| 功能 | 中心任务 | 上游对应 |
| --- | --- | --- |
| 组件列表（pid）、读一个组件的配置（含定义与中英文）、更新配置 | `kura.configuration.list / get / update` | `configuration/v2` 的 `configurableComponents/configurations`、`byPid`、`_update` |
| 快照：列表、拍、写回、回滚 | `kura.snapshot.list / save / write / rollback` | `configuration/v2` 的 `snapshots`、`_write`、`_rollback` |
| 重启 Kura、整机重启（准备/确认/取消） | 操作 24–28（`service.restart`、`system.reboot`） | 上游没有（GWT 也没有） |
| 防火墙、NetworkManager、网络接管（准备/查看/确认/回滚） | `firewall.*`、`nm.*`、`network.*` | 上游 `networkConfiguration/v1`、`NetworkTransactionRestService` 的对应物——**走的是 Agent 自己的路径**（不经 Kura） |
| 网关注册、证书轮换、移交、启动策略 | `certificate.pem`、`agent.pem/key`、`agent.status` 等 | 上游没有 |

**“中心现在”要以发行集安装出来的网关为准**（[R398](four-gateway-r398/README.md)，2026-12-08 实测）：上表里写操作类的能力（配置更新、快照写入、防火墙事务、NM 事务、启动策略、服务重启、整机重启）都是 Agent 的可选授权，**本版安装器不开启**，中心对这些任务回 422 `UNSUPPORTED`，面板也不出现；发行集网关实际宣告的是 11 项：`agent.status`、`kura.configuration.list/get`、`kura.snapshot.list`、`network.inspect`、`network.transaction`、`network.takeover.plan`、`firewall.imported.original.v1` 与三个 task 类能力。所以本版中心在网关上能做的是：Agent 状态、Kura 配置的浏览（列表/读取）、快照列表、网络状态读取、接管类操作。下文“中心现在”一栏照此读。

中心没有的：下面各表里“中心现在”为“无”的项。

## 第一批建议：只读、简单（每项就是一个 GET 或一个同名方法，拿到什么显示什么）

| # | 功能 | 上游 REST | 中心现在 | 说明 |
| --- | --- | --- | --- | --- |
| 1 | 组件清单（含工厂 pid） | `GET configuration/v2/configurableComponents/pidsWithFactory`、`GET configurableComponents` | 只有 pid 列表 | 补上每个 pid 对应的工厂 pid，列表才能按工厂分组 |
| 2 | 工厂组件与定义（OCD） | `GET factoryComponents`、`GET factoryComponents/ocd`、`POST factoryComponents/ocd/byFactoryPid` | 无 | “可以新建哪些组件、各有哪些参数”——第二批新建实例的表单也靠它 |
| 3 | 组件的默认配置 | `POST configurableComponents/configurations/byPid/_default` | 无 | 对照“当前值 vs 默认值” |
| 4 | 读一份快照 | `POST snapshots/byId` | 有列表，没有单份内容 | 回滚前能先看 |
| 5 | bundle 清单 | `GET inventory/v1/bundles` | 无 | 哪个包在跑、状态、版本 |
| 6 | 部署包清单 | `GET deploy/v2`（`inventory/v1/deploymentPackages` 同源） | 无 | 装了哪些 dp |
| 7 | 系统包清单 | `GET inventory/v1/systemPackages` | 无 | 网关上装了哪些 deb（含我们的 agent、core、networking 版本） |
| 8 | 清单摘要 | `GET inventory/v1/inventory` | 无 | 一页概览 |
| 9 | Kura 属性 / 框架属性 / 扩展属性 | `GET` 三组（`SystemRestService`） | 无 | 排障时最先要看的 `kura.properties`、框架属性 |
| 10 | 防篡改服务列表与状态 | `GET tamper/v1/list`、`GET tamper/v1/pid/{pid}` | 无 | 只读；复位是写，放第二批 |
| 11 | 密钥库列表与条目 | `GET keystores`、`GET keystores/entries`、`GET keystores/entries/entry` | 无（中心管的只是 Agent 自己的证书） | 只读；CSR、存证书、删除是写，放第二批 |
| 12（可选） | Kura 自己的网络状态 | `GET networkStatus/v1/interfaceIds`、`/status`、`POST /status/byInterfaceId` | 中心有经 Agent 读 NM 的视图 | 两个来源都保留时才能互相对照；单独看不是必需 |
| 13（可选） | 定位 | `GET position/v1/position`、`/isLocked`、`/dateTime` | 无 | 只在装了 kura-position 的网关上有意义 |

第一批的共同点：全部只读、全部是一个同名方法 + 一张表，没有文件传输、没有事务、没有回执。实现方式都一样——桥里加方法分支，调 REST 资源用的同一个服务实现。

## 第二批：写操作（每项一个动作，但要确认、要回执）

| # | 功能 | 上游 REST | 说明 |
| --- | --- | --- | --- |
| 14 | 新建工厂实例 / 删除工厂配置 | `POST factoryComponents`、`DELETE factoryComponents/byPid` | 依赖第 2 项的 OCD；R369 装 AB PLC 时是手工建的实例，这里是把它做成表单 |
| 15 | **部署包上传 / 安装 / 卸载** | `POST deploy/v2/_upload`（multipart）、`POST _install`（URL）、`DELETE /{name}` | **你明确要的**。多一件事：文件要经中心 → Agent 的通道传到网关再交给桥 |
| 16 | 启停 bundle | `POST inventory/v1/bundles/_start`、`_stop` | |
| 17 | 密钥库写入 | `POST keystores/entries/keypair`、`/certificate`、`/csr`、`DELETE entries`、`keystores/v2` 私钥 | 证书类操作，要审计 |
| 18 | 防篡改复位 | `POST tamper/v1/pid/{pid}/_reset` | |
| 19 | 容器与镜像 | `GET containers`、`images`；`POST _start`、`_stop`、`_delete` | 发行集没有 kura-container，装了才有 |
| 20 | 指纹重载 | `POST command-line-fingerprint/reload`、`security-policy-fingerprint/reload` | 运维动作 |

## 以后再做（复杂，或上游自己的东西）

**另一类——上游 REST 里没有、但你 12-08 的决定要求的**：

| 功能 | 上游 REST | 说明 |
| --- | --- | --- |
| 网关软件升级经管理中心下发（Core、Networking、Agent 等 deb 的安装与升级） | 没有（`inventory/v1/systemPackages` 只能读） | 你的决定：“升级应当需要管理中心 + Agent”。本版协议里没有这类操作，只装了 Agent 的网关升不了（[运维说明第 9 节](../../releases/v2026.12.0-yofc/operations-notes-zh.md)）。要做就是中心 → Agent 的文件通道 + Agent 一侧按产品顺序执行包维护，与第二批的部署包上传是同一条通道 |

| 功能 | 上游 REST | 为什么不在前两批 |
| --- | --- | --- |
| Wires 图、组件定义、通道、资产读写 | `wire/v1`、`assets` | 图形编辑器是独立的一块；读拓扑本身是简单的 GET，但没有界面就没用 |
| 云连接（端点、发布订阅、栈组件） | `cloudconnection/v1` | 连接/断开/配置是一组有状态的操作 |
| Kura 本地身份与权限 | `identity/v1`、`v2` | 中心有自己的用户体系（access）；Kura 本地用户还要不要管，待你定 |
| 安全策略应用 | `security/v2` | 改的是 Kura 自身的 REST 安全策略，经 REST/GWT 已有 |
| Agent 自己提供的监控：CPU、内存、JVM | 上游没有 | 你说过这些不需要 Kura 提供、Agent 自己就能做；不在“挑 REST 已实现的”范围，另列 |

## 不做

| 功能 | 原因 |
| --- | --- |
| 会话、JWT、XSRF、登录登出、改密码（`session/v1`、`token/jwt/v1`） | 中心到 Agent 走 mTLS gRPC + UDS，不需要 Kura 的会话 |
| Marketplace 包描述符（`deploy/v2/_packageDescriptor`） | 中心不走 Marketplace |
| 服务清单（`serviceListing/v1`） | 与第 1、2 项重复 |

## 需要你定的

1. 第一批就按上面 1–11 做（12、13 可选）？
2. 第二批里“部署包上传/安装/卸载”（15）要不要提前，和第一批一起做——它是你点名要的，但多一条文件传输通道。

---

**进度（2026-12-11，R405–R407）**：
- **第一批 1–11 项 + #15（部署包上传/安装/卸载）**（R405）：已完成全链路代码、三制品构建与实机联验（`ALL R405 LIVE CHECKS PASSED`）。
- **第二批核心写操作 #14（工厂实例新建/删除）、#16（Bundle 启停含桥保护）、#17（密钥库导入证书/生成密钥对/生成 CSR/删除条目）、#18（防篡改复位）**（R406）：已完成全链路代码（op 53 `kura.admin.action`）、迁移 0034、双语前端与实机联验（`ALL R406 BATCH 2 LIVE CHECKS PASSED`）。
- **网关软件升级经管理中心下发**（R407）：已完成全链路代码（op 54 `system.package.upgrade`、`system.package.upgrade.v1`、迁移 0035、root socket-activated `package_updater.py` 与系统包页签 `.deb` 上传升级）与实机联验（`kura-networking` 实机升级通过，`ALL R407 PACKAGE UPGRADE LIVE CHECKS PASSED`）。
- 发行标签 `v2026.12.0-yofc` 未动；剩余可选项（12、13、19 容器、20 指纹重载）待后续按需推进。
