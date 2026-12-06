# R336 · 网络配置 REST 的读回体可原样回写：放行“无地址地址族”的 `-1` 前缀（kura-networking `3b05b49`）

父项 #6/#4（R335 新登记的缺陷），关联 #12。R266–R269 为 NM 转换器加入的严格值校验把同一路由自己回传的哨兵值也拒绝了：任一次 PUT 之后，GET 会带回 Kura 物化的默认值（`ip6.prefix=-1`、`ip4.prefix=-1`、`dhcpServer4.*=-1`），这份读回体不改再 PUT 得 400。本轮定位触发条件、修复、出包并在全新 VM 上原位升级复验。随后完成 [#6 签收核对](../parent6-signoff-r336.md)，累计 **6/12**。

## 触发条件（发行集 Networking `729c661`，`yofc-gw-11`）

| 读回体 | 内容 | 原样 PUT |
| --- | --- | --- |
| PUT 之后立刻 GET（返回本次提交的属性） | 不含 `-1` 前缀 | 200 [日志](evidence/r336-roundtrip-before-submitted.log) |
| 稍后再 GET（Kura 物化后的完整属性） | 8 个 `-1` 前缀 | **400** `Malformed network value for net.interface.y289wan2.config.ip6.prefix: expected an IPv6 prefix between 0 and 128`，两次相同 [一次](evidence/r336-roundtrip-before.log) · [再试](evidence/r336-roundtrip-before-retry.log) |

所以“读当前配置 → 改一处 → 写回”这条最常见的读改写路径在发行集上走不通（与 R335 在 `yofc-gw-9` 上看到的一致）。

## 修复（kura-networking `3b05b49`，分支 `heyoulin-kura`，**未入本版发行标签**）

- `ip4.prefix`/`ip6.prefix` 的 `-1` 在该地址族“没有地址”时放行：状态不是 EnabledLAN/EnabledWAN，或同族 `address` 键缺失/为空。地址族带有静态地址时 `-1` 仍被拒绝，其余越界值不变；MTU、VLAN id 的校验不变。[补丁](evidence/r336-networking-commit-3b05b49.patch)
- 回归测试：`writesBackTheUnsetPrefixOfAFamilyWithoutAnAddress`（禁用族、DHCP 客户端、空地址三种形态回写 200）、`stillRefusesAnUnsetPrefixNextToAStaticAddress`（v4/v6 LAN、v6 WAN 三种 → 400、零写入）。去掉修复只留测试时，新测试按预期得到 400 → 200 断言失败 [日志](evidence/r336-bundle-tests-without-fix.log)；带修复 48 项通过 [日志](evidence/r336-bundle-tests.log)。
- 正式构建：`-pl distrib,distrib-firewall -am package`，165 个测试类 **2,297 项、0 失败、0 错误** [命令](evidence/r336-build.command) · [日志](evidence/r336-build.log)；`kura-networking 3.0.0~git20261206083847.3b05b49-336` [SHA-256](evidence/r336-deb-sha256.txt)。

## 实机复验（同一台 `yofc-gw-11`，发行集 Core `a04b2f5` + Agent `b3dc4b7`）

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 首装发行集、双 WAN + DHCP/DNS LAN 配置（PUT 200） | 四个 profile activated | [日志](evidence/r336-device-types-settled.log) |
| 物化读回体原样 PUT（升级前） | 400 ×2 | 见上 |
| 原位升级 Networking（停 Kura、`dpkg -i`、audit 空、五个 NM profile 摘要不变、同 boot） | 新版本 installed，Kura 302，已装 REST bundle 的摘要与构建产物一致（`774afee3…`） | [日志](evidence/r336-upgrade-networking.log) · [构建产物摘要](evidence/r336-built-jar-sha256.txt) |
| 同一份物化读回体原样 PUT（升级后） | **200**，网络属性零差异 | [日志](evidence/r336-roundtrip-after.log) |
| 同批里把带静态地址的 `y289wan` 的 `ip6.prefix` 改成 `-1`，并顺带改 `y289edit` 地址 | **400**，消息点名 `net.interface.y289wan.config.ip6.prefix`；读回仍为 `64` 与 `203.0.113.1`（同批零写入） | [日志](evidence/r336-roundtrip-invalid.log) |
| 重启 Kura | 302、五个 profile 重新激活、`y289edit` 地址 `203.0.113.1/24`、audit 空 | [日志](evidence/r336-cold-restart.log) |

`install` 的退出码 1 是既有的收尾 `Version: unbound variable`（`== install done ==` 之后）。本轮未跑 `await-model` 的 DHCP/DNS 监听核对（脚本首次调用漏了参数，VM 已删除），DHCP/DNS 在冷启后的监听不在本结论内。

## 更正（2026-12-06，复核来宾存档后）：v4 防火墙的读回体在应用窗口内是旧值，写回会把刚提交的规则回退

初稿写的是“v4 防火墙组件稍后 GET 回到默认值而内核与 legacy 规则保持已下发的 NAT 与 67/53 规则”，这不准确。按来宾存档重建时间线：

1. PUT 基线（含 67/53 开放端口与两条显式 NAT，200）之后**立刻** GET，v4 防火墙返回的是应用前的内核状态（`22,443`、`firewall.nat` 空）[读回](evidence/r336-gw11-guest-records.tgz 内 `read-before.json`]。该组件的 `getConfiguration()` 取自实时规则，而规则在 PUT 返回之后才异步下发。
2. 本轮的 `roundtrip-before-submitted` 把这份读回体原样写回，得到 200——等于用旧值覆盖了刚提交的配置。此后所有 GET 都是默认值，来宾末态的规则文件里已没有 67/53，只剩两条自动 NAT 的 MASQUERADE（来自同一批里 LAN 的 `nat.enabled`）。
3. ~~同一次 PUT 带走的快照里 v4 防火墙同样是默认值~~——R337 复核：PUT 带走的快照含已提交的规则，这一条撤回（本轮未对该快照逐键核对）。

即：**在应用窗口内做“读 → 改 → 写”，会用 200 把刚提交的 v4 防火墙规则回退**；快照与 reboot 不受影响。窗口量测与处置建议见 [R337](../firewall-readback-r337/README.md)。本轮“升级后同一份读回体 PUT 200、属性零差异”的结论不受影响（那份读回体里 v4 防火墙已是默认值，前后一致）。该现象在 R216 曾被记为“PUT 后首个 GET 读到旧值”而未追后果，现登记到 #4 第 10 组，由 R337 复现并处置。

## 现场

`yofc-gw-11` 用后删除，只留 R21（[清单](evidence/r336-vm-inventory.log)）；来宾读回体、请求与应答已打包（[gw-11](evidence/r336-gw11-guest-records.tgz)）。宿主可用约 400 GB。
