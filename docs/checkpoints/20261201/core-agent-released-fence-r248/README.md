# R247–R248 Core 维护围栏释放后的 Agent 冷启和正式续配

父项 #3 和 #12，关联 #6。R248 核证围栏已释放、Core 仍为 `half-configured` 时 Agent 自动冷启，以及按 reboot broker 停机条件从原号正式续配。完整父项为 **3/12**，已签收 #2、#10、#11。围栏释放前的独立验证沿用 [R246](../core-agent-ready-retirement-r246/README.md)。

## R247 原故障

Debian 13 ARM64 现场 `718c6cce6f280b0e31fecb342f6c8a00c4af6d951932d251e59ce43767fb0415`，Root `1048735:13195078`。正式 Core 在 `--leave` 已成功、首次外层 `daemon-reload` 即将执行时被截断，dpkg 退出 1。原暂存和围栏已退役，签名 `READY`、capture 和两条包历史仍在，`configured.json` 尚未写入。原装 Core 在新 PID 1 和 D-Bus 上正常自动启动，旧 Agent `c1f167b` 继续读取已释放的维护文件，实测 `FileNotFoundError`、四次重启、无 UDS。原 Root、Linux boot 和原号均可复核。R247 正常停放并冷读 16 件原数据和 4 件阶段与历史证据。宿主首次制品复制因 zsh 数组索引取空失败，确认 guest 尚未复制并改用 Bash 后继续原安装，退出记录保留。[真实中断](r247-original-postinst-after-release.log) · [旧 Agent 拒绝](r247-post-release-agent-refused.log) · [停放校验](r247-protected-cold-read.log) · [退出码](r247-exit-codes.tsv)

## 新 Agent 及冷启结果

Agent `fe4305512b35ba1c4f3c9be98e331f5a254e9bf3` 在 PID 1 启动检查分支识别受保护的原升级历史。仅当包为 `half-configured`、无活动暂存、历史为唯一连续链、链头为升级，而且 manifest 与签名 `READY` 相符时，才按 R246 原路径核对实际 dpkg 版本、postinst 摘要、capture 签名、Root 和 Linux boot。生效前仍要求 systemd 已同步。手动授权继续要求 Core 已配置。ARM64 回归 22 项通过，覆盖分叉历史、版本差异、错误 manifest、remove 历史与未同步的 systemd 状态。[回归](regression-summary.log)

R248 Debian 13.7 ARM64 隔离容器 `3e0f25b9c0e1a1337a7d0e7cb72d54f922853c83b7ffe203f9b94f7467671091`，Root `1048735:13200318`，独立 cgroup、网络为 none、无宿主挂载。正式先装 Agent、Core，再装 Networking、GWT、Deployment、Wires。Core 前驱 `9351c97` 经 Debian 版本顺序核对后升到登记的 `23d1f55c4a`。同一实际截点 dpkg 退出 1。停机冷读核证 16 件原数据及四件 phase/history，重新启动后原 Root、Linux boot、阶段摘要及维护 UUID `6a267461-5468-4396-b10d-17afe1c976cf` 保持，systemd PID 1 与 D-Bus 换代。Core Main 678 和非 root Agent 690 自动上线，Agent 零重启，UDS 返回 `agentAvailable=true` 和 `kuraAvailable=true`。首次手动授权检查与启动锁争用返回 BUSY，随后只读复核按预期返回 Core 尚未配置。两次只读读取沿同一启动，未改变两服务的调用身份。[新现场](create.log) · [实际包中断](original-postinst-after-release.log) · [同 Root 冷启](exact-root-and-pid1-gate.log) · [Agent UDS](automatic-agent-cold-ready-readback.log)

## 正式续配和数据

夹具链路重新接入后，手动激活与 Main 对同一 VLAN 的自动激活相遇，夹具命令退出 4。NetworkManager 日志显示 Main 的正式 provider 完成激活。只读检查同 UUID、双栈和两服务调用身份通过，再进入原号续配。[NetworkManager 日志](post-reload-link-state.log) · [同 UUID 复核](original-vlan-reattached-readback.log)

首次直接 `dpkg --configure kura-core` 时，Main 仍在运行，退出 1。实装后处理日志记录 `UNIT_RUNNING`，实装 `kura_reboot_setup.py resume` 在原 broker 状态前明确检查 Main 已停止。保持原 Root、原维护号和签名记录，正常执行 `systemctl stop kura.service`。Agent PID 和 InvocationID 保持，UDS 返回 Core 不可用。随后原号 `dpkg --configure kura-core` 退出 0，clock/reboot broker sockets 可用，正式 `configured.json` 写入。同一 Agent 在合法 kurad Main 2537 启动后读回 Core。Main 持有写租约，仅有 `cap_net_bind_service` 且 `NoNewPrivileges=yes`。原 NetworkManager VLAN UUID、11 个原配置字段、双栈 802.1Q、265 件已装载荷均通过。最终正常停放退出 130、PID 0、无 OOM，冷读 16 件原始数据和 5 件唯一 phase/history。[拒绝](failed-configure-native-log.log) · [实装 broker 前置条件](installed-dependent-broker-resume.log) · [正式续配](original-native-configure-stopped-main.log) · [合法 Main](loaded-main-and-ready-gwt.log) · [现网配置](original-vlan-after-configure.log) · [已装载荷](installed-pair-final.log) · [停放原件](final-poweroff-and-cold-read.log)

## 制品与剩余边界

| 制品 | 提交与 SHA-256 |
| --- | --- |
| Core ARM64 `6.0.0+api2~git20261203202926.23d1f55-1` | `23d1f55c4a2db098732687cc4c2988b951fdb49a` · `dd7cf94576a92b4038c3f4ca70971a00660f0866201a75a327cb9f28766a12a7` |
| Agent ARM64 `0.1.0~r248.fe43055-1` | `fe4305512b35ba1c4f3c9be98e331f5a254e9bf3` · `870aa1f5907cfb06d2339d3baf3d1d8cc2a0122ae99ab9be7446372c0d1a61e4` |
| 同代 NM observer 独立包 | `d154a444cb85a88da251e2a529240c7e3818ecbbc4722ade06aaffac160e3d78` |

Core 沿用 R246 正式 JDK 21 ARM64 出品并复核 SHA，Agent 从新登记提交以 Rust 1.95 ARM64、锁定 protocol 和 `native-nonroot-v1` profile 正式构建。observer 有打包回执。本轮实装的是 Agent，无 observer 用例。R247 和 R248 的原始记录及制品保留于工作空间 `.management-restart-20261201` 下各自的独立现场。去敏副本可用 `shasum -a 256 -c SHA256SUMS` 核验。[构建输入](agent-build-new-inputs.log) · [安装输入](input-pins-new.tsv) · [命令退出码](exit-codes.tsv)

R190 进程和 Root、R21 Root 和 Linux boot、R229 容器身份均已核对保留。R21 是唯一运行的测试 VM。清理 R248 访客制品暂存 251,800 KiB，宿主可用空间变化 -4 KiB。清理 ARM64 打包的可重建宿主 staging 27,012 KiB，实测宿主可用空间增加 27,028 KiB。[现场保护](protected-after.log) · [VM 盘点](final-running-inventory.log) · [清理](cleanup-summary.log)

Core 仍需将要求 Main 停止的 broker 恢复纳入围栏释放前的正式顺序，随后补证真实跨 Linux boot 及其余发行矩阵。当前候选全四网关部署终验仍待。R248 通过的是具备明确停机条件的正式原号续配，相关自动中断恢复继续待验。
