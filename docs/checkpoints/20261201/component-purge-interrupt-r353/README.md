# R353 · 四个组件包在发行集上的直接 purge 中断、同 Root 冷续接、包缺席冷启与保留重装（GWT、Deployment、Wires、Position）

父项 #3（purge 组合、安装升级卸载），关联 #12。[R347 补记](../remaining-parents-scope-r347.md) 指出 GWT、Deployment、Wires、Position 的 purge 一组都做在标签前的候选包上。本轮在**同一台** Debian 13.7 ARM64 systemd 容器上，用**本版发行集**对四个包各做一轮，**四轮全部通过**。换版不在本轮。完整父项仍 **6/12**。

## 现场与制品

容器 `yofc-component-purge-interrupt-r353-20261207`（`8d766977ae4a…`，网络 none、私有 cgroup、无挂载），Root `44:13966159`，machine-id `06f6472f…`。按正式入口先装 Agent，再装 Core 与四组件，最后装 Position。

| 包 | 提交 | 版本 | SHA-256 前 8 位 |
| --- | --- | --- | --- |
| Core | `a04b2f5` | `6.0.0+api2~git20261205025458.a04b2f5-1` | `563cf2f1` |
| Networking | `729c661` | `3.0.0~git20261205102111.729c661-297` | `ba1e18b5` |
| Agent | `017f799` | `0.1.0~r289.017f799-1` | `8810f872` |
| GWT | `e03c807` | `3.0.0+api2~git20261203075433.e03c807-1` | `6ee7203d` |
| Deployment | `a893fa5` | `2.0.0+api2~git20261203142658.a893fa5-1` | `38a8dc7f` |
| Wires | `36b6aff` | `3.0.0+api2~git20261202191014.36b6aff-1` | `55bf27dd` |
| Position | `9a6c0ea` | `2.0.0+api2~git20261203211353.9a6c0ea-1` | `5c4278c9` |

前六个仓库的提交就是标签 `v2026.12.0-yofc`。Position 仓库没有打标签，`9a6c0ea` 是它当前的 HEAD，也是 R252 用的那一版。

[输入清单](control/input-pins.tsv) · [实装版本](evidence/base-versions-3.log) · [安装](evidence/install.log) · [登记表](evidence/registry-installed.log)

四个包的维护脚本：GWT、Wires、Position 的 postrm 是同一份 129 行脚本，3 处引用登记锁；Deployment 的 postrm 是 584 行，另有 preinst 459 行、prerm 734 行，postrm 同样 3 处引用登记锁。[维护脚本](evidence/maintainer-scripts.log)

## 每个包的一轮

| 步骤 | 结果 |
| --- | --- |
| 基线 | 已装。停 Kura 后记录 7 份原件（快照、加密钥、Agent 的四份授权与状态）和全部载荷文件的 SHA；Agent APPLIED READY |
| 直接 purge 中断 | 临时单元独占 `sibling-install-order.lock`，只派发一次 `dpkg --purge`。文件已移除，postrm 等锁超时返回 1：`purge ok half-installed`，`dpkg --audit` 列出本包；登记表不变；原件不变；Agent READY。四轮都是 `postrm-registry-lock-timeout`，没有用到“直接杀 dpkg”的备用注入 |
| 同 Root 冷启 | poweroff 退出 0 后启动同一容器：Root 不变（D-Bus ID 换代一句见下方更正）；半安装态与登记表原样；Kura 照常启动（登记仍在、目录为空） |
| 续接 | 停 Kura，`dpkg --purge` 退出 0；audit 空；登记表去掉本包；原件不变；重启 Kura 为合法 Main |
| 包缺席冷启 | 再次 poweroff 后启动：D-Bus ID 再次换代，包仍不在，登记表不含本包，audit 空，原件不变；合法 Main |
| 保留重装 | 同一 deb `dpkg -i` 退出 0；audit 空；登记表条目集合相同（重装追加到末尾，顺序与最初不同）；载荷文件与链接逐项与基线相同；原件不变 |
| 重装后冷启 | poweroff 后启动：包已装，audit 空，载荷仍与基线逐项相同，原件不变；合法 Main |

| 包 | 载荷条目 | 中断后 audit 行数 | 续接后 audit 行数 | 合法 Main 的 PID：续接后 / 包缺席冷启 / 重装后冷启 |
| --- | --- | --- | --- | --- |
| GWT | 10 | 4 | 0 | 1601 / 843 / 848 |
| Deployment | 12 | 4 | 0 | 1291 / 838 / 848 |
| Wires | 17 | 4 | 0 | 1549 / 818 / 848 |
| Position | 8 | 4 | 0 | 1577 / 839 / 848 |

每个包有 9 个阶段各核对一次“7 份原件未变”；Agent 在 20 次检查里都是 APPLIED READY。快照 `snapshot_0.xml` 自安装以来没有变化。

[退出码](evidence/exit-codes.tsv) · [终态](evidence/final-state.log) · [来宾内的载荷与原件清单](evidence/guest) · 控制脚本在 [control](control)

## 需要说明

- **退出码非 0 的三条记录**。`base-versions-2`、`installed-payload-versions` 是我在 zsh 里把 `docker --context orbstack` 当成一个词，退出码 127，没有任何动作发生。第一次 `management-ui-baseline` 退出码 1：R323 的脚本依赖来宾里手工建的 `root` 与 `machine.sha256` 两个锚点文件，当时没有进控制脚本；补建后（[identity-anchor](evidence/identity-anchor.log)）重跑通过。另外 `base-versions` 退出码 0 但输出是空行，原因是 `dpkg-query -f` 里的变量被来宾 shell 提前展开，改记为 `base-versions-3`。原记录都保留。
- **“冷启”的含义**：容器的 poweroff 与启动，PID 1 和 D-Bus 换代，宿主 Linux boot ID 不变。与 R323 相同。
- **更正（2026-12-07，做 R355 时发现）**：脚本里“D-Bus ID 换代”那一句写的是 `! cmp -s …`。bash 在 `set -e` 下不会因为被取反的命令退出，所以它不是有效断言，日志里的“冷启检查通过”不代表这句成立。本轮的冷启由 `cycle.sh` 在第 4、9、14 步之前无条件执行的 `poweroff → 确认容器已退出且退出码为 0 → start` 证明，那两处检查是有效的；来宾里的 D-Bus 原件没有拷出（容器已删）。R355 起改为显式比较，并从来宾副本逐一复核。
- **登记表顺序**：四轮之后是 `networking,management-ui,deployment,wires,position`，恰好与安装后相同；单轮之内重装是追加到末尾的。顺序变化的影响未在本轮评估。
- **没有做的**：重装后只核了载荷逐项相同与合法 Main，没有逐个打开 GWT 页面、Wires 图或部署包功能做业务回读。换版（同提交后继包）另做一轮。
- **与 R323 的差别**：本轮每包多两次冷启（包完全缺席后一次、重装后一次）。

## 环境

只新建了这一个容器。其它容器、OrbStack 虚拟机和 Parallels 虚拟机与开始前一致：[排序后的容器差异为空](evidence/diff-docker-sorted.txt)，OrbStack 与 Parallels 无差异。容器保留给换版一轮使用，之后删除。
