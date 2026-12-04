# R277 · 三个修复包全新首装后跨真实 boot 无干预恢复策略与流量

推进父项 #6、#12，关联 #3。R275b 验证的是"首装修复后 Networking/agent + 升级 Core"的混合路径；本轮用 Core `cc8b30d`、Networking `9ef768b`、agent `9f54d9e` 三个修复包在新 Debian 13 ARM64 VM 走正式 `vm-install.sh` **全新首装**，经真实 reboot 后**不做任何手动干预**：启动器先于 Kura 完成并带回记录基线，三个 NM profile 以原名重新激活，12 个发布实例全部成功、归属拒绝 0 次，NAT/转发策略恢复，主 WAN 两族 UDP 回显通过。R274 缺陷的修复在首装路径上闭合。完整父项仍为 **3/12**。[R276](../nm-vm-boot-fix-core-r276/README.md) · [R275](../nm-vm-boot-fix-r275/README.md)

## 首装

新隔离 VM `yofc-nm-vm-boot-fresh-r277b-20261205`（主机名因夹具改名叠加多一个 b，断言一致）。六包经 stdin 送入并校验，`vm-install.sh` 安装 `kura-core 6.0.0+api2~git20261204215931.cc8b30d-1`、`kura-management-agent 0.1.0~r275.9f54d9e-1`、`kura-networking 3.0.0~git20261204214306.9ef768b-275`，`== install done ==`。夹具完成时内核已有启动器建立的 10 条 kura 链，`firewall.service` `Result=success`。双栈双 WAN 配置经正式 REST 写入 200，策略两族 4 条 MASQUERADE，合法 Main，主 WAN 两族回显通过。[安装](evidence/r277-install.log) · [夹具](evidence/r277-fixture.log) · [REST](evidence/r277-rest-before.log) · [策略](evidence/r277-policy-before.log) · [Main](evidence/r277-main-before.log) · [主用](evidence/r277-probe-primary.log)

## 真实 reboot（无干预）

| 时点 | 观察 |
| --- | --- |
| 开机 | boot_id `f705a455…` → `2da92ff9…`；`Finished firewall.service` 06:15:30.6 → `Started kura.service` 06:15:31.6 |
| 链路重建前 | 归属拒绝 **0**，内核 25 条 kura 链、`postrouting` 2 条 MASQUERADE（记录基线已重放），两族 forwarding=1 |
| 重建 veth 并交 NM 管理后 | `kura-y277lan-connection`、`…wan1…`、`…wan2…` **以原名激活**（本轮无 UUID 重建），策略两族 4 条 MASQUERADE，12 个发布实例全部 `Deactivated successfully`，拒绝 0 |
| 流量 | 主 WAN IPv4/IPv6 回显各 1 次通过，备用口零包 |

[开机](evidence/r277-boot-after.log) · [激活](evidence/r277-manage.log) · [策略](evidence/r277-policy-restored.log) · [发布实例](evidence/r277-publish-instances.log) · [跨 boot 探针](evidence/r277-probe-after-boot.log)

备用口探针在本轮未通过，当时记为夹具改名疏漏；实际原因见下文“补证”——VM 内 Kura 配置、对端命名空间和探针全部是 `db8:275` 地址段，先前“改名不一致”的判断不成立，真正阻断是 Kura 对 profile 的归属回滚。记录保留不作判定。[退出码](evidence/r277-exit-codes.tsv)

## 补证：第四次真实 boot 的备用口与主用恢复（2026-12-05）

前两次补做（`third-boot`、`relinks-3`/`manage-3`、`routes-backup-2/-3`、`probe-backup-2/-3`）均未通，且当时把 VM 内 `route-state.sh` 与 `packets.py` 改成了 `db8:277` 地址段。核对 [REST 原配置](evidence/r277-request-initial.json)、对端命名空间脚本和主用通过的记录后确认：VM 内 Kura 配置、三个命名空间与探针原本统一是 `2001:db8:275::`，“地址不一致”的判断不成立，已把两份夹具改回 `db8:275`。

真正的阻断是**产品行为而非地址**：夹具用 `nmcli connection modify` 给 Kura 所属的两条 WAN profile 写探测路由并断开主口后约 4 秒，Kura 的 `NMConfigurationEnforcementHandler` 记录“Roll-back to cached configuration”，以 uid 999 重写三条 profile（`ipv4.routes,ipv6.routes` 被清空）并重新激活主口。也就是说，被断开的主口会被 Kura 按自己的配置拉起，写进 profile 的夹具路由会被回滚。[夹具写入后](evidence/r277-enforcement-after-fixture-pin.log) · [回滚时 Kura 日志](evidence/r277-enforcement-during-backup.log)

据此修正夹具（只改夹具，不改产品）：主用口在其对端命名空间做二层 down（Kura 无法重新激活不可用设备），等待 8 秒让归属回滚过去，探测路由只写入内核而不动 Kura 的 profile。

| 步骤 | 观察 | 证据 |
| --- | --- | --- |
| 第四次真实 boot `6f8b886c…` | 启动器基线在链路重建前已存在（25 条链、两族 MASQUERADE、forwarding=1），归属拒绝 0；链路重建并交 NM 后三个 profile 以原 UUID 激活，策略 4 条 MASQUERADE | [开机](evidence/r277-fourth-boot.log) · [激活](evidence/r277-manage-5c.log) |
| 主用口二层撤销 | `y277wan1` 20 (unavailable)，两族目的路由经 `y277wan2`，源 `198.51.100.65` / `2001:db8:275:3::1` | [路由](evidence/r277-routes-backup-5.log) |
| 备用口报文 | 经 wan2 两族 UDP 回显各 1 次通过，对端实见 MASQUERADE 后的 wan2 地址；wan1 零包 | [探针](evidence/r277-probe-backup-5.log) |
| 策略 | 两族 4 条 MASQUERADE | [策略](evidence/r277-policy-backup-3.log) |
| 主用口恢复 | 对端链路 up 后 Kura 在原 profile `b56ae650…` 上重新激活 `y277wan1`；对端 IPv6 全局地址在链路 down 时被内核清除，夹具补回后两族回显经 wan1 通过，wan2 零包 | [恢复](evidence/r277-primary-restore.log) · [对端地址](evidence/r277-peer-address-restore.log) · [探针](evidence/r277-probe-recovered-3.log) |

首次恢复探针 IPv6 超时（`probe-recovered`、`probe-recovered-2`）即上述对端地址缺失（`2001:db8:275:2::2 FAILED`），属夹具对端状态，不是网关转发问题；[地址读回](evidence/r277-address-converged.log) 保留。`manage-5`/`manage-5b`、`third-boot` 三条 rc≠0 为脚本错误且发生在任何客户机变更之前（`set -e` 下的 `grep -c`、错误目录下的 `cat`、不存在的通配），有效读回见 `manage-5c` 与 `fourth-boot`。[退出码](evidence/r277-exit-codes.tsv)

结论：R277 修复后的首装在第 2、3、4 次真实 boot 均为 0 次归属拒绝；第 4 次 boot 上完成“主用 → 备用 → 主用恢复”的整条链，主备切换全程策略未变、无需重新应用。同时登记一条产品行为供 #6 核定：普通模式下被断开的 WAN 会被 `NMConfigurationEnforcementHandler` 按缓存配置重新激活，外部对 Kura 所属 profile 的修改会被回滚。VM 已停放，R21 仍为唯一运行 VM，保护点与主记录逐字节一致。[终态](evidence/r277-final-state-4.log) · [保护点](evidence/r277-protected-after-4.log)

## 补证：agent 打包测试在 Linux 通过

R275 的 agent 改动在 macOS 上全部 skip；本轮在 ARM64 Linux 容器运行 `test_runtime_setup` 与 `test_native_kura_peer`，初跑 4 项失败（测试夹具写入旧 drop-in 内容），对齐夹具后 **40/40 通过**（kura-management-agent `8e71fd3`）。

## 现场

VM 已 `orbctl stop` 停放保留；连同 R274、R275、R275b 共四台停放 VM。R21 仍是唯一运行 VM；R190/R21 保护点一致。四处提交已于 2026-12-05 快进推送（kura `cc8b30d1`、kura-networking `9ef768b`、kura-management-agent `9f54d9e`/`8e71fd3`）。[终态](evidence/r277-final-state.log) · [保护点](evidence/r277-protected-after.log)

## 剩余验收

受托模式 boot 恢复沿 R116–R122；#6 其余矩阵仍按冻结台账。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-vm-boot-fresh-r277/`。
