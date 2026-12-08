# 父项 #3 最小权限与完整发行 · 签收核对稿（2026-12-08，**待你签收**）

本文件只把冻结条件逐条对到证据，**不新增实机证据，不代表签收**。与 #1、#7 的签收稿同一种写法：先由你核定范围与下面“需要你定”的几项，再把状态改为签收。签收后累计才会变成 **9/12**（现为 8/12）。

冻结条件原文：“完整 privileged broker、各 provider/launcher/模式/资源/平台/purge 组合；Main 仍 11 ambient/13 bounding caps、NNP0。……完整当前源码六组件发行、包配对、安装升级卸载、凭据连续性和全平台门禁仍待完成。”

用户已定的范围：六组件任意组合的矩阵**要求**做（2026-12-07，[R376](six-component-matrix-r376.md)）；后继包六个都取分支头（2026-12-07 晚，[R381](six-matrix-r381-phase2b/README.md)）；reboot service 正向核证要做（[R348](reboot-broker-positive-r348/README.md)）；Ubuntu 上的部署回执按“单机独立安装”的建议做（[R343](boundary-gate-r343/README.md)、[R346](clock-broker-parallels-r346/README.md)）。

| 冻结条件 | 证据 | 状态 |
| --- | --- | --- |
| 完整 privileged broker | broker socket 权限矩阵 [R327](broker-sockets-r327/README.md)；command-executor → generation-proof → icmp-probe 链 [R329](typed-command-r329/README.md)；journal export [R330](journal-export-r330/README.md)；时钟 broker 失败 [R328](clock-broker-r328/README.md) + 正向 [R346](clock-broker-parallels-r346/README.md)；reboot broker 失败 [R331](reboot-broker-r331/README.md) + 正向 [R348](reboot-broker-positive-r348/README.md)；网络接管用的 Root broker 在 #5、#6 的签收范围内 | 通过；**modem broker 为厂商限制（外部延期）**；暂存恢复输入跨 purge 的路径已在发行集上补证（[R392–R396](recovery-input-r392/README.md)） |
| 各 provider（包）的 purge 组合 | 十一个 sibling 类包与 Core 的首装、换版、purge 中断、包缺席冷启、保留重装、安装中断、unpacked、降级：[R353](component-purge-interrupt-r353/README.md)–[R368](core-purge-interrupt-r368/README.md)、[R323](sibling-purge-interrupt-r323/README.md)、[R324](sibling-install-interrupt-r324/README.md)、[R325](sibling-upgrade-r325/README.md)、[R333](sibling-unpacked-r333/README.md)；六组件矩阵第三阶段 83 个包步骤 [R376 第三阶段](six-matrix-r376-phase3/README.md) | 通过；那 8 次读数是 R238 的已知缺口（[R382](agent-without-networking-r382/README.md)），分支头 Agent 已修并实证（[R387](agent-head-r387/README.md)） |
| launcher | 签名启动器与原号冷续配（[R46](core-tls-endpoint-identity-current.md)）；未配置包的推迟与门禁按当前 Main 启动实例核对 [R357](launcher-boot-scope-r357/README.md) | 通过 |
| 六组件组合的首装、换版、移除、purge、重装、中断 | 首装 33/33（[R376 第 4 节](six-component-matrix-r376.md)）；换版 32/33（分支头后继包，[R381](six-matrix-r381-phase2b/README.md)）；purge/重装 83 个包步骤（[第三阶段](six-matrix-r376-phase3/README.md)）；中断/续配 112 个包步骤（[第四阶段](six-matrix-r381-phase4b/README.md)） | 通过；**只有 Agent 的组合无法升级，待你定**（见下） |
| Main 的最小权限 | 每一轮的 `main.sh` 都在核对：Kura 以专用用户 `kurad` 运行、有效能力只有 `net_bind_service`（`CapEff 0000000000000400`）、bounding set 只有它、`NoNewPrivs 1`、写租约在 `/run/kura-key-service/writers/lease.lock`（如 [R380](firewall-disposition-r380/evidence/main-closed-a.log)）；Debian 与 Ubuntu 两平台的 Main 权限与写租约（[R343](boundary-gate-r343/README.md)、[R346](clock-broker-parallels-r346/README.md)） | **按现状通过（用户 2026-12-08 决定：“按现在的目标来，不能把特权依赖 Java 主进程”）**：冻结原文记的是 11 ambient / 13 bounding、NNP=0；本版是 1 个有效能力（`net_bind_service`）、NNP=1——特权操作都在受管的 broker / Agent 里，Main 只留绑定端口 |
| 完整当前源码六组件发行、包配对 | 标签 `v2026.12.0-yofc` 与 [manifest](../../releases/v2026.12.0-yofc/manifest.json)（[R300](release-tag-r300/README.md)；12-07 Core 移动一次，[R375](../20261116/OPEN-TASKS.md)；12-08 Core 与 Networking 再移动到 R379、R380 的提交，[R385](release-tag-move-r385/README.md)；同日 Networking 再移到 `3b40be2921`、Agent 移到 `23508cac83`，[R388](release-tag-move-r388/README.md)）；每次安装日志里的 `PACKAGE-PAYLOAD` / `PACKAGE-SET` / `PACKAGE-PAIR` 回执（[R300](release-tag-r300/README.md)、[R384](release-set-r384/evidence/install.log)） | 通过 |
| 安装、升级、卸载 | 四网关首装与冷启（[R300](release-tag-r300/README.md)）；原位换版 [R302](../20261116/OPEN-TASKS.md)、[R354](component-upgrade-r354/README.md)、[R356](component-artemis-r356/README.md)、[R325](sibling-upgrade-r325/README.md)；Core 的 remove/purge/重装 [R360](core-purge-r360/README.md)、[R368](core-purge-interrupt-r368/README.md)；矩阵四个阶段（上两行） | 通过 |
| 凭据连续性 | Core remove → 重装与 unpacked → 续配：加密钥与 HTTPS 证书不变、封存数据逐字节回填（[R361](core-restore-r361/README.md)、[R362](core-unpacked-r362/README.md)）；四网关四个独立 CSR/证书/绑定（[R300](release-tag-r300/README.md)） | 通过 |
| 全平台门禁 | Debian 13 ARM64（OrbStack 来宾，四网关 4/4——[R300](release-tag-r300/README.md)，并在现在的发行集上重跑通过 [R391](four-gateway-r391/README.md)）；Ubuntu 26.04 ARM64（Parallels，Kura 独立安装、冷启、时钟 broker，不装 Agent） | **amd64 与物理硬件为外部延期**；Ubuntu 上没有带中心与 Agent 的完整四网关部署（按 R347 的建议以“Ubuntu 单机独立安装 + Debian 四网关”为跨平台回执，请你确认） |

## 需要你定（签收前）

1. ~~只有 Agent 的组合无法升级~~——用户 12-08 决定“升级应当需要管理中心 + Agent（走中心下发，不靠本地 dpkg）”：本版没有中心下发升级（协议里没有这类操作），只有 Agent 的网关升不了的事实写进[运维说明第 9 节](../../releases/v2026.12.0-yofc/operations-notes-zh.md)，中心下发升级作为后续版本的功能（[R389 清单](center-function-inventory-r389.md)）。
2. ~~R238 的常驻缺口~~——分支头的 Agent `23508ca` 已修并在 [R387](agent-head-r387/README.md) 实证（清掉 Networking 后两次冷启 Agent 照常），R388 标签移到 `23508ca`；发行集里不再是旧包。
3. ~~标签要不要移到 Core `1a23894` / Networking `5f8d68f`~~——用户 12-08 决定移，已移（[R385](release-tag-move-r385/README.md)）。
4. ~~Main 的最小权限按“1 个能力、NNP=1”的更窄现状签收~~——用户 12-08 决定：按现在的目标（特权不放在 Java 主进程里）签收。跨平台回执按“Ubuntu 单机独立安装 + Debian 四网关”计——这一半仍待你确认。

## 保留与不做

- modem broker（厂商限制）、amd64 与物理硬件：外部延期，不计为通过。
- ~~标签前原件已不在本机的那一条 purge 路径（发布代/暂存恢复输入）：保留的历史缺口~~——已在发行集上补证（[R392–R396](recovery-input-r392/README.md)），并顺带修掉“全新安装上这条路走不通”的缺陷（kura 分支四个提交，标签移动待你定）。
- R21 原 UNKNOWN 继续按原围栏保护，不在本签收里主张通过。

## 没有做的事

没有新增实机证据，没有重跑任何一轮。
