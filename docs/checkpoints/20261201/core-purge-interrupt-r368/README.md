# R368 · 发行集上 Core 的 purge 在删除封存数据时被整组杀掉：冷启后原样、重装被拒、续 purge 与重装通过

父项 #3（purge 组合、安装升级卸载、凭据连续性），关联 #12。R360 走的是完整的 remove → purge → 重装；本轮把 purge 打断在**正在删除封存数据**的那一刻：`dpkg --purge` 在临时单元里跑，封存目录刚被改名成待删的 `.kura-retained.purging-*`（40 万个文件才删了 137 个）就把整个单元进程组 SIGKILL。**27 步退出码全 0**；包自己的协议把每一步都接住了，没有发现缺陷。不改签收，完整父项仍 **6/12**。

## 现场与做法

容器 `yofc-core-purge-interrupt-r368-20261207`，Root `44:14092275`，发行集六包（与 R360/R361 同一批 deb）。为了让“删除封存数据”这一步慢到能被杀在中间，先在运行数据目录里放了 40 万个小文件（`data/purge-fodder/`，kurad 所有，6 秒建完）；随后按 R360 的顺序移除四个依赖包和 Core（封存副本里因此有 400,021 个文件）。purge 开始后来宾脚本每 20 毫秒看一次待删目录，一出现就杀。

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 杀掉（purge 开始后 3.4 秒） | 单元 `Result=signal`、`ExecMainCode=2`。待删目录 `.kura-retained.purging-d65518e5…` 在，里面还剩 **399,884** 个文件（`data`、`user` 两棵树，快照仍在其中）；封存目录 `/var/lib/kura-retained` 已不在；摘走原安装树的 holder 目录已删完；包仍是 `config-files`，audit 空；围栏 `MAINTENANCE`/`remove` 同一个操作号；加密钥不变；Agent `APPLIED/REFUSED` | [purge-interrupt](evidence/purge-interrupt.log) |
| 冷启 | D-Bus 标识已变；待删目录里的文件数**一个不差**（399,884）；包、audit、围栏、加密钥原样；没有任何东西替操作者续 purge | [cold-purging](evidence/cold-purging.log) |
| 此时尝试重装 | `dpkg -i` 发行 Core 被拒：`Core purge is incomplete. Resume the original removal before installing.`，退出 1；包仍 `config-files`，待删目录仍在，audit 空 | [refuse-install](evidence/refuse-install.log) |
| **续 purge** | `dpkg --purge kura-core` 退出 0（4 秒删完剩下的文件）；包不再登记，待删目录与封存目录都不在，`/var/lib`、`/opt` 下没有任何快照；**围栏仍在**（与 R360 的干净 purge 相同）；加密钥不变 | [purge-resume](evidence/purge-resume.log) |
| **重装 Core** | 退出 0，`Finished. KURA has been installed to /opt/eclipse/kura.`；围栏结算、单元 enabled、加密钥不变；合法 Main；`admin/admin` 重新可登（`passwordChangeNeeded: true`），即用户数据与控制台身份确实已被清掉 | [reinstall-core](evidence/reinstall-core.log) · [身份](evidence/identity-after.log) |
| 联合重装四个依赖包 | 先停 Main 再装：一次退出 0，audit 空；合法 Main | [reinstall-siblings](evidence/reinstall-siblings.log) |
| Agent | 重装后自动回到 `APPLIED/READY`（不需要重新授权）；再冷启后相同 | [Agent](evidence/agent-after.log) · [冷启后](evidence/agent-after-cold.log) |
| 再冷启 | 六包 installed、audit 空、合法 Main、没有待删目录 | [终态](evidence/final-state.log) · [Main](evidence/main-after-cold.log) |

来宾里拷出的原件：[evidence/guest](evidence/guest)（dpkg 日志——能看到被杀的那次 purge 之后没有状态行、被拒的那次安装回到 `config-files`、续 purge 4 秒到 `not-installed`；各步 dpkg 输出；D-Bus 标识；Agent 状态 JSON；杀点时刻）。[退出码](evidence/exit-codes.tsv)27 条全 0。

## 这说明什么

- **purge 的“分两段”设计是有效的**：先把封存目录改名成待删目录（同一次改名把身份证明和目录绑在一起），再删内容。杀在删除途中，重试时按待删目录接着删，不需要重新核对里面的每一个文件。
- **打断之后系统是安全且诚实的**：冷启不会续 purge；想装新 Core 会被明确拒绝，要求先把原来的 purge 做完；audit 始终为空（包的状态没有半截记录）。
- **purge 的语义不变**：续做之后用户数据、快照、控制台身份全部清除，加密钥保留，围栏留到重装时结算——与 R360 一次性 purge 完全一致。
- 至此 Core 的三条移除/清除路径在发行集上都有了实证：remove → purge → 重装（R360）、remove → 不 purge → 重装（R361）、purge 被打断 → 冷启 → 续 purge → 重装（本轮）。

## 如实登记

- Agent 状态在 Core 重装后的第一次读数不可用：当时 Agent 服务正在 `activating`（Kura 刚回来，它在重新对账），它自己的状态命令回 `BUSY: preserve the original native setup operation; do not redispatch`。之后的读数（依赖包装回后、再冷启后）都是 `APPLIED/READY`。这是读取时机，不是缺陷；R360/R361 同一位置的读数恰好晚了几秒。
- 放 40 万个文件只是为了把删除窗口拉长到秒级；它们随 purge 一起被删，不进入任何记录之外的产物。
- 没有在更早的时刻（删 holder 目录途中、`capture-purged-generation` 途中）被杀；发布代/暂存恢复输入那条路径在本场景不存在（没有 `generation-current.json`），仍未做。

## 环境

容器用后删除，其余环境不变。完整 **6/12**。
