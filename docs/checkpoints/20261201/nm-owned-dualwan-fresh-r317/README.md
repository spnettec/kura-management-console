# R317 · 受托双 WAN：全新 VM 按 R297 链配成双 WAN 完成接管（COMMITTED）并跨受托冷启（REBOUND），主用 → 切备 → 主用恢复的 UDP 回显全部通过

父项 #6（多 WAN 受托组合：NAT 矩阵两对与切备），关联 #3/#5/#12。承接 R315/R316（R277b 现场历史问题，改用全新 VM）。本轮 `yofc-gw-1`（原停放的 gw-1 改名 `yofc-gw-1-r305`）：R297 链首装（同 SHA-256 发行包）→ 夹具加第二上游 VLAN 239 → `baseline-request.json` 加 `y289wan2`（VLAN 239 on `y289wanpar`，手工 `198.51.100.65/24`）与两条 NAT 规则（`y289lan4→y289wan`、`y289lan4→y289wan2`）→ 观察包列全五个接口 → 接管链 → 受托冷启 → 双 WAN 数据面。完整父项仍 **5/12**。

## 接管链

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| commission | 评审 `UNMANAGED` → PREPARED → FENCED → nativeApply **APPLIED**（172 条规则、129 条替换）→ initialize COMMITTED（`f15be64e…`） | [日志](evidence/commission.log) |
| handover | seal → prepare → verify → stop（LAN 监听者 PID 保持）→ publish → start → STARTUP_VERIFIED → **activate COMMITTED** | [日志](evidence/handover.log) |
| 未准备 boot | 门禁拒绝 1 次 | [日志](evidence/unprepared-boot.log) |
| prepare-cold → 真实 boot `a6ab9f4d…` | 受托恢复 **REBOUND**、拒绝 0、五个 y289 profile activated | [日志](evidence/cold-observe.log) |

## 受托双 WAN 数据面（冷启后，Kura 不参与 NM 写入）

| 步骤 | 结果 |
| --- | --- |
| LAN 客户端 `192.0.2.10` → `203.0.114.77`，主用在线 | 路由经 `y289wan`，WAN 侧实见 MASQUERADE 后的 `198.51.100.1`，回显一致 [日志](evidence/dualwan-primary-ok.log) |
| `ip link set y289wan down`（二层撤销主口） | 内核路由切到 `y289wan2`（metric 200），WAN 侧实见 `198.51.100.65`，回显一致；Kura 回滚/归属拒绝 **0**（受托模式下 Core 不写 NM）[日志](evidence/dualwan-backup-ok.log) |
| `ip link set y289wan up` + 夹具目的路由恢复 | 路由回 `y289wan`，实见 `198.51.100.1`，回显一致；两族 NAT masquerade 各 2、forward 链含两条 `y289wan2` 规则；DHCP/named active，拒绝 0 [日志](evidence/dualwan-final.log) · [规则](evidence/forward-rules.log) |

观察：NM 对 `y289wan` 的 link down 仍报 `100 (connected)`（VLAN 设备），切换由内核路由完成；受托模式下没有被 Kura 拉起的问题（R277 普通模式有）。夹具：两个 WAN 落在同一 `/24`，服务端命名空间需加 `198.51.100.65/32 dev upstream2`；目的路由只写内核。

## 未覆盖

- 受托模式下 IPv6 分片经转发/NAT：本场景 `firewall.ipv6.nat` 为空、IPv6 forwarding 0（R301 已证受托策略对 v6 转发为冻结策略）；需在 baseline 加 v6 NAT 后另做。
- Wi-Fi/modem/unsupported 组合；R277b 现场的 `CONFLICT`（R316）登记为“原位升级/多次改配置现场”待核定。

## 现场

`yofc-gw-1`（R317）已停放于受托 COMMITTED `f15be64e…`（开机后 `relink-boot.sh` + `resolver-fixture.sh`）；R21 仍常驻。
