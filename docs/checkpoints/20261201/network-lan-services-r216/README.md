# R216 网络 REST 快照修复与 DHCP、双栈 DNS 冷恢复

2026-12-03。父项 #6 补齐当前普通模式下的 IPv4 DHCP、以太网 LAN DNS、VLAN IPv6 DNS 及同 Root 服务冷恢复。完整父项为 **3/12（#2、#10、#11）**。

## 原失败与修复

Debian 13.7 ARM64 systemd 容器 `5cf89a1d936824f6ebf0650f7906d7791254b9dc16d0261feb70cf276eadd9c9`，Root `1048610:13019953`。Docker 使用 `network none`，无宿主挂载和默认路由。三个独立的 peer 网络命名空间分别提供客户端 IPv4、VLAN 216 IPv6 和 DNS 上游。先装原正式 Agent，再装 Core 与四个 sibling。[现场身份](evidence/create.log) · [隔离链路](evidence/lan-fixture.log) · [原制品配对](evidence/original-artifact-lineage.tsv)

旧 Networking `017fe03` 的正式网络配置 PUT 带 `takeSnapshot=true`，HTTP 200 后 GET 可见 DHCP 和 DNS 已启用。快照 `1796310472198` 却与配置前的 `1796310432999` 逐字节相同。Main 重启后 GET 不再有原接口配置，NetworkManager 仍保留已经创建的连接。旧实现把配置提交到异步 Config Admin 后，另调 `snapshot()`，因此可能读到旧 provider 状态。接口回归在旧代码上复现了这两个分离调用。[原失败与摘要](evidence/context-before-new-write.log) · [失败回归](evidence/snapshot-regression-red.log)

Networking 提交 `8d846353930ca0334e97cc72d3c01f65b9d3c986` 将请求中的有效网络配置及快照标志一起交给 Core 的现有批量配置 API。Core 使用本次提交的配置生成快照。REST 模块 20 项、JDK 21 正式 Networking reactor 2260 项均通过。新 Debian 包为 `3.0.0~git20261203151340.8d84635-216`，架构字段为 `all`，SHA-256 为 `874eabaf4a073773a813b2921733cde18a60d6bfc70fc53da8e1c522ab5d3133`。在同一 ARM64 Root 核对版本递增，走原生解包、Main 保持停止、正式配置、合法 Main 启动。六包 265 份执行载荷与精确制品匹配，构建读取的四份 Core Maven JAR 与来宾实装 SHA-256 相同。[代码提交](evidence/networking-revision) · [构建](evidence/build-summary.txt) · [正式换版](evidence/formal-networking-upgrade.log) · [实装载荷](evidence/installed-payloads.tsv) · [缓存核对](evidence/core-build-cache-pair.log)

## 运行验收

| 条件 | 结果 |
| --- | --- |
| 一次提交网络、IPv4 和 IPv6 防火墙配置及快照 | 正式 HTTPS PUT 返回 200，生成新快照 `1796310927806`。实际服务应用后，新 DHCP 池为 `192.0.2.110–115`，BIND 仅监听 `192.0.2.1:53` 和 `[2001:db8:216::1]:53`。规则限于对应的两条 LAN。[HTTP](evidence/successor-combined-update.log) · [快照](evidence/successor-snapshots.log) · [生效状态](evidence/candidate-services.log) |
| 实际租约和双栈 DNS | IPv4 客户端从专用 dnsmasq 得到 `192.0.2.113`，租期 3600 秒，网关和 DNS 均为 `192.0.2.1`。IPv4 A 和 VLAN IPv6 AAAA 各通过 UDP、TCP 两次查询，四次查询都由 BIND 经隔离 WAN 发往独立上游并取得预期答复。[租约和请求](evidence/candidate-packets.log) |
| 同 Root 服务冷恢复 | 停止 Kura、DHCP 和 BIND 并核对三个 MainPID 归零，仅启动 Kura 后三项服务换代。冷 GET 与原提交的 31 项网络字段及五条防火墙规则匹配。新快照与其他原快照文件字节不变。再次取得同一租约，四次新 DNS 查询通过。合法 Main 的 UID、写租约、NoNewPrivileges 和恢复 HTTPS 一并核对。[停启](evidence/cold-services.log) · [合法 Main](evidence/main-cold.log) · [冷读](evidence/cold-rest-confirmed.log) · [冷启报文](evidence/cold-packets.log) · [快照](evidence/cold-snapshots.log) |
| 正式禁用 | 正式 HTTPS PUT 返回 200。专用 DHCP 和 BIND 进程、监听均退出。新 DHCP 请求无租约，两族 DNS 查询被拒，上游无该批转发。[禁用](evidence/successor-disable.log) · [负向验证](evidence/disabled-services.log) |

旧包夹具首启缺少基础防火墙链，使用正式 Networking `firewall.service` 初始化。Docker 挂载阻止 NetworkManager 更新 `resolv.conf`，仅卸载本容器内的私有挂载。夹具额外放行本地回环以完成首次启动。LAN 业务端口由正式 API 发布。旧 NAT 关闭时，DHCP 发出了旧池租约且未附 DNS 和网关，按 NAT 关闭的真实行为保留。新正式请求启用 NAT 选项，本轮核证的是租约、DNS 和规则持久性。[初始诊断与复验](evidence/fixture-converge.log) · [回环准备](evidence/loopback-bootstrap.log) · [旧租约](evidence/old-package-packets.log)

IPv4 防火墙的 PUT 后首个 GET 曾读到旧值，随后实际报文、冷读和内核规则证实提交已生效。冷 GET 省略了部分未提交的 provider 默认属性，本轮逐项对照提交字段和生效配置。#6 仍待补故障恢复模式的 DHCP/DNS、受托 VLAN、其他双栈及 NAT/multi-WAN 场景、Wi-Fi、modem、分片、unsupported 和原历史的组合。[原父项台账](../current-parent-audit.md)

两类服务各四组原 intent、result 和 delivered 均通过关联摘要验证。正常停放后冷读 33 份快照、actor 记录及租约原件。R190 与 R21 的原身份前后一致，未增开测试 VM。清理本轮专用 worktree 的 12 个可重建 target，目录减少 47196 KiB，清理窗口宿主可用空间增加 9896 KiB，整轮宿主净减少 558192 KiB。保留正式包、原 Root 与回执。[原号回执](evidence/actor-journals.log) · [冷读](evidence/cold-originals.log) · [关机](evidence/shutdown.txt) · [原现场](evidence/protected-after) · [清理](evidence/cleanup-build.log) · [退出码](evidence/exit-codes.tsv)
