# R381 · 六组件矩阵·第四阶段：逐包换版中断 → 冷启 → 续配，33 个组合 112 个包步骤全部通过

接 [R376 的定义](../20261201/six-component-matrix-r376.md)，后继包与 [第二阶段重跑](six-matrix-r381-phase2b/README.md)相同（六个都取分支头）。每个组合一台全新发行集环境的容器；子集里每个包的换版在维护脚本进行中被停下、**在那个状态冷启一次**、读一次，再 `dpkg --configure` 续配、读一次；最后一次冷启时全部包都在后继版。原件与核对在 [evidence](evidence)（`python3 -B verify.py` 退出 0；逐格读数 [phase4b-analysis.md](evidence/phase4b-analysis.md)）。

## 做法按包分

| 包 | 中断点 | 停下时的状态 | 冷启后的网关 | 续配 |
| --- | --- | --- | --- | --- |
| Core（32 步） | `dpkg --unpack`，postinst 之前（R362） | unpacked | Kura 被单元门禁拦住，addon 目录被收起 | `dpkg --configure kura-core` |
| Agent（16 步） | 保留升级的维护请求已备好，`dpkg --unpack` | unpacked | Kura 照常 | `dpkg --configure`，维护状态 `APPLIED`、单元未启动 |
| Networking、GWT、Deployment、Wires（各 16 步） | 临时单元占住 sibling 登记锁，postinst 等锁 30 秒后放弃（R363、R364） | half-configured | GWT、Wires：Kura 起、推迟该包的 bundle；Deployment、Networking：**Kura 被启动器门禁拦住** | 先停 Kura（Agent 还要先显式停它的单元与 socket），`dpkg --configure`，再起 |

## 结果

- **33 个组合、112 个包步骤：停下 112 次都停在预期的状态（退出码与状态逐一核对），中断态冷启后的读数 112 次 PASS，续配 112 次退出 0，续配后的读数 112 次 PASS**；没有任何一步因根设备号被挡（单并行、主机空闲时设备号全程 44）。
- **中断态跨冷启原样**：`dpkg --audit` 每次都点名该包，已装集合不变，其余包照常；Kura 被拦住的三类（Core、Deployment、Networking）在续配后恢复，合法 Main。
- **最后一次冷启**（全部包都在后继版）：33 个组合的读数全部 PASS；**含 Networking 的 16 个组合全部发布**（5 项完成、0 失败、规则 361 行）——这补上了第二阶段重跑时三台并行下没等到的那 6 个“配对后发布”；`ACN` 的最后一次冷启先碰上设备号变化（封闭），再一次冷启后发布。

## 如实登记

- 驱动改了四轮才走对，原记录都在证据的 `attempts-*` 里：`dpkg --unpack` 退出 0 是正常的（我一开始按失败判断）；Core 解包后 addon 目录被收起，读数不能判为缺失；续配前要像 R363 那样先停 Kura（Kura 在跑时续配，新 bundle 要等下一次启动才进框架）；Agent 续配前要显式停它的单元与 socket（否则 postinst 报 `Explicitly stop the selected original agent before changing its runtime profile`）；Wires 半配置时它的 bundle 在框架清单里以未激活状态存在（推迟启动），读数不能当成“不在装的组件”。
- **三条只有冒烟才看清的规则**：中断与续配必须在根设备号相同的两次启动之间做（Core 的升级捕获也记着设备号，否则 `dpkg --configure` 报 `Deployment history requires the original upgrade capture`）；Networking 半配置时 Kura 被启动器门禁拦住（`Cannot start or replace Kura Main: install the paired typed Networking providers. Networking package is not in a settled state`）；因此第四阶段只能单并行，历时约 4.5 小时。
- 中途 Orca 重启杀掉过驱动一次（容器还在，手工把那一格走完验证了续配），之后驱动改为脱离会话运行。
