# R225–R226 · 接管期间的 IPv4 DHCP 与双栈 DNS

2026-12-04。推进父项 #5、#6，关联正式发行 #12。R226 在 Debian 13.7 ARM64 上完成真实 VLAN LAN/WAN 预检、双围栏、原防火墙规则接管、Core 停服和原号启动。IPv4 DHCP 及双栈 DNS 在停服期间和接管提交后均完成实际收发。完整父项仍为 **3/12（#2、#10、#11）**。[父项台账](../current-parent-audit.md)

## R225 · 设备身份拒绝的原件

R225 容器 `20713a6ac1cac98855c5122d7055f144022c629d425d6fb9140c62a719faec6f`，Root `1048610:13072286`。普通模式的 DHCP 和双栈 DNS 已实际发租约及转发。正式接管预检返回 `CONFLICT`。配置声明 Ethernet 的两条接口在 NetworkManager D-Bus 实际是已管理 veth（类型 20），原 VLAN 为类型 11。全程未生成接管计划、接管号或围栏。[原拒绝](r225/refused-preparation-state.log) · [实际设备类型](r225/cm-versus-nm-device-type.log) · [原报文](r225/baseline-packets.log)

Agent `f248c3cd0e4f98c7a3245e7b6fe47dc8de6e5de0` 将原接管预检的安全拒绝明细写入本机 journal，调用方沿用稳定错误码。用同一个 R225 Root 及原维护号 `7e0088eb-aba8-474b-abc2-2beac5848a8b` 正式配对安装。第一次暂存的包属主为宿主 UID，未进入维护；按原入口核对并修正属主后，由两只材料 socket 尚未停止的检查拒绝。停用并排空后沿原号完成 `UNKNOWN → APPLIED`，维护在 Core 和 Agent 已停时结算。新进程记录拒绝细类 `managed CM role differs from the actual adopted backend device`。原 DHCP、BIND、NetworkManager 运行代及原快照、typed 操作历史在维护期间保持。R225 正常停放，17 件原件冷读。[正式维护](r225/diagnostic-material-resume.log) · [本机拒绝](r225/settled-rejection-detail.log) · [停机原件](r225/stopped-original-read.log)

## R226 · 修复 IPv4 VLAN DNS 的入口遗漏

R226 容器 `aa560cbb0efce6925f5311a273e5abedd741d48b3063506a697f2692d323a745`，系统 Root `1048610:13075722`、writer Root `1048610:13078861`。使用独立的三条 VLAN，IPv4 LAN 为 227，IPv6 LAN 为 226，上游 WAN 为 228。三条接口的 Kura 声明及 NetworkManager 实际类型均为 VLAN。Docker 网络为 `none`，无宿主挂载，无默认路由，DNS 上游运行在独立内部命名空间。正式 HTTPS 配置保存原快照。首次 REST 返回后设备仍在生成，实际类型核对等设备出现后通过。[现场](r226/create.log) · [类型](r226/device-types-settled.log) · [发行输入](r226/input-pins.tsv)

旧正式 Networking 在 IPv4 VLAN 上已经启用 DHCP 配置并下发 DNS 地址，BIND 实际只有 IPv6 监听。IPv4 DNS 的 LAN 筛选涵盖 Ethernet、Wi-Fi 和 Modem，漏掉了 DHCP 已支持的 VLAN。Networking `d8c651b` 将 VLAN 纳入共享的 DNS LAN 类型判断，保留 DHCP 启用、下发 DNS 和 LAN 角色门禁。现有双栈用例分别以 Wi-Fi、VLAN 核对 IPv4 监听网段，旧源码只在 VLAN 项失败。新版本 JDK 21 reactor 共 2,276 项通过，DNS 模块定向覆盖 17 项。四份 Core Maven 输入逐件与来宾实装摘要匹配。[旧监听](r226/baseline-active.log) · [失败回归](r226/dns-vlan-red.log) · [通过回归](r226/networking-build.log) · [输入摘要](r226/core-cache-pair.log)

在同 Root 以正式 `dpkg --unpack` 和 `dpkg --configure` 从 `3.0.0~git20261203151340.8d84635-216` 升至 `3.0.0~git20261203170443.d8c651b-226`，解包后 Main 仍停，续配后 Main `4341 → 6921`、HTTPS 302、三份旧快照匹配。十份 Networking JAR 及实际安装的 `DnsServerMonitor.class` 核对通过。首次后继监听探针只等待已有 IPv6 监听便退出，记录真实失败，按两个监听均就绪的条件复验通过。整个过程中在 R226 只提交一次网络配置。[正式换版](r226/official-networking-successor.log) · [监听收敛](r226/successor-listeners-settled.log)

## 接管业务和原号连续性

接管号 `7508a568-ac47-437c-8e5b-c9c64e616dbd`。保留原规则总数 163，120 条原规则转为带原接管号的规则。正式阶段依次到达 `FENCED`、`STOPPED`、`FILES_PUBLISHED`、`STARTED`、`STARTUP_VERIFIED`、`COMMITTED`。停止旧 Main 后实际 Main PID 为 0，仍收到 DHCP 和 DNS。后继 Main 13249 通过实际规则启动门禁、恢复 HTTPS 及原 writer 租约校验，原 provider 由正式 broker 读到 `CURRENT_CORE_VERIFIED`。DHCP、BIND、NetworkManager 的 PID 在接管前、Core 停服中和接管后分别保持 5668、7580、3641，非 root Agent 保持 PID 2741。[正式接管](r226/commission.log) · [停服及原号启动](r226/handover-with-packets.log) · [运行身份](r226/startup-gate-and-site.log) · [合法 Main](r226/approved-owner.log)

每一阶段都有真实 DHCPACK `192.0.2.111`，网关和 DNS 为 `192.0.2.1`，租期 3600 秒。IPv4 A 和 IPv6 AAAA 分别经 UDP 和 TCP 获得预期内容，每阶段四个独立查询都由 BIND 递送到隔离上游。一个 DHCP 和三个 BIND 原操作的 intent、result、delivered 在接管前后逐件同摘要。三份原快照、两道围栏、导入策略、租约、DHCP 配置及安装载荷等共 25 份停机原件匹配。[接管前报文](r226/baseline-packets.log) · [接管后报文](r226/approved-packets.log) · [原 actor 回执](r226/approved-history.log) · [冷读原件](r226/stopped-original-read.log)

## 正式出品及剩余条件

| 制品 | SHA-256 |
| --- | --- |
| `kura-management-agent_0.1.0~r225.f248c3c-1_arm64.deb` | `072007c6daf7e750a8c8f95a9d7513b8b5800ba6c2c3ac12698781687b38141a` |
| `kura-management-nm-observer_0.1.0~r225.f248c3c-1_all.deb` | `0a9b8cfb93953221da1e87d9a8b9a865b50d280cf2f01b76c8bd92ca1e08ea2f` |
| `kura-networking-3.0.0~git20261203170443.d8c651b-226_all.deb` | `c2cc6b506f30dff091416550ce32cd5861f96ecd043078fc9555255f55613739` |

两个隔离容器均已正常关机，R190 原进程、Root 与 StartedAt，R21 原 Root 与 boot 保持。R21 仍为唯一运行的测试 VM。仅清理 R226 专用 worktree 可重建、无进程消费者的 Maven target。目录减少 57,580 KiB，清理窗口宿主可用空间增加 39,356 KiB，包含两套来宾的整轮宿主可用空间净减少 1,790,372 KiB。原始记录和制品保留在工作空间 `.management-restart-20261201/nm-delegated-lan-r225/` 和 `.management-restart-20261201/nm-delegated-lan-r226/`。 [R225 退出码](r225/exit-codes.tsv) · [R226 退出码](r226/exit-codes.tsv) · [保护现场](r226/protected-after.log) · [清理](r226/cleanup-space.tsv)

本轮通过的是同一 Linux boot 内，Core 停启及正式接管时 IPv4 DHCP、双栈 DNS 和原回执的连续性。受托模式下 DHCP/BIND 服务自身故障及重启恢复、实际跨 Linux boot、退役交还和其他网络矩阵继续按原台账核证。使用 `shasum -a 256 -c SHA256SUMS` 冷核本目录。
