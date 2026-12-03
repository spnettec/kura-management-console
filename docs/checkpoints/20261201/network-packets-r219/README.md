# R219 · 正式双栈转发、NAT、分片及原快照回滚

2026-12-03。父项 #6 的普通 NetworkManager 模式，实测一 LAN、一 WAN 的 IPv4 和 IPv6 报文。使用独立 Debian 13.7 ARM64 systemd 容器 `869f2fd434571d22c165dfd39c6ddafd9dd6dc9ce5c6cdebd09209a1231da97c`，Root `1048610:13030982`，容器无宿主挂载、无 Docker 网络，端点都在本夹具的网络命名空间。两端 veth MTU 为 1280，只测试 UDP。安装原正式六包，Agent 先于 Core 安装，profile 为 `native-nonroot-v1`，本地常驻且中心通道关闭。首次会话和冷启后均核证 Kura 正式 HTTPS，冷启后的 Java Main PID 为 6366、UID 为 993，原写租约和 9443 接口就绪。[场景](evidence/create.log) · [安装](evidence/install.log) · [纳管接口](evidence/fixture.log) · [合法 Main](evidence/legal-main-cold.log)

## 报文与原数据

| 验收条件 | 实测结果 |
| --- | --- |
| 普通双栈转发 | 正式网络配置 HTTPS PUT 和回读均为 200，内核两族 FORWARD 相关规则生效，两条 NAT 专用链均只有 RETURN。两族 96 和 2440 字节数据报实际到达 WAN 监听端并回显，SHA-256 一致。WAN 看到原 LAN 源地址 `192.0.2.10` 和 `2001:db8:219:1::10`。[配置](evidence/plain-policy.log) · [端点实收和 WAN 分片](evidence/plain-packets.log) · [内核计数](evidence/plain-baseline-read.log) |
| 同一拓扑启用双栈 NAT | 正式 PUT 和回读均为 200，实际两族 MASQUERADE 规则仅匹配测试地址、出口和 UDP。WAN 应用见到出口源地址 `198.51.100.1` 和 `2001:db8:219:2::1`，两种长度往返内容一致。WAN 抓到两族完整的首片和尾片，同族偏移与 ID 对应，长度均在 MTU 内。LAN 与 WAN 端点每族各增加两次分片创建、一次成功分片和一次成功重组。[配置](evidence/masq-policy.log) · [实际规则](evidence/masq-active-confirmed.log) · [端点实收、WAN 分片和内核计数](evidence/masq-packets.log) |
| 原 Root 链路重建和冷启 | 停 Core 与 NetworkManager，原两个 peer 命名空间保留，只重建夹具 veth。网关侧 ifindex 分别由 2、3 变为 4、5，MAC 随之变化。NetworkManager 恢复两个原 profile UUID 与地址。两族 NAT 内核 handle `26` 保持。合法 Main 以新 PID 启动，原快照清单逐字节相同，四条新流及首尾分片再次通过。[链路重建](evidence/cold-rebuild.log) · [报文](evidence/cold-masq-packets.log) · [原快照](evidence/snapshot-cold.log) |
| 撤回和同一次原快照回滚 | 正式撤回后两族转发和 NAT 专用链只剩 RETURN，两条新测试流未抵达已监听的 WAN 端。正式快照入口提交原号 `1796312463767` 一次并返回 200。两族 MASQUERADE 的新内核 handle 均为 `27`。确认原 NetworkManager profile 恢复 connected 且正常附着 IPv6 地址后，再用新端口验证，两族两种长度全部往返，WAN 各自看到 NAT 地址与完整分片。原快照 SHA-256 保持。[撤回](evidence/withdraw-packets.log) · [正式回滚](evidence/restore-original-masq.log) · [链路收敛](evidence/restore-link-convergence.log) · [原规则及快照](evidence/final-policy.log) · [恢复后的报文](evidence/restored-converged-packets.log) |

前两次报文观察退出 1，LAN 发送侧被动抓包未提供可配对的两族分片；当时实际套接字已完成所有往返，WAN 采集提供完整分片，双方内核计数也指向成功分片与重组。后续观察保留 LAN 首片作辅助，使用 WAN 同族同 ID 的首尾片、端点数据及内核计数验收。首次查询两接口时 `nmcli` 参数错误退出 2，逐接口回读通过。首次快照回滚后立即探测时 IPv4 通过、IPv6 短包超时；该窗口日志记录了 NetworkManager 对两个原连接的异步重新激活。待连接收敛后的观察退出 0，沿原回滚结果执行。各失败与回读均保留原输出。[首次接口读回](evidence/masq-active-sets.log) · [收敛前探测](evidence/restored-masq-packets.log) · [全部退出码](evidence/exit-codes.tsv)

## 制品、现场和剩余范围

Core `fb984b71cc4e7aa95da4f9612cf1b2699f8a9e31`，Debian 版本 `6.0.0+api2~git20261203153035.fb984b7-1`，SHA-256 `b3f805b32c4b0a003c7aff8bc4bd4f4d654180a6e3b0663227520f9178ca1843`。Networking `8d846353930ca0334e97cc72d3c01f65b9d3c986`，Debian 版本 `3.0.0~git20261203151340.8d84635-216`，SHA-256 `874eabaf4a073773a813b2921733cde18a60d6bfc70fc53da8e1c522ab5d3133`。沿用登记制品，未重建。六包提交、路径和 SHA-256 附表可查。冷启与回滚后再次核对实际安装路径，265 件执行载荷均与归档匹配。[全部制品](evidence/stage.log) · [实装载荷](evidence/final-payload.log)

R219 正常 poweroff，Docker 退出 130、PID 为 0、无 OOM。停机冷核六份快照及 52 份防火墙发布、启动恢复和规则文件，58 份均匹配登记摘要。R190 原容器、PID、启动时间、Root 保持，R21 原虚拟机、Root 和 boot 保持，仍为唯一运行的测试 VM。没有手工删除宿主目录，关机释放来宾 tmpfs 的 251064 KiB 下载暂存。宿主可用空间在停放窗口减少 84 KiB，整轮净减少 813824 KiB。正式制品、已停止的 Root 及原始日志保留在工作空间 `.management-restart-20261201/network-packets-r219/`。[停机](evidence/parked-state.log) · [保留原件](evidence/stopped-original-read.log) · [保护现场](evidence/protected-after) · [空间记录](evidence/space.tsv)

父项仍为 **3/12（#2、#10、#11）**。#6 下一步核证受托 broker 的 VLAN 接管与恢复，再推进 DHCP/DNS 的其他恢复及接管组合、双栈 NAT 与多 WAN 的剩余组合，以及 Wi-Fi、modem、其余报文、unsupported 和跨 boot、命名空间重建的合成矩阵。真实 NM/cloud-init 和物理硬件沿原外部延期口径。[父项台账](../current-parent-audit.md)
