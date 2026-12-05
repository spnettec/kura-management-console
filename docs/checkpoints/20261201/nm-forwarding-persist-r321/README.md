# R321 · R318 缺陷修复：Agent 把导入策略所需的 forwarding 族持久化并启用受托开机 companion 单元；含 IPv6 NAT 的受托网关冷启自行 REBOUND

父项 #6（受托 IPv6 分片经转发/NAT、boot 后合法 restore、多 WAN），关联 #3/#12。承接 R318（缺陷：IPv6 forwarding 未持久化 → 受托冷启 FORBIDDEN/CONFLICT、Kura 不启动）与 R319（方向 (a) 实机验证）。本轮按 [fix-plan](../nm-owned-ipv6nat-boot-r318/fix-plan.md) 方向 (a) 落产品代码并出 ARM64 包，**全新 VM `yofc-gw-6` 重做 R318 流程：未做任何手工 sysctl，受托冷启 REBOUND、拒绝 0**。完整父项仍 **5/12**（#6 签收核对另行做，见末尾）。

## 产品改动（`kura-management-agent`，分支 `heyoulin-kura`，未入 `v2026.12.0-yofc` 标签）

| 提交 | 内容 |
| --- | --- |
| `0db67f8` | 新增 root 动作 `native-nm-firewall-boot persist-boot-prerequisites`（`src/firewall/boot/prerequisites.rs`）：按 `Image::forwarding_families()` 原子写 `/etc/sysctl.d/90-yofc-nm-owned-forwarding.conf`（幂等）、`sysctl -p` 并读回 `/proc/sys`、`systemctl enable` 四个 companion 单元并复核；`review` 增加 `bootPrerequisites` 报告；`require_forwarding` 的 FORBIDDEN 带族名/路径/修复提示 |
| `235382c` `c15ead8` `239236c` `13b2529` | 仅测试：Linux 下编译 root-only 用例、POSIX 假 sysctl、子进程 stderr 入诊断 |
| `3e34e7a` | sysctl.d 文件归 `root:root`（actor 为读 writer guard 带 `kura-management` 组，首次构建写成 `root:kura-management`，已纠正） |

设计边界不变：**只持久化导入策略已经要求的族**，不替系统所有者开任何新能力；`require_forwarding` 仍在缺 forwarding 时拒绝。之所以放在 root 执行的 firewall-boot actor 而不是 `Store::activate_inner`：Agent 服务是非 root，接管提交无法写 `/etc`；持久化由操作员在 prepare-cold 步骤显式执行（见下）。

包：`kura-management-agent_0.1.0~r321.3e34e7a-1_arm64.deb`（`05d6e199…`）、`kura-management-nm-observer_0.1.0~r321.3e34e7a-1_all.deb`（`ed97ed32…`），R289 配方 + `native-nonroot-v1` 正式打包参数，容器内 `cargo test --release -- linux_lock prerequisites` 8/8（含 root-only 的 persist 端到端用例）。宿主全量 `cargo test`（436 s）：819 通过、30 ignored、2 失败——`native_state::…retained_native_database…`（基线 `757e120` 同样失败）与 `local::…firewall_v2_uds_preserves_schema…`（全量并行下失败 1 次，单独重跑 3/3 通过；上一轮全量里失败的是 `recovery::…guarded_normal_drift…`，同样单独 3/3）。两者都不经过本改动的代码（macOS 上 `native_boot` 不编译），属宿主负载敏感/既有。

## 全新 VM 复验（`yofc-gw-6`，machine-id `4c31afe2…`，System Root `1048758:257`）

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 首装（发行集 Core `a04b2f5`/Networking `729c661` + 本轮 Agent） | `== install done ==`，PACKAGE-PAIR 一致 | [日志](evidence/install.log) |
| commission | 评审 → FENCED → nativeApply APPLIED（175 条规则、132 条替换）→ initialize，操作 `4db618eb…` | [日志](evidence/commission.log) |
| handover | … → STARTUP_VERIFIED → **activate COMMITTED** | [日志](evidence/handover.log) |
| 未准备 boot `fb256ca4…` | 按预期被门禁拒绝（`refused=1`，无 sysctl.d 文件、v6 forwarding 0） | [观察](evidence/unprepared-observe.log) |
| prepare-cold · review | `bootPrerequisites`：需要 v4+v6，`sysctlFilePresent=false`、`forwardingNow.ipv6=false`、仅 agent-v2 enabled | [日志](evidence/prepare-cold.log) |
| prepare-cold · persist | `applied`、文件重写、SHA `6fcb7d84…`、**`644 root:root`**、三单元新 enabled（agent-v2 原 enabled）、v4/v6 读回 1；**再次执行 `sysctlFileRewritten=false`、0 单元变更（幂等）** | 同上 |
| **受托冷启 `b696a3ff…`（无手工 sysctl）** | firewall-boot success → **REBOUND**、`refused=0`、Kura active | [观察](evidence/cold-observe.log) |
| DHCP/DNS | 首次（relink 后约 40 s）第一条转发出查 SERVFAIL（`0x8182`，保留）；重试通过：v4/v6 × UDP/TCP 四条，上游见到 4 条查询且来源均为 `198.51.100.1` | [首次](evidence/service-packets.log) · [通过](evidence/service-packets-retry2.log) |
| 受托 IPv6 分片经 NAT | 96/2440 字节 UDP：服务端从翻译地址 `2001:db8:235:237::1` 收到完整数据报；WAN 抓包两片（1448+1000）、src 为翻译地址 | [日志](evidence/v6frag-owned.log) |
| 第二次受托冷启 `3c3f168b…` | **REBOUND**、`refused=0`；DHCP 租约与四条 DNS 通过 | [观察](evidence/third-cold-observe.log) · [DNS](evidence/dns-third.log) |
| 双 WAN 回归（R317 同脚本） | 主用回显 → `y289wan` down 后切备（`198.51.100.65`，回滚/拒绝 0）→ 主用 up 后回主用；masquerade v4 4 / v6 1 | [日志](evidence/dualwan-regression.log) |
| 终态 | Agent/observer `0.1.0~r321.3e34e7a-1`，audit-clean，四单元 enabled，v4/v6 forwarding 1/1，`refused=0 dhcp-refused=0` | [终态](evidence/final-state-third.log) · [sysctl](evidence/sysctl-final.log) |

首次通过（`13b2529` 包，VM `yofc-gw-5`）流程与结论相同，仅文件组为 `kura-management`，证据留在 [first-pass](evidence/first-pass/prepare-cold.log)；正式结论以上表 `3e34e7a` 为准。

## 现场脚本说明（非产品问题，均保留在证据里）

- `companion-install` 首次遇 dpkg 数据库锁（紧随首装），原脚本 `dpkg -i … | tail -1` 吞掉了退出码；本轮改为重试并校验 `db:Status-Status`。
- `chain` 首次 `baseline-history` 因 DHCP `.delivered` 尚未出现失败，`chain2` 重跑通过（与 R318 相同）。
- 操作员失误各一次并已更正：`run.sh reboot` 步骤把 `boot.id` 写成新 boot 导致 prepare-cold 的“必须换过 boot”检查退出 3（恢复为夹具 boot 后重跑）；`service-packets.sh` 的 range 用了 12/1（钩子只接受 10x/11x）；`dualwan-owned.py` 首次未推入 VM（record.sh 拒绝覆盖日志，旧日志改名为 stale）。

## 对台账的影响

- R318 缺陷（含 IPv6 NAT 的受托网关冷启不能自恢复）**已在分支修复并复验**；“接管时未启用开机 companion 单元”缺口随 persist 动作关闭。
- [parent6-readiness-r320](../parent6-readiness-r320.md) 所列三项缺口的剩余：R315（Kura 先于其 NM 设备启动时评审被拒且不可诊断）**仍待用户核定**是否登记；若登记需修复或给出可诊断拒绝。
- Agent 发行包仍为 `017f799`（标签 `v2026.12.0-yofc`）；本修复及其后的 `757e120`（removal allowance）尚未进入任何发行集——是否出下一版包/标签待用户核定。

## 现场

`yofc-gw-6`（受托 COMMITTED `4db618eb…`，已持久化）与 `yofc-gw-5`（首次通过）均停放。R21 仍常驻。
