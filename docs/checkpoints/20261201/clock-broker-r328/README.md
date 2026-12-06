# R328 · 本版 Core 的时钟 broker：真实 NTP 样本走到 broker 与内核调用；OrbStack 来宾拒绝 `clock_settime`，broker fail-closed

父项 #3（“完整 privileged broker”），承接 R326/R327。R327 已证 Docker 容器里时钟 broker 因无 `CAP_SYS_TIME` 过不了自检；本轮换到 OrbStack 来宾 `yofc-gw-2-r314`（发行集 Core `a04b2f5`、Networking `729c661`，普通模式）做正向尝试。**结论：到内核调用为止的整条链在本版上工作；OrbStack 来宾（`systemd-detect-virt`=lxc，内核 `7.2.12-orbstack`）连 root 执行 `clock_settime` 都返回 EPERM，所以正向“改系统时间”在 OrbStack 来宾上同样做不了，必须在 Parallels VM 上做。** 完整父项仍 **5/12**。

## 实际经过

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 | Core `a04b2f5`；`/dev/rtc0` 不存在；clock socket active/listening、service 按需；PID 1 bounding set 全量；经正式 REST 登录并读到 ClockService 配置（`enabled=false`、`0.pool.ntp.org`） | [基线](evidence/baseline.log) |
| 夹具 | 在 WAN 侧 netns 起静态 NTP 服务器（应答 = 系统时间 +3 s，路由经 `y289wan`）；夹具首版多打包了 4 字节，Kura 侧连续报“Please verify network connectivity”，修正后 Kura 才取到样本（下文 `Offset: 3000` 即应答有效的证据） | [服务器](evidence/control/ntp-server.py) |
| 配置 | 经 `/services/configuration/v2/configurableComponents/configurations/_update` 把 ClockService 改为 `enabled=true`、`java-ntp`、主机 `198.51.100.3`、不写 RTC；PUT 200 | [日志](evidence/apply.log) |
| **样本** | Kura：`Clock update. Offset: 3000` → `ClockPrivilegeClient.adjustRealtime(3000)` → clock control socket → `kura-clock-broker.service` 启动，写入 `intent.json`（`adjust-realtime`、`correctionMillis: 3000`）、`prepared-context.json`、`commit-intent.json` | [细节](evidence/broker-detail.log) |
| broker 身份 | 进程 uid/gid `kura-clock`、附加组 `systemd-journal`；CapInh/Prm/Eff/Bnd/Amb **全部恰为 `0x2000000`（仅 CAP_SYS_TIME）**、NNP=1 | 同上 |
| **内核拒绝** | `result.json`：`state: FAILED`、`reason: OS_ERROR`、`errno: 1`（EPERM），并记录调用前后的 monotonic 与 realtime 观测；同机 root 直接 `clock_settime` 同样 rc=-1/errno 1 | 同上 |
| Kura 侧 | 约 11 s 后 `Clock sample was not applied; preserve the original broker decision`；系统时钟未跳变（等待期间墙钟差与流逝时间一致） | 同上 |
| 还原 | `enabled=false`（主机字段留在 `198.51.100.3`，服务不启用）；停止 NTP 夹具；Kura/Agent active，`dpkg --audit` 空 | [还原](evidence/restore.log) |

[退出码](evidence/exit-codes.tsv)：`apply` 前三次 rc=1 是夹具迭代（请求体键名 `configs`/多余的 `schemaVersion`、未剔除 `service.pid`、一次脚本名错误），都在配置被接受之前，原日志保留在现场。

## 对 #3 的含义

- 时钟 broker 的“typed 请求→最小权限进程→耐久意图与回执→失败不谎报”在本版上成立（真实失败路径）。**正向改时间**只能在 Parallels VM 核；11-17 的 `core-clock-broker-checkpoint` 是在 Parallels 上做的，但当时的 Core 早于本版。
- 环境限制汇总：时钟 broker 在 Docker 容器过不了自检（无 CAP_SYS_TIME），在 OrbStack 来宾过不了内核（EPERM）；两者都是 fail-closed。
- 其余空白格不变：reboot service、command-executor、journal-export 下载、icmp-probe、modem 的正向 typed 请求；generation-proof。

VM 停放（`yofc-gw-2-r314`，普通模式，未接管）。R21 仍常驻。
