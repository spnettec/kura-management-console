# R238 · Networking 直接 purge、中断和同 Root 保留重装

补原父项 #3、#6、#12。当前正式 Networking 可在独立 Root 完成直接 purge 中断、同 Root 原 dpkg 状态续接与保留重装。实装发现 Agent 在 Networking 半安装与完全缺席时的冷启动缺陷。完整父项仍为 **3/12**（#2、#10、#11）。[退出码](exit-codes.tsv)

## 现场与制品

Debian 13.7 ARM64 systemd 容器，系统 Root `1048735:13111658`。网络模式 `none`，无挂载卷，专属 veth 对端和 VLAN 238。先装正式 `native-nonroot-v1` Agent `d95834571e91b2a98f34dced05eb7c35073f4604`，再装 JDK 21 Core `9351c9739e`、Networking、GWT、Deployment 和 Wires。Networking `d8c651b64ef23c3903ec9758ce3d0f6303c46049`，版本 `3.0.0~git20261203170443.d8c651b-226`，deb SHA-256 `c2cc6b506f30dff091416550ce32cd5861f96ecd043078fc9555255f55613739`。实装 postrm 与 deb 内容逐字节相同。通过正式 HTTPS API 创建专属 VLAN，一次提交，确认两族 802.1Q 报文及活动 profile `63b5f233-d360-4095-8d8c-9d4ad34db614`。[现场](create.log) · [制品与提交](input-pins.tsv) · [实装前态](baseline-package.log) · [真实报文](physical-network-pre-state.log)

## 包动作与运行态

1. 从 installed 直接执行正式 `dpkg --purge kura-networking`。prerm 停妥 Main。测试探针只终止本轮 dpkg 子树中负责发布 sibling 登记表的 `mv`，实际停在其 `renameat2` 入口。正式 postrm 退出 137，dpkg 退出 1，状态为 `purge ok half-installed`。Networking 载荷与 vendor drop-in 已移除，原登记行、12 份原件及原 NetworkManager 进程仍在，对端 IPv4、IPv6 均可达。活跃非 root Agent 通过实际 `kurad` 的 UDS 返回 `agentAvailable=true`、`kuraAvailable=false`。[原中断](direct-purge-interrupt.log) · [实际本机回读](interrupted-live-agent-socket.log)
2. 同容器正常关机、冷读并重启 PID 1。原 Root、包半安装状态与 12 份原件匹配，D-Bus 实例改变。Core 显式门禁因 Networking 未结算而保留 MainPID 0。Agent 持续启动失败，报 `Kura peer authority differs from its original Root proof`。原初始化回执仍为 `APPLIED`，当前准入拒绝。实际 follow-up 的 `dpkg --purge` 在同 Root 续接成功，登记精确移除 Networking，dpkg audit 为空。[停机冷读](poweroff-interrupted.log) · [Core 门禁](cold-actual-core-gate.log) · [Agent 冷启失败](cold-original-agent.log) · [正式续接](resume-original-purge.log)
3. 缺包阶段 Core 启动为其合法独立 Main。NetworkManager 保留原连接配置。新命名空间中首次激活返回 4，现查 VLAN 设备尚无 udev 初始化。对该夹具设备补发 udev add 并按原 UUID 激活，两族报文恢复。Agent 当前正式启动检查仍拒绝，说明问题持续到已完成 purge 的场景。原 Networking Root 级移除回执存在，未装状态的 Core 有效 capabilities 仍仅低端口绑定。[独立 Main](main-without-networking.log) · [udev 诊断](inspect-isolated-nm.log) · [原 UUID 激活](refresh-fixture-vlan.log) · [缺包期 Agent](absent-agent-check.log) · [Root 移除回执](official-removal-receipt.log)
4. 同 SHA-256 正式 deb 通过解包与配置，原档案和原 12 份文件在这两个包阶段逐项匹配。首个脚本探针赶在 Agent 下一次正常重试前退出 1，随后查实 dpkg 已结算，正式 Agent 自行恢复。合法 Main 2695 恢复实际 NetworkManager D-Bus provider。首次 GWT 读到 404，同一 Main 只读等待后返回 200。通过正式 API 读回原 VLAN 的 11 个字段，原 UUID、VID 和两族地址保持，实际带标签报文通过。比对 265 份实装载荷，与正式档案匹配；实际 `kurad` 原 UDS 返回 Agent 和 Kura 均可用。[原包重装](reinstall-original-networking.log) · [Agent 自行恢复](reinstall-actual-state.log) · [同一 Main 只读复验](restored-rest-same-main.log) · [原配置](restored-config-projection.log) · [报文](restored-physical-network.log) · [实装和 UDS 回读](installed-package-match.log)

恢复 provider 后，NetworkManager 重新生成了原 profile 的 keyfile，inode 与文件摘要变化。其余 11 份文件的字节和元数据与原件相同。原 profile 的逻辑配置及连接 UUID 由 REST、D-Bus 和报文共同复核。最终停机分别冷读 11 份原件与当前 keyfile，均匹配末态现场。[文件差异](original-data-readback-delta.log) · [末态冷读](poweroff-final.log)

## 待修复的 Agent 缺口

Agent Root 预启动检查把 Networking vendor drop-in 是否存在纳入原 Kura peer 的完整相等比较。正式卸载合法移除这个仅声明服务依赖的已审查 drop-in，实际 Core 单元、loader 和原 peer 资料仍在，原 grant 因相等比较失败。Rust 又会独立校验原 grant 所记录的 vendor drop-in，此处也需要正式的当前维护证明。下一次准入验收需验证半安装与完全缺席的合法移除、原授权和拒绝未审查漂移，以及重装后配对恢复。Agent 的常驻缺口保持未闭环。

R238 已正常进入 poweroff，Docker 记录退出 130、PID 0、无 OOM。R229、R190、R21 原现场核对一致，无新 VM。经校验所有原制品及消费者情况，删除可重建的来宾包暂存共 251,792 KiB，清理窗口宿主可用空间减少 4 KiB。原始现场和脚本位于工作空间 `.management-restart-20261201/networking-direct-purge-r238/`。[最终停放状态](final-state.json) · [R190/R21](protected-after.log) · [R229](original-r229.log) · [空间](cleanup-space.tsv)

在证据目录执行 `shasum -a 256 -c SHA256SUMS` 核对去敏材料。
