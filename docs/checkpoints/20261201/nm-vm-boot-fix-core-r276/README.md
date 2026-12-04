# R276 · 跨 boot 策略恢复修复收尾：Core 审阅启动器排序 drop-in，两次真实 boot 后策略与流量恢复

承接 R275。R275b VM 上的 `NM_OWNERSHIP_UNREADABLE` 定位到 Core 读取器：`kura_journal_export.py` 的 `paired_unit(main=True)` 只放行哈希在 `NETWORKING_SHAS` 内的 Networking drop-in，新 drop-in `dd9d53c2…` 不在集合里 → `UNPAIRED_EXPORT` → 读取器断连 → Java 侧 `NM_OWNERSHIP_UNREADABLE`。本轮在 Core 加入该审阅哈希、正式重打 Core 包、在 R275b VM 升序换版并经历两次真实 boot：启动器均在 Kura 之前完成，归属拒绝 0 次，22 个发布实例全部成功，NAT 策略恢复，经 wan2 的两族 UDP 回显通过。**R274 缺陷候选的三层修复闭合。** 完整父项仍为 **3/12**。[R275](../nm-vm-boot-fix-r275/README.md) · [R274](../nm-vm-boot-r274/README.md)

## 第三层修复与正式包

- **kura `cc8b30d1`**：`NETWORKING_SHAS` 增加 `dd9d53c293cc833747dd454188c47e9b0f10a4eca0eb8ebc23c0025a6532a2bf`（保留两个前代）。`test_journal_export` 12 项、`test_firewall_publish` 3 项通过。[谱系](evidence/r276-core-lineage)
- 按 R228 模板从登记提交正式构建：build-support → Core reactor → aarch64 deb，dhcp/bind 回归先行，全部退出码 0；`kura_6.0.0+api2~git20261204215931.cc8b30d-1_arm64.deb` SHA-256 `4aa98e4482f458101a086f56fdf9aa82596c6c17bffd04cbb5783cff57ea554b`。[构建退出码](evidence/r276-exit-codes.tsv) · [摘要](evidence/r276-core-sha256.txt)
- 在 R275b VM（已装 Networking `9ef768b-275` 与 agent `0.1.0~r275.9f54d9e-1`）停 Main 后 `dpkg -i` 升序换版：`6.0.0+api2~git20261203225448.b72be74-1 → …20261204215931.cc8b30d-1`，`dpkg --audit` 为空，已装读取器含新哈希。[升序](evidence/r276-upgrade-versions.txt) · [换版](evidence/r276-core-upgrade.log)

## 两次真实 boot

| boot | 启动器先于 Kura | 归属拒绝 | 发布实例 | 策略 | 流量 |
| --- | --- | --- | --- | --- | --- |
| `beed018b…` | `Finished firewall.service` 06:03:45.38 → `Started kura.service` 06:03:46.32 | 本 boot **0** | 重建链路并经正式 REST 重新应用后 **22 个全部成功** | `check-policy` 两族 4 条 MASQUERADE | 探测路由随 reboot 前的旧 profile UUID 失效，首次探针无路由（未补路由） |
| `7f7d4fbb…` | `Finished firewall.service` ×1 | 本 boot **0** | — | 探针前已生效 | 给重建后的 wan2 profile 补回夹具路由后，经 wan2 的 IPv4/IPv6 回显均通过，wan1 零包 |

[第一次 boot](evidence/r276-boot-after.log) · [重新应用](evidence/r276-rest-reapply.log) · [策略](evidence/r276-policy-after-reapply.log) · [发布实例](evidence/r276-publish-instances.log) · [第二次 boot](evidence/r276-second-boot.log) · [路由](evidence/r276-routes-restore.log) · [探针](evidence/r276-probe-fixed-boot-2.log)

观察到的既有现象（不属本修复）：reboot 后 Kura 为 lan/wan2 重建了 NM 连接（新 UUID），wan1 连接未自动重选，需 `nmcli device set … managed yes` 与等待；夹具写入旧 profile 的探测路由随之失效。R121/R265 已记录过冷启后的连接重选与显式激活。

## 记录分类

退出码非零的记录均为产品观察或夹具时序，不是脚本错误：`boot-after`/`second-boot`（链路重建前无 NAT 规则）、`nm-manage`/`nm-settle`（profile 未在窗口内自动激活）、`policy-after-boot`/`routes-backup`/`probe-fixed-boot`（路由缺失）、`ownership-this-boot`/`publish-instances`（记录命令本身因 `grep -c` 返回非零）。[退出码](evidence/r276-exit-codes.tsv)

## 三层修复汇总

| 层 | 提交 | 内容 |
| --- | --- | --- |
| Networking | kura-networking `9ef768b` | drop-in `Wants=/After=firewall.service`，前代 drop-in 可升级，2,292 项回归 |
| Agent | kura-management-agent `9f54d9e` | 审阅模板加入新 drop-in 哈希，登记 ELF 重打 `0.1.0~r275.9f54d9e-1` |
| Core | kura `cc8b30d1` | 读取器 `NETWORKING_SHAS` 加入新哈希，正式重打 `…cc8b30d-1` |

三处提交均为本地未推送。VM R275b 已 `orbctl stop` 停放（R274、R275 两台亦停放保留）；R21 仍是唯一运行 VM；R190/R21 保护点一致。[终态](evidence/r276-final-state.log) · [保护点](evidence/r276-protected-after.log)

## 剩余验收

跨 boot 后 NM 连接自动重选（wan1 未自动激活）与探测路由的持久化属夹具/既有行为，另行核定；受托模式的 boot 恢复沿 R116–R122 原件；#6 其余矩阵仍按冻结台账。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-vm-boot-fix-core-r276/`。
