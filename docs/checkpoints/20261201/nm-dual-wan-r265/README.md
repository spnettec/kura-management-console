# R264–R265 普通 NetworkManager 双栈主备 WAN 和原快照恢复

推进父项 #6，关联 #4 第 10 组和 #12。用当前正式 Core、Networking、Agent、GWT、Deployment 和 Wires实测双栈多 WAN。两族同时启用 NAT、按族及出口分别停用 NAT、原快照回滚，共成功 14 次 UDP 往返。完整父项仍为 **3/12**。受托 IPv4 多 WAN 和普通双栈单 WAN 沿用各自的原证据。[R128](../nm-native-nat-r128/README.md) · [R219](../network-packets-r219/README.md)

## R264 原失败保留

首个新 Debian 13.7 ARM64 容器 `c460d0693a4047d7a596935747b5d36d11f9f8f3e4e3d3c5e14783fe880481fa`，Root `1048735:13367691`。首次正式装机的包装器日期断言提前退出，实际包数据库干净。更正包装器后正式安装退出 0。夹具给 veth 发 udev 事件时 sysfs 只读，重启实际 NetworkManager 后三口均为 managed。随后正式 firewall 启动在 IPv4 forwarding 写入处因 `/proc/sys` 只读失败，原号 `2585113b-53f4-4243-b0ff-6c014a03e900` 已有 pending。隔离 `/proc/sys/net` 的挂载诊断后，单元正式入口报告原已派发步骤未决并拒绝继续。原号停放，冷读 pending SHA-256 `9b43ab5aa58a17b01fceea3ed7f554428693e35d02c38ca3929be4c98a7a203b` 匹配。[原错误与围栏](evidence/r264-firewall-original-fence.log) · [原件](evidence/r264-firewall-original-files.log) · [停机冷读](evidence/r264-cold-pending.sha256) · [退出码](evidence/r264-exit-codes.tsv)

## R265 当前制品与拓扑

新隔离 Debian 13.7 ARM64 容器 `90b9f6b10ae6b3a989ba58cacae981b023c3871f0f244208a96f28640a5d0fdf`，Root `1048735:13369808`，Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`，无外部网络或宿主挂载，私有 cgroup 和挂载传播。启动前只在自身挂载和网络命名空间内使 `/proc/sys/net` 可写，`/proc/sys` 仍为只读。首次包装器替换误改镜像摘要，Docker 在建场前拒绝，按原登记镜像摘要更正后成功。R265 重新使用新机器标识和新数据。[场景](evidence/r265-create-with-verified-pin.log) · [挂载](evidence/r265-private-net-sysctl.log)

Agent 先于 Core 正式安装，运行 profile 为 `native-nonroot-v1`，授权 READY、中心通道关闭。Core `b72be74ee2`，Debian API2 ARM64 SHA-256 `8a029dc64d16192916eb00c934730c3b4d7b4d51fc7258d64be405f6576ce9a3`。Networking `64909a7` 正式包 SHA-256 `114c3b5355fea218d6a18f2aebb1fa47cbe3b4492b13bd39dd13a34dc7cd466e`。Agent `45cedea` 正式 ARM64 包 SHA-256 `7730505ced3c2a4a87244f78b7471ea61415520ebb39b953687016533f968f7b`。GWT、Deployment 和 Wires 的提交、摘要与归档路径列于输入清单。复用已发行配对制品，六包共 265 份运行载荷逐件比对。[制品](evidence/input-pins.tsv) · [实装](evidence/r265-final-payload.log)

三个独立对端网络命名空间分别担当一 LAN 和两 WAN。Kura 正式网络 REST 配置三口和两族防火墙规则。只给测试目的地址在 NetworkManager 的两条 WAN profile 中加入优先级 100 和 200 的探测路由，系统与对端均无默认路由。测试流为新端口和独立负载，两个 WAN 均监听，另一个 WAN 必须实收零包。[端点](evidence/r265-network-fixture.log) · [路由](evidence/r265-exact-test-routes.log)

## 实际报文与原政策恢复

| 正式规则与出口 | IPv4 对端实见源地址 | IPv6 对端实见源地址 |
| --- | --- | --- |
| 双族 NAT，主 WAN | `198.51.100.1` | `2001:db8:265:2::1` |
| 双族 NAT，主口断开后备用 WAN | `198.51.100.65` | `2001:db8:265:3::1` |
| 双族 NAT，主 WAN 原 profile 恢复并收敛 | `198.51.100.1` | `2001:db8:265:2::1` |
| 分族 NAT，主 WAN 仅开启 IPv4 NAT | `198.51.100.1` | 原 LAN `2001:db8:265:1::10` |
| 分族 NAT，备用 WAN 仅开启 IPv6 NAT | 原 LAN `192.0.2.10` | `2001:db8:265:3::1` |
| 分族 NAT，主 WAN 恢复 | `198.51.100.1` | 原 LAN `2001:db8:265:1::10` |
| 正式原快照回滚后，主 WAN 双族 NAT | `198.51.100.1` | `2001:db8:265:2::1` |

IPv4、IPv6 内核转发与 MASQUERADE 规则逐条读回，十四个实际响应与原负载 SHA-256 一致。[双族规则](evidence/r265-policy-reviewed-nat.log) · [主用](evidence/r265-all-primary.log) · [备用](evidence/r265-all-backup.log) · [恢复](evidence/r265-all-recovered-after-address-ready.log) · [分族规则](evidence/r265-policy-mixed.log) · [分族主用](evidence/r265-mixed-primary.log) · [分族备用](evidence/r265-mixed-backup.log) · [分族恢复](evidence/r265-mixed-recovered.log)

夹具首次把两条 NAT 规则直接相连。正式 REST 返回 200，实际两族 NAT 均为空，端口配置已成功。核证读回后，只提交改用分号分隔的正确防火墙配置。保留错误输入被静默接受的现象，后续验证应检查畸形规则的拒绝和同批持久化。主口首次恢复时，显式激活与 Kura 对原连接重新激活重叠，调用退出 4。原 profile UUID 已成功恢复，但外加测试路由被重建过程清除。沿该 profile 恢复两个测试目的路由。首次 IPv6 流量早于出口源地址收敛，WAN 一度看见网关的另一地址。等待路由与实际源地址收敛后，新流复验通过。测试路由由夹具维护，验收范围为 Kura 实际防火墙转发和地址转换。[空规则读回](evidence/r265-initial-firewall-readback.log) · [合法提交](evidence/r265-firewall-reviewed-rest.log) · [原连接诊断](evidence/r265-primary-reactivation-diagnostic.log) · [首次 IPv6](evidence/r265-all-recovered.log) · [收敛](evidence/r265-primary-address-converged.log)

首次主备轮换前后快照清单、Main PID 3948 与 Agent PID 2699 的 InvocationID 字节一致。原快照 `1796339116463` 走真实 REST 回滚，HTTP 200，原摘要 `d51989d0931371a7c9bbbb38717a172eba30a78943bb3d25e797d3cc74ab7c0f` 保持。正式双族 NAT 恢复，按原 profile 重新设置测试目的路由后，两族实际报文通过。合法 JDK 21 Main 持写租约，恢复 HTTPS 返回 200。[轮换前](evidence/r265-snapshot-before-failover.log) · [轮换后](evidence/r265-snapshot-after-failover.log) · [回滚](evidence/r265-rollback-original-snapshot.log) · [已装规则](evidence/r265-rollback-restored-policy.log) · [恢复报文](evidence/r265-rollback-real-primary.log) · [Main](evidence/r265-final-main.log)

## 原件、空间和剩余验收

R265 正常关机，从停机容器冷读核证 50 份快照、NetworkManager profile、防火墙原件和机器身份。R264 原 pending、R208 停机现场、R190、R229 原进程及 R21 原 boot 均保持。R21 仍为唯一运行测试 VM。只清理 12 KiB 可重建 Python 缓存和 358 字节的临时脚本副本，清理窗口宿主可用减少 4 KiB。整轮包括两个新隔离容器的保留，宿主可用净减少 1,597,984 KiB。[冷读](evidence/r265-cold-material.log) · [保护点](evidence/r265-protected-after.log) · [R208 与 R229](evidence/r265-other-protected-state) · [测试 VM](evidence/r265-only-running-test-vm) · [空间](evidence/r265-cleanup.tsv)

受托模式的双栈多 WAN、其他报文、Wi-Fi、modem、unsupported 和新的 Linux boot、网络命名空间下的原历史合法恢复仍按冻结台账核证。R264 原待决只沿原围栏核定。去敏证据和命令退出码可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-dual-wan-r264/` 和 `.management-restart-20261201/nm-dual-wan-r265/`。[R265 退出码](evidence/r265-exit-codes.tsv)
