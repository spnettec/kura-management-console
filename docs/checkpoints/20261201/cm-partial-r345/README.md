# R345 · 第 9 组在独立 Kura 上按正确快照结构复测：缺属性回默认、声明的接口被创建、读不出的快照整份回退；更正 R341 的两条结论

父项 #4（原第 9 组“空、部分与不一致 CM 恢复”）。R341 的“外部 PID”“工厂实例带矛盾值”两项把属性直接挂在 `<configuration>` 下，Core 的解析器读不到，结论不可靠。本轮用正确结构（`<configuration><properties><property>`）重做，并补 R341 未覆盖的“缺属性（部分 CM）”与“声明了系统上不存在的接口”。现场是**不装 Agent 的独立 Kura**：`yofc-gw-19`（OrbStack Debian 13），Core `a04b2f5`、Networking `729c661`（均为发行标签内的包；R344 的 `41e6397` 不在其中）、无 `kura-management-agent`（[最终状态](evidence/r345-final-state.log)）。每个场景：改最新快照 → 真实重启 → 重建链路后读回。完整父项仍 **6/12**。

脚本：[夹具](evidence/r345-control-partial.py)、[入口](evidence/r345-control-run.sh)、[读回](evidence/r345-control-after.sh)。

## 结果

| 场景（最新快照的内容） | 启动 | 策略 | 证据 |
| --- | --- | --- | --- |
| **缺属性**：`ClockService` 的全部 8 个 `clock.*` 属性移除 | 正常（HTTPS 302，5 个 profile、DHCP、NAT 4 全回来） | 回到元数据默认值（`0.pool.ntp.org` / `123` / `java-ntp`），无错误 | [写入](evidence/r345-missing-write.log) · [启动后](evidence/r345-missing-boot.log) · [链路重建后](evidence/r345-missing-after-relink.log) |
| **工厂实例缺属性**：新建 `r345-f`（`MqttDataTransport`），只给 `client-id` | 正常，组件数 25 → 26 | 实例照常创建，缺的属性取默认值 | [写入](evidence/r345-factory-write.log) · [读回](evidence/r345-factory-after-relink.log) |
| **工厂实例带矛盾值**：`r345-f` 的 `keep-alive`（应为整数）写成 `abc` | 正常 | 实例**被创建**，`abc` 以字符串原样存进配置；日志有完整的创建记录、无错误 | [写入](evidence/r345-factorywrong-write.log) · [实例状态与日志](evidence/r345-factorywrong-detail.txt) · [启动后](evidence/r345-factorywrong-boot.log) |
| **防火墙规则属性全缺**：`firewall.open.ports` / `port.forwarding` / `nat` 移除 | 正常，HTTPS 可达，DHCP/DNS 照常 | 回到默认：开放端口只剩 **22、443**（IPv4 安全默认），显式 NAT 为空；站点自己加的端口与 NAT 不再生效，**不会把管理口关掉** | [写入](evidence/r345-fwempty-write.log) · [链路重建后](evidence/r345-fwempty-after-relink.log) |
| **外部 PID**（未安装组件 `org.example.not.installed`） | 正常，网络摘要不变 | 保留、不报错、不出现在组件列表；运行期再取的快照里仍在 | [写入](evidence/r345-external-write.log) · [链路重建后](evidence/r345-external-after-relink.log) |
| **声明了系统上不存在的接口**：`net.interfaces` 加 `y289ghost`，完整 VLAN 配置（父 `y289trunk4`、id 240、`203.0.113.129/24`），系统上既无链路也无 NM profile | 正常 | **快照即期望状态**：Kura 启动时自己建出 NM profile `kura-y289ghost-connection`、VLAN 240 与地址并激活，不丢弃、不报错；防火墙与 NAT 同基线（ACCEPT 6 条、NAT 4） | [写入](evidence/r345-ghost-write.log) · [启动后](evidence/r345-ghost-boot.log) · [链路重建后](evidence/r345-ghost-after-relink.log) |
| **读不出的快照**（本轮夹具事故的副产品，两次）：快照里有属性带空值 | 两次启动都回退到上一份可读快照，Kura 正常起来 | 整份快照判坏、改名 `.bad`、依次向前一份；日志 `error snapshot config file … rename to .bad` → `Error decoding value.` → `Loading init configurations from: <上一份>`。坏快照不被跳过后再加载，之后每次启动仍会重试并再次失败（两个 `.bad` 留在目录里） | [来宾日志摘录与两份坏快照的空值清单](evidence/r345-bad-snapshot-log.txt) · [第一次回退后的读回](evidence/r345-ghost-fixture1-ghost-after-relink.log) |

ghost 场景里 VLAN、地址与 profile 的明细来自 VM 删除前的一次交互式读回（`nmcli con show`、`ip -br addr`：`y289ghost@y289trunk4 UP 203.0.113.129/24`、`kura-y289ghost-connection:y289ghost:activated:vlan`），该次输出未落入记录脚本；可冷核的是 [链路重建后读回](evidence/r345-ghost-after-relink.log) 的 `hasGhostProfile=1`、`activated-y289=6`、加载的快照号，以及来宾日志 `Settings iface "y289ghost":NM_DEVICE_TYPE_VLAN`。

## 对 R341 的更正

见 [R341 README 的“更正”一节](../cm-recovery-r341/README.md)：

- **工厂实例带矛盾值**：R341 记为“实例没有被创建、静默丢弃”。那是夹具结构错误造成的假象——属性没被解析，实例自然没有工厂 PID。按正确结构，**实例被创建，矛盾值原样存入配置**，与 R341 对非工厂组件（`clock.ntp.port = abc`）的观察一致。结论由“静默丢弃”改为“启动路径对工厂实例同样不做元数据校验”。
- **外部 PID**：结论不变（保留、无害），本轮按正确结构重新取证。

## 结论与登记

- 第 9 组的策略现在是一致的四条：**缺 → 默认值**；**多出来（外部 PID、声明的接口）→ 照单生效或保留**；**值矛盾 → 原样装入，不校验**（R341、[R338](../config-entry-r338/README.md)）；**整份读不出 → 回退上一份并留 `.bad`**。
- 需要写进运维说明的两点：快照里缺防火墙规则属性时站点端口与 NAT 会静默回到默认（管理口仍在）；读不出的快照每次启动都会重试，目录里的 `.bad` 会一直留着，需要人工处置。
- 建议不变：启动装载对元数据不接受的值记一条 WARN（含工厂实例）。
- 未覆盖：多个连续快照都读不出时的最终落点；IPv6 与 DHCP/DNS 属性缺失的单独用例；R344 修复包（`41e6397`）不在本轮包里，R344 已单独实测。

## 现场与说明

- `yofc-gw-19` 用后删除，只留 R21（[清单](evidence/r345-vm-inventory.log)）；[空间](evidence/r345-space.tsv)：宿主可用 404,575,340 → 404,670,028 KiB。来宾记录（快照目录、`kura.log`、会话文件）留在场景的 `private/guest-records.tgz`（含加密口令，不入库）。
- 退出码非 0：三次 `*-relink`（`factory`、`fwempty`、`ghost`）——链路重建脚本末尾在等“恰好 4 个 profile 激活”，而本场基线是 5 个，等待循环自然超时；脚本其余步骤（链路、udev、上游 DNS、`active`）都已在日志里，随后的 `after-relink` 读回均为 0。`bad-snapshot-handling` 两行 1 是一次参数写错的调用（`machine not found: '-u'`），没有产生判定，日志未收录。
- 夹具返工：取属性值的函数把命名空间多包了一层花括号，读到的值恒为空，于是 ghost 的两份快照带着空值写成、被 Core 判坏（即上表最后一行）；修正后第三次才测到 ghost 本身。中间留下的一份快照（`…773711`）比最新的一份旧，不会被加载。
- 启动刚完成时 `activated-y289=0`、`dhcp=inactive` 是 OrbStack 来宾重启后 veth/netns 链路不存在所致，链路重建脚本恢复后即为基线；所有判定以 `after-relink` 读回为准。
