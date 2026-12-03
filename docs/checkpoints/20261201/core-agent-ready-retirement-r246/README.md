# R245–R246 Core 配置完成并退役暂存后冷续配

父项 #3 和 #12，关联 #6。R246 通过 Core 已发布 `READY`、原暂存已退役、原维护围栏尚未释放的中断与续配。当前完整父项为 **3/12**，已签收 #2、#10、#11。R208 的 AB PLC 正式 DP 热升级沿用原证据。本轮仅验证新中断点。[R208](../abplc-hot-upgrade-r208/README.md)

## R245 旧配对故障

Debian 13 ARM64 夹具 `e69e22bd30b91992917bbfe706a90aee5ace6aef91c92e6f154a3a04c6377673`，Root `1048735:13184009`。Core `3014285b73` 的配置控制在 `--leave` 启动前被截住，`READY` 签名、五道原准备回执、已无原暂存副本和 `half-configured` 均由现场读回核定。初次夹具对 dpkg 与 postinst 的直接父子关系作了过窄断言，退出 1。后续同一 R245 Root 以独立只读检查核定已经达成的中断状态，保留原始退出和失败栈。

正常 poweroff 并冷读 19 件原件后，重启同容器，Root、Linux boot、维护标记和 `READY` 摘要相同，systemd PID 1 和 D-Bus 代际已更换。旧 Agent `7eb8f4a` 仍从 `/opt/eclipse/.kura-preserve/.capture.json` 认证初始 peer。该目录已按正式流程退役，启动实际报 `FileNotFoundError`，重启四次且 Agent Main PID 和 UDS 均未出现。R245 保留在原 `half-configured` 围栏内，正常停放。[中断夹具退出](r245-interruption-harness.log) · [同 Root](r245-before.json) · [新 PID 1](r245-after.json) · [拒绝](r245-agent-refusal.log) · [停放](r245-stopped.json)

## R246 正式候选与复验

Core `23d1f55c4a2db098732687cc4c2988b951fdb49a` 在发布签名 `READY` 前，将核签后的原 capture 字节写入私有 phase 目录并同步落盘。原文件可用时仍按原 staging 路径核证。暂存退役后的专用冷启入口由 Agent `c1f167b4b79607c317e9d1008c0c89e65f676c72` 实施，仅接受 `half-configured`、原升级维护 UUID、签名 `READY`、实际 dpkg 版本及已安装 postinst 摘要，再核对原 capture 的 Root、Linux boot、暂存设备号与 inode。手动检查仍要求 Core 已配置。ARM64 回归 Core 24 项、Agent 22 项通过，覆盖签名无效、错误版本、摘要、状态和目录身份。[回归](regression-summary.log)

Debian 13.7 ARM64 夹具 `870140f6a9fc2a988f48a7f79c9f3851b0d9e48dcf58e55a85f1f7f5921d2011`，Root `1048735:13190981`。独立 cgroup、网络为 none、无宿主挂载，在现有 OrbStack 上运行。正式先装 Agent、Core，随后按正式入口装 Networking、GWT、Deployment、Wires。前驱 Core `9351c97` 用 `dpkg --compare-versions` 验证新版本顺序，再用 `dpkg --unpack` 和 `dpkg --configure` 进入实际换版。只在确认原 staging 已退役、真实 `READY` 已签发、capture SHA 与解包原件相同后，在真实后处理调用 `--leave` 的入口截断。dpkg 退出 1，现场确认为 `install ok half-configured`，原会话 UUID `60a7be6c-bf41-4f10-b0d7-866442ef0fbb`。[安装身份](create.log) · [制品输入](input-pins-new.tsv) · [中断](original-postinst-after-restore.log) · [签名后置条件](signed-ready-postconditions.log)

正式 poweroff 后读回 16 件原始数据和 4 件阶段及载荷证据。一次身份校验读取到 D-Bus 启动前的提示，JSON 解析工具退出 1。修正为仅使用唯一一行身份 JSON，在同一次启动回执上验证通过，期间没有再次启动。新 PID 1 与 D-Bus 身份变化，原 Root、Linux boot、`READY` 和升级围栏保持。[冷读](stopped-after-ready-originals.log) · [解析失败](exact-root-and-pid1-gate.log) · [校验通过](exact-root-and-pid1-gate-readback.log)

冷启动后 Main 为 0，非 root Agent 自动上线，PID 313、`NRestarts=0`，原授权 UDS 返回 `agentAvailable=true`、`kuraAvailable=false`。正式 `dpkg --configure kura-core` 续配一次退出 0。Agent PID、InvocationID 及零重启计数保持，原 UDS 接回 Kura。Main PID 1177 为 `kurad`，持有原写租约，具备 `NoNewPrivileges` 和仅有的 `cap_net_bind_service`。GWT 和恢复 HTTPS 就绪，原 NetworkManager VLAN UUID、11 个配置字段及双栈 802.1Q 报文通过。核对正式六包中 265 件 JAR、Agent 可执行文件及 Python 层的实装载荷。最终正常停放为 130、PID 0、无 OOM，16 件原数据与 4 件 phase/history 逐字节冷读。[Agent 冷启](automatic-agent-cold-ready.log) · [原号续配](original-native-configure.log) · [合法 Main](loaded-main-and-ready-gwt.log) · [双栈及配置](original-vlan-after-configure.log) · [实装载荷](installed-pair-final.log) · [最终冷读](final-poweroff-and-cold-read.log)

## 制品与剩余边界

| 制品 | SHA-256 |
| --- | --- |
| Core ARM64 `6.0.0+api2~git20261203202926.23d1f55-1` | `dd7cf94576a92b4038c3f4ca70971a00660f0866201a75a327cb9f28766a12a7` |
| Agent ARM64 `0.1.0~r246.c1f167b-1` | `585480ab137772e09aad9fb938477a6c296edc4e662b5860ab5b24df18e1c11f` |
| 同代 NM observer 独立包 | `d4f0aa861194d0b464b69f4ee85e4f96575165266d9c3474637ac493918722f1` |

Core 在登记提交的独立检出上用 JDK 21 和 Maven 3 离线重建 build-support、Core reactor 和 ARM64 distrib，显式指定新本地 Maven 写仓及已登记的只读 tail 依赖。Agent 按正式 Rust 1.95 ARM64、锁定 protocol 发布件与明确的 `native-nonroot-v1` profile 构建。NM observer 仅为同代打包制品，此轮没有安装它。[构建 lineage](agent-build-new-inputs.log) · [退出码](exit-codes.tsv)

R190 的进程、Root 和启动时间、R21 的 Root 和 Linux boot、R229 的容器身份保持。R21 仍是唯一运行测试 VM。先清理 R246 来宾包暂存 251,804 KiB，对应宿主观测为 -16 KiB。再清理本轮可重建、无消费者的 Maven target 和 Debian 打包目录 1,489,392 KiB，宿主实测增加 295,688 KiB。正式制品、原场、缓存和回执保留，去敏副本可用 `shasum -a 256 -c SHA256SUMS` 核对。[保护前](protected-before.log) · [保护后](protected-after.log) · [R229](r229-still-original.log) · [VM 核对](final-running-inventory.log) · [空间计量](cleanup-summary.log)

下一缺口为围栏已释放但最终 package configure 回执尚未写入时的 Agent 冷启动，以及其余正式发行中断矩阵和四网关部署终验。此次是独立 PID 1 与 D-Bus 冷启动，Linux boot 保持原值。两个隔离 Root 的完整原始记录和制品存于工作空间的 `.management-restart-20261201/core-agent-cold-maintenance-r245/` 与 `.management-restart-20261201/core-agent-cold-maintenance-r246/`。
