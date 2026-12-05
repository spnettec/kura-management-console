# R291 · 交还发布评审 `UNMANAGED_CORE` 根因与 Core 修复

承接 [R290 续](../nm-cross-boot-r290/README.md)：受托网关在退役、逆向、交还源核定之后，Core 发布评审返回 `UNMANAGED_CORE`，根因未定位。本轮定位为 **Core 对 Networking drop-in 的摘要钉死未随 kura-networking 升级更新**，修复并重打 Core（kura `a04b2f5`）；实机链路在 [R292](../nm-handback-chain-r292/README.md) 闭合。完整父项仍为 **3/12**。

## 根因

- kura-networking `9ef768b`（R275）把 `/usr/lib/systemd/system/kura.service.d/kura-networking.conf` 改为同时把 `firewall.service` 列入 `Wants=`/`After=`，摘要由 `06589b8d…` 变为 `dd9d53c2…`。当时只审阅了 Core 读取器 `kura_journal_export.NETWORKING_SHAS`（kura `cc8b30d1`）。
- Core `kura_key_store.NETWORKING_DEPENDENCIES_SHA` 与 `kura_reboot_broker.NETWORKING_SHA256` 仍钉在 `06589b8d…`。`kura_key_generation.Generations.unit()` 经 `check_networking_dropin` 把该 `Refused` 转成 `UNMANAGED_CORE`，所以 Core 停机检查（交还发布评审、generation 启动/恢复）与重启代理的配对检查在已发行的 Core `265e788` + Networking `9ef768b` 组合上一律拒绝。
- 未改产品文件的完整回溯：从 `/opt/eclipse/kura/bin` 直接导入未修改的 helper 调 `recovery_input`，定位到 `kura_key_store.py:483 Unexpected Networking drop-in for published credentials` → `kura_key_generation.py:114 UNMANAGED_CORE`。[回溯](evidence/vm/r290-scene-trace-review3.log)
- 更正：R290 续末尾记录的 `RECOVERY_INPUT_REFUSED` 是调试补丁的副产物——改动 helper 文件会破坏 `lifecycle.assets()` 的包清单校验（`Installed key-service asset differs from its package manifest`）。[副产物](evidence/vm/r290-scene-debug-traceback.log)

## 修复（kura `a04b2f533a`）

`kura_key_store.py` 与 `kura_reboot_broker.py` 改为接受两份已审阅的 vendor 模板（`06589b8d…`、`dd9d53c2…`）；实装 drop-in 仍须等于 Networking 包内模板，其他内容一律拒绝。新增回归：已发布凭据接受带防火墙排序的 drop-in、多出任何行即拒；重启代理配对对两份模板分别验证。[源码 lineage](evidence/core-lineage)

| 验证 | 结果 |
| --- | --- |
| `test_crypto_key_lifecycle.py` / `test_reboot_broker.py` / `test_journal_export.py`（`python:3.12-slim`，root） | OK（修改前后；macOS 上这两份因 `/lib` 别名等环境原因本就报错，前后一致） |
| `distrib/src/test` 全量 discover（容器） | 1376 项，failures=30 errors=340，与基线逐项相同（均为环境依赖） |
| 构建（clock/dhcp/bind 回归 → build-support → core-reactor → core-deb，全部 rc 0） | `kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb`，SHA-256 `563cf2f1…` [摘要](evidence/core-sha256.txt) |

未改动并登记：kura-management-agent `runtime_identity.rs` 的 `CORE_NETWORKING_DEPENDENCIES_SHA256` 仍为旧摘要，只影响“Networking 已移除”豁免分支（`expected == 旧摘要`），在 R292 现场不触发；供 #3 的移除流程核定。

## R290现场的续接试验（停放保留）

把新 Core 原位升级到 R290 的退役网关：`dpkg -i` 审计干净、版本 `a04b2f5`、双文件含新摘要、Kura 保持停机、Agent/NM/firewall-boot 保持。[换版](evidence/vm/upgrade-core.log) 但交还源核定仍拒绝：`CONFLICT: retained startup input changed during publication`——Agent 的原生启动档案把 `bin/kura_key_store.py` 等 8 个 Core 文件按摘要绑定在接管时（[漂移](evidence/vm/startup-profile-drift.log)、[拒绝](evidence/vm/trace-source-after-upgrade.log)）。

结论：**退役/交还挂起期间不接受 Core 升级**，属于围栏语义（交还源必须证明仍是退役时的 Core）。由此登记一项运维缺口：因本缺陷已退役且 Core ≤ `265e788` 的网关在原位没有合法续接路径（旧 Core 发布评审必拒，新 Core 又进不了交还源）。R290 VM 以 Core `a04b2f5` + `retirement.json` 停放，Kura 开机被门禁正确拒绝。[终态](evidence/vm/final-state.log) 修复只能经新装或接管前升级生效，R292 据此重跑整条链。

## 夹具记录

- OrbStack 来宾默认无 udevd：`relink.sh` 在 `test -S /run/udev/control` 处退出，须先起 `systemd-udevd-control.socket`/`-kernel.socket` 与 `Type=notify` 的 udevd 再 `udevadm --settle`（[补全](evidence/vm/r290-scene-relink-boot4-finish.sh)）。
- 跨 boot 后 veth/netns 消失，`native-nm-startup retired-handback-source-fd` 先报 `UNSUPPORTED: NM bus source unavailable`，relink 后才能到 Core 侧检查。
- R290 VM 停放（`park` rc 0）。本目录证据可用 `shasum -a 256 -c SHA256SUMS` 核对。
