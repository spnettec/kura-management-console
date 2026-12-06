# R331 · 本版 Core 的 reboot broker：非 Main 的调用（即使带 Main 的 uid 与组）在发出请求前即被拒

父项 #3（“完整 privileged broker”），承接 R326–R330。现场 `yofc-gw-7`（发行集 Core `a04b2f5`，普通模式）。**reboot broker 的正向路径在本轮没有做**：代码里 Core 内调用 `SystemAdminService.reboot()` 的只有 `CloudDeploymentHandlerV2`（云侧下发命令），web2 控制台与 Core REST 都没有重启入口；本轮核的是拒绝路径。完整父项仍 **5/12**。

## 结果

| 调用方 | 结果 |
| --- | --- |
| kurad 的 uid/gid 与全部附加组（含 `kura-key-control`）、与 Main 相同的 capability 与 NNP，但进程不是 Main 的子进程 | client 输出 `UNPAIRED_INSTALLATION`、rc=1，没有向 broker 发出请求 |
| nobody | 连 helper 文件都读不了（`root:kura-key-control` 0640）：`Permission denied` |
| root | 同样 `UNPAIRED_INSTALLATION`（root 也不是 Main） |

三次尝试前后 boot id 相同（`58f304b1…`）、`/var/lib/kura-reboot-broker/operations` 为空、Main PID 1279 与 `NRestarts 0` 不变、Kura 保持 active；journal 里没有 `UNAUTHORIZED`，也没有任何重启动作。[日志](evidence/impostor.log)

broker 的对端校验（`kura_reboot_broker.py` `main_peer`）要求：对端 uid/gid 等于 Main 的、**PPid 等于 Main 的 PID**、同一 cgroup、命令行逐字匹配，并核对 `kura.service` 的 `MainPID/ControlGroup/ActiveState/InvocationID`——所以“冒用身份”不可能通过，必须在 Main 进程内发起。broker 单元以 root 运行但 capability 为空、NNP（[R327 清单](../broker-sockets-r327/README.md)）。

## 对 #3 的含义

reboot broker 与 clock broker 的正向路径是 #3 最后两个需要特定调用方的格子：前者需要云连接（Deployment 的云命令处理），后者需要 Parallels（`clock_settime`）。modem 沿原登记的厂商限制。

VM `yofc-gw-7` 停放。R21 仍常驻。[退出码](evidence/exit-codes.tsv)（两条 rc=1 是首版脚本的 `set -e` 在 nobody 读文件失败处中止，原件保留在现场）
