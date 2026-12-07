# R387 · Agent 不依赖 Kura 的 Networking：分支头 `23508ca` 的 Agent 在 Networking 清掉后的冷启照常运行（R238/R382 缺口关闭）

用户 2026-12-08 决定：“Agent 不应强依赖 Kura 的 Networking，它自己能管理简单网络。”R382 定性过这个缺口：发行集的 Agent（`017f799`）在 `kura-networking` 清掉之后的那次启动上，对 Core Networking drop-in 的摘要核验落到一个已经不存在的文件，以一句没有说明的 `No such file or directory (os error 2)` 退出、每 3 秒重启——这是台账 R238 登记的常驻缺口。分支头 `23508ca` 里有修复（`757e120`：移除豁免认得带防火墙顺序的那份 drop-in 摘要 `dd9d53c2`），本轮把**分支头的 Agent 包**（R335 的 `0.1.0~r335.23508ca-1`，SHA-256 `8018aa2e…`）和 **R386 的 Networking 包**（`…3b40be2-386`）放到发行集上实证。没有改产品，没有出新包。原件与核对在 [evidence](evidence)（`python3 -B verify.py` 退出 0）。

修复走的路径（读源码）：对端授权里记着 Core Networking drop-in 的摘要；drop-in 不在、摘要属于已复核的两份 vendor 副本之一、且 Root 在预启动阶段发布了移除证明（`/run/kura-native-peer/networking-removal.json`，由 `runtime_setup.py` 在 Agent 的 ExecStartPre 里按本次启动号、boot、根身份和 peer 摘要签发）时，原生 daemon 走“Networking 已移除”的豁免。发行集的 Agent 只认旧摘要，所以从不进这个分支。

## 实证（[evidence](evidence)）

全新容器 `yofc-agent-head-r387-20261208`（Debian 13 / OrbStack arm64），六个包：Core `1a23894`、Networking `3b40be2`、**Agent `23508ca`**，GWT、Deployment、Wires 与发行集相同；按四网关安装器的步骤装；根设备号全程 44。

| 场景 | 结果 | 证据 |
| --- | --- | --- |
| 安装启动、冷启（对照） | 六个包都是预期版本，`dpkg --audit` 空；读数 PASS（244 个 bundle，sibling 的 bundle 全 ACTIVE，四个 REST 入口 200/302）；防火墙 361 行、5 项发布完成；**Agent active、`NRestarts=0`**；R379 的行为在位（没有定义的 pid → 404） | [read](evidence/read-cold-1.log) · [agent](evidence/agent-cold-1.log) · [fw](evidence/fw-cold-1.log) · [undefined](evidence/verify-undefined.log) |
| **用普通 `dpkg --purge kura-networking` 清掉 Networking**（Kura 先停） | 退出 0；`not-installed`；`dpkg --audit` 空。清的当时正在运行的 Agent 保持 active | [purge](evidence/purge-networking-2.log) |
| **没有 Networking 的冷启** | **Agent active、`NRestarts=0`、移除证明在**（`networking drop-in: absent; removal proof: present`）；Kura 照常 active、合法 Main（恢复端点 200）；读数 PASS——Networking 的入口 404、sibling 目录里没有 networking、nft 0 行、iptables 3 行，其余三个包照常 | [agent-1](evidence/agent-without-networking-1.log) · [main](evidence/main-without-networking-1.log) · [read](evidence/read-without-networking.log) |
| 30 秒后 | Agent 没有重启（同一启动号） | [agent-2](evidence/agent-without-networking-2.log) |
| **再冷启一次** | Agent 新起一次即 active，`NRestarts=0`，证明仍在 | [agent-3](evidence/agent-without-networking-3.log) |
| 根设备号没变，装回 Networking | 根设备号仍是 44（不用等配对）；`dpkg -i` 退出 0，版本 `…3b40be2-386`，Kura 启动 | [paired](evidence/agent-paired-again.log) · [reinstall](evidence/reinstall-networking.log) |
| 最后冷启 | 读数 PASS、规则 361 行（INPUT/FORWARD DROP 策略、跳转到 kura 链）；Agent active，drop-in 在、证明不在（drop-in 在时不发证明，符合设计）；`--disposition status` 三项均为空 | [read](evidence/read-final.log) · [agent](evidence/agent-final.log) · [state](evidence/state-final.log) |

整个容器生命里 Agent 起了 5 次（安装启动、冷启、没有 Networking 的两次、装回后），每次一行 `agent local control ready`，日志里 Agent 的 ERROR 0 条、`os error 2` 0 次（[journal](evidence/guest/journal.txt)）。

32 个记录步骤里 31 个退出码 0；唯一的 1 是驱动自己的错，见下。

## 如实登记

- **`purge-networking` 退出 1 是驱动的错**：从矩阵场景复制来的 `cycle-one.sh` 里还写着 `/srv/yofc-r376`，`cd` 失败在任何包操作之前，dpkg 没有被调用（[purge-networking](evidence/purge-networking.log)）。改正路径后以 `purge-networking-2` 重跑通过；原件 `cycle-one-r387.sh`（改前）与 `cycle-one.sh`（改后）都在 [control](control)。
- 驱动分三段跑完（`run.sh` → `run2.sh` → `run3.sh`），中间两次被会话重启打断；同一台容器、同一个根设备号 44，每个标签只记一次。
- Agent 日志里有两条 WARN `local control peer rejected error=unexpected end of file`，时间正是 purge 和装回时 Kura 被停下的那一刻——Kura 一侧的桥断开了控制 socket，属正常。
- Kura 日志里有 Networking 的那次启动各有一条 `Unable to apply configuration to the device lo` ERROR（共 3 次：安装启动、冷启、装回后），没有 Networking 的两次启动没有——R343 登记过的 OrbStack 上 NM 配置回环的消息，与本轮无关。
- 这台网关没有绑定中心（远程开关关着）。表里的“配对”指 R374 的根作用域重新配对（根设备号回到安装启动那次的值），不是与中心配对。
- 容器的 `boot_id` 是 OrbStack 内核的，容器冷启前后相同；“冷启”指容器 `poweroff` → `docker start`。

## 结论与后续

- R238 的常驻缺口在分支头上关闭：**Agent 不依赖 Kura 的 Networking**——包被清掉之后照常启动、照常运行、两次冷启都稳定；装回后恢复原状。
- 发行集里的 Agent 还是旧包（`017f799`，带着这个缺口）。按你的决定标签要移，Agent 标签移到 `23508ca`、随 R335 的包发行；Networking 标签因 R386 再移到 `3b40be2`（R388）。
