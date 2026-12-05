# R302 · 双 WAN 双栈网关同 Root 升级到本版发行集（v2026.12.0-yofc）：普通模式主备切换与跨 boot 恢复通过

父项 #12（发行集在双 WAN 双栈场景的升级与门禁），关联 #3/#6。R277b 现场（VM `yofc-nm-vm-boot-fresh-r277b-20261205`，Root `1048743:257`）原装 Core `cc8b30d`、Networking `9ef768b`、agent `9f54d9e`，配置为双 WAN、`firewall.ipv6.nat` 两族 MASQUERADE。本轮在**同一 Root、同一配置、同一快照**上把它升到本版发行集（Core `a04b2f5` deb `563cf2f1…`、Networking `729c661` deb `ba1e18b5…`、Agent `017f799` deb `8810f872…`，SHA-256 与 `docs/releases/v2026.12.0-yofc` 一致），作为 #6 受托双 WAN 接管的前置。完整父项仍 **5/12**。

## 升级过程（三条产品围栏都按原样触发并被满足）

| 步骤 | 结果 |
| --- | --- |
| 一条 `dpkg -i` 装 Networking + Core + Agent | Networking 升到 `729c661-297` 并 configure；**Core preinst 拒绝**：“Cannot start or replace Kura Main: … Networking package is not in a settled state”（同一 dpkg 批内 Networking 尚未 configure）；**Agent preinst 拒绝**：“Explicitly stop the selected original agent before changing its runtime profile”。`dpkg --audit` 为空，旧 Core/Agent 保持 [日志](evidence/upgrade.log) · [dpkg 输出](evidence/vm/dpkg-upgrade.out) |
| 单独 `dpkg -i` Core（Networking 已 settled） | `CONFIGURED upgrade`，audit 为空，`kura-core 6.0.0+api2~git20261205025458.a04b2f5-1`；Kura 未自动重启（升级开始时它已被上一步停掉），`systemctl start kura` 后 GWT 302，合法 Main（uid 999、NNP 1、caps `0x400`），三个 profile activated、两族 4 条 MASQUERADE、forwarding 1/1，主 WAN 两族回显通过 [日志](evidence/upgrade-core.log) · [启动](evidence/start-kura.log) · [策略](evidence/policy-after-core.log) |
| 单独 `dpkg -i` Agent（已停 agent） | 仍拒绝：“Retained native profile requires original upgrade/removal maintenance; preserve all data” [日志](evidence/upgrade-agent.log) |
| 保留换版（R231 路径）：停 Kura、停 agent 与两个 enrollment socket → `kura-agent-setup prepare-material-kura-source-update --initialization-id 5ee8ba4b… --request-id 2ef4bb85… --package agent.deb --sha256 8810f872…` → `dpkg -i agent.deb` → `source-update-status` | Maintenance prepared → dpkg rc=0 → **Maintenance APPLIED, unitStarted False**，`kura-management-agent 0.1.0~r289.017f799-1`；恢复 agent/sockets 与 Kura 后 GWT 302、audit 0。第一次尝试未停 Kura 被同一围栏拒绝（`stopped('kura.service')`），保留为 [stale 记录说明](#披露) [日志](evidence/agent-retained-upgrade.log) |

## 升级后验证（普通模式，boot `31e3267b…`）

- 六包：Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`（后三包与 R277 相同未动）。
- 主用 WAN：IPv4/IPv6 UDP 回显各 1 次通过对端实见 MASQUERADE 后的 `198.51.100.1` / `2001:db8:275:2::1`，备用口零包 [探针](evidence/probe-release-primary.log)。
- 主用口二层撤销：两族目的路由经 `y277wan2`，对端实见 `198.51.100.65` / `2001:db8:275:3::1`，wan1 零包，Kura 回滚 0 次 [切备](evidence/failover-backup.log)。
- 主用口恢复：Kura 在原 profile `b56ae650…` 重新激活 `y277wan1`，两族回显再次经 wan1 通过，wan2 零包（首次探针在对端地址收敛前超时，5 s 后通过，与 R277 登记一致）[恢复](evidence/primary-restore2.log)。

## 真实 reboot（发行集，boot `e1a3aa69…`）

链路重建前：Root 与 machine-id 不变，Kura/agent/NM active，启动器基线已带回（34 处 kura 链跳转、两族 MASQUERADE、forwarding 1/1），归属拒绝 0；重建 veth 后三个 profile 以原 UUID 激活，主 WAN 两族回显通过、wan2 零包、拒绝 0 [开机](evidence/boot-observe.log) · [冷启探针](evidence/probe-cold.log)。终态：v4/v6 MASQUERADE 各 2、3 份快照、audit 0、kura-core/networking/agent/gwt/deployment/wires 六包 `ii` [终态](evidence/final-state.log)。

## 夹具记录

- R277 的 `route-state.sh primary` 把探测路由写进 NM profile，会被 Kura 的 `NMConfigurationEnforcementHandler` 回滚；本轮改为只在内核加目的路由（`r302-fixture-routes.sh`），不触碰 Kura 所属 profile。
- `packets.py check` 必须在网关根命名空间运行（它自己 `ip netns exec` 各命名空间），在 `r277-lan` 内运行会因 `ip route get … iif y277lan` 失败。

## 披露

- `agent-retained-upgrade` 的第一次尝试在停 agent 后仍被拒（Kura 在运行），rc=1；`kura-why`/`kura-why2`/`agent-units`/`agent-sockets` 是定位该围栏的只读检查。
- `exit-codes.tsv` 的 rc 是 `record.sh` 包装层的退出码；凡在命令内部以 `dpkg rc=N` 形式打印的真实退出码以其日志为准（`upgrade`=dpkg rc 1、`upgrade-agent`=dpkg rc 1）。
- 两个 dpkg 输出（`dpkg-agent-retained.out`、`maintenance.id`、`prepare-update.json`、`update-status.json`）为 root 0600，未取回；关键结果已在 [agent-retained-upgrade.log](evidence/agent-retained-upgrade.log) 中逐行打印。
- VM 已停放；再开机需 `relinks.sh` + `r302-fixture-routes.sh`。R21 仍唯一运行 VM。
