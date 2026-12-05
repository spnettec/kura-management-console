# R316 · R277b（双 WAN）按“relink 后先重启 Kura”复评：由 `UNSUPPORTED` 变为 `CONFLICT`，去掉 IPv6 NAT / 第二 WAN / 全部 NAT 后仍 `CONFLICT`（未闭合）

父项 #6（受托双 WAN）。承接 R315 根因。本轮在 R277b（本版发行集、原位升级、双 WAN、`firewall.ipv6.nat`、R303 已配 DHCP/DNS、observer 覆盖全部接口、writer root 已供给）上：开机 → `relinks.sh` → 启动 observer/writer socket → **重启 Kura**（GWT 302、kura-dhcp/named active、三个 profile activated）→ 评审。**结果：`CONFLICT: native writer broker review`**（不再是 `UNSUPPORTED`，R315 的根因修复对该现场同样生效）。完整父项仍 **5/12**。

| 步骤（经正式 REST，PUT 均 200） | `review` |
| --- | --- |
| 重启 Kura 后的原配置（双 WAN、v4/v6 NAT、DHCP/DNS LAN） | `CONFLICT` [日志](evidence/kura-restart.log) |
| 清空 `firewall.ipv6.nat`（ip6 nat masquerade 0） | `CONFLICT` [日志](evidence/ipv6nat-off.log) |
| 再停用 `y277wan2` 两族（NM 只剩 lan/wan1） | `CONFLICT` [日志](evidence/wan2-off.log) |
| 再清空 `firewall.nat`（两族 masquerade 0；LAN `nat.enabled` 属性仍在） | `CONFLICT` [日志](evidence/nat-off.log) |
| 用 R304 的原请求体还原（双 WAN、两族 NAT 各 2、三 profile activated） | — [日志](evidence/restore2.log) |

其他读回：旧防火墙规则文件随每次 PUT 重写且含 67/53 规则（3 处）；Kura 日志只有 `eth0`（OrbStack 上联 veth，Kura 未配置）被 “Disabling...” 的常规告警，无防火墙错误 [日志](evidence/rules-state.log)。

## 结论与下一步

- R315 的夹具规则有效：R277b 的拒绝从 `UNSUPPORTED` 推进到 `CONFLICT`（agent 侧原生 writer broker 评审）。
- `CONFLICT` 与 IPv6 NAT、第二 WAN、NAT 规则无关，剩余变量是 **R277b 的场景历史**（原位升级 Core、R303 多次配置改动、观察包/writer root 事后补装）以及可能的 LAN IPv6+DHCP 组合。
- **建议下一步（R317）**：不再修 R277b，改为在全新 VM 上按 R297 链首装，再经 REST 配成双 WAN（主/备）+ DHCP/DNS LAN，按 R315 规则评审后走接管链，做受托双 WAN 主备与 IPv6 分片；若通过，R277b 的 `CONFLICT` 即登记为“原位升级/多次改配置现场的受托接管不可用”（#3/#6，待核定）。

## 现场

R277b 配置已还原并停放（普通模式，接管未开始，无 operation/lease）；R314 `yofc-gw-2` 运行中（评审通过，接管未开始）；R21 仍常驻。
