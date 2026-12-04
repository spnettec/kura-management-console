# R267 正式网络 REST 拒绝旧解析器会丢弃的防火墙规则行

推进父项 #6，关联 #4 第 4/10 组和 #12。R266 只校验了 `firewall.nat`。同一套旧解析器还负责 `firewall.open.ports` 和 `firewall.port.forwarding`（两族共六项属性），同样会跳过无法解析的行，并把未识别的伪装开关读成 `false`。本轮在 kura-networking `9aea735` 把入口校验延伸到六项属性，正式 ARM64 包在同一 Root 保留升级后，经正式 REST 实测截断的开放端口行和 `enabled` 开关的 IPv6 端口转发行均返回 400 且整批零写入，含空网络简写行的正确批次 200 并在两族内核生效。完整父项仍为 **3/12**。[R266](../nm-nat-rest-batch-r266/README.md) · [R265 登记的入口缺口](../nm-dual-wan-r265/README.md#实际报文与原政策恢复)

## 解析器真实接受面与修复设计

先用独立探针逐行核对 `FirewallConfiguration` 与 `FirewallConfigurationIPv6` 的真实行为：合法行（显式许可网络、端口范围、`TRUE/FALSE` 大小写、尾随分号）全部被接受；截断行、无分隔符拼接行、未知协议、非数字端口、非法地址均被静默丢弃；许可网络留空（字段数正确）被接受并规范化为默认网络；IPv6 地址回写为 Java 的不压缩形式。因此 R266 对 NAT 使用的字符串往返对开放端口和端口转发过严，本轮改为对六项属性统一校验：**提交的每一行都必须被解析器接受（行数守恒），伪装开关必须是 `true`/`false` 字面量**；R266 的两类 NAT 用例语义等价保留。IPv6 解析复用 `org.eclipse.kura.core.net` 的 `FirewallConfigurationIPv6`，provider 的 `Import-Package` 新增 `org.eclipse.kura.core.net;version="[1.2,2.0)"`；单测类路径补 Guava（`IPAddress.parseHostAddress` 依赖），产品运行时由 API bundle 自行导入。

新增回归覆盖两族的截断行、拼接行、未知协议、非数字端口、非法网络、非法地址和 `enabled` 开关（均 400 且不写 Config Admin、不快照），以及含空网络简写行和尾随分号的合法批次（200，原值透传）。provider 模块 29 项、正式构建 2,270 项测试 0 失败。[正式构建测试汇总](evidence/r267-formal-tests-summary.tsv) · [提交谱系](evidence/r267-networking-lineage) · [构建命令](evidence/r267-build.command) · [限定符](evidence/r267-build-qualifier)

## 同一 Root 的正式保留升级

新隔离 Debian 13.7 ARM64 容器 `2109a8cd335fbff707a0360742c1f0cb5982dab23a0a4d46e130bb2cdaa6b8f0`，六包来源沿用输入清单（Core `b72be74ee2`、原 Networking `64909a7`、Agent `45cedea`、GWT `e03c8074`、Deployment `a893fa5d`、Wires `36b6aff1`），Agent 先于 Core 安装，首次登录改密后经正式 REST 写入三口与两族 NAT。[输入清单](evidence/input-pins.tsv) · [建场](evidence/r267-create.log) · [安装](evidence/r267-install.log) · [原 REST](evidence/r267-original-rest.log)

`9aea735` 以限定符 `20261204132750` 正式构建：`kura-networking-3.0.0~git20261204132750.9aea735-267_all.deb` SHA-256 `c19f197108e78f7b8d16e9dfcdcb34232079d00af0d3c551c1121bd76d80734b`，`kura-firewall-only` SHA-256 `452aa524d54d86c50ef1e66eb6970a5b2449842d15141582c71caf8efa1fbdd9`。升级序列与 R266 相同：停 Main → `dpkg --unpack` 门禁 → `dpkg --configure` → `dpkg --audit` 为空、Root/boot 不变、NetworkManager 与 Agent 进程代不变、原快照与 NM profile 摘要不变 → 实装 JAR SHA-256 `6e8b472960cc1241f2c65fc4c9c453d90a215fc8359174eaad25f6ebfce181ce`，`NetworkConfigurationRestService.class` SHA-256 `87414979006f6c4ad244b121ed8957f45f5f4e5af4a3ec3f53ddb700f964a018`，Bundle-Version `3.0.0.20261204132750` → 启动 Main。[现场核对](evidence/r267-successor-site.log) · [实装载荷](evidence/r267-actual-artifacts.log) · [生效 provider](evidence/r267-effective-provider.log)

Main 启动后的 GWT 探针再次先得 404 再得 302，复现并越过了 R266 记录的启动竞态；合法 Main 为 UID 993、`CapEff=0x400`、`NoNewPrivs=1`、持写租约，恢复 HTTPS 200。[会话](evidence/r267-successor-session.log) · [Main](evidence/r267-successor-main.log)

## 正式 REST 实测

三份批次都基于原配置并带 `takeSnapshot: true`，同时在同一批里改动 LAN 地址。

| 批次 | 同批改动 | 规则 | 实际结果 |
| --- | --- | --- | --- |
| `reject-open-v4` | LAN 地址 `192.0.2.71` | `firewall.open.ports` 第二行截断为 `443,tcp` | **400** `Malformed firewall rules in firewall.open.ports` |
| `reject-fwd-v6` | LAN 地址 `192.0.2.72` | `firewall.ipv6.port.forwarding` 伪装开关写成 `enabled` | **400** `Malformed firewall rules in firewall.ipv6.port.forwarding` |
| `admitted-open-v4` | LAN 地址 `192.0.2.9` | 开放端口新增 `8080,tcp,,,,,,#`（空网络简写）并新增合法 IPv6 端口转发行 | **200** |

两次拒绝前后分别抓取两族的 forward/postrouting、`forward-kura-pf`、`input-kura`、NM 地址、快照、legacy 防火墙 44 份原件、NM profile 与三进程代，三份抓取逐字节相同，证明整批零写入、未生成快照。正确批次返回 200 后，NetworkManager 将 `y267lan` 置为 `192.0.2.9/24`，`iptables input-kura` 同时开放 22、443、8080，`ip6tables forward-kura-pf` 出现 `2001:db8:267:1::10` 的入站与已建立回程两条 ACCEPT，两族 NAT 各两条 MASQUERADE 不变，原快照与 NM、Agent 进程代保持。REST 读回为规范化值：空网络回写 `0.0.0.0/0`，IPv6 地址回写 `2001:db8:267:1:0:0:0:10`，与内核一致。该次写入新增快照 `snapshot_1796391075928.xml` SHA-256 `a16badc1360dbb51d5adfebc344530f451a3047b51c50d2d234aaf76fecd5306`。[开放端口拒绝](evidence/r267-open-ports-malformed-rest.log) · [响应体](evidence/r267-write-fresh.json) · [端口转发拒绝](evidence/r267-port-forwarding-malformed-rest.log) · [响应体](evidence/r267-write-reject.json) · [拒绝前](evidence/r267-before-rejection.log) · [开放端口拒绝后](evidence/r267-after-open-ports-rejection.log) · [端口转发拒绝后](evidence/r267-after-port-forwarding-rejection.log) · [请求原件](evidence/r267-request-reject-open-v4.json) · [请求原件](evidence/r267-request-reject-fwd-v6.json) · [请求原件](evidence/r267-request-admitted-open-v4.json) · [接受](evidence/r267-corrected-rest.log) · [内核](evidence/r267-corrected-driver.log) · [规范化读回](evidence/r267-actual-http-readback-normalized.log) · [终态原件](evidence/r267-final-material.log)

两条 rc=1 记录均为本轮脚本错误：`actual-http-readback-converged` 的脚本残留 R266 目录名；`actual-http-readback-settled` 期望提交原文而非产品规范化值。两者不涉及现场观察，记录保留。[记录一](evidence/r267-actual-http-readback-converged.log) · [记录二](evidence/r267-actual-http-readback-settled.log) · [退出码](evidence/r267-exit-codes.tsv)

## 停机冷读、保护点与空间

R267 正常关机退出 0，Docker、OrbStack、Parallels 列表与建场前一致。从停机容器冷读 52 份原件（机器标识、四份快照、legacy 防火墙 44 份原件、三份 NM profile），摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 逐字节一致；R208 停机现场与 R229 原进程 PID 665273 保持。R21 仍为唯一运行测试 VM。[关机](evidence/r267-park.log) · [冷读](evidence/r267-cold-material.log) · [保护点](evidence/r267-protected-after.log) · [R208 与 R229](evidence/r267-other-protected-state) · [测试 VM](evidence/r267-only-running-test-vm)

按惯例只清理 worktree 的 13 个 `target` 构建目录，目录减少 48,396 KiB，清理窗口宿主可用增加 30,264 KiB。整轮宿主可用从 74,281,780 KiB 变为 73,509,224 KiB，主要为新停机容器的可写层。[清理](evidence/r267-cleanup.tsv) · [宿主前](evidence/r267-host-before) · [宿主后](evidence/r267-host-after)

## 剩余验收

`NetworkConfigurationService` 自身属性（地址、前缀、DNS、网关）的畸形值在正式入口的行为尚未系统核对；受托双栈多 WAN、其他报文、Wi-Fi、modem、unsupported 与跨 Linux boot 的原历史合法恢复仍按冻结台账核证。去敏证据和命令退出码可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-firewall-rest-batch-r267/`。
