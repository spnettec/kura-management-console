# R292 · OrbStack 来宾：受托 → 交还 → 跨真实 boot → 普通 Main 合法恢复 → 再接管

父项 #5 的 OrbStack 链闭合，关联 #3/#6/#12。在 [R291](../nm-handback-dropin-r291/README.md) 修复的 Core `a04b2f5` 上全新首装一台 OrbStack Debian 13 ARM64 来宾，经历 4 次真实 boot：受托接管 COMMITTED → 未准备开机被正确拒绝 → 准备后受托合法恢复 → 受托 writer 改址、停机 NAT 源、退役、逆向、**Core 发布评审/发布通过** → 交还释放 → 真实 reboot 后普通 Main 合法恢复 → 原代归档、新号再接管 COMMITTED。完整父项仍为 **3/12**（#2、#10、#11 未动）。 父项 #5 随后按原冻结范围签收（[核对](../parent5-signoff-r292.md)），累计 **4/12**。

现场：VM `yofc-nm-handback-r292-20261205`（[id](evidence/id)，isolated，3G/2cpu），系统 Root `1048750:257`，writer Root `1048750:30756`，machine-id `fee08049…`。包：Core `a04b2f5`（`563cf2f1…`）、Networking `9ef768b`、Agent/Observer `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`（[pins](evidence/control/input-pins.tsv)）。

## 四个 boot

| boot | 结果 | 证据 |
| --- | --- | --- |
| `b258e885…` 首装与接管 | 正式 `vm-install.sh` 首装（载荷校验 Core 233 文件等），commission：nativeApply APPLIED、initialize COMMITTED；startup：seal → prepare → OLD_JVM_ASSOCIATED → STOPPED → FILES_PUBLISHED → STARTED → STARTUP_VERIFIED → **COMMITTED `d589fb77…`**，新 Main 24753 持写租约 | [安装](evidence/install-first-record-observer-version-unbound.log) · [commission](evidence/commission.log) · [接管](evidence/handover.log) · [Main](evidence/approved-owner.log) |
| `e4ac68a0…` 未准备 | `kura.service` 被门禁拒绝 1 次（需原防火墙恢复与重绑），firewall-boot 未启用；随后 `prepare-cold` 启用四个 companion 单元 | [观察](evidence/unprepared-boot.log) · [准备](evidence/prepare-cold.log) |
| `ce6ac663…` 受托冷启 | firewall.service 保留规则 → firewall-boot 恢复已确认防火墙（boot receipt）→ **REBOUND** → Kura 受托合法启动（Main 1098，拒绝 0）；relink 后四个 NM profile 以原名重新激活 | [观察](evidence/cold-observe.log) · [relink](evidence/relink.log) |
| `899e53e6…` 交还后 | 门禁 `{"state":"HANDBACK_RELEASED"}`、拒绝 0；Kura 在开机时即以普通模式启动（Main 1233，11:14:43），NM Dbus connector 应用配置，HTTPS 302 | [门禁](evidence/release-gate.log) · [普通 Main](evidence/ordinary-after-release.log) |

## 交还链（boot `ce6ac663…`）

1. 受托 writer 改址 `y289edit → 203.0.113.3/24`，原 profile 确认并归档（`9273b71d…` COMMITTED，对端 ARP 应答）。[事务](evidence/confirmed-edit.log)
2. 停 Main，暂存单字段候选快照并准备 Main 启动（restore `rec-dcdd06db…`，`MAIN_LAUNCH_PREPARED`，原 3 份快照不变）。[候选](evidence/original-candidate.log)
3. **登记**：同 boot 内重启 Kura 被门禁拒绝——`serve-native-nm-core-boot: CONFLICT: imported current native source changed`（writer 已下发 NAT 代次 4，而提供者尚未发布对应源）。属围栏语义：Core 只能在与已发布源一致的内核上启动；R290 续同类重启因发布已完成而通过。[拒绝](evidence/same-boot-restart-refusal.log)
4. 停机 NAT 源：错误 NM 号被拒、改写评审被拒，`STOPPED_NAT_SOURCE_REVIEWED → OBSERVED（historical）→ STOPPED_SOURCE_VERIFIED`，内核代次 4 不变。[NAT 源](evidence/original-stop-nat.log)
5. 退役 `RETIRED` → 逆向 `RETIRED_INVERSE_APPLIED`（代次 5，120 条原规则）→ `RETIRED_HANDBACK_SOURCE_VERIFIED` → **Core 发布评审两次同摘要** → 发布 `NM_HANDBACK_PUBLISHED`（`snapshot_1796440393819.xml`，`d151750c…`，仅 `net.interface.y289edit.config.ip4.address`），原 3 份快照与 NM/Agent/named PID 不变。[发布](evidence/original-publish.log) · [原件](evidence/vm-raw/r230/publication-review.raw)
6. 交还计划 `NM_HANDBACK_RELEASE_PREPARED`（审查摘要 `7afce5f8…`，错摘要被拒）→ `handback-release-apply`：错摘要被拒且无意图落盘，**`NM_HANDBACK_RELEASED`**（代次 6，`inet yofc_nm` 自动 NAT 三项移除，228 条表外声明与句柄逐项保持），同号再调用不重派发。[计划](evidence/release-plan.log) · [释放](evidence/release-apply.log) · [原件](evidence/vm-raw/release/apply.json)

## 普通恢复与再接管（boot `899e53e6…`）

- 普通 Main 1233：uid 999、`NoNewPrivs 1`、`CapEff 0400`、持写租约、HTTPS 302；`y289edit` 原 profile `6e640d9e…` 保持 `203.0.113.3/24`（发布快照生效）；无 `inet yofc_nm`，遗留 `postrouting-kura` 对 `y289wan` 伪装；NetworkManager PID 与 relink 后一致。[恢复](evidence/ordinary-after-release.log)
- 原代归档 `NM_OWNER_ARCHIVED`（错摘要被拒；57 个 writer 路径整体迁入 `nm-owner-history/d589fb77…`，内核与 Main 不变；原交还结果仍可读）。[归档](evidence/retakeover-archive.log)
- 新号 `e4817249…`：旧号复用被拒 `CONFLICT`；prepare PREPARED，旧号读回 `NM_OWNER_ARCHIVED`；围栏 FENCED、nativeApply（163→163 条规则，120 条替换标记）、initialize COMMITTED；startup STOPPED → FILES_PUBLISHED → STARTED → STARTUP_VERIFIED → **COMMITTED**，Main 1233→9864，`CURRENT_CORE_VERIFIED`，两份系统围栏指向新号，新旧租约摘要不同，retained-before 全部摘要复核通过。[计划](evidence/retakeover-fresh-plan.log) · [围栏](evidence/retakeover-fence.log) · [启动](evidence/retakeover-startup.log) · [终检](evidence/retakeover-final.log)

终态：Main 9864、Agent/NM/DHCP/named active、审计干净、本 boot 拒绝 0（1 条 handover 拒绝来自第 7 步的旧号复用探针）。[终态](evidence/final-state.log) · [策略](evidence/retakeover-policy.log) VM 已停放；终态取证后为导出原件短暂开机约 10 秒即关机（未再取证）。[保护点](evidence/protected-after.log)

## 退出码与夹具记录

- rc≠0 的正式步骤：`install` 1（与 R289 相同，脚本末尾 `${Version}` 在 `set -u` 下未绑定；安装本身 `== install done ==`，observer 由 `companion-install` 装入）；`prepare-cold` 1（末尾对尚无 NM 历史的 `nm/history/*.receipt.json` 做 sha256sum，四个单元已 enabled）。其余正式步骤全部 0。[退出码](evidence/exit-codes.tsv)
- 保留的失败重跑（stale-*）：`baseline-history` 两次撞上进行中的 DHCP 事务（`.delivered` 尚未落盘），第三次通过；`commission` 重放被首条断言拒绝（标记已存在，无变更），`commission.log` 为首次成功记录；`handover` 前两次分别因 `startup-request.json` 非 0600（`FORBIDDEN: private ordinary installation request required`）和夹具把 `source-profile.id` 覆盖成随机值（`FORBIDDEN: ordinary observer identity not pinned`，应取自 `/etc/kura-startup/nm-owner.jvm.args` 的 `ordinary.profile.id`）被拒，修正后通过；`relink` 前两次分别因误设 boot 守卫与 `grep -c` 在 `set -e` 下退出 1；`final-state`/`release-gate` 首次为 shell 引号问题。
- OrbStack 来宾无 udevd：`relink-boot.sh` 先起 `systemd-udevd-control.socket`/`-kernel.socket` 与 `Type=notify` 的 udevd；发行版 `dnsmasq.service` 须持久 mask 才能把 `:53` 留给 Kura；`y289wan` 的自动激活可能晚于其余三个 profile，须等待 4 个都 activated。
- 受托模式冷启后 `kura-dhcp.service` 仍 inactive（R290 登记的缺口，本轮未改）。

## 续：再接管后的受托 boot 与检查点自然到期（boot `abb47b11…`）

再接管 COMMITTED 后真实关机再开机：`firewall.service` 保留规则 → firewall-boot 恢复 → **REBOUND** → Kura 受托合法启动（Main 1070，拒绝 0），同 Root、同 machine-id；relink 后四个 profile 重新激活。[观察](evidence/boot5-observe.log) · [relink](evidence/boot5-relink.log)

沿新号 `e4817249…` 的原授权做检查点到期（R223 序列）：`prepare`（`203.0.113.4/24`，确认窗口 45 s，附权威 NAT 矩阵 `y289lan4→y289wan`）→ `apply` **WAIT_CONFIRM**，系统中恰有一个 NM 检查点，`.4` 实收 ARP；错号 `recover` 被拒且检查点保留；约 39.63 s 后 NetworkManager 自行释放检查点，持久与运行态地址已回到 `203.0.113.3/24`；原号 `recover` 返回 **`ROLLED_BACK / expired-rollback`**，随后归档；profile UUID 与 `CURRENT_CORE_VERIFIED` 保持。[到期](evidence/expiry.log) · [原件](evidence/vm-raw/r234/)

登记（产品行为）：不带 NAT 矩阵的提案在已确认 NAT 的现场返回 `FORBIDDEN: NAT proposal differs from authoritative Kura roles; use a joint role change`——权威 NAT 矩阵必须随提案一并提交；错误码经本地套接字只回 `FORBIDDEN`，完整原因不外露。[首次尝试](evidence/expiry-first-attempt-no-nat-matrix.log)

夹具记录：第二次尝试的 `prepare` 已成功（留下 PREPARED 事务）但脚本因 `open('x')` 重名在保存回执前退出、令牌丢失；按正式入口 `status`→`recover`（PREPARED → CANCELLED）→`archive` 结算，无任何内核效果；其后两次重跑分别因旧回执文件与 `OUTCOME_UNKNOWN` 退出，清理后才得到上面的通过记录。`orphan-prepared-settlement`/`orphan-prepared-archive` 的 rc=1 均为断言/文件名问题（archive 实际返回 `{"archived": …}`）。[结算](evidence/orphan-prepared-archive.log)

终态（boot `abb47b11…`）：Main 1070 持写租约、uid 999、NNP 1，Agent/NM/DHCP/named active，拒绝 0，`203.0.113.3/24`，HTTPS 302，审计干净。[终态](evidence/final-state.log)（boot 4 的终态见 [此处](evidence/final-state-boot4.log)）VM 已停放。

## 续二：受托 boot 后的 LAN 服务缺口（缺陷候选，boot `d1ae92e4…`）

第三次受托冷启同样 REBOUND、拒绝 0，但受托网关的 LAN 服务没有恢复：`kura-dhcp.service` inactive，客户端 udhcpc 四次 discover 后 `no lease`；`wire4` 只有链路本地地址，IPv4 DNS 因无地址不可达；`named` 以发行版默认 `named.conf.options`（43 字节，无 Kura 转发配置）运行，IPv6 UDP/TCP 查询均 `SERVFAIL`。原因是 `NMConfigurationServiceImpl.update()` 在受托模式整体被 `NetworkOwnership.enterLegacy` 拒绝，`DhcpServerMonitor`/`DnsServerMonitor` 也随 `runLegacy` 一并抑制，而 Agent 不管理 DHCP/DNS——受管服务在受托模式下没有 boot 所有者。接管时保留的监听者（R292 `handover.log` 的 listener PID）只能在同一 boot 内存续。[探针](evidence/owned-packets.log) · [静态地址补测](evidence/owned-packets-static.log) · [服务状态](evidence/owned-services-state.log) · [boot 观察](evidence/boot6-observe.log) · [终态](evidence/final-state-boot6.log)

对照：普通模式交还后的 boot `899e53e6…` 中 `kura-dhcp.service` active（[终态](evidence/final-state-boot4.log)）。该缺口把 #6 的“DHCP/DNS 的接管组合、受托报文”格子整体阻断，升级为 **#3/#6 缺陷候选**；修复方向是让受托模式的 Core 仍按已登记（冻结）配置恢复 DHCP/DNS 守护进程，而不恢复 NM/防火墙写入——需先核定“受托范围内 DHCP/DNS 的归属”。VM 已停放。

## 清理计量

移除 R291 场景的 Core 源码 worktree（1,702,588 KiB，可由提交 `a04b2f5` 重建）与空的 Maven 缓存目录；R291 正式 deb、构建日志与两处 VM 证据保留。本轮新建 VM 磁盘使宿主可用空间从 41,053,304 KiB 降至 39,202,772 KiB（来宾磁盘，停放保留）；清理后为 40,295,000 KiB（+1,092,228 KiB）。[清理前](evidence/space-after.tsv) · [清理后](evidence/space-after-cleanup.tsv)

本目录证据可用 `shasum -a 256 -c SHA256SUMS` 核对，`python3 -B verify.py` 为冷读复核。
