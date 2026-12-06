# R355 · 四个组件包在发行集上的安装中断（half-configured）、unpacked 跨冷启、续配与原位降级（GWT、Deployment、Wires、Position）

父项 #3（安装升级卸载、unpacked 与 half-configured 门禁），关联 #12。[R353](../component-purge-interrupt-r353/README.md) 与 [R354](../component-upgrade-r354/README.md) 补齐了这四个包的 purge 与换版；本轮在同一类 Debian 13.7 ARM64 systemd 容器上，用本版发行集对四个包各做两轮，**全部通过**。完整父项仍 **6/12**。

## 现场与制品

容器 `yofc-component-install-interrupt-r355-20261207`，Root `44:13973831`，machine-id `b4e47380…`。发行集与 R353 相同（Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`，另装 Position `9a6c0ea`），并暂存 R354 的四个后继包（修订号 354）供降级使用。[输入清单](control/input-pins.tsv) · [版本](evidence/base-versions.log) · [后继包摘要](evidence/successor-staged.log) · [登记表](evidence/registry-installed.log)

**中断点怎么来的**：这四个包的 postinst 本身不提登记锁，它调用包内的 addon 安装脚本，脚本经 `sibling_registry.sh` 以 `flock -x -w 30` 等登记锁（[记录](evidence/addon-install-scripts.log)）。所以和另外六个 sibling 一样，临时单元独占登记锁后 `dpkg -i` 会在 postinst 阶段等锁超时返回 1，状态为 `install ok half-configured`。

## 每个包的两轮

| 步骤 | GWT、Wires、Position | Deployment |
| --- | --- | --- |
| 干净 purge | 退出 0，audit 空，登记表去掉本包 | 同左 |
| **安装中断** | 持锁 `dpkg -i` 退出 1，`install ok half-configured`；文件已在盘上且与配置完成后的包逐项相同；登记表无本包；audit 4 行；原件不变 | 同左 |
| 未配置时启动 Kura | Kura 正常启动为合法 Main；启动器日志 `Debian sibling '<name>' is not configured; deferring its bundles`（取值范围见下方更正） | **Kura 不启动**：保持 `enabled、inactive`，MainPID、ControlPID、NRestarts 都是 0；启动任务被断言拒绝（生成器写入 `AssertPathExists=!/`）；Agent 保持 READY |
| 同 Root 冷启 | 仍为 half-configured，载荷不变，合法 Main（“启动器仍推迟”的日志见下方更正） | 仍为 half-configured，门禁仍在，三个计数仍为 0 |
| 续配 | `dpkg --configure` 退出 0；`install ok installed`，audit 空，登记表恢复；合法 Main | 同左，门禁断言随之消失 |
| **只解包** | `dpkg --unpack` → `install ok unpacked`；Wires、Position 的文件逐项相同；**GWT 还缺 `console/skin/` 下四个图标文件**（由 Core 的 addon 代码策略在 postinst 阶段转存到规范路径），其余文件相同；登记表无本包；Kura 启动并推迟 | `install ok unpacked`；文件逐项相同；Kura 被门禁拒绝 |
| 同 Root 冷启 | 仍为 unpacked，盘上文件与解包时相同，合法 Main（同上） | 仍为 unpacked，门禁仍在 |
| 续配 | 退出 0，登记表与轮前相同，合法 Main | 同左 |
| **原位降级** | 先装后继包（`-354`），再 `dpkg -i` 原包：`warning: downgrading`，退出 0；回到发行版本，audit 空，登记表不变，载荷与原包相同；合法 Main | 同左 |

两次冷启（安装中断后、只解包后）都是容器的 poweroff 与启动；**每次冷启前后的 D-Bus 标识都不同**（本轮的脚本用显式比较强制这一点，来宾里的原始记录在 [evidence/guest](evidence/guest)）。

**Deployment 与另外三个包的差别是产品有意设计**：Deployment 未配置期间，生成器 `kura-deployment-main-transition` 给 kura.service 加断言，让 Main 完全不启动（单元注释：在 dpkg 恢复期间不让启动任务和重启竞争）；其余三个包只是推迟加载各自的 bundle。台账此前对这条门禁已有口径（Main `enabled、inactive`、三个计数为 0），本轮是在发行集上对 half-configured 和 unpacked 两种状态各核一次，含冷启。

最后一轮全体冷启后：四个包均回到发行版本 `installed`、audit 空、Root 与 machine-id 不变、快照自安装以来未变、合法 Main（[终态](evidence/final-state.log)）。

## 以哪些记录为准

| 包 | 安装中断一轮 | unpacked 一轮 |
| --- | --- | --- |
| GWT | `management-ui-install-*` | `management-ui-u-*` |
| Deployment | `deployment-r3-install-*` | `deployment-u-*` |
| Wires | `wires-r2-install-*` | `wires-r2-u-*` |
| Position | `position-install-*` | `position-u-*` |

[退出码](evidence/exit-codes.tsv)共 111 条。**退出码非 0 的 7 条都是我的操作或脚本问题**，原记录保留：`deployment-install-verify`（我按“启动器推迟”去判 Deployment，实际是门禁拒绝启动）、`deployment-install-verify-2`（`systemctl show` 的属性顺序与我写的字符串不同）、`deployment-r2-install-interrupt`（上一轮留下的“只做一次”标记文件挡住了重跑）、两条 `wires`/`position-install-purge-clean`（现场被前面的失败弄得不干净）、两条 `operator-recovery-main`（恢复后查得太早，第一次是判定行写错）。

**另有两类退出码为 0 但不能当证据的记录**：`deployment-install-cold-check` 与 `deployment-install-cold-main` 是从第 4 步续跑的，那一次没有冷启（来宾里 `dbus.before-i` 与 `dbus.cold-i` 相同），已由 `deployment-r3-*` 整轮重做取代；`wires-install-*`（第一步之后的那组）与 `wires-u-purge-clean/u-unpack/u-unpacked-main` 是我在循环运行中修改驱动脚本被打断的前半段，已由 `wires-r2-*` 整轮重做取代。

被打断后按产品文档的恢复方式把现场复原（`dpkg --configure kura-wires`、停 Kura 后重装 Deployment，[记录](evidence/operator-recovery.log)），之后的轮次才继续。

## 需要说明

- **更正（2026-12-07，做 R356、R357 时发现）**：本轮“启动器推迟”的日志是用 `journalctl -b` 取的，在这些容器里它返回容器整个生命期的记录，所以表里“冷启后仍推迟”的**日志依据不成立**。成立的是状态依据：包状态跨冷启未变（每次都有记录）、Kura 在新启动里重新起来（新的 MainPID 与 InvocationID）、续配通过；按启动器代码，状态不是 `installed` 的包必然被跳过。按启动实例归属的日志证据见 [R357](../launcher-boot-scope-r357/README.md)，四个包都在内（取的是 `unpacked` 状态）。
- **这一轮暴露了我沿用的脚本缺陷**：`! cmp -s a b` 这种被取反的命令在 bash 的 `set -e` 下不会让脚本退出，所以 R323、R353 以及本轮 GWT 那组里“D-Bus 换代”的断言实际上没有约束力。冷启本身在这些轮次里由脚本中被强制执行的 `poweroff → 确认 exited 0 → start` 证明；本轮各次冷启另外从来宾副本逐一确认了 D-Bus 标识变化。R353 的说明已补了更正。
- 门禁证据的层级：启动器日志的“deferring”与登记表缺席、kura.service 的断言与计数；没有在 OSGi 运行时逐 bundle 核对类可见性。
- 未做业务回读（GWT 页面、Wires 图、部署包功能、定位）；降级后没有再单独冷启（与 R354 换版后冷启是同一条路径）。
- **GWT 在 unpacked 状态下盘上文件不等于配置完成的包**：`/opt/eclipse/kura/console/skin/` 的四个图标（`favicon.ico`、`favicon-16x16.png`、`favicon-32x32.png`、`favicon-96x96.png`）在 deb 里就有，但由 Core 的 `addon-code-policy.py` 在 postinst 阶段从版本目录转存到规范路径；只解包时不在，续配后与配置完成的包逐项相同。安装中断那一轮（postinst 已跑到登记锁之前）它们已经在盘上。脚本的 `cmp … && echo` 在比较失败时不会让步骤失败，所以这一步的退出码是 0 而日志里是 `differ`；`verify.py` 按包断言：其余三个包必须有“逐项相同”那一句，GWT 必须恰好缺这四行。
- 容器冷启指 PID 1 换代，宿主 boot ID 不变。

## 环境

只新建了这一个容器，结束时已删除（[记录](evidence/container-removed.log)）。运行中的容器、OrbStack 虚拟机、Parallels 虚拟机与建场前逐一相同（三项差异均为 0 行）。
