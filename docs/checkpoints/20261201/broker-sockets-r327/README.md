# R327 · 本版发行集 Core 的 privileged broker socket 权限矩阵（拒绝路径基线）与时钟 broker 的容器环境限制

父项 #3（“完整 privileged broker”），承接 R326 冷核（44/60 个 broker 文件自 11 月核证后已改）。本轮在 R323 现场（发行集 Core `a04b2f5`、Networking `729c661`、Agent `017f799`，六个 sibling 为 R325 后继版）上做只读探测：对系统里全部 Kura socket 分别以 **外部无特权用户（nobody）** 与 **Main 的身份（kurad，uid 993，仅 net_bind_service 一个 ambient cap、NNP）** 发起连接，记录内核层的结果。**不发送任何协议内容**，因此这是拒绝路径与监听状态的基线，不是各 broker 的正向功能核证。完整父项仍 **5/12**。

## 结果

| 探测身份 | 结果 | 证据 |
| --- | --- | --- |
| nobody | 现存的 22 个 Kura socket **全部 `Permission denied`**（含 bind、dhcp、firewall-publish/tables、icmp-probe、journal-export、command-executor、modem-driver/reset、ownership-markers、clock 四个、reboot、key-service、generation-proof、enrollment、enrollment-reader、snapshot-validation/inventory、filemove） | [矩阵](evidence/socket-matrix.log) |
| kurad（Main） | **恰好连通 13 个**：filemove、bind、command-executor、dhcp、firewall-publish、firewall-tables、icmp-probe、journal-export、modem-driver、modem-reset、ownership-markers、reboot control、key-service control；对 clock 的 chrony-config/chrony-step/rtc（组 `kura-clock`）、main-generation-proof、enrollment、enrollment-reader、snapshot-inventory、snapshot-validation control（组 `kura-management-agent`）**被拒**；clock control 一次 `Connection refused`（见下） | 同上 |
| Main 本身 | 探测全程 Kura `active`、`NRestarts 0` | 同上 |

socket 清单、属主/模式与各单元 enable/active 状态见 [清单](evidence/sockets-inventory.log)。`kura-main-generation-proof.socket` 与 `kura-snapshot-inventory.socket` 平时 inactive：前者由 command-executor/icmp/journal-export 的 @.service 拉起（[引用](evidence/inactive-sockets-refs.log)），后者是 snapshot-validation 的内部中继，属按需监听。

## 时钟 broker：本现场无法通过自身身份检查（环境限制）

连接 clock control 会触发 `kura-clock-broker.service`；它每次启动都在日志里写 `UNSAFE_ACTOR` 并失败，10 秒内 5 次后 socket 单元也进入 failed（[监听探测](evidence/clock-broker-listen.log) · [探测后](evidence/clock-broker-after-probes.log)）。原因是容器 PID 1 的 capability bounding set `00000000a82c35fb` **不含 `CAP_SYS_TIME`**，单元里的 `CapabilityBoundingSet=CAP_SYS_TIME`/`AmbientCapabilities=CAP_SYS_TIME` 无法生效，broker 的 `CapBnd == CAP_SYS_TIME` 自检失败——即 fail-closed 正确（[caps](evidence/clock-broker-caps.log) · [身份与单元](evidence/clock-broker-identity.log) · [组](evidence/clock-broker-group.log)）。结论：**时钟 broker 的正向核证必须在具备 CAP_SYS_TIME 的环境（OrbStack 来宾 VM）做，不能在 Docker 容器里做**；这与 R249/R290 在 VM 上核证过的结果不矛盾，但那两轮的 Core 早于本版。

## 对 #3 的含义

- 本版发行集上，R326 列出的 C 类 broker（icmp-probe、journal-export、command-executor、modem-driver、modem-reset）**至少在 socket 层已具备**：监听、拒外部 uid、放行 Main。其正向 typed 请求仍未在本版上做。
- clock/reboot 的 service 正向路径、generation-proof、journal-export 下载、icmp 探测、modem 仍是空白格；时钟类需换到 VM 现场。
- 探测本身有副作用：每次连接都会启动对应 @.service 并留下一条拒绝日志；时钟 broker 在本容器会因 start limit 进入 failed，直到下次启动。现场已正常关机。

[终态](evidence/final-state.log) · [停机](evidence/park-state.txt) · [清单](evidence/lists-after) R21 仍常驻。
