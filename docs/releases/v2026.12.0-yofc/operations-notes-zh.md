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
- **更新一个没有定义的 pid**（kura `1a23894fa9`，2026-12-08 起在标签内）：通用配置 REST 回 **404** `No configuration definition for pid …; nothing was updated`，整批不落；此前是回 200 然后静默忽略。包卸载后留在快照里的实例同样 404；启动装载快照的路径不受影响。[R379](../../checkpoints/20261201/write-path-r379/README.md)

实测范围：[R341](../../checkpoints/20261201/cm-recovery-r341/README.md)、[R345](../../checkpoints/20261201/cm-partial-r345/README.md)。

## 5. 网络与防火墙配置的修改入口

- **现场规则**：网络与防火墙配置只经 `networkConfiguration/v1` 或 GWT 事务路径修改。通用 Core 配置 REST（`services/configuration/v2/configurableComponents/configurations/_update`）对网络与防火墙 pid **不做值校验**，会回 200 并把值写进配置存储。
- 用户 2026-12-07 接受为本版状态：**坏值会进配置存储，但不生效**。防火墙服务对读不出的规则属性沿用上次生效的值，不会关掉管理端口；接口类坏值（前缀、状态名）由 NetworkManager 自己拒绝。修正方法是通过带校验的入口显式提交正确值。
- **v4 防火墙读回窗口**：此前 PUT 之后约 0.5–1 秒内 GET 仍是旧规则，这段时间里原样写回会把刚提交的规则回退（R337 量到 +1.086 秒）。kura `1a23894fa9`（2026-12-08 起在标签内）让写入方在服务锁之外等自配置组件报出提交的键（最多两秒）：PUT 返回后 0.03 秒的第一次 GET 已含新规则，原样写回不再回退。[R379](../../checkpoints/20261201/write-path-r379/README.md)

实测范围：[R338](../../checkpoints/20261201/config-entry-r338/README.md)、[R344](../../checkpoints/20261201/firewall-selfguard-r344/README.md)、[R337](../../checkpoints/20261201/firewall-readback-r337/README.md)、[R379](../../checkpoints/20261201/write-path-r379/README.md)。

## 6. 启动期站点防火墙恢复被中断之后（放行并记录原因；处置命令已提供）

- **症状**：一次启动在防火墙恢复进行中被关机或重启后，之后每次启动 journal 与 Kura 日志都有 `Cannot restore site firewall rules: Pending firewall restore belongs to different inputs, Root, boot or namespace`，防火墙发布全部被拒，站点防火墙策略与 DHCP **在正确快照恢复后仍不生效**。
- **这种启动现在是放行的**（kura-networking `3b40be2`，2026-12-08 起在标签内；用户同日决定“失败放行，只记录失败原因”，取代早些时候的封闭规则）：内核保持启动自带的状态——没有任何规则、策略全是 ACCEPT——所以 LAN 侧服务、Kura 的 443、恢复端点 9443 和管理通道都照常应答；原因写进 `/var/lib/kura-legacy-firewall/boot-restore/refused.json`（原因、profile、启动号、根身份、时间）。
- **放行的代价**：那次启动里 Kura 自己的防火墙/NAT 发布也被拒，所以既没有站点规则、也没有 Kura 的开放端口与 NAT；LAN 侧设备要经网关上网时不成立，直到下一次正常启动或下面的处置命令。
- **处置**（Root）：`/opt/eclipse/kura/bin/firewall --disposition status` 看有没有待处置的恢复记录；`--disposition complete-restore` 核对记录后归档并**当场恢复**站点规则；`--disposition abandon-restore` 只归档，把规则留给下一次启动。每一步都在 `/var/lib/kura-legacy-firewall/boot-restore/dispositions/` 留回执，记录不删除。Kura 在恢复被拒期间被拒的那次防火墙更新留在配置里，恢复之后下一次更新或重启才会带出来。
- **仍然手工的情况**：记录本身不是合法的恢复记录（命令会拒绝并保持原样）。

实测范围：[R342](../../checkpoints/20261201/bilingual-firewall-r342/README.md)（发现）、[R380](../../checkpoints/20261201/firewall-disposition-r380/README.md)（处置命令）、[R386](../../checkpoints/20261201/firewall-refused-r386/README.md)（放行与记录）。

## 7. 云连接：broker 中断后不自动重连

Raw MQTT 栈在 broker 中断后不会自己重连，需要做一次 `connect`；口令错误与地址不可达会被拒绝且状态可见，修正后可恢复。[R340](../../checkpoints/20261201/cloud-recovery-r340/README.md)

## 8. 冷启后站点防火墙不恢复、Kura 的防火墙与 NAT 也不发布（原因已定位；产品不改，这种启动放行并记录原因）

- **症状**：某一次启动的 journal 里有 `Cannot restore site firewall rules: Original firewall publication is pending`，之后 `Firewall publication failed: UNPAIRED: original firewall request` 与 `Kura firewall publication refused: NO_FIREWALL_RESULT` 成对出现；Kura 日志里是 `Failed to apply firewall configuration`、`Failed to set Firewall Flooding Protection`、`Failed to replace all NAT rules`，原因都是 `Incomplete firewall publication response`。**那一次启动里内核没有 Kura 的规则**，站点自己的防火墙规则与 Kura 的开放端口、NAT 都不生效。Kura 进程、Agent 照常。那次启动里内核是默认 ACCEPT（不过滤）。**kura-networking `3b40be2`（2026-12-08 起在标签内）把这种启动记为放行并留下原因**：内核保持默认，LAN 侧的 DHCP 服务端、DNS、443、恢复端点 9443 和管理通道都正常应答；原因 `Original firewall publication is pending` 写在 `/var/lib/kura-legacy-firewall/boot-restore/refused.json`，`--disposition status` 以 `refusedRestore` 报出。代价是那次启动里没有站点防火墙规则、没有 Kura 的开放端口与 NAT（见第 6 节）。
- **原因**：防火墙发布的 Root 作用域把根文件系统的**设备号**算在内。此前每次发布都记录在设备号 X 下；某次启动根设备号变成 Y，这次启动就把它们全部当成“另一个 Root 的发布”，拒绝恢复也拒绝发布。
- **什么时候发生**：在 OrbStack/Docker 容器里，overlay 根的设备号大多数启动是 44，偶尔是 49、54（宿主有负载时更容易出现）。实体机与 VM 的根设备号由主次设备号决定，目前只在容器里见到过；在真实设备上是否可能变化（换过存储、设备号重新编号）没有实测。
- **现场做法**：`/opt/eclipse/kura/bin/firewall --disposition status` 报 `pendingPublication: true`（或看 `stat -c '%d:%i' /` 的设备号是否与平时相同）就是这种启动：网关没有防火墙规则（放行），可经 SSH 与管理通道到达，**再重启一次**；设备号回到原值后那一次启动自己恢复、记录自动删除。期间 `dpkg` 维护 Networking 包会被拒（`Cannot maintain Networking packages: Original firewall publication is pending`），等恢复后再做。
- **用户 2026-12-07 决定产品不改**（记为容器环境限制）：作用域照旧含设备号。给这类启动做 Root 处置的三种做法都在实证中被否决（原生 worker 只认它自己作用域下的记录，见 R380），所以**没有**它的处置命令。产品里不含设备号的 `kernel-fh-v2` Root 域在 OverlayFS 上不受支持。实体机与 VM 的根设备号由主次设备号决定，目前只在容器里见到过。

实测范围：[R369](../../checkpoints/20261201/dp-install-r369/README.md)（首次出现）、[R370](../../checkpoints/20261201/firewall-boot-r370/README.md)、[R371](../../checkpoints/20261201/firewall-dp-boot-r371/README.md)、[R372](../../checkpoints/20261201/firewall-cold-stress-r372/README.md)、[R374](../../checkpoints/20261201/firewall-cold-catch-r374/README.md)（定位）、[R380](../../checkpoints/20261201/firewall-disposition-r380/README.md)（处置命令）、[R386](../../checkpoints/20261201/firewall-refused-r386/README.md)（放行与记录）。

## 9. 网关软件升级：只装了 Agent 的网关本版升不了；升级不经管理中心

- **本版的升级只有本地一条路**：按产品自己的顺序做 `dpkg`——先停 Kura 与 Agent，Core 单独升，addon 一起升，Agent 走保留升级（维护请求 → `dpkg -i` → 维护状态 `APPLIED`）；一次 `dpkg -i` 六个包会被拒（addon 的 Pre-Depends 与 Agent 的“显式停”要求）。发行集上的实证：[R376 第二阶段](../../checkpoints/20261201/six-matrix-r376-phase2/)、[R381 第二阶段重跑](../../checkpoints/20261201/six-matrix-r381-phase2b/README.md)。
- **只装了 Agent、没装 Kura 的网关**：两条路都被产品拒绝——普通 `dpkg -i` 回 `Retained native profile requires original upgrade/removal maintenance; preserve all data`；保留升级的维护请求回 `An original local Kura grant is required for this joint source action`（[R377](../../checkpoints/20261116/OPEN-TASKS.md)）。**本版没有它的升级办法**；要升级就先装 Kura，或卸掉重装 Agent（卸载走保留移除，初始化记录会随 purge 删除，重装后要重新初始化）。
- **管理中心不下发升级**：中心 ↔ Agent 的协议只有 48 个操作（网络、防火墙、NM、配置读写、快照、启动策略、服务重启、整机重启），没有软件包安装或升级；Agent 也没有对应的本地命令。你 2026-12-08 的决定是“升级应当需要管理中心 + Agent（走中心下发，不靠本地 dpkg）”——这是后续版本要加的功能（与[管理中心功能清单](../../checkpoints/20261201/center-function-inventory-r389.md)里的部署包上传同类），本版按上面的本地办法。

## 10. 暂存恢复输入：路径可用，但没有操作员入口；`recovery-main` 毛边已修

- **它是什么**：管理员把一份配置快照作为“恢复输入”暂存在网关上（`/var/lib/kura-recovery-input`，root 私有），供受控恢复使用；跨 Core remove → purge → 重装**逐字节保留**（与加密钥一样刻意保留；purge 清掉的是封存的用户数据）。[R392](../../checkpoints/20261201/recovery-input-r392/README.md)
- **本版修了什么**：Core `995be9ce0b` 之前，全新安装的网关上 `kura-recovery-input.service` 以自己才创建的目录为启动条件，从不启动；Agent 第一次读或暂存得到 `UNKNOWN`，一次请求后 socket 单元就 `failed (trigger-limit-hit)`。现在服务启动前由 systemd 建好目录，目录不存在时未授权的读写答 `FORBIDDEN`（有名目）。
- **现状**：两个入口都要内部知识——Agent 的暂存要先由管理员用 root 命令 `kura_key_service.py --recovery-input delegate …` 授权并带上验证绑定摘要，管理员的 `stage` 也要这个摘要；**没有任何界面或命令面把它提供给操作员**。手工往 Agent 环境文件里加授权会被 Agent 的预启动检查拒绝（`Current remote-switch authority differs from its original Root proof`）。**用户 2026-12-08 决定：本版只写运维说明，不给操作员入口**（入口归后续版本，列在管理中心功能清单里）。
- **`recovery-main` 毛边已修（Core `1011f51307`，R400/R401/R404）**：此前 `kura-recovery-main.service` 在全新安装的网关上读一次会把 socket 单元打死（`CONFLICT` → `trigger-limit-hit`）；现服务不再以启动目录存在为条件，目录不存在时对未授权读写发布一律答 `FORBIDDEN` 且 socket 保持健康，启动目录仍绝不预先建。该修复已通过四网关终验（R401）并随 `v2026.12.0-yofc` 标签发行（R404）。

