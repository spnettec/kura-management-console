# R305 · `handover review` 的触发条件收敛：Kura 一旦持有以太网型 NM profile 即 `UNSUPPORTED`；零接口时通过

父项 #6（受托接管），关联 #3/#12。承接 R304（前置齐全的 `yofc-gw-1` 评审通过）。本轮给 `yofc-gw-1` 加独立 LAN 夹具（`y304lan` veth + `r304-lan` 命名空间）并经正式 REST 让 Kura 持有接口，结果评审由通过转为 `UNSUPPORTED`，随后做二分：

| Kura 配置（经 REST PUT，均 200） | `review` |
| --- | --- |
| 零 Kura 所属接口（R304 前置态） | result（`UNMANAGED`）[R304](../nm-takeover-review-r304/README.md) |
| `y304lan` 以太网 LAN（v4/v6 + DHCP/DNS + 67/53 开放端口） | `UNSUPPORTED` [日志](evidence/commission4.log) |
| 观察包接口 `["eth0","y304lan"]` / `["eth0"]` / `["y304lan"]` | 均 `UNSUPPORTED`（观察包接口不是变量）[日志](evidence/obs-flip.log) |
| 仅 `eth0` 作为 Kura 所属 WAN（DHCP client） | `UNSUPPORTED` [日志](evidence/bisect3.log) |
| `y304lan` 仅 v4 LAN → +DHCP → +IPv6 LAN → +开放端口（每步一 PUT） | 四步均 `UNSUPPORTED` [日志](evidence/bisect3.log) |
| 等待 45 s 稳定后再评（DHCP/named active，无 Kura 错误） | `UNSUPPORTED` [日志](evidence/settle.log) |

通过的 R292/R297 现场与以上被拒现场的共同差异：**通过现场里 Kura 所属 profile 全部是 VLAN**（NM 视图 `connectionType: vlan`、`wiredShape: false`），被拒现场（R277b 的 `y277*`、gw-1 的 `eth0`/`y304lan`）全部是普通以太网 profile（`802-3-ethernet`，`wiredShape: true`）。这与被拒路径一致：Core 桥的 `kura.firewall.origin` 在 writer 模型无法表达来源时抛 `UnsupportedOperationException` → `UNSUPPORTED` → agent 记 `registered Kura handover source unavailable`。

**未完成的验证**：把 gw-1 的 `y304lan` 改成 VLAN（parent `y304trunk`，普通 NM profile）并让 `eth0` 退出 Kura 配置——PUT 返回 200 但 Kura **没有应用**（读回 `net.interfaces` 仍为 `eth0,y304lan`，两个 profile 仍为 `802-3-ethernet`），评审仍 `UNSUPPORTED` [日志](evidence/vlan-state.log)。因此“以太网型 profile 不被受托源支持”目前是与全部观测一致的假设，尚缺 VLAN-only 的正面通过来定论；下一步应在 gw-1 上用**新接口名**建 VLAN LAN（`y304vlan` on `y304trunk`）、不再让 Kura 持有 `eth0`（或新建一台只用 VLAN 夹具的 VM），再做评审；若通过即登记为产品缺口：**真实以太网口（非 VLAN）的 Kura 配置无法被受托接管**。

## 其他读回

- 内核 Kura 链：ip/ip6 × filter/mangle/nat，5/5/7 条 kura 链，与 R297 同形 [日志](evidence/kura-chains.log)；旧防火墙规则文件为标准 Kura 模板 [日志](evidence/legacy-rules.log)。
- gw-1 的 Agent 远程开关为 enabled/bound（E2E 登记），通道 DISCONNECTED；R297 的探针断言远程关闭，本轮改为只记录。
- 接管未开始：无 operation.id、无 owner 标记、仍普通模式 [终态](evidence/final-r305.log)。

## 现场

`yofc-gw-1` 现状（已停放）：Kura 持有 `eth0`（WAN，DHCP client）与 `y304lan`（LAN，DHCP/DNS），普通 profile 参数、观察包 `["y304lan"]`、writer root 已供给；再开机需重建 veth（`y304lan`、`y304trunk`）与命名空间。R21 仍唯一运行 VM。
