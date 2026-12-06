# 网络管理的两层设计与通道保护（设计说明，未实现）

2026-12-06。第一版按现状发布（标签 `v2026.12.0-yofc` 加分支上的修复），本文是**后续版本**的目标。依据是用户当天的核定（记录在 `checkpoints/20261116/OPEN-TASKS.md` 顶部“网络管理的设计方向”），承接 [2026-11-05 的边界核定](management-network-nm-decision-20261105.md)：保留 NetworkManager，Kura 可独立使用，Agent 增加远程与故障管理能力。本文只定方向、边界和样板范围；没有代码结论的地方标“待定”。

## 1. 原则（用户核定）

1. **边界**：Kura 必须能独立安装运行，不依赖 Agent 和管理控制台；控制台与 Agent 不能依赖 Kura 是先装还是后装。R343 已实测。
2. **网络这一层的掌控者是 Agent**。Kura 没装、坏了、起不来，Agent 仍能把网络管好。
3. **两层执行路径**：
   - Kura 正常 → Agent 调用 Kura 的 Networking 做网络管理，**不走 REST**（不多开一层 HTTP），走本机 socket；做完后 **Core 不在网络配置的路径上**。
   - Kura 不健康或 Networking 损坏 → Agent 切到自身的网络管理。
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
| 第 1 层写路径 | 桥上唯一的通用写方法 `kura.configuration.update` 转给 Core 的 `ConfigurationService`，再由 Config Admin 送回 Networking（Agent → 桥 → Core → Networking） | 正是用户否定的路径：Core 在网络配置路径上，R338/R344 的问题由此而来 |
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

### 3.2 第 1 层：Kura 正常，Agent → 桥 → Networking

- 桥上增加**按资源划分**的写方法，直接调用 Networking 自己带校验的入口（即 R338/R344 里返回 400 的那条路径），不经过 `kura.configuration.update`：
  - 接口地址/状态（`kura.network.interface.apply`，暂名）；
  - 防火墙（`kura.firewall.apply`，暂名：开放端口、端口转发、NAT）。
- 读方法同样按资源划分，Agent 不再为读网络配置去碰 Core 的通用配置接口。
- **待定：持久化。** Networking 的配置目前存在 Config Admin、靠 Core 的活动快照跨重启（R341/R345）。生效不经 Core 之后，重启拿什么恢复有两个候选：(a) 生效由 Networking 完成，记账仍提交 Config Admin，记账失败则回滚生效并向 Agent 报错；(b) Networking 自己持久化、Kura 启动时由 Networking 恢复，Core 的快照里不再有网络配置。建议先做 (a)（改动小、快照仍是单一事实），样板里验证“Core 停止时经桥改防火墙仍生效，Core 回来后记账一致”。

### 3.3 第 2 层：Kura 不健康，Agent 自己恢复网络

- **触发**（待定阈值）：桥断开超过 N 秒；`kura.service` 失败或重启循环；桥连着但 Networking 的写方法持续不可用。需要防抖，避免 Kura 正常重启期间误切。
- **动作（从简）**：恢复 **Ubuntu 原生网络的初始状态**——按一份基线记录设置接口地址/路由/DNS，清掉 Kura 留下的防火墙与 NAT 规则。不做 VLAN、DHCP/DNS 服务、细粒度防火墙。
- **基线**（推断，待确认）：Agent 在安装时、Kura 接管网络之前记下原生网络状态；没有基线时（Kura 先装）以“能到达控制中心的最小配置”为准。
- **目的**：让 Agent 能再安装、恢复 Kura。
- **对账**：Kura 回来后，Agent 把“基线”与“Kura 快照里的期望状态”的差异报给中心；以 Kura 快照为准接管，Agent 退出降级。降级期间 Agent 做过的每一步都入日志（中心任务回执 + 本机日志）。

### 3.4 管理通道保护（配置标识）

- **标识**（暂名 `protected-channel.console`）：通道授权建立时由 Agent 写入，记录中心地址与端口、Agent 使用的本地源地址/接口、所依赖的默认路由。它属于 Agent ↔ 中心这一层，**只能经中心授权修改或撤销**，不能经 Kura Networking 改。
- **约束对象**：此后经 Kura Networking（无论来自 Agent、GWT、REST、快照回滚）的**所有**修改——接口地址/状态、路由、DNS、开放端口、端口转发、NAT。
- **预检**：Networking 应用前算出变更后的状态，检查 Agent → 中心是否仍可达：源地址/接口还在、到中心的路由还在、出站不被丢弃、源地址不被 NAT 改写。不满足则**拒绝**，返回可诊断的错误（暂名 `MANAGEMENT_CHANNEL_WOULD_CLOSE`，指明是哪一项、违反的是哪条依赖）。
- 通道是 Agent 发起的**出站** mTLS gRPC，所以入站开放端口的增删一般不影响它；真正危险的是默认路由、WAN 地址、WAN 接口关闭、出站链、NAT 源改写。
- **与边界的关系**：不装 Agent 的独立 Kura 没有这份标识，也就没有这项约束——Kura 独立使用不受影响。标识随通道授权建立而产生，随中心授权撤销而消失。

## 4. 改动落点（预估）

| 仓库 | 改动 |
| --- | --- |
| `kura-networking` | 桥增加按资源的读写方法并接到 Networking 自己的校验入口；通道保护预检；对端进程身份校验；去掉对纪元/见证/租约的依赖 |
| `kura-management-agent` | 简化 `ownership_review`：本机策略文件 + 对端身份，替代“当前所有者”证明；健康判定细化；降级模式（基线、恢复、对账）；通道保护标识的写入与上报 |
| `kura-management-console` | 中心侧显示通道保护状态与降级状态；降级期间的任务回执；标识的授权修改入口 |
| `kura`（Core） | **不改**。Core 不在网络配置路径上 |

## 5. 样板（未开始）

1. **第 1 层**：IPv4 防火墙经桥直接进 Networking、不经过 Core——Core 停止时经桥改开放端口并生效；Core 回来后记账一致；带校验入口对坏行仍返回拒绝。
2. **第 2 层**：Kura 停机 → Agent 给接口配地址并生效、清防火墙，操作入日志；Kura 恢复后对账，Agent 退出降级。
3. **通道保护**：授权建立后，经 Kura Networking 改默认路由/WAN 地址被拒并给出原因；入站开放端口的正常修改不受影响；撤销授权后约束消失；独立 Kura（无 Agent）不受约束。

## 6. 未决问题

- 3.2 的持久化选 (a) 还是 (b)。
- 3.3 的触发阈值与防抖；基线在“Kura 先装”时怎么来。
- 通道保护是“一律拒绝”，还是允许运维在中心显式确认后放行一次。
- 现有重授权机制里哪些要整体删除、哪些被别的路径（例如 R21 发布链、R017 激活）复用，删除前要逐个核对。
