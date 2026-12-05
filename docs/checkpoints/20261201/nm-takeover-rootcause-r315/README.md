# R315 · 根因：Kura 在其 NM 设备出现之前启动时，受托评审被拒（`UNSUPPORTED`/`INTERNAL`）；设备齐全后重启 Kura 即恢复

父项 #6（受托接管）。R303–R314 排除了安装路径、运行时长、远程开关、中心登记、前置顺序、配置形态、NM dns/rc-manager。本轮在**同一台 VM**上做出可逆复现，得到根因。完整父项仍 **5/12**。

| 同一台 VM 的时序 | `review` | 证据 |
| --- | --- | --- |
| R314 `yofc-gw-2`：首装（无 reboot）、配置、observer、writer root；+20 分钟 | 通过 | [time-check](evidence/time-check.log) |
| R312 `yofc-gw-4`（已登记中心）：reboot 前 | 通过 | R312 |
| R312：**reboot 后**（夹具 veth 不在、kura-dhcp/named inactive） | **`UNSUPPORTED`**；启动 observer/writer socket 后仍 `UNSUPPORTED` | [time-check](evidence/time-check.log) · [socket](evidence/socket-hypothesis-r312.log) |
| R314：**reboot 后** | **`UNSUPPORTED`** | [日志](evidence/reboot-flip-r314.log) |
| R314：relink（veth 回来、kura-dhcp/named active、upstream 起）后，不重启 Kura | **`INTERNAL: native writer broker review`**（6 次，约 50 s） | [日志](evidence/relink-after-reboot.log) · [复测](evidence/upstream-after-reboot.log) |
| R314：**`systemctl restart kura`** 后 | **通过**（两次） | [日志](evidence/kura-restart-after-relink.log) |

## 解释了此前全部现象

- 所有被拒的评审（R303 R277b、R305 gw-1、R306 gw-2 relink 后、R307 gw-2/3、R310 gw-4）都发生在 **reboot/relink 之后而未重启 Kura**；所有通过的评审（R292/R297 的 lan-fixture、R304 gw-1、R309/R311/R312/R314）Kura 都在设备存在后启动或重启。
- R306 gw-2 的“瞬态通过”：补 WAN 后未 reboot 即评审 → 通过；之后 relink（reboot）→ `UNSUPPORTED`。
- 错误码随状态变化：无 LAN 服务 `UNSUPPORTED`，LAN 服务回来后 `INTERNAL`，均不是真实原因。

## 登记（#3/#6，供核定是否作为产品缺口）

- **现象**：Kura（`NetworkConfigurationService`/NM provider）在其 NM 设备尚不存在时启动，之后设备出现（夹具 relink；现网对应 USB/热插拔网卡、晚于 Kura 就绪的 VLAN 父口），受托接管评审持续被拒；重启 Kura 后恢复。说明评审所依赖的“已注册 Kura 源”绑定在 Kura 启动时的 NM 设备视图上，设备后到时不刷新。
- **可诊断性**：拒绝码 `UNSUPPORTED: registered Kura handover source unavailable` / `INTERNAL: native writer broker review` 未能指向“设备晚于 Kura”，排障成本高（本轮 12 轮）。
- 现网常规部署设备先于 Kura 存在，不触发；但受托接管的设计目标包含“后到设备”场景时需修复或至少给出可诊断的拒绝。

## 现场

R314 `yofc-gw-2` 运行中（评审通过，接管未开始）；R312 `yofc-gw-4` 停放；`yofc-gw-4-r310` 停放（现场经多次改动，仅作对照）；R21 仍常驻。
