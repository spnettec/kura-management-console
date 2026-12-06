# R338 · 值校验只在网络 REST 这一层：通用 Core 配置 REST 对同一 pid 接受越界前缀、未知状态名和畸形 NAT 行（200，带真实后果）

父项 #4（原第 4 组“配置完整值与类型”的“其余入口的值约束”；关联第 10 组）。R266–R269 给 `networkConfiguration/v1` 的 PUT 加了写前校验，R336 修了它对哨兵值的误拒。本轮核对**另一个入口**——Core 自带的通用配置 REST `services/configuration/v2/configurableComponents/configurations/_update`（`ConfigurationRestService.updateComponentConfigurations`，只做请求结构校验后直接调 `configurationService.updateConfiguration`）。完整父项仍 **6/12**。

## 结果（`yofc-gw-13`，发行集 Core `a04b2f5` / Networking `729c661` / Agent `b3dc4b7`）

| 经通用 REST 提交 | HTTP | 实际后果 | 证据 |
| --- | --- | --- | --- |
| `net.interface.y289edit.config.ip4.prefix = 33`（带快照） | **200** | Kura 配置变成 `203.0.113.1/33`；NM 拒绝 `Invalid IPv4 address prefix '33'`，profile 与设备保持 `/24` → 配置与运行态不一致；快照把 33 固化 | [日志](evidence/r338-prefix33.log) · [Kura 日志](evidence/r338-snapshot-state.log) |
| 同一状态下走校验过的网络 REST 做读改写 | 400 | 校验入口拒绝回写这份配置（先报 `ip6.prefix=-1` 哨兵；修正哨兵后轮到 33） | [日志](evidence/r338-validated-roundtrip.log) |
| 用通用 REST 显式改回 24 | 200 | 配置恢复 `/24` | [日志](evidence/r338-correct-status.log) |
| `net.interface.y289edit.config.ip4.status = netIPv4StatusBogus` | **200** | 配置里出现未知状态名，Kura 报 `ip4 and ip6 status should not be UNKNOWN`，设备无法应用 | [日志](evidence/r338-bogus-status.log) |
| 改回 `netIPv4StatusEnabledLAN` | 200 | 恢复 | [日志](evidence/r338-restore-status.log) |
| `firewall.nat = y289lan4,y289wan,udp,999.0.2.10/33,x,#` | **200** | 原有两条显式 NAT 规则被这一条解析失败的行**整体替换为空**：GET 的 `firewall.nat` 长度 116→0，内核 MASQUERADE 4→2 | [日志](evidence/r338-bad-nat.log) · [状态](evidence/r338-bad-nat-state.log) |
| 用校验过的网络 REST 重提原基线 | 200 | 显式 NAT 恢复（长度 116、MASQUERADE 4） | [日志](evidence/r338-restore-nat.log) |
| 再次写入 33 并**真实 reboot** | 200 | 启动后配置仍为 `/33`，NM profile 与设备仍为 `/24`（NM 每次都拒绝），不一致跨 boot 保持；该次启动的 Kura 日志另有 `Cannot establish the current paired DHCP state` 一条错误，未判定与本次污染的因果关系 | [重启后](evidence/r338-after-reboot.log) · [终态](evidence/r338-final-state.log) |

对照：同样三类值经网络 REST 提交会被 R266–R269 的校验在写入前拒绝（400、零写入）。

## 结论与建议（待核定）

- 值校验目前只存在于 Networking 的专用 REST 层；Core 的写路径对 SelfConfiguringComponent 没有值校验（源码里仍是上游的 `FIXME: validation of properties for self-configuring components`），所以凡是绕过专用 REST 的入口——通用 Core REST、经评审放进 allowlist 的 Agent 远程配置（`kura.configuration.update`）、GWT 直连服务——都能把 NM 无法应用的值写进配置并持久化。
- 后果不是“拒绝写入”而是“200 + 配置与运行态分叉 + 快照固化”，其中畸形 NAT 行会清掉已有的显式 NAT。恢复需要显式提交正确值（校验入口的读改写会被 400 挡住）。
- 建议方向：把校验下沉到 Core 写路径的统一校验点。Core 现有机制是 `ProviderDefinition.withValidatedProperties`（带 `AttributeDefinition.validate` 的 MetaTypeProvider），让网络配置服务以 provider 形式发布带校验的元数据，即可让所有入口共用同一套规则。这改的是 Core 已验证的写路径与网络服务的元数据发布方式，需要重出 Core/Networking 包并复验，待用户核定后再做。
- 本轮不改代码。现场规则：网络与防火墙配置只经 `networkConfiguration/v1` 或 GWT 的事务路径修改；通用配置 REST 不用于这两个 pid。

## 处置（2026-12-06 更新）

- 上文“校验下沉到 Core 写路径”的建议**已按用户判断撤回**：都走 Core，Core 损坏时网络层就无法控制（[R343](../boundary-gate-r343/README.md)）。Core 保持发行标签原样。
- 修复改在 Networking 自己的生效路径上：防火墙服务对读不出的规则属性保留生效规则，实机在不装 Agent 的独立 Kura 上通过（[R344](../firewall-selfguard-r344/README.md)）。这解决了本检查点表里“畸形 NAT 行清空已有规则”的后果；“坏值被写进配置存储、配置与运行态分叉”仍登记为未解决。

## 现场与说明

- `yofc-gw-13` 用后删除，只留 R21（[清单](evidence/r338-vm-inventory.log)）；来宾请求/应答存档见 [gw-13](evidence/r338-gw13-guest-records.tgz)。
- 退出码非 0：`install`（既有收尾 `Version: unbound variable`）、`bad-nat`（PUT 已被接受并生效，随后读状态时用了一个保留阶段名而报错，状态由下一条 `bad-nat-state` 补读）。
