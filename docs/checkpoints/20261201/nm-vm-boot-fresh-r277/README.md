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

备用口探针未通过属夹具改名疏漏：`route-state.sh` 备用分支的 IPv6 目的地址仍为 `2001:db8:275:ff::77`，与探针的 `db8:277` 不一致，路由缺失；策略本身与 R275b 一致，记录保留不作判定。[退出码](evidence/r277-exit-codes.tsv)

## 补证：agent 打包测试在 Linux 通过

R275 的 agent 改动在 macOS 上全部 skip；本轮在 ARM64 Linux 容器运行 `test_runtime_setup` 与 `test_native_kura_peer`，初跑 4 项失败（测试夹具写入旧 drop-in 内容），对齐夹具后 **40/40 通过**（kura-management-agent `8e71fd3`）。

## 现场

VM 已 `orbctl stop` 停放保留；连同 R274、R275、R275b 共四台停放 VM。R21 仍是唯一运行 VM；R190/R21 保护点一致。本地提交未推送：kura `cc8b30d1`、kura-networking `9ef768b`、kura-management-agent `9f54d9e`/`8e71fd3`。[终态](evidence/r277-final-state.log) · [保护点](evidence/r277-protected-after.log)

## 剩余验收

备用口跨 boot 探针待以修正后的夹具地址补做；受托模式 boot 恢复沿 R116–R122；#6 其余矩阵仍按冻结台账。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-vm-boot-fresh-r277/`。
