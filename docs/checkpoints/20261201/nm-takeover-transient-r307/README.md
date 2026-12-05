# R307 · 接管评审的“通过”是瞬态：稳态下三台发行集网关均 `UNSUPPORTED`（未闭合）

父项 #6（受托接管），关联 #3/#12。承接 R306（gw-2 在补 WAN 后评审通过）。本轮复核该通过态并尝试在 gw-3 复现，**结论：R306 记录的通过只在 gw-2 补 WAN 后的短窗口内出现；gw-2 重启重建夹具后回到 `UNSUPPORTED`，gw-3 以同一配置从未通过。** 完整父项仍 **5/12**。

| 现场 | 配置 | 观察包 | `review` |
| --- | --- | --- | --- |
| gw-2（重启重建 veth 后） | VLAN LAN 1306 + VLAN WAN 1307 + 以太网 LAN（经 REST 移除不生效，读回仍含 `y306eth`） | 完整 | `UNSUPPORTED` [日志](evidence/rm-eth.log) |
| gw-3（全新首装，一次 PUT：VLAN LAN 1307 + DHCP/DNS + `nat.enabled` + VLAN WAN 1308 + 67/53） | 同 R306 通过态 | 完整 | `UNSUPPORTED` [日志](evidence/gw3-rest2.log) |
| gw-3 同配置重 PUT（200）后 2/5/10/20/30/60 s | 同上 | 完整 | 六次均 `UNSUPPORTED` [日志](evidence/timing.log) |

R297/R292（同版包、VLAN 夹具、含 WAN）在当时评审通过；本轮三台网关（gw-1 原位持有 eth0、gw-2、gw-3）稳态全部被拒。gw-2 在 R306 的那次通过，与后续差异只可能是**时间窗口**（补 WAN 后约 30 s 内）或当时的中间状态，而不是稳定的配置差异。

## 登记

- R306 的“两条准入”仍是必要条件（缺观察包接口、缺 WAN 必被拒），但**不是充分条件**；稳态下还有未定位的拒绝原因。
- gw-2 的 `y306eth`、gw-1 的 `eth0` 一旦被 Kura 持有，经 REST 移除均不生效（PUT 200、读回不变）——Config Admin 接受了请求，网络组件没有应用；需单独核对该写入的“接受但未应用”行为（#3/#4 的写路径语义）。

## 下一步（建议）

1. 用 R297 的**原脚本顺序**重做一遍全新首装（`vm-install.sh` → `companion-install`（含 `installed.py` 配对核对）→ `lan-fixture`（含 `/etc/kura-startup` 与 udev）→ `stock-resolver` → `baseline-active`（`await-model`）→ `baseline-history` → `commission`），而不是本轮的“E2E 安装 + 事后补前置”；若通过，再逐项去掉差异（E2E 安装路径、远程开关 enabled/bound、观察包安装时序、`dnsmasq` mask）定位。
2. 对比 R297 评审时的 `review.raw`（`sourceDigest`、`nativeSource`）与现在的拒绝，确认是 Core 桥回复的 `UNSUPPORTED` 还是 agent 侧的方法未注册。

## 现场

gw-1/gw-2/gw-3 均已停放（普通模式、前置齐全、接管未开始）；R21 仍唯一运行 VM。
