# R376 · 六组件任意组合的矩阵：范围定义与进度（用户 2026-12-07 决定“要求”）

审计行 #3 的开放式条件原文：“全部 typed broker、provider、launcher 与**六组件组合**的首装、换版、移除、独立 purge、保留重装及中断矩阵”。[R347](remaining-parents-scope-r347.md) 曾建议不要求任意组合；用户 2026-12-07 决定**要求**。本文件先把这个条件钉成可执行的清单，再按阶段跑；四个阶段都已完成（第二、四阶段用分支头后继包，R381），进度表在末尾，签收数字不因本文件变化（**8/12**）。

## 1. 什么叫“六组件”与“任意组合”

六组件就是本版发行集的六个包（R300 四网关安装集）：Agent（A，`kura-management-agent`）、Core（C，`kura-core`）、Networking（N，`kura-networking`）、GWT（G，`kura-management-ui`）、Deployment（D，`kura-deployment`）、Wires（W，`kura-wires`）。

组合按包的依赖关系取**依赖闭合**的子集：从六个包的 `Depends` 读出——N、G、D、W 都 `Depends: kura-core`，C 不依赖其余五个，A 独立于 Kura（[R343](boundary-gate-r343/README.md)）。所以：

- 含 Core 的子集 2⁵ = 32 个（A、N、G、D、W 各自在或不在）；
- 不含 Core 而能装的只有“只有 Agent”1 个；
- 空集不计。**合法组合 33 个**：`A`、`C`，以及 `C` 加上 A/N/G/D/W 的任意组合。

包级矩阵里“每个包单独一行”的格子（十一个 sibling 类包与 Core 的首装、换版、purge 中断、包缺席冷启、保留重装、安装中断、unpacked、降级）已在发行集上做完（[R353](component-purge-interrupt-r353/README.md)–[R368](core-purge-interrupt-r368/README.md)），本矩阵补的是**组合之间**的那一半。

## 2. 每个组合要做的五类操作与通过条件

制品：Core 用移动后的标签提交的包（`9b62139d88`，`…9b62139-1`），其余五个用发行标签包（与 [manifest](../../releases/v2026.12.0-yofc/manifest.json) 相同）。环境：全新 OrbStack 系统容器，每格一台，用后删除。

| 操作 | 做法 | 通过条件 |
| --- | --- | --- |
| **首装** | 全新容器，按四网关安装器的步骤装这个子集（依赖、按摘要核对、`apt-get install` 逐包、Agent 初始化与授权、起服务）；安装启动后读一次，冷启后读一次 | `dpkg --audit` 空；已装集合恰为该子集；Core 在则 Kura 起、合法 Main、恢复端点 200；每个在装的 sibling 包的 bundle 全部 `ACTIVE`（惰性包允许 `STARTING`），它的 REST 入口 200（N `networkConfiguration/v1/configurableComponents`、D `deploy/v2`、W `wire/v1/graph`、G 首页）；不在装的组件目录不存在、bundle 不出现、入口 404；Agent 在则服务 active |
| **换版** | 子集里每个包换到同源的后继包（Core → `9b62139d88` 的包；G/D/W → R354 的后继包；N、A 的后继包待确认），冷启 | 版本升高、audit 空、其余同首装 |
| **移除 / 独立 purge / 包缺席冷启** | 按依赖的反序逐个 `dpkg --purge`（依赖 Core 的先于 Core），每清一个冷启一次再读 | 剩余集合照常工作（Kura 在则起、剩余组件的 bundle 与入口正常）；被清的包文件与配置不在 |
| **保留重装** | 每个清掉的包原包装回，冷启 | 回到首装后的状态 |
| **中断** | 子集里每个包的换版在 postinst 进行中被整组杀掉（R362–R365 的做法），冷启，`dpkg --configure` 续配 | 半配置态跨冷启原样、续配后同换版 |

启动后的读数同时记**根文件系统的设备号**：[R374](firewall-cold-catch-r374/README.md) 定位过，设备号变了的那次启动防火墙不发布；那种启动不计入防火墙结论，自动再冷启（最多两次）取设备号不变的一次。

## 3. 阶段

1. **首装 + 冷启，33 个组合**——已完成（见第 4 节）。驱动与读数脚本在工作区 `.management-restart-20261201/six-matrix-r376/control/`（`driver.py`、`install-subset.sh`、`read.py`、`main.sh`、`fw.sh`）。
2. 换版 + 冷启。
3. 逐个 purge → 包缺席冷启 → 保留重装。
4. 换版中断 → 冷启 → 续配。

第四阶段的做法按包分（R362–R364 已各自在发行集上做过）：Core 与 Agent 用 `dpkg --unpack` 停在 postinst 之前；Networking、GWT、Deployment、Wires 由一个临时单元占住 sibling 登记锁，postinst 等不到锁而放弃（半配置态）。中断与续配必须在根设备号相同的两次启动之间做——Core 的升级捕获、Deployment 的围栏、发布历史和 Agent 的回执都记着写入那次启动的设备号。

## 4. 第一阶段结果（2026-12-07）：首装 + 冷启，33 个组合全部通过

证据与驱动在 [six-matrix-r376](six-matrix-r376/)（`python3 -B verify.py` 退出 0；逐格读数见 [phase1-analysis.md](six-matrix-r376/evidence/phase1-analysis.md)）。三台并行，每格一台全新容器，用后删除；入场与退场的 Docker、OrbStack、Parallels 清单相同。

- **33 个组合的安装退出码都是 0**；安装启动后与冷启后的每一次读数都是 PASS：已装集合恰为该组合、`dpkg --audit` 空；Core 在则 Kura 起、合法 Main、恢复端点 200；在装的 sibling 包的 bundle 全部 `ACTIVE`（惰性包 `STARTING`）、REST 入口 200（GWT 首页回 302 到登录页）；不在装的组件目录不存在、bundle 不出现、入口 404；Agent 在则服务 active。
- **只有 Agent 的组合（`A`）**：不装 Kura 时只做本地初始化——`initialize` 退出 0（`initialized: true`、`created: true`、`remoteEnabled: false`），Agent 服务 active，冷启后相同；没有 Kura，所以没有 443、没有 bundle、没有防火墙发布。
- **防火墙与 NAT 只随 Networking 包发布**：17 个不含 N 的组合在任何启动里都是 nft 0 行、0 次失败——Core 自身不发布防火墙，GWT/Deployment/Wires 也不。
- **含 N 的 16 个组合共 30 次冷启，把 [R374](firewall-cold-catch-r374/README.md) 的机制从正面验到底**：根设备号与安装启动相同的 11 次全部发布（nft 361 行）；根设备号变了的 19 次全部被拒（nft 0 行、Kura 日志有失败行）。三台并行时设备号变化很常见（见到 44、45、49、53、54、55、62、63、70、72、78、87、142、146、148、149、151、162），所以这 19 次不是特例。**这 19 次启动里网关没有 Kura 防火墙规则**，是 R374 待定事项的规模数据。
- 如实登记：读数脚本的前三次试跑是我的脚本错误（`s` 未定义、遮蔽了同名的辅助函数、只有 Agent 的组合去等 443 监听、两个 REST 入口的路径与返回码），原记录留在证据的 `attempts/` 里；`ACNGDW`、`A` 两个组合按修正后的脚本重跑取代。每次读数在 Kura 成为 active 之后 25 秒，安装启动那一次有 16 格读到了完整的 361 行、其余 17 格本来就没有发布。

## 5. 第二阶段结果（2026-12-07，同源后继包）：换版 + 冷启，33 个组合里 32 个通过，1 个被产品拒绝

**用户当晚决定后继包六个都取分支头，已按此重跑，见 [R381](six-matrix-r381-phase2b/README.md)：结果相同（32 个换版通过，`A` 被拒），换版后规则仍在；设备号变了的冷启这次是封闭的。** 本节保留同源后继包那一轮的记录。

证据与核对在 [six-matrix-r376-phase2](six-matrix-r376-phase2/)（`python3 -B verify.py` 退出 0；逐格读数 [phase2-analysis.md](six-matrix-r376-phase2/evidence/phase2-analysis.md)）。

**后继包**（[原件与摘要](six-matrix-r376-phase2/evidence/successors/successors-sha256.txt) 在工作区 `matrix-successors-r377`）：Core、Networking 从发行提交重建（只换构建时间戳与修订号；与发行包逐文件对照，659/52 个文件清单相同，只有 jar 的 `MANIFEST.MF` 时间戳与随包摘要不同）；GWT、Deployment、Wires 用 R354 的后继包；**Agent 必须是另一个源码代**——同源重建被产品的保留升级拒绝（`The same native source cohort is not a new update`），所以用分支最新提交 `23508ca` 的 R335 包（绑定输入与发行包相同：loader `547a54ef…`、bridge `55d185…`、`native-nonroot-v1`）。

**换版按产品自己的顺序做**（三次试跑才走对，原记录在证据的 `attempts*` 里）：一次 `dpkg -i` 六个包会被拒（addon 的 Pre-Depends 要求 Core 已配置；Agent 要求显式停），产品的顺序是——停 Kura、停 Agent → Core 单独 → addon 一起 → Agent 走保留升级（`prepare-material-kura-source-update` 维护请求 → `dpkg -i` → 维护状态 `APPLIED`）。

| 项 | 结果 |
| --- | --- |
| 32 个含 Core 的组合 | 换版退出 0；换版后与冷启后的读数都 PASS；六个包的版本都是后继版 |
| 只有 Agent 的组合 `A` | **被产品拒绝**：普通 `dpkg -i` 回 `Retained native profile requires original upgrade/removal maintenance; preserve all data`；保留升级的维护请求回 `An original local Kura grant is required for this joint source action`——没有装 Kura 的网关，已初始化的 Agent 两条升级路径都走不通 |
| 含 N 的 16 个组合的 29 次冷启 | 根设备号与安装启动相同的 11 次全部发布；变了的 18 次全部被拒（R374 机制，与第一阶段 11/11、19/19 一致） |

**附带发现（待你定）**：不装 Kura 时 Agent 无法升级。这与“Agent 不依赖 Kura 是否先装后装”的边界不一致——Kura 没装、被清掉或起不来时，Agent 自己的升级被挡住。本版的处置可以是写进运维说明（先 purge 再装会丢初始化），也可以改产品。

## 5b. 第三阶段结果（2026-12-07）：逐包 purge → 包缺席冷启 → 保留重装

33 个组合、83 个包步骤：purge 与重装各 83 次退出 0；包缺席的读数里剩下的集合照常工作；装回后回到首装状态；最后一次冷启 97 次读数全 PASS。166 次读数里 158 次 PASS，另外 8 次是同一个已知缺口——同时有 Agent 和 Networking 的组合，清掉 Networking 后的那次冷启里 Agent 以一句没有说明的 `No such file or directory` 退出并重启（台账 R238 的“常驻缺口”，原因见 [R382](agent-without-networking-r382/README.md)），Networking 装回后 8/8 恢复 active。[原件与核对](six-matrix-r376-phase3/README.md)

## 5c. 第四阶段结果（2026-12-08）：换版中断 → 冷启 → 续配

33 个组合、112 个包步骤：Core 与 Agent 用 `dpkg --unpack` 停在 postinst 之前（48 步），四个 addon 由临时单元占住 sibling 登记锁、postinst 等锁 30 秒后放弃（64 步，半配置态）。**停下 112 次都在预期状态，中断态冷启后的读数 112 次 PASS，续配 112 次退出 0，续配后的读数 112 次 PASS**；最后一次冷启（全部包在后继版）33 个组合全部 PASS，含 Networking 的 16 个组合全部发布。[原件与核对](six-matrix-r381-phase4b/README.md)

## 6. 进度

| 阶段 | 状态 |
| --- | --- |
| 1 首装 + 冷启 | **完成**：33/33 通过 |
| 2 换版 + 冷启 | **完成**：同源后继包 32/33（第 5 节）；分支头后继包重跑 32/33（[R381](six-matrix-r381-phase2b/README.md)）；只有 Agent 的组合被产品拒绝（待你定） |
| 3 逐包 purge → 包缺席冷启 → 保留重装 | **完成**：83 个包步骤 purge 与重装全部退出 0；158/166 读数 PASS，其余 8 次是 R238 的已知缺口（第 5b 节） |
| 4 换版中断 → 冷启 → 续配 | **完成**：33 个组合 112 个包步骤，中断态冷启后的读数与续配后的读数 112/112 PASS；最后一次冷启全部 PASS，含 N 的 16 个组合全部发布（[R381](six-matrix-r381-phase4b/README.md)） |

## 7. 没有做的事

没有新增 typed broker、provider、launcher 的组合（它们的清单在 [R349](scope-lists-r349/README.md)、[R352](scope-lists-r352/README.md)，均已逐项有实证）；modem broker（厂商限制）、amd64 与物理硬件仍是外部延期。#3 不因本文件改判。
