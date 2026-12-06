# R344 · R338 的修复改在 Networking 自己的生效路径上：读不出的防火墙规则属性不再把生效规则清空，也不会关掉管理端口

父项 #4（原第 4/10 组“其余入口的值约束”），承接 [R338](config-entry-r338/README.md) 与 [R343 的边界](boundary-gate-r343/README.md)。按用户判断**不走 Core**：值校验放在真正应用配置的组件里，任何入口（Core 的通用 REST、Agent 远程、GWT 直连）到这一步都被守住；Core 保持发行标签原样。完整父项仍 **6/12**。

## 修复（kura-networking `41e6397`，分支 `heyoulin-kura`，**未入本版发行标签**）

- 两个防火墙服务共用的 `updated()` 在应用前逐个检查规则属性（开放端口、端口转发、NAT）：提交的行数必须等于解析器接受的行数，伪装开关必须写成 true/false。
- 含读不出的行的那个属性：**沿用上一次生效的值**；从未生效过则按默认。同批的其它属性照常应用。
- 为什么不是“整批拒绝”：启动时若配置里存着一条坏行，整批拒绝会让开放端口规则也不生效，网关可能被锁在外面。按属性处理则开放端口始终按配置生效。
- 单元测试：`anUnreadableRulePropertyKeepsTheRulesInEffectForItAndTheOtherPropertiesStillApply`——合法 NAT 生效后，坏 NAT 行不再替换、从未生效的坏开放端口行回落到 22/443 默认、读不出的伪装开关不落成 false、合法变更照常应用。去掉修复时该测试失败。正式构建 165 个测试类 **2,298 项、0 失败** [日志](evidence/r344-build.log)。包 `kura-networking 3.0.0~git20261206125937.41e6397-344` [SHA-256](evidence/r344-deb-sha256.txt)。
- 开发中单元测试抓到过我的一个错误（算出了替换值却仍用原始属性去应用），修正后才出包。

## 实机（`yofc-gw-18`，**不装 Agent 的独立 Kura**，Core `a04b2f5` 发行包 + 本 Networking）

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 原位升级 Networking | 新版本 installed、audit 空、已装 jar 摘要与构建产物一致；重启后合法配置照常生效，无误拒日志 | [升级](evidence/r344-upgrade-networking.log) · [之后](evidence/r344-after-upgrade.log) |
| **经通用 Core REST 写入 R338 那条畸形 NAT 行**（该入口自身不校验，返回 200） | 内核里原有的两条显式 NAT（MASQUERADE 共 4 条）**一条没少**（R338 时降为 2）；日志一条 ERROR 指名 `firewall.nat` | [日志](evidence/r344-bad-nat.log) |
| 经同一入口合法追加开放端口 5353 | 生效（内核出现 5353 规则），没有误拒 | [日志](evidence/r344-add-port.log) |
| 带校验的网络 REST 写同一坏行 | 仍然 400 `Malformed NAT rules in firewall.nat`，行为不变 | [日志](evidence/r344-validated-refusal.log) |
| 回归：干净快照 → 真实 reboot | 配置、NAT、端口全部恢复 | [日志](evidence/r344-regression-clean-after-relink.log) |
| **配置里存着坏行时冷启动**（把最新快照里的 NAT 改成坏行再 reboot） | Kura 起来、HTTPS 可达、开放端口（67/53/5353）按配置生效、DHCP/DNS 正常、链路重建后 5 个 profile 恢复；NAT 回落到默认（只剩两条自动 NAT），启动日志一条 ERROR 指名该属性并说明“无生效规则、按默认” | [写入](evidence/r344-poison.log) · [启动](evidence/r344-lockout-boot.log) · [重建后](evidence/r344-lockout-after-relink.log) · [规则与服务](evidence/r344-lockout-ports.txt) |
| 经校验入口提交正确批次 | NAT 两条显式规则恢复（MASQUERADE 回到 4） | [日志](evidence/r344-fix.log) |

说明：本夹具的基线本来就没有对 LAN 开放 443（管理端口只在回环可达），这一点修复前后相同，所以上表的“HTTPS 可达”是回环读数；“不关管理端口”的证据是开放端口属性在坏行存在时仍完整生效。

## 仍未解决（登记）

- 坏值经通用 REST 进来时，Core 仍会把它写进配置存储（返回 200），Networking 只是**不应用**并保留原规则；写入前的 400 只能由各入口自己的校验给出（网络 REST 有，通用 REST 没有）。
- 接口类值（前缀、状态名）仍由 NM 自身拒绝（R338 里已有“NM 拒绝、profile 不变”的行为），本修复只覆盖防火墙规则三类属性。
- IPv6 防火墙服务共用同一段逻辑，本轮没有单独做实机用例。

## 现场

`yofc-gw-18` 用后删除，只留 R21（[清单](evidence/r344-vm-inventory.log)）。退出码非 0：`upgrade-networking`（脚本在查询未安装的 Agent 包时退出，升级本身已完成，Kura 随后手动启动并记入同一日志）；`lan-fixture` 首次因上一轮留下的 `root` 文件未清而中止（stale）；`lockout-relink`（relink 脚本按 4 个 profile 断言，本场景有 5 个；链路已重建）。
