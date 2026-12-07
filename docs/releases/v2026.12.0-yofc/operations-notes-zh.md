# v2026.12.0-yofc · 运维说明

本版发行中“按现状发布、写明即可”的行为。每条都指向发行集上的实测轮次（`docs/checkpoints/20261201/`）。标了“待定”的条目是产品处置还没定，现场先按这里的做法操作。

## 1. 中心：启动时数据库不可达，进程直接退出（预期行为）

用户 2026-12-07 核定：这是预期行为，不改产品。

- **数据库还没起来时启动中心**：进程在约 60 毫秒内以**退出码 1** 结束，日志是 `database operation failed … Temporary failure in name resolution` 与 `Error: error communicating with database`。进程自己不等待、不重试数据库。
- **由部署单元的重启策略拉起**：本仓库的两种部署都带重启策略——systemd 单元 `Restart=on-failure`、`RestartSec=3`（`packaging/kura-management-console.service`、`kura-management-console@.service`）；docker compose `restart: unless-stopped`（`docker/compose.yml`）。数据库恢复后，中心由该策略再次启动，就绪探测回到 200。
- **如果是手工 `docker run --restart no`**：数据库恢复后需要人工再启动一次中心。
- **运行中数据库停了**：`/health/ready` 立刻 503、`/health/live` 保持 200、进程不变；数据库恢复后**不重启即自愈**，就绪体与基线相同。

实测范围：[R272](../../checkpoints/20261201/console-pg-outage-r272/README.md) 是 `restart=no` 的现场（退出码 1、恢复后人工再启动、22 张业务表不变）；部署单元里的重启策略按单元文件与 compose 文件的内容记录，没有单独做过“数据库恢复后由 systemd/compose 自动拉起”的实测。

## 2. H2：`H2DbServer` 工厂的默认参数对所有网络接口开放，凭据是 `SA` 与空口令

用户 2026-12-07 决定：第一版不收紧，只写文档。

- 发行 Core 自带两个数据库工厂：`org.eclipse.kura.core.db.H2DbService`（默认 `jdbc:h2:mem:kuradb`）与 `org.eclipse.kura.core.db.H2DbServer`（WEB、TCP、PG 三个服务）。
- `H2DbServer` 的默认参数是 `-tcpPort 9123 -tcpAllowOthers -ifExists`：TCP 服务监听**所有接口**的 9123 端口，接受 H2 默认账号 `SA`、空口令。R359 的进程外客户端就是不带口令连上并写入的。
- **现场做法**：建 `H2DbServer` 实例时去掉 `-tcpAllowOthers`（只监听回环）并设置数据库口令；或者用网关防火墙不开放 9123。没有改动默认值。
- 另外两条与 H2 有关的观察：`H2DbServer` 依赖本机主机名可解析，解析不了时实例启动失败但配置仍在；`H2DbService` 的实例是惰性的——创建只登记配置，首个消费者取服务时才激活，每次重启后回到未激活。本版的定义登记缺陷已修（kura `9896e3e836`，[R367](../../checkpoints/20261201/lazy-metatype-fix-r367/README.md)）。

实测范围：[R359](../../checkpoints/20261201/h2-factories-r359/README.md)、[R366](../../checkpoints/20261201/metatype-dormant-r366/README.md)。

## 3. 出厂快照不再带本版不发行的三个组件的配置

kura `9b62139d88` 从两份出厂快照里去掉了 `DataService`、`CloudService`、`MqttDataTransport` 三段配置：本分支没有提供它们的 bundle，此前界面与 REST 会把它们列成可配置项，改了回 200 却不生效。[R366](../../checkpoints/20261201/metatype-dormant-r366/README.md) · [R373](../../checkpoints/20261201/phantom-snapshot-r373/README.md)

## 4. 快照就是持久化：缺、多、矛盾与读不出时的行为

- **缺属性**：回到声明的默认值。防火墙规则属性全缺时开放端口只剩 22 与 443、显式 NAT 为空——站点自己加的端口与 NAT 会静默失效，管理口不会被关。
- **多出来的配置**（本机没有的接口、未安装组件的配置）：启动正常、不报错；快照里完整的网络配置会被当作期望状态建出来。
- **值矛盾**：经带校验的入口（`networkConfiguration/v1`、GWT 事务）会被拒绝；经通用 Core 配置 REST 写入或经快照启动则**原样装入、不校验**。
- **整份快照读不出**：改名 `.bad`，回退到上一份，之后每次启动都会重试它。连续多份读不出、IPv6/DHCP/DNS 属性缺失没有覆盖。
- **最新快照为空**：Kura 进程在，但 HTTPS 不通、DHCP/DNS 不起、防火墙规则为 0（降级启动）。恢复只能是把真实快照复制成最新文件再重启；9443 恢复端点可达但 `/api/inspect` 只管钥，不管配置。

实测范围：[R341](../../checkpoints/20261201/cm-recovery-r341/README.md)、[R345](../../checkpoints/20261201/cm-partial-r345/README.md)。

## 5. 网络与防火墙配置的修改入口

- **现场规则**：网络与防火墙配置只经 `networkConfiguration/v1` 或 GWT 事务路径修改。通用 Core 配置 REST（`services/configuration/v2/configurableComponents/configurations/_update`）对网络与防火墙 pid **不做值校验**，会回 200 并把值写进配置存储。
- 用户 2026-12-07 接受为本版状态：**坏值会进配置存储，但不生效**。防火墙服务对读不出的规则属性沿用上次生效的值，不会关掉管理端口；接口类坏值（前缀、状态名）由 NetworkManager 自己拒绝。修正方法是通过带校验的入口显式提交正确值。
- **v4 防火墙读回窗口（处置待定）**：PUT 之后约 0.5–1 秒内 GET 仍是旧规则；这段时间里把读到的内容原样写回，会把刚提交的规则回退。现场做法：读改写之前等配置事件，或至少等 1–2 秒。快照与重启不受影响。

实测范围：[R338](../../checkpoints/20261201/config-entry-r338/README.md)、[R344](../../checkpoints/20261201/firewall-selfguard-r344/README.md)、[R337](../../checkpoints/20261201/firewall-readback-r337/README.md)。

## 6. 启动期站点防火墙恢复被中断之后（处置待定）

- **症状**：一次启动在防火墙恢复进行中被关机或重启后，之后每次启动 Kura 日志都有 `Cannot restore site firewall rules: Pending firewall restore belongs to different inputs, Root, boot or namespace`，防火墙发布全部被拒，站点防火墙策略与 DHCP **在正确快照恢复后仍不生效**。
- **手工处置**：以 Root 把 `/var/lib/kura-legacy-firewall/boot-restore/` 下的未决记录移走，再重启；R342 的现场这样做之后完全恢复。
- **产品内处置命令待定**：是否补一个 Root 授权的处置命令（核对未决记录绑定的输入后明确完成或放弃并留回执）。

实测范围：[R342](../../checkpoints/20261201/bilingual-firewall-r342/README.md)。

## 7. 云连接：broker 中断后不自动重连

Raw MQTT 栈在 broker 中断后不会自己重连，需要做一次 `connect`；口令错误与地址不可达会被拒绝且状态可见，修正后可恢复。[R340](../../checkpoints/20261201/cloud-recovery-r340/README.md)

## 8. 冷启后站点防火墙不恢复、Kura 的防火墙与 NAT 也不发布（原因已定位，处置待定）

- **症状**：某一次启动的 journal 里有 `Cannot restore site firewall rules: Original firewall publication is pending`，之后 `Firewall publication failed: UNPAIRED: original firewall request` 与 `Kura firewall publication refused: NO_FIREWALL_RESULT` 成对出现；Kura 日志里是 `Failed to apply firewall configuration`、`Failed to set Firewall Flooding Protection`、`Failed to replace all NAT rules`，原因都是 `Incomplete firewall publication response`。**那一次启动里内核没有 Kura 的规则**（`nft list ruleset` 为空，`iptables -S` 只剩三条默认链、策略 ACCEPT），站点自己的防火墙规则与 Kura 的开放端口、NAT 都不生效。Kura 进程、HTTPS、Agent 照常。
- **原因**：防火墙发布的 Root 作用域把根文件系统的**设备号**算在内。此前每次发布都记录在设备号 X 下；某次启动根设备号变成 Y，这次启动就把它们全部当成“另一个 Root 的发布”，拒绝恢复也拒绝发布。
- **什么时候发生**：在 OrbStack/Docker 容器里，overlay 根的设备号大多数启动是 44，偶尔是 49、54（宿主有负载时更容易出现）。实体机与 VM 的根设备号由主次设备号决定，目前只在容器里见到过；在真实设备上是否可能变化（换过存储、设备号重新编号）没有实测。
- **现场做法**：启动后核对两样——`stat -c '%d:%i' /` 的设备号是否与平时相同，以及 `nft list ruleset | wc -l`、`iptables -S | wc -l` 是否有 Kura 的规则。设备号变了且规则不在，就**再重启一次**；设备号回到原值后下一次启动自己恢复。失败的启动不留下新的发布记录，所以设备号一直回不去的话会一直失败。
- **产品处置待定**：作用域是否不再把设备号算进去；配不上 Root 的那次启动是否应该拒绝启动网络服务或落到封闭的默认规则（现在是内核默认 ACCEPT）；与第 6 节的处置命令是否一并考虑。

实测范围：[R369](../../checkpoints/20261201/dp-install-r369/README.md)（首次出现）、[R370](../../checkpoints/20261201/firewall-boot-r370/README.md)、[R371](../../checkpoints/20261201/firewall-dp-boot-r371/README.md)、[R372](../../checkpoints/20261201/firewall-cold-stress-r372/README.md)、[R374](../../checkpoints/20261201/firewall-cold-catch-r374/README.md)（定位）。
