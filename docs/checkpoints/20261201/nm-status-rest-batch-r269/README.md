# R269 正式网络 REST 拒绝 NetworkManager 无法应用的接口状态、地址方式与 VLAN 值

推进父项 #6，关联 #4 第 4/10 组和 #12。继 R266（NAT 规则）、R267（开放端口与端口转发）、R268（地址/网关/前缀/MTU）之后，本轮覆盖 `NetworkConfigurationService` 其余由 NM 转换器严格解析的属性。源码核对表明 Config Admin 写入路径的 metatype 校验对受管组件取不到 OCD（`// FIXME: why the returned ocd is always null?`），自配置组件亦未校验，因此未知状态名、非法地址方式与越界 VLAN 同样会被 REST 200 接受、持久化，再由异步 NM 写入丢弃。kura-networking `9a5aa22` 按转换器的真实接受面校验，正式 ARM64 包同 Root 保留升级后实测未知 IPv4 状态名与非法 IPv6 地址方式均返回 400 且整批零写入，合法地址方式 200 并在 NetworkManager 生效。完整父项仍为 **3/12**。[R268](../nm-interface-rest-batch-r268/README.md)

## 接受面与修复

`KuraIpStatus.fromString` 只识别 `netIPv4Status{Disabled,Unmanaged,L2Only,EnabledLAN,EnabledWAN}` 与对应的 `netIPv6Status*` 五个名称，其余映射为 UNKNOWN 并在 `buildIpv4Settings` 抛 `IllegalArgumentException`；`KuraIp6ConfigurationMethod.fromString` 只接受 `netIPv6Method{Auto,Dhcp,Manual,Shared}`（Dhcp 已弃用但按 Auto 处理），其余抛异常；`buildVlanSettings` 把 `vlan.parent` 原样、`vlan.id` 按整数交给 NM。修复在 R268 的按键名校验上增加：`ip4.status`/`ip6.status` 必须是各自家族的五个名称之一，`ip6.address.method` 必须是四个名称之一，`vlan.id` 为 0–4094 的整数，`vlan.parent` 为非空接口名。错误文本列出全部合法值。新增 9 个畸形值用例（含跨家族状态名、空状态、空父接口）与合法值用例（含 VLAN 100/eth0），provider 模块 51 项、正式构建 2,292 项测试 0 失败。[正式构建测试汇总](evidence/r269-formal-tests-summary.tsv) · [提交谱系](evidence/r269-networking-lineage) · [构建命令](evidence/r269-build.command)

## 同一 Root 的正式保留升级

新隔离 Debian 13.7 ARM64 容器 `7d0f41ed19107768a7ee975a46cb976f1aee2bac47d6573578e905aeb2b7c1f6`，六包来源沿用输入清单（原 Networking `64909a7`）。`9a5aa22` 以限定符 `20261204141233` 正式构建 `kura-networking-3.0.0~git20261204141233.9a5aa22-269_all.deb`（SHA-256 `7eaf01b13495ac75a17e5b7b425453b55841d2946f0d5757f09dd779d64cc806`）。升级序列同前：停 Main → unpack 门禁 → configure → audit 为空、Root/boot 不变、NM 与 Agent 进程代不变、原快照与 NM profile 不变 → 实装 JAR SHA-256 `1b719174fcb34a07e7908ba959095b6e0aa044393f02b62718ff4ce5aa799861`，`NetworkConfigurationRestService.class` SHA-256 `7b37ebb2ef993447e59a061acbfc8e0f09569eb3b249ba54dbeca45d6e371f67`，Bundle-Version `3.0.0.20261204141233` → 启动 Main。GWT 探针第四次先 404 后 302；合法 Main 为 UID 993、`CapEff=0x400`、`NoNewPrivs=1`、持写租约。[输入清单](evidence/input-pins.tsv) · [建场](evidence/r269-create.log) · [现场核对](evidence/r269-successor-site.log) · [实装载荷](evidence/r269-actual-artifacts.log) · [生效 provider](evidence/r269-effective-provider.log) · [会话](evidence/r269-successor-session.log) · [Main](evidence/r269-successor-main.log)

## 正式 REST 实测

三份批次都带 `takeSnapshot: true`，基于原配置只改 LAN 的一个属性。

| 批次 | 提交值 | 实际结果 |
| --- | --- | --- |
| `reject-status-v4` | `…lan.config.ip4.status` = `netIPv4StatusBogus` | **400** `Malformed network value for net.interface.y269lan.config.ip4.status: expected one of [netIPv4StatusDisabled, netIPv4StatusEnabledLAN, netIPv4StatusEnabledWAN, netIPv4StatusL2Only, netIPv4StatusUnmanaged]` |
| `reject-method-v6` | `…lan.config.ip6.address.method` = `netIPv6MethodStatic` | **400** `…expected one of [netIPv6MethodAuto, netIPv6MethodDhcp, netIPv6MethodManual, netIPv6MethodShared]` |
| `admitted-method-v6` | `…ip6.address.method` = `netIPv6MethodAuto` | **200**，NM 连接 `kura-y269lan-connection` 的 `ipv6.method` 变为 `auto` |

两次拒绝前后分别抓取两族 forward/pf/input/postrouting、NM 地址、快照、legacy 防火墙 44 份原件、NM profile 与三进程代，三份抓取逐字节相同，证明整批零写入、未生成快照。正确批次后 NM 的 `ipv6.method` 为 `auto`，REST 读回一致，IPv4 地址 `192.0.2.1` 等原值不变，两族 NAT 各两条不变，原快照与 NM、Agent 进程代保持；新增快照 `snapshot_1796393654293.xml`。[状态拒绝](evidence/r269-status-malformed-rest.log) · [响应体](evidence/r269-write-fresh.json) · [方式拒绝](evidence/r269-method-malformed-rest.log) · [响应体](evidence/r269-write-reject.json) · [拒绝前](evidence/r269-before-rejection.log) · [状态拒绝后](evidence/r269-after-status-rejection.log) · [方式拒绝后](evidence/r269-after-method-rejection.log) · [请求原件](evidence/r269-request-reject-status-v4.json) · [请求原件](evidence/r269-request-reject-method-v6.json) · [请求原件](evidence/r269-request-admitted-method-v6.json) · [接受](evidence/r269-corrected-rest.log) · [NM](evidence/r269-corrected-driver.log) · [读回](evidence/r269-actual-http-readback-exact.log) · [终态原件](evidence/r269-final-material.log)

`actual-http-readback-final` 的 rc=1 是读回脚本用 Python 列表表示拼期望文本（带引号）而产品输出无引号，修正后以独立标签通过；不涉及现场观察，记录保留。[记录](evidence/r269-actual-http-readback-final.log) · [退出码](evidence/r269-exit-codes.tsv)

## 停机冷读、保护点与空间

R269 正常关机退出 0，三类 VM 列表与建场前一致。从停机容器冷读 52 份原件，摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 逐字节一致；R208 停机现场与 R229 原进程 PID 665273 保持。R21 仍为唯一运行测试 VM。只清理 worktree 的 13 个 `target` 构建目录，目录减少 48,424 KiB，清理窗口宿主可用增加 30,208 KiB；整轮宿主可用从 72,719,120 KiB 变为 71,898,732 KiB，主要为新停机容器的可写层。[关机](evidence/r269-park.log) · [冷读](evidence/r269-cold-material.log) · [保护点](evidence/r269-protected-after.log) · [R208 与 R229](evidence/r269-other-protected-state) · [测试 VM](evidence/r269-only-running-test-vm) · [清理](evidence/r269-cleanup.tsv) · [宿主前](evidence/r269-host-before) · [宿主后](evidence/r269-host-after)

## 剩余验收

VLAN 的实机应用未在本现场执行（无 VLAN 接口，校验以回归覆盖）；Wi-Fi、modem、802.1X 属性因夹具无对应硬件留待原矩阵。受托双栈多 WAN、跨 Linux boot 的原历史合法恢复仍按冻结台账核证。去敏证据和命令退出码可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-status-rest-batch-r269/`。
