# R221–R223 · 受托 VLAN 的到期恢复与冷启动门禁

2026-12-04。父项 #5、#6，关联 #3 的启动门禁。沿用 R220 已正式配对的 Agent、observer 和 Core 等发行包。R221 仅续查已确认的 R220 原 Root，R222 和 R223 为分别登记的 Debian 13.7 ARM64 隔离现场。三者分时运行，无 Docker 外部网络和宿主挂载。[R220 配对与已通过条件](../nm-broker-vlan-r220/README.md)

## R221 · 原 R220 的共享基线拒绝

同一容器 `3c24bbec8c80c3de38891acec27f49ce1bfb1001aee1533c5be52764ed0f650f` 重启后，系统 Root `1048610:13034766` 保持。Linux boot ID 为 `0a772a86-c508-404d-8e6a-5f2abbf021ce`，网络命名空间 inode 从 `4026532762` 变为 `4026532760`。正式 `kura-networking-shared-firewall-boot.service` 拒绝发布，`kura-management-nm-firewall-boot.service` 随之失败，Core Main PID 为 0。原内核的 159 条规则有 114 条接管标记。未被接管的两条夹具回环放行存在于 IPv4 和 IPv6 的 filter INPUT，正式 Networking 模型没有这两条。当前内核为空，两条正式发布链均无回执。原 25 件证据停机前后匹配，已重新停放。[启动观察](r221/initial-status.log) · [正式拒绝](r221/official-firewall-restore.log) · [原规则差异](r221/refused-original-retained.log) · [停机原件](r221/stopped-after-rc.log)

## R222 · 原件设备号变化与命名空间编号复用

独立容器 `1553be2fa521d7d404720d800e8cf0b942b10589e7f72036a59739a32582a59e` 使用正式网络配置和原防火墙模型，无夹具放行规则。实际内核 157 条规则，114 条起原接管号。通过正式 broker 把持久 VLAN 222 确认为 `.15` 和 `::15`，新地址在两族 UDP 实收及实际 VLAN 标签中得到验证。接管号 `aa3a0396-8f5f-4e37-8d20-315a2a13e9d4`，确认号及归档见原回执。[原接管](r222/commissioning.log) · [确认与报文](r222/confirm-for-restart.log) · [停机前历史](r222/audit-before-park.log)

| 实际启动 | 观察 |
| --- | --- |
| 网络命名空间换代，overlay 设备号变化 | 同一容器中，系统设备号从 `1048610` 变为 `1048696`，系统、writer Root 和初始策略文件各自 inode 保持。正式启动按物理原件校验报 `original initialized policy is missing or changed`。原策略字节和已确认历史匹配，当前内核为空，Core 保持 PID 0。继续采用原物理身份。[现场](r222/restart-initial-readback.log) · [原始摘要与无发布证明](r222/refused-device-invariant.log) |
| 系统 Root 匹配，原命名空间编号被复用 | 系统 Root 仍为 `1048610:13060500`，网络命名空间数字身份再次为 `5:4026532760`，Linux boot ID 相同。正式恢复要求新物理代并拒绝，实际内核为空。Core 门禁却返回 `ORIGINAL_EPOCH`，Java Main 实际启动为 PID 682。发现后已停止 Main。当前源码 `require_native_core_boot_at` 在原 epoch 相等时核对文件绑定，未在该分支证明实际内核基线存在。该路径列为正式启动门禁缺陷。[恢复拒绝与原代判断](r222/original-root-epoch-gate.log) · [空内核、Main 与无恢复回执](r222/recycled-epoch-readback.log) |
| 保留旧命名空间后再次启动 | 临时轻量容器只保留测试命名空间引用，已释放。实际网络命名空间变为 `5:4026532973`，文件系统设备号为 `1048611`，仍不满足原件校验。无防火墙发布或重绑定，原历史匹配，R222 已关机。三次启动均在同一 Linux boot，真实跨 Linux boot 尚待验收。[现场](r222/qualified-original-root-and-epoch.log) · [原件与无发布核对](r222/pinned-restart-readonly.log) · [停机回读](r222/final-cold-after-refusal.log) |

## R223 · NetworkManager 检查点自然到期与原号结算

独立容器 `6e47edd7221370c959dafcfa586ff1a4f7798e534c6c2e281320e273fd60c211`，系统 Root `1048610:13064652`，writer Root `1048610:13067105`。正式 Agent 和 observer 仍是 `0.1.0~r220.df4e8f3-1`，SHA-256 分别为 `82dcd325dafc655b15d8f9123b72d9d7be71a66926e44b152e2d913bc6855a38` 与 `e195ece0440384ddaa8dbb00ac4d81b2e08f185d3a75172e19f01fb1ba1c2dff`。Core、Networking 和其余基础 Debian 包沿用已登记制品，265 件执行载荷均配对。实际非 root Agent 和原 JVM 写入租约通过核对，中心通道关闭。[包与提交摘要](r223/stage.log) · [实装载荷](r223/installed-current.log) · [合法 Main 与 Agent](r223/actual-main-agent.log)

正式接管号 `d3742faf-574f-4292-b5af-2023a12da390`。VLAN 223 的 profile UUID 为 `c9dffc0a-52bb-4287-a0b1-3ee0f496682d`。新事务 `9aa817a2-8b4c-43c4-8862-66551717d744` 同时应用 IPv4 `192.0.2.17/24` 与 IPv6 `2001:db8:223::17/64`，进入 `WAIT_CONFIRM`，系统中存在一个 NetworkManager 检查点。配置确认窗口为 45 秒。不同事务号的 recover 被拒，原检查点保留。轮询实际检查点约 40 秒后观察到其自动消失，Agent 此时仍记为 `WAIT_CONFIRM`。在提交正式 recover 前，持久和运行态地址已经恢复为 `.10` 和 `::10`。原号 recover 返回 `ROLLED_BACK / expired-rollback`，随后归档。应用后、自然到期后和结算后，双栈 UDP 端点的内容与 VLAN 223 的实际发送和接收标签分别通过。[接管启动](r223/startup-handover.log) · [检查点、报文和结算](r223/vlan-real-expiry.log)

归档意图、日志、回执及三条动作意图的 SHA-256 与原事务、接管租约一致。原两道围栏、租约、导入策略、NetworkManager 持久 profile 和三份 Core 快照与测试前逐件相同。16 件原证据停机冷读匹配。R221、R222、R223 全部正常停放。R190 和 R21 的原身份核对保持，R21 仍为唯一运行的测试 VM。[已结算历史](r223/audit-settled.log) · [停机冷读](r223/stopped-original-read.log) · [停机](r223/final-parked.log) · [保护现场](r223/protected-after) · [退出码](r223/exit-codes.tsv)

本轮无源码修改、制品重建或宿主目录删除。两个临时命名空间容器已释放，R223 停机卸载含 250116 KiB Debian 暂存的来宾 tmpfs。整轮宿主可用空间净减少 1571620 KiB。原制品、原现场和原始逐步日志分别保留在工作空间的 `.management-restart-20261201/nm-broker-vlan-r221/`、`.management-restart-20261201/nm-vlan-epoch-r222/` 和 `.management-restart-20261201/nm-vlan-expiry-r223/`。[空间计量](r223/space.tsv)

完整父项仍为 **3/12（#2、#10、#11）**。受托 VLAN 的实际检查点到期、双栈回滚和原号结算已验收。下一步修正 R222 暴露的 Core 原代门禁，核证命名空间编号复用时的拒绝与原 Root 下真实跨 boot 恢复。受托 DHCP/DNS 与其余网络矩阵仍待核证。[父项台账](../current-parent-audit.md)
