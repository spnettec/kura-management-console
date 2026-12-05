# R303 · 双 WAN 双栈网关的受托接管在评审处被拒（未闭合）：`UNSUPPORTED: registered Kura handover source unavailable`

父项 #6（受托双 WAN、IPv6 转发分片），关联 #3/#5。在 R302 已升到本版发行集（Core `a04b2f5`、Networking `729c661`、Agent `017f799`）的 R277b 现场（VM `yofc-nm-vm-boot-fresh-r277b-20261205`，Root `1048743:257`）按 R292/R297 的接管链做受托接管。**结论：评审 `network.nm.writer.handover review` 返回 `UNSUPPORTED`，真实 reboot 后相同；接管未开始（无 operation.id、无 lease、两个 owner 标记均不存在、Kura 仍为普通模式）。** 同一评审在同版发行集**全新首装**的 R297/R300 现场通过（`UNMANAGED`），差异指向“原位升级后的 Core”。完整父项仍 **5/12**。

## 已完成的前置（现场已变更，均为普通模式内的正式路径）

| 步骤 | 结果 |
| --- | --- |
| LAN 服务（接管启动器要求 `kura-dhcp`/`named` 常驻） | 经正式 REST `PUT _update` 200：`y277lan` 启用 DHCP（`192.0.2.110–115`、passDns、1 h），两族开放端口加入 67/53；`kura-dhcp.service`（dnsmasq，绑定 y277lan）与 `named.service` active，监听 `192.0.2.1:53`、`0.0.0.0%y277lan:67` [写入](evidence/lan-services.log) · [状态](evidence/lan-services-state.log) |
| 普通模式 profile 参数 | `/etc/kura-startup/nm-owner.jvm.args`（`ordinary.profile.id=profile-008c8c35…`、`ordinary.verification.enabled=true`，root 0644/0755），Kura 重启后 JVM 以 `@/etc/kura-startup/nm-owner.jvm.args` 启动 [准备](evidence/takeover-prep.log) · [参数](evidence/profile-arg.log) |
| 观察包 | `kura-management-nm-observer 0.1.0~r289.017f799-1`（deb `f4cf113e…`，与 agent 同版）安装；`/etc/kura-management-nm-observer/config.json` 接口 `y277lan/y277wan1/y277wan2` |
| commissioning | writer socket/observer socket 启动；`provision-nm-writer-root --initialization-id 5ee8ba4b…` → `rootProvisioned: true`（0:0:700，空）；agent `uid 499 / CapEff 0 / NNP 1`；旧防火墙规则摘要 `36c705c4…`/`3cc424e4…` [日志](evidence/commission.log) |

## 被拒点

`native-fence-probe.py` 第一步 `review` → `{"error":"UNSUPPORTED"}`；agent 日志：`Native NM handover request refused: UNSUPPORTED: registered Kura handover source unavailable`。[评审](evidence/review-why.log) · [重启后](evidence/review-after-reboot.log) · [直接调用](evidence/review3.log)（`network.nm.inspect` 正常返回 NM 源，`agent.status kuraAvailable=true`）。

代码路径（以当前源码为准）：`RegisteredSource::read`（`kura-management-agent/src/nm/writer_broker/commissioning.rs`）先调 `local.network_roles()`，即经桥调用 Core 的 `kura.network.roles`；Core 侧 `ManagementBridge` 对该方法只在两种情况回 `UNSUPPORTED`：`ConfigurationRevisionService` 引用为 null，或 `NetworkRolesCommand.read` 抛 `Rejected(UNSUPPORTED)`（`readRevision` 对被 `ExternalConfigurations` 持有的 PID 抛出）。本轮在来宾上没有拿到 Core 侧的原因日志（Kura 的 log4j 文件未在预期路径，journal 只有启动器行）。

## 排除项与读回

- kura-peer：`kura-peer-status` 对原号 `9c9f3e84…` 为 `APPLIED / currentReadiness READY`；`authorize-kura-peer` 重授权被拒 `Existing control-group authority requires its original migration`（保留 profile 的围栏，`authorize()` 见已有成员即拒），未改动 [状态](evidence/peer-status2.log) · [尝试](evidence/authorize-peer.log)（该次尝试在 `set -e` 下中止于两服务已停，随后立即恢复 [恢复](evidence/restart-services.log)）。
- Core 的 Java 桥由 agent 包提供（`/usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar`，`java-bridge.json` 版本 `1.0.0.202612020942`、SHA `55d18528…`），按 core-loader 协议加载，不在 `plugins/` 下（`find` 无结果是预期的）[桥元数据](evidence/agent-files.log) · [postinst](evidence/postinst-bridge.log)。
- `plugins/4s/org.eclipse.kura.core.configuration-3.0.0-SNAPSHOT.jar` 与 `plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar` 存在 [bundle](evidence/siblings.log)；`/var/log/kura/sibling-bundle-conflict.log` 只有 R277 已登记的 wireadmin 重复条目 [冲突日志](evidence/conflict-log.log)。
- JVM 参数文件只含三项 profile 属性，无 `kura.network.confirmed.provider` / `kura.configuration.external.pids` [参数](evidence/jvm-props2.log)。

## 下一步（改变动作）

1. 取 Core 侧原因：让 Core 的桥/`ConfigurationServiceImpl` 日志可见（确认 log4j 输出位置或临时提高级别），或在来宾用 OSGi 控制台核对 `org.eclipse.kura.management.bridge` 的 `revisions` 引用与 `ConfigurationRevisionService` 是否注册；区分“引用未绑定”与“PID 被外部 owner 持有”。
2. 对照实验：在**全新首装**本版发行集的普通模式网关上做同一 `review`（R300 的 `yofc-gw-*` 或新建），若得到 `UNMANAGED`，则把“原位升级 Core 后桥不可用”登记为升级缺陷候选（#3/#12 的发行门禁项）。
3. 通过后再继续 R297 的 commissioning → handover → 受托双 WAN/IPv6 转发分片验证。

## 现场与披露

- VM 已停放；现处普通模式、本版发行集、LAN 带 DHCP/DNS、观察包已装、writer root 已供给、Kura 以普通 profile 参数启动；再开机需 `relinks.sh`（DHCP/named 随 y277lan 回来）。R21 仍唯一运行 VM。
- 两次失败尝试（`authorize-peer` 中止、`review` 直接调用时 agent 已停）均已在同一分钟内恢复，无 UNKNOWN 事务产生；接管从未开始。
