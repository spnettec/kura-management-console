# R268 正式网络 REST 拒绝 NetworkManager 无法应用的接口值

推进父项 #6，关联 #4 第 4/10 组和 #12。R266、R267 闭合了防火墙规则属性；本轮核对 `NetworkConfigurationService` 自身属性。NM provider 把 IPv4/IPv6 地址原样作为字符串交给 NetworkManager 异步应用，前缀按 `Short` 读取；畸形值会被 NM 拒绝，而组件已把它存入现行配置并继续发事件，于是 REST 200、快照持久化、组件报告畸形值、运行中的 profile 仍是旧状态。本轮在 kura-networking `52e164b` 于写入前校验，正式 ARM64 包同 Root 保留升级后实测 `999.1.2.3` 地址与越界 IPv6 前缀 129 均返回 400 且整批零写入，合法地址 200 并在 NetworkManager 生效。完整父项仍为 **3/12**。[R267](../nm-firewall-rest-batch-r267/README.md) · [R266](../nm-nat-rest-batch-r266/README.md)

## 缺陷路径与修复

`NMConfigurationServiceImpl.updateLegacy` 先 `this.networkProperties = new NetworkProperties(modifiedProps)` 再 `writeNetworkConfigurationSettings` → `nmDbusConnector.asyncApply`；`NMSettingsConverter.buildIpv4Settings` 直接 `addressEntry.put("address", new Variant<>(address))`，NM 拒绝后只记录日志。REST 层此前对该 PID 的值不做任何检查。

修复在 `NetworkConfigurationRestService` 对 `NetworkConfigurationService` 的每个 `net.interface.<名>.config.<属性>` 键按键名校验：`ip4.address`、`ip4.gateway` 必须是严格 IPv4 字面量，`ip6.address`、`ip6.gateway` 必须是严格 IPv6 字面量（`IPAddress.parseHostAddress` 用 Guava 字面量判断，不做 DNS，主机名被拒绝），`ip4.prefix` 0–32、`ip6.prefix` 0–128、`ip4/ip6.mtu` 0–65535 且必须是整数类型；空地址或空网关保留（DHCP 或未编号接口的常规形态）。其余属性不在本轮范围。provider 的 `Import-Package` 新增 `org.eclipse.kura.net;version="[2.7,3.0)"`。新增 14 个回归用例（13 个畸形值各 400 且不写 Config Admin、不快照；1 个含空网关与合法字面量的批次 200 原值透传），provider 模块 43 项、正式构建 2,284 项测试 0 失败。[正式构建测试汇总](evidence/r268-formal-tests-summary.tsv) · [提交谱系](evidence/r268-networking-lineage) · [构建命令](evidence/r268-build.command)

## 同一 Root 的正式保留升级

新隔离 Debian 13.7 ARM64 容器 `d0b38e67adeae92bbd6c8ae1269e9098598a5cddb7095450db40531ae0d6063f`，六包来源沿用输入清单（原 Networking `64909a7`），Agent 先于 Core 安装，经正式 REST 写入三口与两族 NAT。[输入清单](evidence/input-pins.tsv) · [建场](evidence/r268-create.log) · [原 REST](evidence/r268-original-rest.log)

`52e164b` 正式构建 `kura-networking-3.0.0~git20261204134335.52e164b-268_all.deb`（SHA-256 `7658675e88a61a183962aae21cc2047fa14e08ec726f4d5fec87280bc34e578f`）与 firewall-only（`d4e96a96…`）。升级序列同 R266/R267：停 Main → unpack 门禁 → configure → audit 为空、Root/boot 不变、NM 与 Agent 进程代不变、原快照与 NM profile 不变 → 实装 JAR SHA-256 `e8e4d270efd718bc82fcc3567d285e5c7050edc4f42d74cfa882f29df34bf4b5`，`NetworkConfigurationRestService.class` SHA-256 `86594f4f363d0eee5f3858127ae4a55d83bf7d35f3f97d7dc641b9aa05c0958a`，Bundle-Version `3.0.0.20261204134335` → 启动 Main。GWT 探针第三次先 404 后 302，越过已记录的启动竞态；合法 Main 为 UID 993、`CapEff=0x400`、`NoNewPrivs=1`、持写租约。[现场核对](evidence/r268-successor-site.log) · [实装载荷](evidence/r268-actual-artifacts.log) · [生效 provider](evidence/r268-effective-provider.log) · [会话](evidence/r268-successor-session.log) · [Main](evidence/r268-successor-main.log)

## 正式 REST 实测

三份批次都带 `takeSnapshot: true`，基于原配置只改 LAN 的一个属性。

| 批次 | 提交值 | 实际结果 |
| --- | --- | --- |
| `reject-addr-v4` | `net.interface.y268lan.config.ip4.address` = `999.1.2.3` | **400** `Malformed network value for net.interface.y268lan.config.ip4.address: expected an IPv4 address` |
| `reject-prefix-v6` | `net.interface.y268lan.config.ip6.prefix` = `129`（SHORT） | **400** `…ip6.prefix: expected an IPv6 prefix between 0 and 128` |
| `admitted-addr-v4` | `…ip4.address` = `192.0.2.9` | **200**，NetworkManager 将 `y268lan` 置为 `192.0.2.9/24` |

两次拒绝前后分别抓取两族 forward/pf/input/postrouting、NM 地址、快照、legacy 防火墙 44 份原件、NM profile 与三进程代，三份抓取逐字节相同，证明整批零写入、未生成快照。正确批次后 LAN 地址在 NM 与 REST 读回一致，IPv6 前缀等原值不变，两族 NAT 各两条不变，原快照与 NM、Agent 进程代保持；组件按惯例回写了合并后的默认值属性（autoconnect、dhcpServer4.*、nat.enabled 等），原键中只有地址改变。该次写入新增快照 `snapshot_1796391986054.xml`。[地址拒绝](evidence/r268-address-malformed-rest.log) · [响应体](evidence/r268-write-fresh.json) · [前缀拒绝](evidence/r268-prefix-malformed-rest.log) · [响应体](evidence/r268-write-reject.json) · [拒绝前](evidence/r268-before-rejection.log) · [地址拒绝后](evidence/r268-after-address-rejection.log) · [前缀拒绝后](evidence/r268-after-prefix-rejection.log) · [请求原件](evidence/r268-request-reject-addr-v4.json) · [请求原件](evidence/r268-request-reject-prefix-v6.json) · [请求原件](evidence/r268-request-admitted-addr-v4.json) · [接受](evidence/r268-corrected-rest.log) · [读回](evidence/r268-actual-http-readback-final.log) · [终态原件](evidence/r268-final-material.log)

`actual-http-readback-converged` 的 rc=1 是读回脚本把组件回写的默认值属性误判为差异，改为只比较原有键后以独立标签通过；不涉及现场观察，记录保留。[记录](evidence/r268-actual-http-readback-converged.log) · [退出码](evidence/r268-exit-codes.tsv)

## 停机冷读、保护点与空间

R268 正常关机退出 0，三类 VM 列表与建场前一致。从停机容器冷读 52 份原件，摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 逐字节一致；R208 停机现场与 R229 原进程 PID 665273 保持。R21 仍为唯一运行测试 VM。只清理 worktree 的 13 个 `target` 构建目录，目录减少 48,420 KiB，清理窗口宿主可用增加 30,336 KiB；整轮宿主可用从 73,536,276 KiB 变为 72,711,820 KiB，主要为新停机容器的可写层。[关机](evidence/r268-park.log) · [冷读](evidence/r268-cold-material.log) · [保护点](evidence/r268-protected-after.log) · [R208 与 R229](evidence/r268-other-protected-state) · [测试 VM](evidence/r268-only-running-test-vm) · [清理](evidence/r268-cleanup.tsv) · [宿主前](evidence/r268-host-before) · [宿主后](evidence/r268-host-after)

## 剩余验收

NM 路径不读取 `dns.servers`，该属性不在本轮范围。状态枚举、VLAN、Wi-Fi、modem 等其余接口属性的畸形值准入，以及受托双栈多 WAN、跨 Linux boot 的原历史合法恢复仍按冻结台账核证。去敏证据和命令退出码可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-interface-rest-batch-r268/`。
