# R215 实装 NetworkManager 双栈 VLAN、冷恢复与原快照回滚

2026-12-03。父项 #6 补齐普通模式下 VLAN 的创建、双栈地址换配、同 Root 重建、正式禁用和原配置历史回滚。完整父项仍为 **3/12（#2、#10、#11）**。

## 现场与正式制品

新 Debian 13.7 ARM64 systemd 容器 `44f950e1507c0dc7ed7eacbddf311d5a0dc3c1fd545771bbf3ff7e781b2156d7`，Root `1048610:13016457`。Docker 网络为 `none`，无宿主挂载，cgroup namespace 独立。测试端口仅在夹具内使用。独立 peer 网络命名空间连接 veth，VLAN 标签为 215，两侧没有默认路由。[创建身份](evidence/create.log) · [链路准备](evidence/init-network.log)

复用已登记的正式 Debian 包，Core 为 `3fc651dd0d`，Agent 为 `30d02f5`，Networking 为 `017fe03`。先装 `native-nonroot-v1` Agent，再装 Core、Networking、GWT、Deployment 和 Wires。逐件核对六包 Git 提交、外层 SHA-256、实装版本和 265 份执行载荷。Agent 为 READY 且远程通道关闭。NetworkManager 实际版本为 1.52.1。[制品提交与 SHA-256](evidence/artifact-lineage.tsv) · [配置回执](evidence/installation.txt) · [实装载荷](evidence/installed-payloads.tsv)

## 正式网络与历史验收

配置经本机实际 Kura HTTPS 的授权会话、XSRF 和网络 ConfigurationService 写入。始终比对原 TLS 公钥及实际 Java Main 的监听归属。NetworkManager 审计记录的写者是 Kura Main 的 UID 993。报文在 peer 的父 veth 上被动捕获，分别核对 802.1Q tag 215、双栈源和目的地址、ICMP 请求及应答。[Kura 与 NetworkManager 双侧日志](evidence/final-read.log) · [捕获脚本](evidence/tagged-icmp-capture.py)

| 条件 | 结果 |
| --- | --- |
| 正式创建 | 网络 PUT 和 GET 均为 200。NetworkManager 创建 VLAN 215，地址为 `192.0.2.10/24` 与 `2001:db8:215::10/64`。两族各 3/3 ping，捕获四类带标签报文。[HTTP](evidence/vlan-create.log) · [报文](evidence/tagged-initial-retry.log) |
| 正式换配 | 同一个连接 UUID `fdb7c010-0411-44b1-89c1-1d75ceb22d15` 改用 `.11` 与 `::11`。NetworkManager 记录原连接的两族地址更新。两族各 3/3 ping，捕获四类带标签报文。[HTTP](evidence/vlan-change.log) · [报文](evidence/tagged-changed.log) |
| 同 Root 冷恢复 | 停止 Kura 和 NetworkManager，确认 MainPID 均为 0 并移除运行态 VLAN 接口。服务启动后 ifindex 从 3 换为 4，主进程换代，原连接 UUID、两族地址和四份快照的字节保持。Kura Main 恢复非 root、NoNewPrivileges 及原写者租约，Recovery HTTPS 200。两族各 3/3 ping，捕获四类带标签报文。[停启](evidence/cold-rebuild.log) · [合法 Main](evidence/main-cold.log) · [接口及报文](evidence/tagged-cold.log) · [快照](evidence/snapshot-cold.log) |
| 正式禁用 | 网络 PUT 和 GET 均为 200，两族状态均为 Disabled。NetworkManager 删除原连接，VLAN 设备消失，peer 对两个原地址的 ping 各退出 1。[HTTP](evidence/vlan-disable.log) · [设备与负向报文](evidence/tagged-disabled.log) |
| 原快照回滚 | 正式列表和按原 ID `1796309990758` 回滚均为 200。恢复初次下发的两个地址，NetworkManager 新建连接 `25962175-d505-4f48-a911-dc6b99e68a58`。两族各 3/3 ping，捕获四类带标签报文。原快照摘要保持。[HTTP](evidence/vlan-rollback.log) · [报文](evidence/tagged-rollback.log) · [快照](evidence/snapshot-after-rollback.log) |

## 失败、原件和剩余条件

首启 API 返回 200 但仅有 PID。Equinox 报告容器的 `/tmp` 为 noexec，JFFI 无法加载 native stub。调整本容器的 tmpfs 选项后 Main 加载正常。父 veth 另被 NM 因 udev 未初始化标为 unmanaged，原因码为 71。使用 APT 验签的同版 Debian udev 工具启动独立测试 daemon，只触发此 veth，待实际 udev 数据库就绪后正式启用该父接口。初期 Kura TLS 已就绪而 GWT 仍返回 404，随后正式端点上线。首次报文观察器因 nmcli 的冒号转义退出 1，关闭输出转义后复验通过。本轮产品源码无变更。[JFFI 诊断](evidence/fixture-resume.log) · [udev 制品](evidence/udev-dependency.log) · [父接口复验](evidence/parent-up.log) · [全部退出码](evidence/exit-codes.tsv)

各场景使用普通 NetworkManager VLAN。正式日志另有防火墙模型尚未初始化的警告，NAT 未请求，报文结果只计 VLAN。#6 仍缺受托 broker 的 VLAN 接管和恢复、更多普通与 recovery 模式的双栈/NAT/multi-WAN 组合、DHCP、DNS、Wi-Fi、modem、分片、unsupported，以及原围栏下的跨 boot、历史和再次接管组合。[原父项台账](../current-parent-audit.md)

R215 经来宾 `systemctl poweroff` 达到 systemd `poweroff.target`，停放命令退出 0。Docker 进程退出码记录为 130。从停止的容器冷读六份快照和一份 NetworkManager 配置，七份 SHA-256 均匹配。R190 的容器 ID、PID、Root 与 R21 的 Root、原 boot 前后一致，未增开 VM。[关机日志](evidence/shutdown.txt) · [停机冷读](evidence/cold-originals.log) · [保留现场](evidence/protected-after)

来宾关机卸载 `/tmp`，消除 251064 KiB 临时 Debian 包副本。宿主工作空间目录无手工删除，宿主可用空间从 124481220 KiB 变为 123598616 KiB，整轮净减少 882604 KiB。保留原 Root、`/srv/yofc-r215/packages` 下的制品和冷读原件。[来宾计量](evidence/final-clean-audit.log) · [宿主起点](evidence/host-before.tsv) · [宿主终点](evidence/host-after.tsv)
