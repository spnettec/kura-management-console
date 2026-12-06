# R341 · 第 9 组的三种配置恢复策略（发行集，实机）：全空活动快照会让网关降级启动、外部 PID 被保留无害、矛盾值不经启动校验

父项 #4（原第 9 组“空、部分与不一致 CM 恢复”：全空 Core 活动快照、外部 PID、部分或矛盾 CM 的各项策略）。本轮在全新发行集 VM `yofc-gw-14`（Core `a04b2f5` / Networking `729c661` / Agent `b3dc4b7`，双 WAN + DHCP/DNS LAN 基线）上逐项做，[脚本](evidence/r341-cm.py)。完整父项仍 **6/12**。

背景（源码）：Kura 的 Config Admin 不跨重启持久，**活动快照就是持久化**。启动时 Core `loadLatestSnapshotInConfigAdmin` 用最新快照初始化全部配置（工厂实例从中创建）；运行期的 rollback 也走快照。

## 结果

| 场景 | 结果 | 证据 |
| --- | --- | --- |
| **全空活动快照启动**：把一份 0 条配置的快照写成最新，真实 reboot | Kura 进程 active，但**降级**：HTTPS 不通（`HttpService: KeystoreService not available. Starting without HTTPS.`，HTTP 服务器用的 keystore 工厂实例随快照消失）、kura-dhcp/named 未起、NAT 与开放端口规则为 0；该次 boot 里 Core 又自动写了两份约 18 KB 的快照 | [写入](evidence/r341-empty-write.log) · [启动后](evidence/r341-empty-after-reboot.log) · [日志摘录](evidence/r341-empty-boot-log.txt) |
| 恢复：把之前的真实快照复制成最新文件，真实 reboot | 完全恢复：HTTPS 302、DHCP/DNS、NAT 4/1，网络配置摘要与降级前一致（`3e931345150081a1`），25 个组件 | [恢复](evidence/r341-restore-after-reboot.log) |
| 运行期经 REST `rollback` 到全空快照 | 请求本身没有收到应答（连接被断开：HTTPS 的 keystore 实例在回滚中被删除），系统随即进入同样的降级态，并写下一份新快照；仍靠“写回真实快照 + reboot”恢复 | [日志](evidence/r341-rollback-to-empty.log) |
| **外部 PID**（结论不变；夹具结构同样有误，[R345](../cm-partial-r345/README.md) 已按正确结构重新取证）：最新快照 = 真实快照 + 一条 `org.example.not.installed`（未安装组件）的配置，真实 reboot | 启动正常（全部服务、网络摘要不变），该 PID 不出现在组件列表（25），Kura 日志无相关错误；之后重新取快照，这条配置**仍被保留**（27 条） | [写入](evidence/r341-external-write.log) · [启动后](evidence/r341-external-after-reboot.log) · [再取快照](evidence/r341-external-retake.log) |
| **矛盾值经 API**：通用 REST 把 `ClockService` 的 `clock.ntp.port`（Integer）写成字符串 `abc` | 被拒绝：HTTP 500 `The operation succeeded only partially`，Kura 日志 `The configuration attribute clock.ntp.port cannot accept value abc: Value "abc" is not a number.`；未写入 | [日志](evidence/r341-generic-wrong-type.log) · [日志摘录](evidence/r341-wrong-type-readback.log) |
| **矛盾值经快照启动**：最新快照里 `clock.ntp.port` 为 `String abc`，真实 reboot | 启动正常、ClockService 正常激活，但 `abc` **被原样装进配置**（REST 读回 `{'value': 'abc', 'type': 'STRING'}`）——启动路径不做元数据校验；下一次从干净快照启动恢复为 `123` | [写入](evidence/r341-wrong-type-write.log) · [启动后读回](evidence/r341-wrong-type-readback.log) · [下一次启动](evidence/r341-factory-wrong-after-reboot.log) |
| **工厂实例带矛盾值**：最新快照里加一条 `r341-ext-factory`（`MqttDataTransport` 工厂，`keep-alive` 写成 `abc`），真实 reboot | ~~启动正常；该实例没有被创建，日志里既无创建记录也无错误——静默丢弃~~ **已由 [R345](../cm-partial-r345/README.md) 更正：夹具结构错误造成的假象；按正确结构实例被创建，矛盾值原样存入配置** | [写入](evidence/r341-factory-wrong-write.log) · [启动后](evidence/r341-factory-wrong-after-reboot.log) · [按 PID 读回](evidence/r341-factory-instance-readback.log) |

## 结论与登记

- **全空活动快照 = 配置全丢**：网关能起但没有 HTTPS、DHCP/DNS 和防火墙策略，Web/REST 都不可用，只能靠文件级恢复（把真实快照放回最新位置再 reboot）。这是“快照即持久化”的直接后果；建议登记为运维说明，并核对 R218 一类的密钥恢复路径（`kura-key-recovery`，9443）在这种情况下是否可达——本轮未验证该路径。
- **外部 PID**：保留、不报错、不影响启动，等对应组件安装后再生效——策略合理。
- ~~**工厂实例则被静默丢弃且无日志**~~ → 见下方“更正”。
- **矛盾值**：API 入口会按元数据拒绝（但返回 500 “部分成功”而不是 400，可诊断性一般）；**快照启动路径不做校验**，类型矛盾的值会原样进入配置。与 [R338](../config-entry-r338/README.md) 同源：值约束只在部分入口生效。登记到 #4 第 4/9 组，建议启动装载时对按元数据无法接受的值记一条 WARN（或回退到默认值并写回快照）。
- 未覆盖：“部分 CM”（缺必填属性）的策略（R345 已补）、R218 密钥恢复路径在全空快照下的行为（R342 已补：9443 可达但 `UNAVAILABLE`）。

## 现场与说明

- `yofc-gw-14` 用后删除，只留 R21（[清单](evidence/r341-vm-inventory.log)）。来宾里的快照文件未能打包带回（经 `orbctl run` 回传的二进制流在主机侧损坏，VM 已删）；快照内容的事实来自来宾内的检查输出（上表各“写入/读回”日志）。
- 退出码非 0：`install`（既有收尾 `Version: unbound variable`）、`empty-relink`（relink 脚本在降级启动后的一段读回失败，不影响判定）、`generic-wrong-type`（已取到 500 应答后，脚本用网络路由读 ClockService 配置时找不到该 PID 而中止；该值改由通用路由读回）。
- 夹具返工：取快照的路由是 `snapshots/_write`、按 ID 回滚是 `snapshots/byId/_rollback`（两次 405/空应答的尝试保留为 stale，不作产品判定）；首次“外部 PID”尝试是在降级态的快照基础上做的，被中止后从真实快照重做。

## 更正（2026-12-06，R345）

本轮给快照新增配置时把 `<property>` 直接挂在 `<configuration>` 下，Core 的解析器只读 `<configuration><properties>` 里的属性。受影响的两行：

- **工厂实例带矛盾值**：原记“实例没有被创建、静默丢弃”。实际是夹具写出的配置里没有可读的工厂 PID，实例无从创建。[R345](../cm-partial-r345/README.md) 按正确结构重做：实例**被创建**，`keep-alive` 的 `abc` 以字符串原样存进配置，日志有完整的创建记录、无错误——与本轮对非工厂组件的观察（原样装入、不校验）一致。原“启动路径不做元数据校验”的结论扩大到工厂实例；“静默丢弃”作废。
- **外部 PID**：同一夹具问题。R345 重做后结论不变（保留、不报错、不出现在组件列表、再取快照仍在）。
- 其余各行（全空快照、矛盾值经 API、矛盾值经快照启动）在既有配置上就地修改，不受影响。
- 补证：“缺属性（部分 CM）”→ 回到元数据默认值；“声明了系统上不存在的接口”→ Kura 启动时自己创建；整份读不出 → 改名 `.bad` 并回退上一份。均见 R345。
