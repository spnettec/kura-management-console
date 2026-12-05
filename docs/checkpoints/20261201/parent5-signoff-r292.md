# 父项 #5 完整实际接管链 · 按原冻结范围的签收核对（2026-12-05）

依据 2026-11-24 [冻结台账](../20261116/OPEN-TASKS.md#冻结完整台账) 第 5 条与[父项复核](../20261116/parent-status-review-20261124.md)的剩余条件“在同一原现场沿原授权覆盖原 forward／confirm／inverse、source observation、停机/到期全链”，逐阶段核对当前证据。OrbStack 来宾为用户核定的可接受环境（R286）。**结论：#5 按原冻结范围签收，累计 4/12（#2、#5、#10、#11）。**

冻结原文：“合法原记录恢复；registered CM/runtime/source→一次加密导出→paired fences→真实 Java drain→native/realStore 初始化→startup/Core owner→ordinary boot/recovery→原 forward/confirm/inverse/source observation/stopped/expiry。已经发生的 UNKNOWN 不可绕过以重做整轮；未执行/未证明的阶段保持 pending。”

| 阶段 | 同一现场（R292，VM `yofc-nm-handback-r292-20261205`，Root `1048750:257`）的证据 | 其他现场 |
| --- | --- | --- |
| 合法原记录恢复 | 原 restore 号 `original` → `RECOVERY_INPUT_ABSENT` → `stage`/`prepare-main` → `MAIN_LAUNCH_PREPARED`；发布评审要求无既有意图，发布后同号读回 [候选](nm-handback-chain-r292/evidence/original-candidate.log) | R217/R218 缺钥自动重试与单钥恢复；R230 原号同启动代核定 |
| registered CM/runtime/source → 一次加密导出 | `review` UNMANAGED → `prepare` PREPARED，`nm-template/*.cipher`，“Once-only export prepared and original readback matched” [commission](nm-handback-chain-r292/evidence/commission.log) | R229、R289 |
| paired fences | `publish-native-nm-fence` → FENCED，`markerPairVerified: true`，两份系统标记同计划摘要 [commission](nm-handback-chain-r292/evidence/commission.log) | R229、R289、R292 再接管 [围栏](nm-handback-chain-r292/evidence/retakeover-fence.log) |
| 真实 Java drain | `verify` OLD_JVM_ASSOCIATED → `stop` STOPPED，原 Main 停妥、LAN 监听者 PID 不变 [接管](nm-handback-chain-r292/evidence/handover.log) | R116–R134、R236 |
| native/realStore 初始化 | `nativeApply` FENCED / nativeTransfer APPLIED（nft 120 条替换标记）→ `initialize` COMMITTED（revision 1）[commission](nm-handback-chain-r292/evidence/commission.log) | R289、R292 再接管 |
| startup / Core owner | `publish` FILES_PUBLISHED → `start` STARTED → `complete` STARTUP_VERIFIED → `activate` COMMITTED，`CURRENT_CORE_VERIFIED`，新 Main 持写租约 [接管](nm-handback-chain-r292/evidence/handover.log) · [再接管](nm-handback-chain-r292/evidence/retakeover-startup.log) | R289、R290、R234 |
| ordinary boot / recovery | 受托冷启两次（`ce6ac663…`、`abb47b11…`）firewall-boot 恢复 → REBOUND → 合法 Main、拒绝 0；交还释放后真实 reboot 门禁 `HANDBACK_RELEASED`、普通 Main 1233 开机合法且发布地址生效 [冷启](nm-handback-chain-r292/evidence/cold-observe.log) · [释放后](nm-handback-chain-r292/evidence/ordinary-after-release.log) · [再接管后](nm-handback-chain-r292/evidence/boot5-observe.log) | R224、R232、R290 |
| 原 forward / confirm | 受托 writer 改址 prepare PREPARED → apply WAIT_CONFIRM（检查点 1）→ confirm COMMITTED → archive，对端 ARP 实收 [事务](nm-handback-chain-r292/evidence/confirmed-edit.log) | R220、R222、R236、R290 |
| inverse | `retired-inverse-review/prepare/apply` → `RETIRED_INVERSE_APPLIED`（120 条原规则，代次 5），同号读回 [发布](nm-handback-chain-r292/evidence/original-publish.log) | R230、R236 |
| source observation | `stopped-source` STOPPED_SOURCE_VERIFIED；`retired-handback-source` RETIRED_HANDBACK_SOURCE_VERIFIED（ownerGrant=false）[NAT 源](nm-handback-chain-r292/evidence/original-stop-nat.log) · [发布](nm-handback-chain-r292/evidence/original-publish.log) | R230、R236 |
| stopped | `stopped-nat-review/apply/original` OBSERVED（historical），内核代次不变 [NAT 源](nm-handback-chain-r292/evidence/original-stop-nat.log) | R230、R236 |
| expiry | 再接管后沿新号 `e4817249…` 的授权：apply WAIT_CONFIRM → NM 检查点自然释放（39.63 s，地址自动回 `.3`）→ 原号 recover `ROLLED_BACK / expired-rollback` → archive [到期](nm-handback-chain-r292/evidence/expiry.log) | R223 |
| 交还与再次接管（原条件的 ordinary boot/recovery 所需） | 退役 RETIRED → Core 发布评审/发布 `NM_HANDBACK_PUBLISHED`（单字段快照）→ 交还计划 → `NM_HANDBACK_RELEASED` → 原代归档 `NM_OWNER_ARCHIVED` → 新号再接管 COMMITTED，新旧租约隔离 [发布](nm-handback-chain-r292/evidence/original-publish.log) · [释放](nm-handback-chain-r292/evidence/release-apply.log) · [归档](nm-handback-chain-r292/evidence/retakeover-archive.log) · [终检](nm-handback-chain-r292/evidence/retakeover-final.log) | R231–R236 |
| 进程中断续接 | — | R236（交还与归档实进程 SIGKILL 后沿原号续接）、R235 |
| 已发生的 UNKNOWN 不可绕过 | 本轮未重做任何 UNKNOWN 轮次；R21 原 UNKNOWN 所在 VM 仍运行且未触碰 [保护点](nm-handback-chain-r292/evidence/protected-after.log) | R189、R255 原件保留 |

## 边界与登记（不影响本父项签收，转入对应父项）

- R291 修复的 Core 缺陷（Networking drop-in 摘要钉死）及其导致的 R290 退役现场无原位续接路径，登记在 [R291](nm-handback-dropin-r291/README.md)，供 #3/#12 的发行门禁核定。
- 受托冷启后受管 DHCP 不恢复、产品未在接管时启用开机 companion 单元、受托 writer 已下发 NAT 而提供者未发布时同 boot 重启被门禁拒绝：登记在 R290/R292，属 #3/#6。
- `runtime_identity.rs` 的旧 drop-in 摘要只影响 Networking 移除豁免分支：登记在 R291，属 #3。
- 提案错误码经本地套接字只回类别（`FORBIDDEN`）：可诊断性登记在 R292。

本核对只使用 [R292](nm-handback-chain-r292/README.md)（含续）与既有检查点的冷读证据；R292 的 `verify.py` 与 `SHA256SUMS` 可复核。
