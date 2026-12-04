# R275 · 普通模式跨 boot 策略恢复的修复尝试：启动器路径已证实，配对包已构建，VM 复验被归属读取器阻断（修复未完成）

承接 R274 的缺陷候选。本轮在 R274 VM 上手工证实遗留启动器路径可恢复基线且其后发布全部成功；据此在 kura-networking 落地"让 Kura 每次启动都拉起并等待启动器"的修复，并按配对门禁要求同步更新 agent 的审阅模板、重打 agent 包；两者在新 VM 上正式安装通过，但复验暴露第二处交互：启动器在开机先于 Kura 运行后，agent 的归属读取器对 NM 归属回答 `NM_OWNERSHIP_UNREADABLE`，NM provider 拒绝一切更新，策略从未写入。**修复未通过，记为进行中。** 完整父项仍为 **3/12**。[R274](../nm-vm-boot-r274/README.md)

## 启动器路径的手工证实（R274 VM）

`systemctl start firewall.service` 后：`-P INPUT DROP`、`-A INPUT -j input-kura`，filter/nat 各 23 条 v4、59 条 v6 kura 规则，两族 forwarding=1，并写入绑定当前 boot 的新 boot-restore 记录；随后经正式 REST 重新应用返回 200，`check-policy` 两族 4 条 MASQUERADE 通过，发布实例 `@13`–`@16` 全部 `Deactivated successfully`，不再 CONFLICT。[手工运行](evidence/r274-launcher-manual-run.log) · [发布实例](evidence/r274-publish-instances-after-launcher.log) · [策略](evidence/r274-policy-after-launcher.log)

R274 VM 上的接线诊断：`firewall.service`（Networking 包，`/opt/eclipse/kura/bin/firewall`）`enabled: disabled`，`kura.service` 未排在其后；该启动器在普通模式下 exec `kura_firewall_boot.py networking` 重放记录基线；Networking 的 postinst（`kura_network_install.sh`/`kura_network_unit.py`）只维护 `kura.service.d/kura-networking.conf` drop-in，从不启用该单元。[接线诊断](evidence/r274-launcher-diagnosis.log)

## 修复落地

- **kura-networking `9ef768b`**：`kura-networking.conf` drop-in 增加 `Wants=firewall.service` 与 `After=firewall.service`（受托模式下启动器自行退出，无害）；`kura_network_unit.py` 的 `LEGACY_SHA256` 改为已审阅前代集合，升级可替换原 drop-in；新增 `tests/test_networking_service_dropin.py`。脚本测试 38 项通过；正式构建 `kura-networking-3.0.0~git20261204214306.9ef768b-275_all.deb`（SHA `dc1b022a…`），回归 2,292 项 0 失败。[谱系](evidence/r275-networking-lineage) · [测试汇总](evidence/r275-formal-tests-summary.tsv) · [构建命令](evidence/r275-build.command)
- **kura-management-agent `9f54d9e`**：首次在新 VM 安装时被配对门禁拒绝 `Core Networking drop-in differs from its reviewed package template`（R224/R254 的有意设计），遂更新 `runtime_setup.py` 的 `REVIEWED_NETWORKING_DROP_INS`（新增 `dd9d53c2…`，保留 `06589b8d…` 为前代）；agent 的 ELF 未变，按 R260 流程用登记 ELF 重新打包 `kura-management-agent_0.1.0~r275.9f54d9e-1_arm64.deb`（编译源输入与 R260 一致）。macOS 上 agent 打包测试全部 skip（需 Linux）。[agent 谱系](evidence/r275-agent-revision) · [二进制谱系](evidence/r275-agent-binary-lineage.txt) · [deb](evidence/r275-agent-deb-path)

新 Debian 13 ARM64 VM `yofc-nm-vm-boot-restore-r275b-20261205` 以修复后的两包走正式 `vm-install.sh`：载荷校验、配对 `PACKAGE-PAIR core=8a029dc6… agent=b1d7f688…`、Agent 三项授权 READY、`== install done ==`；开机时 `firewall.service` 在 Kura 之前 `Finished`（journal `0 0`），Kura 随后启动。[安装](evidence/r275-r275b-install.log) · [夹具续接](evidence/r275-r275b-fixture-resume.log)

## 第二处交互（阻断复验）

Kura 启动与每次配置更新均记录 `NMConfigurationServiceImpl - Network update refused: NM_OWNERSHIP_UNREADABLE: preserve installation`（本轮三次启动、一次 REST PUT 全部如此）；正式 REST 返回 200 但内核无任何 NAT 规则，`/var/lib/kura-legacy-firewall/rules/` 为空，无发布实例产生；`/etc/kura` 与 framework 目录均无 owner 标记文件。即：启动器在开机先于 Kura 建立遗留 boot-restore 产物后，agent 的归属读取器无法归类 NM 归属。R274（启动器未运行）无此现象。[拒绝记录](evidence/r275-r275b-ownership-refusal.log) · [发布诊断](evidence/r275-r275b-pre-reboot-publish-diagnosis.log) · [归属服务](evidence/r275-r275b-ownership-diagnosis.log)

结论：修复不能只靠启用并排序启动器；还需 agent 的归属读取器把遗留启动器的 boot-restore 产物识别为"遗留归属（可读）"，或在普通模式下由读取器给出明确的归属答案。这是下一轮的工作，本轮**不记为通过**。

## 现场与状态

三台 VM 均已 `orbctl stop` 停放并保留：R274（缺陷现场）、R275（配对门禁拒绝的半装现场）、R275b（修复后安装但归属阻断）。R21 仍是唯一运行 VM；R190/R21 保护点一致。两处本地提交（kura-networking `9ef768b`、kura-management-agent `9f54d9e`）未推送。[停放](evidence/r275-r275b-final-state.log) · [保护点](evidence/r275-protected-after.log) · [测试 VM](evidence/r275-only-running-test-vm)

## 下一步

1. 定位 agent 归属读取器对 `NM_OWNERSHIP_UNREADABLE` 的判定（`kura-management-agent` 的 network-ownership 读取路径与 `/var/lib/kura-legacy-firewall/boot-restore` 的关系），设计普通模式下"启动器产物 = 遗留归属"的识别；
2. 同步更新 agent（Rust/打包）与可能的 Networking 读取侧，重打配对包；
3. 以 R275 同一 VM 流程复验：reboot 后无干预即恢复策略并通流量。

去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-vm-boot-fix-r275/`、`nm-vm-boot-restore-r275/` 与 `nm-vm-boot-restore-r275b/`。
