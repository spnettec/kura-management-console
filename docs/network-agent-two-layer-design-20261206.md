# 网络管理的两层设计与通道保护（设计说明，方向已确认，未实现）

2026-12-06。第一版按现状发布（标签 `v2026.12.0-yofc` 加分支上的修复），本文是**后续版本**的目标。依据是用户当天的核定（记录在 `checkpoints/20261116/OPEN-TASKS.md` 顶部“网络管理的设计方向”），承接 [2026-11-05 的边界核定](management-network-nm-decision-20261105.md)：保留 NetworkManager，Kura 可独立使用，Agent 增加远程与故障管理能力。本文只定方向、边界和样板范围；没有代码结论的地方标“待定”。

## 1. 原则（用户核定）

1. **边界**：Kura 必须能独立安装运行，不依赖 Agent 和管理控制台；控制台与 Agent 不能依赖 Kura 是先装还是后装。R343 已实测。
2. **网络这一层的掌控者是 Agent**。Kura 没装、坏了、起不来，Agent 仍能把网络管好。
3. **两层执行路径**：
   - Kura 正常 → Agent 调用 Kura 的 Networking 做网络管理，**不走 REST**（不多开一层 HTTP），走本机 socket；做完后 **Core 不在网络配置的路径上**。
   - Kura 不健康或 Networking 损坏 → 运维在控制中心切到“手动管理网络”，Agent 用自己的网络管理恢复原生网络。
4. **降级模式从简**：Agent 自己的网络管理只恢复 **Ubuntu 原生网络**（IP 设置、清理防火墙等）到**初始状态**，不实现完整的网络模型。目的是让 Agent 能再安装、恢复 Kura；Kura 恢复后再经 Agent 调 Networking 做细粒度控制。
5. **授权两层、互相独立**：
   - 控制中心 ↔ Agent 是管理网关的第一步，该严的在这里严（现行 mTLS gRPC 双向流不动）。
   - Agent ↔ Kura 是另一个层面、另一份配置；同一台机器，简单可靠即可。Agent 的权限不派生自 Kura；Kura 在不在只决定走哪条路，不决定 Agent 有没有权限。
6. **管理通道受保护**：控制中心 ↔ Agent 的通道一旦授权建立，需要一个**配置标识**；此后经 Kura Networking 做的**所有**修改都不能关闭这条通道。
7. Kura 自带的网络 REST 是上游默认，由 Kura 自己配置开关，**不动**。

## 2. 现状（代码核对，2026-12-06）

| 项 | 现状 | 与目标的差距 |
| --- | --- | --- |
| 本机通道 | Networking 的 `org.eclipse.kura.management.bridge` 经 Unix domain socket 与 Agent 通信。桥上的方法：`kura.register`、`kura.configuration.get/list/update/outcome`、`kura.snapshot.list/save/rollback`、`kura.network.owner/roles/fence/startup-profile`、`kura.firewall.source/origin`、`kura.management.*`、`kura.ordinary.verify`、`kura.recovery.complete/verify`、`kura.network.template.export` | 没有“直接进 Networking 生效”的写方法 |
| 第 1 层写路径 | 桥上唯一的通用写方法 `kura.configuration.update` 转给 Core 的 `ConfigurationService`，再由 Config Admin 送回 Networking（Agent → 桥 → Core → Networking） | Agent 被迫走 Core 的写入口；这条路是本分支加的，上游没有。R338/R344 的问题由此而来 |
| Agent 侧执行门禁 | `src/nm/writer_broker.rs::ownership_review`：`Execute`、`ConfirmCurrent` 都要求“当前所有者”证明（`CURRENT_CORE_VERIFIED`），所有者来自桥的 `kura.network.owner`，并绑定原交接操作、纪元、租约 | Kura 一停就没有所有者证明，第 2 层走不通 |
| Agent 对 Kura 健康的判断 | `kuraAvailable` 即“桥是否连着” | 只有一个布尔值，区分不了“Core 挂了、Networking 还在”和“整机不在” |
| 已有的原生写入器 | Agent 的 NM 写入器已具备（受托模式） | 被上面的门禁挡住 |
| 通道保护 | Agent 侧对控制通道的开关是本机持久控制（`src/remote.rs`）；Networking 的防火墙规则只管入站 | 没有把“到中心的出站通道”作为受保护对象；改默认路由/WAN 地址/出站链时无人拦 |

## 3. 目标

### 3.1 授权 B：Agent ↔ Kura（简化）

- 通道：保留现有 Unix domain socket。
- 对端校验：内核提供的对端进程身份（`SO_PEERCRED` 的 pid/uid → 进程归属 `kura.service`），双向各做一次。不再要桥接纪元、`authorize-kura-peer`、主进程见证、租约。
- 权限来源：一份**独立的** Agent 本机配置（暂名 `kura-local-network-policy`），声明“Agent 对本机网络有管理权”以及允许调用的方法清单。它由 Agent 的安装/配置流程管理，不受 Kura 快照影响，也不由 Kura 授予。
- Kura 在不在只决定走哪条路（3.2 或 3.3）。

### 3.2 第 1 层：Kura 正常，Agent → 桥 → Networking（2026-12-07 用户确认方向：生效不经 Core 的写入口；生效后由 Networking 调用 Core 的配置组件记录）

**上游的配置模型（不改）**：防火墙和网络组件是声明式服务组件，属性放在 OSGi Config Admin；启动时 Config Admin 调它的 `activate(properties)`，变更时调 `updated(properties)`。Kura 的 `ConfigurationService` 负责写入并打快照，启动时按活动快照把属性推给组件。所以快照里没有的网络改动，**重启后会被打回**（[R345](checkpoints/20261201/cm-partial-r345/README.md)：快照里声明的接口，Kura 启动时会自己建出来）。这套存储和启动恢复都是上游的：kura-networking `origin/develop` 的同一个类同样声明为 `SelfConfiguringComponent`，Core 的写路径连同“自配置组件不做值校验”的 FIXME 也与上游一字不差。

**本分支加的只有“路”**：桥上的 `kura.configuration.update`（2026-11-01）把 Agent 的写入转给 Core 的写入口，再由 Config Admin 送回 Networking（Agent → 桥 → Core → Networking）。上游没有这条路。

**目标路径**（Agent 只调一个桥方法，只看一个结果）：

1. 桥上增加按资源划分的写方法（接口地址/状态、防火墙），直接进 Networking 自己带校验的入口（R338/R344 里返回 400 的那条路径）。
2. Networking 校验（含 3.4 的通道保护预检）并**先生效**：写 NetworkManager、改内核规则。
3. 生效成功后，由 **Networking 调用 Core 的配置组件**（`ConfigurationService`）把这份已生效的配置记入 Config Admin，随后进入快照。**记录失败则回滚生效，向 Agent 返回错误。**
4. Agent 从头到尾不调用 Core 的配置接口，也不需要 Core 的“所有者”证明。

**与上游的关系**（用户 2026-12-07：“不跟上游偏离太多，说的是设计偏离，不是功能”）：

- 设计不偏离：存储、快照、启动时按快照应用、REST/GWT 入口、组件由 Config Admin 推动——全部保持上游原样。不另建第二份网络配置记录，不改启动语义。12-07 上午写过的“Networking 自己持久化、启动时不采信旧快照”撤回。
- 功能可以不同：多一个入口（Agent 经本机 socket 直接进 Networking），以及记录由谁发起——从“Core 先记账”变成“Networking 生效后记账”。上游入口的顺序不动。
- 记录为什么仍走 Core 的配置组件：不记录，下次启动会被旧快照打回。这就是“必须走 Core 的才走 Core”——记录是必须的，控制不是。
- 记录的值已经生效过，所以不会再把未经 NM/内核接受的值写进存储。上游 REST/GWT 入口的校验缺口（R338）由组件自己的守卫（R344）承担，Core 的通用写路径不改。

**为什么先生效、后记录**（与上游入口先记账、后生效的顺序相反，仅限 Agent 这条路）：现在的顺序会把没通过校验的值先写进存储（R338/R344 的根源）。先生效保证只有 NM/内核接受的值才进存储。两步之间断电或崩溃时，运行态领先于存储，重启后按较旧的快照恢复，等于自动回滚，安全；反过来则会留下“存了但从未对 NM 验证过”的配置。

Core 进程本身托管 Networking（同一个 JVM）。Core 进程坏了等于整个 Kura 坏了，由运维切到“手动管理网络”；需要防的是“JVM 在、Core 的配置层坏了”（例如 [R341](checkpoints/20261201/cm-recovery-r341/README.md) 的降级启动）。这种情况下记录会失败 → 回滚 → Agent 得到明确错误 → 控制中心显示该次修改被拒及原因。

### 3.3 第 2 层：手动管理网络（2026-12-06 用户核定：不设自动阈值，由人在控制中心切换）

- **进入方式——手动**：管理控制中心的网关页加一个开关“**手动管理网络**”。运维打开后，控制中心经自己与 Agent 的通道（不经过 Kura）通知 Agent，Agent 进入手动模式并把“原生网络的初始状态”恢复出来。不做自动阈值、不做防抖。
- **Kura 的健康状况只做展示，不做触发**：控制中心显示 Kura 是否可用（桥是否连着、`kura.service` 状态），供运维判断；是否切换由人决定。
- **动作（从简）**：恢复 **Ubuntu 原生网络的初始状态**——按基线设置接口地址/路由/DNS，清掉 Kura 留下的防火墙与 NAT 规则。不做 VLAN、DHCP/DNS 服务、细粒度防火墙。目的是让 Agent 能再安装、恢复 Kura。
- **手动模式期间**：Agent 自己的网络写入不受 3.4 对 Kura Networking 的拒绝规则约束，但恢复动作本身要守住通道（见下）；每一步操作入日志（中心任务回执 + 本机日志）。Kura 若仍在运行，其 Networking 不应把 Agent 的恢复结果改回去——开关状态要让 Kura 知道（经桥下发一个“网络由 Agent 手动管理”的标记），Kura 在此期间不自动应用网络配置。
- **基线（2026-12-06 用户核定）**：**Ubuntu 初始安装时的网络状态**（所有接口 DHCP、没有 Kura 加的地址/路由、防火墙为空）。
- **但恢复不得切断控制中心 ↔ Agent 的通道**：通道所依赖的地址、接口、路由和 DNS 保持为**当前能连通的值**，不随基线回退。例如原本是固定 IP 连着控制中心，基线是 DHCP，而现场没有 DHCP 或分不到能到达中心的地址——这时不能改成 DHCP，该接口的地址设置原样保留。即：基线恢复的是“通道之外”的一切；通道依赖的那几项以通道保护标识里的记录为准（与 3.4 同一份标识）。
- 恢复前先做一次判断：按基线恢复后 Agent 还能不能连到控制中心；能则全恢复，不能则只恢复不影响通道的部分，并在控制中心说明哪些项因通道保留。
- **退出方式——也是手动**：运维在控制中心切回“由 Kura 管理”。Kura 可用时，以 Kura 快照里的期望状态为准接管；Agent 把“基线”与这份状态的差异报给中心后退出手动模式。Kura 不可用时先由 Agent 重装/恢复 Kura，恢复后再切回。
- 开关状态存在 Agent（本机持久），控制中心只读写它；通道断开时开关保持最后状态。

### 3.4 管理通道保护（配置标识；2026-12-06 用户核定：一律拒绝，只约束 Kura Networking）

- **标识**（暂名 `protected-channel.console`）：通道授权建立时由 Agent 写入，记录中心地址与端口、Agent 使用的本地源地址/接口、所依赖的默认路由。它属于 Agent ↔ 中心这一层，只能经中心授权修改或撤销，不能经 Kura 改。
- **约束对象——只有 Kura Networking 的生效路径**：无论变更来自 Agent 经桥下发、GWT、Kura 的网络 REST、通用配置 REST，还是启动/回滚时按快照应用，只要是 Networking 去生效，就做检查。
- **不受限制的途径**：Agent 自己的网络管理（手动管理网络模式）、中心对 Agent 的直接指令、运维在主机上的手工操作。Agent 是这条通道的主人，对它的限制由中心 ↔ Agent 这一层的授权负责，不在 Kura 里再加一道。
- **规则——一律拒绝**：Networking 应用前算出变更后的状态，检查 Agent → 中心是否仍可达（源地址/接口还在、到中心的路由还在、出站不被丢弃、源地址不被 NAT 改写）。不满足即拒绝，不提供“确认后放行一次”。返回可诊断的错误（暂名 `MANAGEMENT_CHANNEL_WOULD_CLOSE`，指明是哪一项、违反的是哪条依赖）。确实需要改这些依赖时，先在中心调整标识，再由 Kura 改网络。
- 通道是 Agent 发起的**出站** mTLS gRPC，所以入站开放端口的增删一般不影响它；真正危险的是默认路由、WAN 地址、WAN 接口关闭、出站链、NAT 源改写。
- **与边界的关系**：不装 Agent 的独立 Kura 没有这份标识，也就没有这项约束。启动时若 Agent 尚未连上、Kura 取不到标识，按快照应用不受约束，并在日志里说明。
- **与第 1 层的关系**：检查放在 Networking 生效之前。被拒的修改不写 NM、不改内核，也不记入 Config Admin。

## 4. 改动落点（预估）

| 仓库 | 改动 |
| --- | --- |
| `kura-networking` | 桥增加按资源的读写方法并接到 Networking 自己的校验入口；生效成功后由 Networking 调用 `ConfigurationService` 记录、失败回滚；通道保护预检（一律拒绝）；对端进程身份校验；去掉对纪元/见证/租约的依赖。存储与启动恢复不动 |
| `kura-management-agent` | 简化 `ownership_review`：本机策略文件 + 对端身份，替代“当前所有者”证明；手动管理网络模式（开关状态、基线、恢复、对账）；向桥公布“网络由 Agent 手动管理”标记；通道保护标识的写入与上报 |
| `kura-management-console` | 网关页增加“手动管理网络”开关（现有网关页只有 NM、防火墙面板与远程通道开关，没有这个开关）；显示 Kura 可用性与通道保护状态；手动模式期间的任务回执；标识的授权修改入口 |
| `kura`（Core） | **不改**。存储、快照、启动恢复和通用写路径保持上游原样；Agent 不使用 Core 的写入口 |

## 5. 样板（未开始）

1. **第 1 层**：IPv4 防火墙经桥直接进 Networking——改开放端口先生效、后记录；重启后按快照恢复，不打回；记录失败时回滚且存储不变；带校验入口对坏行仍返回拒绝，坏行不入库。Agent 这条路上 Config Admin 与快照里只出现生效过的值。Core 进程停止的情形属第 2 层，不在本样板。
2. **第 2 层**：Kura 停机 → Agent 给接口配地址并生效、清防火墙，操作入日志；Kura 恢复后对账，Agent 退出降级。
3. **通道保护**：授权建立后，经 Kura Networking（桥、GWT、REST、快照回滚）改默认路由/WAN 地址一律被拒并给出原因；入站开放端口的正常修改不受影响；Agent 自己的写入不受约束；撤销授权后约束消失；独立 Kura（无 Agent）不受约束。

## 6. 未决问题

- 已定（2026-12-06）：不设自动触发阈值，由控制中心的手动开关进入/退出手动管理网络（3.3）。
- 已定（2026-12-06）：基线为 Ubuntu 初始安装状态，通道依赖的地址/接口/路由/DNS 保持当前连通值（3.3）。
- 现有重授权机制里哪些要整体删除、哪些被别的路径（例如 R21 发布链、R017 激活）复用，删除前要逐个核对。
- 已定（2026-12-07，用户确认方向）：生效不经 Core 的写入口；生效后由 Networking 调用 Core 的配置组件记录。存储与启动恢复保持上游原样，不另建记录、不改启动时按快照应用的语义；偏离只在功能，不在设计（3.2）。通道保护一律拒绝、只约束 Kura Networking（3.4）。
