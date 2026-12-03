# R217/R218 缺钥恢复期间的网络连续性和原号启动门禁

2026-12-03。补父项 #1 的单钥正式恢复启动门禁和 #6 的故障恢复期间 DHCP、IPv4 DNS、VLAN IPv6 DNS。完整父项仍为 **3/12（#2、#10、#11）**。两个场景使用各自独立的 Debian 13.7 ARM64 systemd 容器，无宿主挂载及默认路由，保持一台测试 VM 上限。正式 Agent 先安装，使用 `native-nonroot-v1`，远程通道保持关闭。

## R217 原现场

容器 `c6235ca896578bc8cfe9ad3e777fd04a5beca3044a7daa41c64e5e2ea39159c7`，Root `1048610:13024411`。使用 Core `3fc651dd0d` 和 Networking `8d84635`。停止 Main 并暂存这台夹具自己的测试钥后，普通启动在 PID 1 凭据加载阶段以 `243/CREDENTIALS` 退出，PID 1 排入自动重启。9443 恢复服务按原号 `24c6151b-ee8d-4204-80c6-1a9df347e010` 恢复原钥。随后 Main 在独立启动请求提交前自行上线。原请求未提交，两个启动台账均无该启动条目，恢复 receiver 原标记仍 pending。[现场](r217/create.log) · [PID 1 失败与排队](r217/pid1-original.log) · [原恢复](r217/recovery-original.log) · [原启动台账](r217/unexpected-original-state.log)

缺钥期间原 DHCP 租约、双栈 DNS 实际请求和应答继续通过。R217 正常停放，原恢复状态不补写，七份原件按停机前摘要冷核一致。[缺钥报文](r217/outage-packets.log) · [原停机冷读](r217/stopped-original-read.log)

## R218 正式修复

Core `fb984b71cc4e7aa95da4f9612cf1b2699f8a9e31` 在 PID 1 装载凭据前核对原钥路径。Root 对通过恢复接口实际恢复的当前材料，按已认证的 sender、原操作和固定启动台账核验原号启动授权。凭据准入和运行期写租约共用该核验。旧版本的回归复现缺失原号门禁，修复后定向回归 77 项通过，macOS 跳过两项 Linux socket 专用用例。JDK 21 的构建支持、Core reactor 和正式 ARM64 打包均退出 0。[提交](r218/core-revision) · [旧实现回归](r218/original-signed-gate-red.log) · [启动回归](r218/signed-start-admission-regression.log) · [受控启动回归](r218/recovery-start-regression.log) · [维护回归](r218/unit-assets-regression.log) · [构建](r218/build-summary.txt)

正式 Core `6.0.0+api2~git20261203153035.fb984b7-1`，SHA-256 `b3f805b32c4b0a003c7aff8bc4bd4f4d654180a6e3b0663227520f9178ca1843`。独立容器 `de0a701ec7f6c1e51e38ff9c85964fcebbdd8742cad7af9c71987a67d577dc8d`，Root `1048610:13027789`。六包 265 份执行载荷匹配，实际 systemd unit 和 Root Python 执行文件也与正式归档逐字节一致。首次核对误用了运行路径作为归档成员路径，随后按正式包的版本化路径核对通过。[配对制品](r218/stage.log) · [实装载荷](r218/installed-payloads.tsv) · [实际启动载荷](r218/installed-boot-source-confirmed.log) · [退出码](r218/exit-codes.tsv)

| 验收条件 | R218 实测 |
| --- | --- |
| 缺钥后普通启动 | PID 1 断言拒绝，超过原 5 秒重试间隔后 MainPID 和重启计数仍为 0，9443 可读原指纹，443 无监听。[断言](r218/key-missing-assertion.log) · [恢复状态](r218/inspect-outage.log) |
| 确认缺钥和恢复后的网络连续 | 缺钥时以及原钥已恢复、Main 尚未显式启动时，分别取得原 DHCP 租约 `192.0.2.115`，IPv4 A、VLAN 218 IPv6 AAAA 的 UDP/TCP 查询均到达独立上游并返回预期值。原 NetworkManager、dnsmasq、named 和非 root Agent 的 PID、InvocationID、启动 ticks 一致。原规则、三份连接和九份已有 actor 回执保持。[缺钥报文](r218/outage-packets.log) · [原号恢复](r218/recovery-original.log) · [启动前报文](r218/before-start-packets.log) |
| 验证需原号启动授权 | 恢复号 `7e15a630-cbd7-4c4d-87dd-b739742fce00` 的实际原钥已恢复，凭据准入和写租约都返回 `RECOVERY_START_REQUIRED`，Main 保持 inactive。[原号拒绝](r218/require-original-start.log) · [显式启动前](r218/hold-before-explicit-start.log) |
| 独立显式启动、业务回读与确认 | 启动号 `43816709-20f0-42c1-8bc1-4e937deefff1` 绑定原恢复号。Root 返回 `SYSTEMD_JOB_ACCEPTED`，随后独立核证合法非 root Main、原写者租约及恢复 HTTPS。31 项网络提交字段及两族防火墙原范围回读匹配。原加密快照 `1796311948763` 字节相同，四个网络进程的运行代保持，DHCP 与四条新 DNS 查询通过。正式完成请求清除 pending，保留原启动回执。[原启动](r218/recovery-start.log) · [合法 Main](r218/legitimate-main.log) · [原配置](r218/restored-network-config.log) · [恢复后报文](r218/post-recovery-packets.log) · [完成](r218/recovery-complete.log) |

两场景正常关机，R217 七份和 R218 二十一份快照及回执停机 SHA-256 匹配。R190 与 R21 原身份前后相同，R21 仍为唯一运行的测试 VM。清理只涉及本轮专用 Core 构建的 76 个可重建 target，目录减少 1462468 KiB，清理窗口宿主可用空间增加 270868 KiB，整轮宿主净减少 3024676 KiB。正式包、原 Root、原回执和加密备份均保留。[R218 冷读](r218/stopped-candidate-read.log) · [关机](r218/shutdown.txt) · [保护现场](r218/protected-after) · [清理](r218/cleanup-build.log)

#6 仍需核证受托 VLAN、DHCP/DNS 的其他恢复及接管组合、双栈和 NAT/multi-WAN 余项、Wi-Fi、modem、分片、unsupported 以及原围栏下跨 boot 和网络命名空间重建。#1 的多代材料、provider 和中断矩阵继续按原台账核证。[父项台账](../current-parent-audit.md)
