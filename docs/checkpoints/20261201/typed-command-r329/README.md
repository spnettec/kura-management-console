# R329 · 本版 Core 的 typed 命令路径：真实 Main 的受管 ICMP 探测全程走通；冒用 Main 身份的非 Main 进程被拒

父项 #3（“完整 privileged broker”），承接 R326–R328。现场 `yofc-gw-2-r314`（发行集 Core `a04b2f5`，普通模式，Main 环境 `KURA_MANAGED_ICMP_PROBE=1`）。本轮覆盖 command-executor、icmp-probe 与 main-generation-proof 三个 broker 在本版上的实际路径。完整父项仍 **5/12**。

## 结果

| 路径 | 结果 | 证据 |
| --- | --- | --- |
| **真实 Main 的受管探测（正向）** | Core 的 `SystemServiceImpl.isPingable` 周期性检查外网连通性（`KURA_MANAGED_ICMP_PROBE=1` 时走 `kura_command_executor.py icmp-client`）：70 秒内 8 个 `kura-icmp-probe@<序号>-<PID>-999.service` 实例（4 次检查 × IPv4/IPv6）**全部 `Deactivated successfully`**，窗口内无 `UNAUTHORIZED`；Main 全程 `NRestarts 0`。链路：Main（kurad）→ command-executor socket → executor worker 核对 Main 代际证明（`kura-main-generation-proof.service` 被拉起并保持 running）→ icmp-probe worker | [主进程探测](evidence/main-probes.log) · [状态](evidence/summary.log) · [调用方](evidence/ping-callers.log) |
| worker 最小权限 | icmp-probe worker：`User=kura-icmp-probe`，`CapabilityBoundingSet=CAP_NET_RAW`、`AmbientCapabilities=CAP_NET_RAW`、NNP；generation-proof：root 但 **bounding/ambient 为空，运行时 `CapEff`/`CapBnd` 均为 0、NNP=1、`ProtectSystem=strict`** | [状态](evidence/summary.log) · [单元](evidence/icmp-probe-detail.log) |
| **冒用 Main uid（拒绝）** | 以 kurad 的 uid/gid、同样的 capability 与 NNP 从 Main 之外直接运行 `icmp-client -4 198.51.100.2`：client 通过 socket（权限层放行），executor worker 起 icmp-probe 实例后判 **`UNAUTHORIZED`**（4 次尝试一致），client 得 `ICMP_RESULT_UNAVAILABLE`、rc=1 | [原因](evidence/icmp-refusal-reason.log) · [细节](evidence/icmp-probe-detail.log) · [源码](evidence/icmp-serve-source.log) |
| 参数校验（拒绝） | `icmp-client 4 127.0.0.1`（族写法不合法）对 kurad/nobody/root 三种身份都在 client 本地即 `INVALID_ICMP_TARGET`，rc=1 | [日志](evidence/icmp-client.log) |

本轮**未**证明探测的“可达”判定为真：夹具里没有外网，默认检查目标不可达，worker 完成即返回判定；“可达为 true”的正向结果需要给默认检查目标提供可达路径，留作空白。journal-export 的下载、modem、reboot service 的正向路径仍未做。

## 顺带观察

- 同一窗口 journal 里有 `BIND_JOB_FAILED` ×25、`DHCP_INTERFACE_UNAVAILABLE` ×48：这是 R315 登记的现象（relink 后未重启 Kura，LAN 服务未随设备恢复），不是本轮引入；本轮未处理。
- generation-proof 的 socket 平时不在，由 command-executor/icmp/journal 的 @.service 拉起；本轮它因真实探测而处于 running。

VM 停放（`yofc-gw-2-r314`）。R21 仍常驻。[退出码](evidence/exit-codes.tsv)（`icmp-positive` 一次 rc=1 是首版探测命令被输出截断，原件保留为 [首次](evidence/icmp-positive-first.log)）
