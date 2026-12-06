# R322 · R315 结论修正：设备晚于 Kura 出现后，受托评审在约 1.5–2 分钟内自行恢复，不需要重启 Kura

父项 #6（受托接管评审），复核 R315 的登记项“Kura 先于其 NM 设备启动 → 评审持续被拒，重启 Kura 才恢复”。本轮在 R315 的同一台复现机 `yofc-gw-2-r314`（R314 现场，评审可过、未接管）上做受控复现：**R315 的“需要重启 Kura”不成立——R315 只观察了约 50 s（6 次），而恢复发生在 relink 后约 104 s。** 完整父项仍 **5/12**。

## 复现（同一 boot 内，Kura 未重启）

| 时刻（UTC） | 动作 | `review` | 证据 |
| --- | --- | --- | --- |
| 开机后 | 设备缺席（`ip link` 无 y289），启动 observer/writer socket | `UNSUPPORTED`（Agent 日志：`UNSUPPORTED: NM bus source unavailable`） | [日志](evidence/review-no-devices.log) · [等待 40 s 后仍为 UNSUPPORTED](evidence/review-no-devices-wait.log) |
| 00:01:25 / 00:01:31 | relink 前再评审两次 | `UNSUPPORTED` | [对照 B](evidence/variant-b.log) |
| 00:01:39 | relink（veth/netns/VLAN 重建，udev 触发） | — | 同上 |
| 00:01:40–00:02:57 | 每 10–11 s 一次 | **`INTERNAL` ×8** | 同上 |
| 00:03:10 | | **`CONFLICT`（瞬态）** | 同上 |
| **00:03:23** | **无任何重启** | **通过**（relink 后 104 s） | 同上 · [终态](evidence/final.log) |

另一个 boot（[second-boot](evidence/settle-without-restart.log)）：socket 在 relink 前启动、relink 前不做评审，relink 完成后 4 s 即通过。Kura 的 `/var/log/kura.log` 在两种 boot 下开机时都有 `Could not obtain device for y289vlan/y289edit/y289wan/y289lan4`；恢复前后可见 `NMConfigurationEnforcementHandler … Roll-back to cached configuration` 与各接口的 `Settings iface …` 重新处理（[第一次 boot 的模型日志](evidence/kura-model-after-relink.log)，其中 y289edit/vlan/wan/lan4 以约 30 s 间隔逐个重处理）。

排除项：relink 后 `systemctl restart kura-management-agent-v2` 不改变 `INTERNAL`（[日志](evidence/agent-restart.log)），即恢复取决于 Kura 侧的配置执行收敛，不在 Agent。

## 对 R315 登记项的修正

- **不是“持续被拒、需重启 Kura”**：设备后到时 Kura 需要一段收敛时间（实测 relink 后 ≤ 104 s；一次 boot 中 relink 紧跟开机则立即通过），期间评审依次返回 `INTERNAL`、瞬态 `CONFLICT`，随后自行通过。
- **仍成立的缺口（可诊断性）**：收敛窗口内的拒绝码 `INTERNAL`（无细节）与瞬态 `CONFLICT` 不指向“Kura 仍在处理晚到的设备”，操作员无法与真实冲突区分；R303–R310 的排障成本由此而来。现场规则相应改为：**reboot/relink 后重试评审直到通过（实测 ≤ 2 min），不必重启 Kura**。
- 现网含义：常规部署设备先于 Kura 存在，不出现该窗口；后到设备（热插拔网卡）场景下有约 2 分钟的不可评审窗口，属瞬态。

**待用户核定**：(1) 是否把“收敛窗口内拒绝码不可诊断”登记为产品缺口并做可诊断化（评审时区分“Kura 仍在收敛”与真实 CONFLICT）；(2) 若不登记，#6 可执行矩阵即无剩余已知缺陷，可做签收核对。

## 现场

`yofc-gw-2-r314` 停放（评审通过、未接管，Kura 自 08:01:13 CST 起未重启）。R21 仍常驻。
