# R290 · 已接管的 OrbStack 网关跨真实 Linux boot 的合法恢复

推进父项 #5、#6，关联 #3/#12。在 R289 正式接管（`COMMITTED`）的同一现场，经历两次真实 boot：第一次未做开机准备时网关**正确拒绝**普通启动；按 R122 的开机准备启用 companion 开机单元后，第二次 boot 由 `kura-management-nm-firewall-boot.service` 恢复已确认的防火墙、`REBOUND`，Kura 以受托所有权合法启动，拒绝 0。**"再接管"与"交还后的普通恢复"仍未做**（见剩余）。完整父项仍为 **3/12**。[R289](../nm-handover-diagnostic-r289/README.md) · [R122](../nm-native-cold-r122/README.md)

## 三个 boot

| boot | 现象 | 证据 |
| --- | --- | --- |
| `28e53d29…`（R289 接管） | 接管 COMMITTED，新 Main 29491 | [R289](../nm-handover-diagnostic-r289/README.md) |
| `5ac80099…`（停放后启动，未准备） | `kura.service` **inactive**：`kura-management-nm-core-boot@` 的 `native-nm-firewall-boot check-core` 拒绝 `CONFLICT: Core cold boot requires original firewall restore and rebind`；`kura-management-nm-firewall-boot.service` 处于 disabled、从未运行；Agent/NM active；接管号 `126d233b…` 的 COMMITTED 事务与围栏原件保持 | [状态](evidence/r290-boot-owned-state.log) · [拒绝](evidence/r290-boot-refusal.log) · [单元](evidence/r290-firewall-boot-state.log) |
| `6314ac3f…`（开机准备后） | `firewall.service`（Agent 拥有，保留规则）→ `kura-management-nm-firewall-boot.service` 恢复已确认防火墙（boot receipt，scope 绑定 Root/网络命名空间/租约）→ `REBOUND` → Agent → `kura.service` active；同 Root、同 machine-id、audit 空；`handover/firewall publication/startup` 拒绝均 0 | [观察](evidence/r290-cold-observe.log) · [顺序](evidence/r290-boot-sequence.log) · [Main](evidence/r290-owned-cold-main.log) · [策略](evidence/r290-owned-cold-policy.log) · [终态](evidence/r290-final-state.log) |

开机准备（沿 R122 `prepare-cold.sh`，本轮 [脚本](evidence/r290-prepare-cold.sh)）：`native-nm-firewall-boot review`（58 链、120 规则、需外部基线）/`original`/`original-networking-baseline`（均 NO_RECORD，本现场无 NM 事务）；同 epoch `restore` 被拒（`independently restored shared firewall declarations differ from the original baseline`，无 boot-restore 记录）；`systemctl enable` `kura-management-nm-firewall-boot.service`、`kura-management-agent-v2.service`、writer/observer socket。[准备](evidence/r290-prepare-cold.log)

## 登记

1. **产品没有在接管时启用开机 companion 单元**（R122/R290 都由夹具 `systemctl enable`）。已接管的网关若未做这一步，冷启后普通 Kura 启动会被门禁拒绝（这是正确行为），但没有正式入口完成"启用"——供 #3/#12 核定是否纳入发行步骤（部署手册或 Agent 的 startup 步骤）。
2. 跨 boot 后 veth/命名空间消失，需 `relink`；OrbStack 来宾默认无 udevd，`udevadm --settle` 会挂起，须先经 `systemd-udevd-control.socket` 启动（本轮一次夹具挂起后手工恢复，[记录](evidence/r290-relink.log)）。Kura 为四个接口按原 profile 重新激活，`y289edit` 仍 `203.0.113.1/24`。
3. 跨 boot 后受托的 `inet yofc_nm` 表不在（恢复的是已确认的导入模型），`:53` 由开机后的发行版 dnsmasq 监听（R286 之前的运行时 mask 不跨 boot）。策略等价性与接管后 nft 表的跨 boot 归属留待下一轮核定，不作结论。

## 剩余

交还（`confirmed-edit` → 停 Main → 候选快照 → `stopped-nat` → `publish-original` → `release-plan`）→ 真实 boot → 普通 Main 合法恢复（`ordinary-after-release`）→ 原号再接管（R233/R234 recommission/owner-archive）。VM 已停放保留在同一现场。[停放](evidence/r290-park.log) · [保护点](evidence/r290-protected-after.log)
