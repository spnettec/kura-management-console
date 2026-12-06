# R335 · R306/R316 的 `CONFLICT: native writer broker review` 定位并修复：Kura 的以太网型配置落在 veth（NM DeviceType 20）上，Agent 只把 DeviceType 1 当作 ETHERNET

父项 #6（受托接管的网络组合），关联 #3/#12。承接 R316（R277b 现场 `CONFLICT` 的剩余变量为“场景历史”）与 R306（以太网型 profile 的 `CONFLICT` 子因待定位）。本轮先排除两个假设，再用 R334 的可诊断拒绝拿到确切原因，在分支修复后于全新 VM 上走完带普通以太网 LAN 的受托接管整链。完整父项仍 **5/12**（#6 签收前另有一项本轮新登记的 REST 读回缺陷，见下）。

## 三个实验

| 实验 | VM 与现场 | 操作 | `handover review` |
| --- | --- | --- | --- |
| E1 普通 profile 参数不是原因 | `yofc-gw-9`，发行集首装 + Agent `b3dc4b7`，双 WAN | 去掉再恢复 `/etc/kura-startup/nm-owner.jvm.args`（已核对 java 命令行带该参数） | 两种情况均通过 [无参数](evidence/e1-review-without-profile.log) · [有参数](evidence/e1-review-with-profile.log) |
| E2 原位升级历史不是原因 | `yofc-gw-10`，旧集（Core `cc8b30d`/Networking `9ef768b`/Agent `9f54d9e`）首装 → 同 Root 升到发行集（`a04b2f5`/`729c661`）→ Agent 保留换版到 `b3dc4b7` → 再配双 WAN | [升级](evidence/e2-upgrade.log) · [Agent 换版](evidence/e2-upgrade-agent.log) · [评审](evidence/e2-review.log) | 通过（`UNMANAGED`，含完整准备源）[终态](evidence/e2-final-state.log) |
| E3a 以太网型接口即原因（全新 VM） | `yofc-gw-9`，在 E1 的通过态上新增一对 veth `y335eth`（NM 管理、`802-3-ethernet`、LAN `10.235.0.1/24`，与既有网段不重叠），观察包列全 | [加入](evidence/e2-eth-gw9-add.log) | **`CONFLICT`**；native writer 日志：`managed CM role differs from the actual adopted backend device` [日志](evidence/e2-eth-gw9-journal.log) |
| E3b 同上（原位升级历史 + R277b 形态） | `yofc-gw-10`，在 E2 的通过态上新增 `y336eth`（以太网 LAN + DHCP 服务器） | [加入与设备类型](evidence/e2-eth-gw10-add.log) | **`CONFLICT`**，同一条原因；设备表：`y336eth agentDeviceType 20 … NM DeviceType 20` |

## 根因

- Kura Networking 把 NetworkManager 的 `NM_DEVICE_TYPE_VETH`（20）与 `NM_DEVICE_TYPE_ETHERNET`（1）同样当作普通以太网配置：`NMDbusConnector.CONFIGURATION_SUPPORTED_DEVICE_TYPES` 含 VETH，状态转换 `NMStatusConverter`/`NMDbusConnector` 两处 `case VETH: case ETHERNET:`。因此 Kura 持有的 veth 接口在角色投影里是 `ETHERNET`。
- Agent `src/nm/roles.rs::ConfigurationRoles::adopted_nat` 只接受 `ETHERNET => 1`，遇到 DeviceType 20 即 `CONFLICT`；`src/nm.rs` 里 `wired_shape`（可编辑的有线 profile 形态）同样只认 1。
- R306 的 `CONFLICT` 与 R316 的 R277b `CONFLICT` 因此是同一件事：这两个现场都含 Kura 持有的以太网型接口，而夹具里的非 VLAN 链接全是 veth（OrbStack 上联 `eth0` 也是）。R316 留下的三个剩余变量里，原位升级与“观察包/writer root 在 Kura 运行之后才供给”由 E2 排除；“多次改配置”由 E3 排除——在通过态上只新增一个以太网型接口就得到同一条拒绝。

## 修复（Agent `23508ca`，分支 `heyoulin-kura`，**未入本版发行标签**）

- `ETHERNET` 角色采用 DeviceType 1 或 20，其他角色仍各只认一个类型；`wired_shape` 同步认 20。补两项单元测试（物理/虚拟以太网组合与拒绝项、veth 的 wired 形态）。[补丁](evidence/agent-commit-23508ca.patch)
- Linux 全量：**860 通过、0 失败、54 忽略** [日志](evidence/e3-linux-tests-full.log)。
- ARM64 包：`kura-management-agent 0.1.0~r335.23508ca-1`、配对 observer 同版本 [SHA-256](evidence/deb-sha256.txt)（[构建](evidence/e3-arm64-build.log)）。

## 实机复验（`yofc-gw-9`，发行集 + 修复后的 Agent）

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| Agent 保留换版（停 Kura、维护号 APPLIED）+ observer | audit 空、Kura 恢复 302 | [日志](evidence/e3-upgrade-agent.log) |
| 重建 `y335eth`、观察包列全 → 评审 | **通过**；设备表 `y335eth … DeviceType 20`，无拒绝 | [日志](evidence/e3-review-fixed.log) |
| commission | `UNMANAGED` → PREPARED → FENCED → nativeApply **APPLIED**（175 条规则、132 条替换）→ initialize **COMMITTED**（`d29e10f3…`） | [日志](evidence/e3-commission.log) |
| handover | seal → prepare → verify → stop（LAN 监听者 PID 保持）→ publish → start → STARTUP_VERIFIED → activate **COMMITTED**，六个 profile 含 `kura-y335eth-connection` 全部 activated | [日志](evidence/e3-handover.log) · [终态](evidence/e3-approved-owner.log) |
| 未准备 boot | 门禁拒绝 1 次 | [日志](evidence/e3-unprepared-observe.log) |
| prepare-cold → 真实 boot `1b6fe2cd…` | 受托恢复 **REBOUND**、拒绝 0、六个 profile 原 UUID 激活、forwarding 文件 root:root 0644 | [日志](evidence/e3-cold-observe.log) |
| 受托 writer 对以太网 LAN 做类型化编辑（地址 `10.235.0.1→.3` + MTU 1400，带权威双 WAN NAT 矩阵） | `wiredShape: true` → PREPARED → WAIT_CONFIRM（检查点 1）→ **COMMITTED** → archive，原 profile UUID 不变（`7a7995eb…`） | [日志](evidence/e3-edit-eth.log) |
| DHCP/DNS 回归、无 relink 再启动一次 | kura-dhcp/named active；再次 boot `dc8997ce…` 仍 REBOUND | [日志](evidence/e3-owned-services-state.log) · [日志](evidence/e3-unrelinked-restart-boot.log) |
| 终态 | `refused=0 handover-refused=0 dhcp-refused=0`，audit 空 | [日志](evidence/e3-final-state.log) |

退出码中非 0 的四项：`e3-review-fixed`（当时诊断脚本末尾的 `grep` 无拒绝行而返回 1，评审本身通过）、`e3-unprepared-observe`（门禁按预期拒绝）、`e2-eth-gw9-fixture`（接口已建并被 NM 管理后，脚本里一行显示用的 `nmcli` 字段名写错；已改正）、`e2-eth-gw9-*-diag` ×2（诊断脚本当时无执行位，改为 `bash` 调用后重取，内容在 `e2-eth-gw9-teardown.log`/`e2-eth-gw9-restore.log`）。E2 的首次 `upgrade`/`upgrade-agent` 失败是既有的三条升级围栏（直接换版被拒、Agent 须显式停），按原记录保留。

## 附带发现（已登记，未修复）

1. **网络配置 REST 的读回体不能原样回写**：任一次 PUT 之后，GET 会带回 Kura 物化的默认值（`ip6.prefix=-1`、`ip4.prefix=-1`、`dhcpServer4.*=-1` 等），把这份读回体不改再 PUT 得 400 `Malformed network value for net.interface.<x>.config.ip6.prefix: expected an IPv6 prefix between 0 and 128`。[读回体](evidence/e2-read-after.json) · [请求](evidence/e2-put-after.json) · [应答](evidence/e2-write-after.json)。R266 加入的值校验拒掉了同一服务自己发出的值；管理台不使用这条路由（源码检索无引用），影响直接走 REST 的读改写客户端。属于 #6/#4，待核定处置（校验放行“未设置”哨兵，或 GET 不回哨兵）。
2. Kura 持有的接口经 REST 从 `net.interfaces` 去掉（PUT 200）或设备被删除后，角色行仍在：观察包不列它 → `UNSUPPORTED: managed CM role endpoint has no adopted backend mapping`（R306 第 4 条的现象，现在有确切原因）[日志](evidence/e2-eth-gw9-teardown.log)。
3. 受托冷启后紧接着做类型化编辑，首次调用在“所有权为 `CURRENT_CORE_VERIFIED`”的断言处失败（当时启动日志记一条 native writer 拒绝，该段日志未存档），约 1 分钟后同一调用通过；与 R322/R334 的收敛窗口规则一致（relink 后重试 ≤ 2 分钟）[日志](evidence/e3-stale-edit-eth-settle-window.log)。

## 边界

- 物理以太网口（DeviceType 1）的正面核证仍无硬件；本轮证明的是“veth 作为以太网型接口”，以及代码路径对 1 与 20 同等处理。
- 修复与 R318 修复（`3e34e7a`）、诊断改进（`13627be`/`b3dc4b7`）同在分支，均未进 `v2026.12.0-yofc` 的 Agent；是否随下一版包/标签发布待核定。kura-networking `f8ee022` 的 bridge 日志同样未实机（R334）。
- Wi-Fi/modem 外部延期不变。

## 现场

`yofc-gw-9`、`yofc-gw-10` 用后删除（[清单](evidence/e3-vm-inventory-before-delete.log)），只留 R21；来宾原始回执已打包（[gw-9](evidence/e3-gw9-guest-records.tgz) · [gw-10](evidence/e2-gw10-guest-records.tgz)）。
