# R227–R228 · 接管后的 DHCP 与 BIND 独立恢复

2026-12-04。推进父项 #5、#6，关联 #3、#12。正式 ARM64 两个独立 Root 验证接管后 DHCP 与 BIND 各自异常退出及恢复。Core `9351c9739e` 使专用 DHCP 在异常退出后由 systemd 重启，继续使用已发布的配置和 DHCP 租约文件。完整父项仍为 **3/12（#2、#10、#11）**。[父项台账](../current-parent-audit.md) · [R226 接管期间业务连续性](../nm-delegated-lan-r226/README.md)

## R227 · 现行包的故障与恢复

Debian 13.7 ARM64 容器 `9d062b132dfcc5f0bf1ce8db49f237f8c5f6ba5a10d5e4a93906d1f25f4062c5`，系统 Root `1048610:13079720`，接管号 `e4de9947-689c-4c5a-9e89-81574d7b3ac9`。使用 R226 的 Agent、Networking 及正式 Core `fb984b71cc`，实际 provider 为 `CURRENT_CORE_VERIFIED`。三条 VLAN 与隔离 WAN 内的测试上游均为现场独有，Docker 网络为 `none`，无宿主挂载。准备时观察到来宾 stock `dnsmasq.service` 占用 53，先核对其 PID 和 cgroup，再停止该独立 unit。正式 DHCP 与上游测试进程保持，BIND 经正式重启后监听两个 LAN 地址。[现场](r227/create.log) · [监听冲突](r227/listener-conflict-state.log) · [配置后监听](r227/listeners-settled.log) · [原号启动](r227/handover.log)

接管提交后，仅令专用 `kura-dhcp.service` 主进程 5564 异常退出。实际 `Restart=no`、`Result=signal`、`MainPID=0`、`NRestarts=0`，PID 1 无待执行启动作业。独立客户端发出 DHCP Discover 后无租约，已持地址的客户端仍能通过原 BIND 查得上游 DNS。显式 `systemctl start kura-dhcp.service` 创建新 PID 13880。原探针随后因预期的 systemd 文本未出现在此 unit 的日志筛选中提前退出。以原 Root、原号和已恢复进程继续读回，未再次注入 DHCP 故障；客户端获得原 `192.0.2.110` 租约和原 DNS／网关选项。[故障、无租约与正式启动](r227/daemon-recovery.log) · [同现场续证](r227/daemon-recovery-resume.log)

随后，仅令 BIND 主进程 6097 异常退出。实际 vendor unit `Restart=on-failure`，无显式启动命令，PID 1 自动恢复为 PID 14190，`NRestarts=1`。IPv4 和 IPv6 的 UDP、TCP 查询全部到独立上游。DHCP PID 13880 一直运行，Core 11231、Agent 2741 与 NetworkManager 3647 从两次故障开始到结束连贯，原网络 profile、持租客户端及 actor 回执匹配。23 份原件在关机后逐件冷读。[BIND 恢复及共同连续性](r227/daemon-recovery-resume.log) · [最终进程](r227/final-runtime.log) · [停机原件](r227/stopped-original-read.log)

## R228 · 正式 Core 候选自动恢复

`9351c9739e2a4555182b62a982ec59dad2876811` 为专用 `kura-dhcp.service` 增加 `Restart=on-failure` 和 1 秒重试间隔，复用系统现有启动限速。宿主定向 DHCP 和 BIND 回归共 20 项通过，19 项需 root 的测试跳过。用 JDK 21 和固定 Maven 输入从登记提交构建 Core ARM64 `6.0.0+api2~git20261203171603.9351c97-1`。Debian 版本顺序、API2、Agent 期望的 Core loader、265 件执行载荷和实装 DHCP unit 字节已核对。初次 unit 比对采用了安装 staging 路径，正式安装并不保留该路径。复验直接将包内 vendor unit 与 PID 1 实际加载文件逐字节比较。有效限速为 10 秒 5 次，服务仍以 `dnsmasq` 用户运行并保持 `NoNewPrivileges=yes`。[源码谱系](r228/core-lineage) · [JDK 21 构建](r228/build-outcomes.log) · [DHCP 回归](r228/dhcp-regression.log) · [BIND 回归](r228/bind-regression.log) · [实装策略](r228/installed-dhcp-policy.log) · [制品配对](r228/paired-candidate.log)

R228 容器 `7049c1dc1e8c2cdb996f96b597714f5e2f6158dbe6acd85824bd820c2c4d42e0`，系统 Root `1048610:13083410`、writer Root `1048610:13085959`，接管号 `2510a3c4-48a1-47aa-9f35-272a123169e1`。三条独立 VLAN 为 232、233、234。为给该隔离现场的 BIND 保留 53 端口，只在 R228 运行时掩蔽 stock `dnsmasq.service`，正式专用 DHCP 和隔离上游照常运行。接管完成后，专用 DHCP Main 5571 异常退出，观察到 `MainPID=0`，随后 PID 1 自动启动 13392，`NRestarts` 从 0 到 1。客户端重新获得原 `192.0.2.111` 租约，实际两族 UDP、TCP DNS 转发通过。再由运维显式停专用 unit，连续五秒保持 inactive、Main 为 0 且无重启作业，按正式入口启动后 PID 13482，再次发出原租约。Core 10732、Agent 2741、NetworkManager 3759、BIND 5454 与原接管租约保持，原 provider 最后核证为 `CURRENT_CORE_VERIFIED`。两份 BIND vendor unit 与可执行文件在两个停机 Root 逐件同摘要，R228 沿用 R227 的 BIND 异常恢复结论。23 件 R228 原件通过关机后冷读。[正式接管](r228/handover.log) · [恢复与显式停机](r228/daemon-recovery.log) · [进程身份](r228/final-runtime.log) · [BIND 载荷对照](r228/bind-parity-while-parked.log) · [停机原件](r228/stopped-original-read.log)

## 制品、停放和剩余条件

| 正式制品 | SHA-256 |
| --- | --- |
| `kura_6.0.0+api2~git20261203171603.9351c97-1_arm64.deb` | `d0dcf615e808a00113fdd6ed9886eb501fce473121848dc5e0d54f102588c910` |
| `kura-management-agent_0.1.0~r225.f248c3c-1_arm64.deb` | `072007c6daf7e750a8c8f95a9d7513b8b5800ba6c2c3ac12698781687b38141a` |
| `kura-management-nm-observer_0.1.0~r225.f248c3c-1_all.deb` | `0a9b8cfb93953221da1e87d9a8b9a865b50d280cf2f01b76c8bd92ca1e08ea2f` |
| `kura-networking-3.0.0~git20261203170443.d8c651b-226_all.deb` | `c2cc6b506f30dff091416550ce32cd5861f96ecd043078fc9555255f55613739` |

两个隔离容器正常关机，退出 130、PID 0、无 OOM。R190 的容器、进程、StartedAt、原 Root 和 R21 的 Root、boot 保持，R21 是唯一运行的测试 VM。仅清理 R228 专用 Core 工作树 76 个可重建且无消费者的 `target` 目录。目录减少 1,461,992 KiB，清理窗口宿主可用空间增加 268,352 KiB。从 R227 建场至 R228 停放含构建的宿主可用空间净减少 2,674,088 KiB。 [R227 退出码](r227/exit-codes.tsv) · [R228 退出码](r228/exit-codes.tsv) · [R228 保护现场](r228/protected-after.log) · [空间清理](r228/cleanup-space.tsv)

受托模式下单个 DHCP/BIND 进程故障恢复在同一 Linux boot 已实证。真实跨 Linux boot 恢复、退役交还及其余网络组合继续核证。原始记录与出品保留在工作空间 `.management-restart-20261201/nm-lan-recovery-r227/` 和 `.management-restart-20261201/nm-lan-recovery-r228/`。本目录用 `shasum -a 256 -c SHA256SUMS` 冷核。
