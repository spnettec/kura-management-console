# R376 · 六组件任意组合的矩阵：范围定义与进度（用户 2026-12-07 决定“要求”）

审计行 #3 的开放式条件原文：“全部 typed broker、provider、launcher 与**六组件组合**的首装、换版、移除、独立 purge、保留重装及中断矩阵”。[R347](remaining-parents-scope-r347.md) 曾建议不要求任意组合；用户 2026-12-07 决定**要求**。本文件先把这个条件钉成可执行的清单，再按阶段跑；进度表在末尾，签收数字不因本文件变化（**8/12**）。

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

1. **首装 + 冷启，33 个组合**——进行中（本轮已启动）。驱动与读数脚本在工作区 `.management-restart-20261201/six-matrix-r376/control/`（`driver.py`、`install-subset.sh`、`read.py`、`main.sh`、`fw.sh`）。
2. 换版 + 冷启。
3. 逐个 purge → 包缺席冷启 → 保留重装。
4. 换版中断 → 冷启 → 续配。

## 4. 进度

| 阶段 | 状态 |
| --- | --- |
| 1 首装 + 冷启 | 进行中；结果逐格记在本文件末尾与工作区 `evidence/results.jsonl` |
| 2–4 | 未开始 |

## 5. 没有做的事

没有新增 typed broker、provider、launcher 的组合（它们的清单在 [R349](scope-lists-r349/README.md)、[R352](scope-lists-r352/README.md)，均已逐项有实证）；modem broker（厂商限制）、amd64 与物理硬件仍是外部延期。
