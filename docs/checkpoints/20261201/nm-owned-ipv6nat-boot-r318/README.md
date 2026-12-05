# R318 · 缺陷候选：含 IPv6 NAT 的受托网关冷启失败——开机时 IPv6 forwarding 为 0，共享防火墙基线发布被拒，恢复 CONFLICT，Kura 不启动

父项 #6（受托 IPv6 分片经转发/NAT），关联 #3/#12。承接 R317（受托双 WAN 通过）。本轮全新 VM `yofc-gw-2`：在 R317 的双 WAN 基础上给 WAN `y289wan` 加 IPv6（`2001:db8:235:237::1/64`）、LAN `y289vlan` 启用 `nat.enabled`，并写入 `firewall.ipv6.nat`（`y289vlan,y289wan,udp,2001:db8:235::20/128,2001:db8:235:237::77/128,true`），走同一接管链。**接管链本身通过；受托冷启失败（fail-closed）。** 完整父项仍 **5/12**。

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| commission | 评审 `UNMANAGED` → FENCED → nativeApply APPLIED（175 条规则、132 条替换）→ initialize COMMITTED（`cc686627…`） | [日志](evidence/commission.log) |
| handover | … → STARTUP_VERIFIED → **activate COMMITTED** | [日志](evidence/handover.log) |
| 未准备 boot | 按 R309/R317 同链预期被门禁拒绝；本轮未单独归档该次观察（cp 发生在 observe 之前），以 journal 为准 | — |
| prepare-cold | 四个单元 enabled，Staged next boot | [日志](evidence/prepare-cold-2.log) |
| 受托冷启 `b672865b…` | **失败**：`kura-networking-shared-firewall-boot.service` → `FORBIDDEN: requested address family forwarding is not enabled by the system owner`；随后 `kura-management-nm-firewall-boot` → `CONFLICT: independently restored shared firewall declarations differ from the original baseline`；Core 启动 `CONFLICT: Core cold boot requires original firewall restore and rebind`；Kura inactive，`startup refused` 1 | [观察](evidence/cold-observe.log) · [日志](evidence/refuse-why.log) · [细节](evidence/conflict-detail.log) |

## 判定

- **根因**：IPv6 NAT 的策略需要 `net.ipv6.conf.all.forwarding=1`。普通模式下由 Kura 的 LinuxFirewallIPv6 在运行时写入；受托接管时该值为 1（Kura 刚写过），所以接管与评审都通过。但没有任何环节把它**持久化**（sysctl.d / 启动器 / prepare-cold），冷启后为 0 → 共享基线发布 `FORBIDDEN` → 恢复 `CONFLICT` → Core 不启动。IPv4 forwarding 在本环境开机即为 1，所以 R317（仅 v4）与 R309（无 NAT）不受影响。
- **影响**：含 IPv6 NAT（双栈 NAT）的网关一旦被受托接管，**重启后不能自行恢复**（Kura 不启动，LAN 侧 DHCP/DNS 随之不在）。这是现网双栈部署的常见配置。
- **正面**：门禁 fail-closed 正确——没有 UNKNOWN、没有错误地应用策略、没有越过基线；恢复失败后 Agent/NetworkManager 仍 active，可由操作员处置。
- **修复方向（供核定）**：(a) prepare-cold / 接管提交时把导入策略所需的 forwarding 族持久化（`/etc/sysctl.d/`），并在评审时拒绝不能持久化的策略；或 (b) 共享基线发布在 forwarding 缺失时给出可诊断的拒绝并阻止 prepare-cold，而不是允许进入不可恢复的冷启。

## 修复方案

代码位置与两种方向的改动清单见 [fix-plan.md](fix-plan.md)（方向 (a) 已由 R319 实机验证可行）。

## 现场与恢复路径

`yofc-gw-2` 停放于受托 COMMITTED、冷启失败态。恢复：开机后 `sysctl -w net.ipv6.conf.all.forwarding=1`（并写入 sysctl.d）→ 重新运行 `kura-management-nm-firewall-boot`/Core 启动门禁，或按 R236 原号续接路径处置；本轮未尝试（保留现场供复现）。R21 仍常驻。
