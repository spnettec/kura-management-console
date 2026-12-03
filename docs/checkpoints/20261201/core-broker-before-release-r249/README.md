# R249 Core broker 恢复完成后释放围栏

父项 #3 和 #12，关联 #6。Core `195823bc22` 修复 R248 中 Main 自启后原号直接续配触发 reboot broker `UNIT_RUNNING` 的顺序问题。R249 在原升级号上正式续配成功，维持冷启后的原 Main 和 Agent。完整父项为 **3/12**，已签收 #2、#10、#11。[R248 原失败](../core-agent-released-fence-r248/README.md)

## 发布顺序与 ARM64 回归

Core 先验证签名 `READY` 与原恢复副本完成退役，随后在原围栏内核对安装的 clock 和 reboot helper 摘要，恢复两个 broker 并同步其结果，写入绑定原事务、dpkg 版本、manifest、postinst 和恢复副本身份的签名 `brokers-resumed.json`。Core 释放围栏后，正式续配同时校验原包历史、`READY` 和 broker 回执，从 `RELEASED` 分支收尾。仍在围栏内时，同一签名回执允许在不重发恢复动作的情况下完成释放。Core 原先的 agent 授权、落盘记录与 reboot broker 的停机检查保留。

Linux ARM64 上 Core configure 24 项、运行时所有权 24 项、维护生命周期 36 项、reboot helper 8 项、clock 单元 25 项通过。回归核证恢复副本仍存在时拒绝 broker 恢复，未耐久记录阶段保持原围栏，重复进入同一恢复阶段采用原回执，以及释放后缺失回执拒绝收尾。[回归](regression-summary.log)

## 新 Root 真实中断与直接续配

Debian 13.7 ARM64 现场 `975a3ad02355c36bda842dc1c4176ff9fc3de44524094652a72fd3847a9fbc78`，Root `1048735:13209452`，独立 cgroup、网络 none、无宿主挂载。正式 Agent 先于 Core 首装，随后装 Networking、GWT、Deployment、Wires。前驱 `23d1f55c4a` 与候选按 Debian 版本比较器验明升序。受控夹具在真实 postinst 的 `--leave` 入口读到原围栏仍在、Main PID 为 0、五个 broker socket active 且 enabled，并核签 broker 恢复回执。放行 `--leave` 后在第一次外层 `daemon-reload` 入口中断，dpkg 退出 1，现场为 `install ok half-configured`。原维护 UUID 为 `9d72826e-fe13-492f-9b13-83219f3d689a`。[实际中断](original-postinst-after-release.log) · [实际控制件](installed-core-control-digest.log)

正常 poweroff 后冷读 16 件原文件及 5 件阶段和历史记录。重启同容器后，Root、Linux boot 和原签名摘要保持，PID 1 与 D-Bus 换代。Main 679 与非 root Agent 695 自行启动。Agent 零重启，UDS 核定 `agentAvailable=true`、`kuraAvailable=true`。手动授权检查一度与启动锁争用，冷启现场的后续只读检查返回 Core 尚未配置。收尾包装脚本一度因沿用 R248 的日志标签提前退出，修正标签后复核同一运行现场的两项调用身份，再继续正式续配。[冷读](stopped-after-ready-originals.log) · [同 Root 校验](exact-root-and-pid1-gate.log) · [服务启动](automatic-agent-cold-ready.log) · [夹具退出](finish-wrapper-label.log)

仅重新接入独立测试链路，Core 与实际 NetworkManager provider 恢复原 VLAN UUID。保持冷启中的 Main 和 Agent 进程，直接执行原号 `dpkg --configure kura-core` 一次退出 0，`dpkg --audit` 为空，正式 `configured.json` 写入。Main 和 Agent 的 PID 和 InvocationID 保持，合法 kurad Main 持写租约，`NoNewPrivileges=yes` 且仅 `cap_net_bind_service`。GWT 与恢复 HTTPS 就绪，原 VLAN 的 11 个字段和 IPv4、IPv6 802.1Q 实收通过，265 件已装 JAR 与 Agent 载荷配对。最终正常停放退出 130、PID 0、无 OOM，停机冷读 16 件原数据与 6 件唯一 phase/history。[provider](original-vlan-reattached.log) · [正式续配](original-native-configure.log) · [合法 Main](loaded-main-and-ready-gwt.log) · [双栈连续性](original-vlan-after-configure.log) · [已装载荷](installed-pair-final.log) · [最终冷读](final-poweroff-and-cold-read.log)

## 制品、现场与剩余范围

| 制品 | Git 提交 | SHA-256 |
| --- | --- | --- |
| Core ARM64 `6.0.0+api2~git20261203204759.195823b-1` | `195823bc22c5927bfb49a79576ac0bd8cee14c88` | `18d131189976f610f29060c4f5e7b95be3752a45c7e0752f1d2b263a44b7f633` |
| Agent ARM64 `0.1.0~r248.fe43055-1` | `fe4305512b35ba1c4f3c9be98e331f5a254e9bf3` | `870aa1f5907cfb06d2339d3baf3d1d8cc2a0122ae99ab9be7446372c0d1a61e4` |

从登记 Core 提交的独立检出用 JDK 21、Maven 3.10 构建 build-support、Core reactor 和 ARM64 distrib，显式使用新本地 Maven 写仓与登记的只读 tail。Agent 沿用 R248 以 `native-nonroot-v1` 正式构建的原件并复核 SHA。[构建入口](core-deb.command) · [安装输入](input-pins.tsv) · [命令退出码](exit-codes.tsv)

R190 原进程和 Root、R21 Root 和 boot、R229 容器身份均核对保留。R21 是唯一运行测试 VM。清理来宾可重建包暂存 251,800 KiB，宿主窗口变化 -8 KiB。清理本轮无消费者的 Maven target 1,461,624 KiB，宿主实测可用空间增加 267,688 KiB。原现场、正式制品和回执保留在工作空间 `.management-restart-20261201/core-agent-cold-maintenance-r249/`。证据目录可用 `shasum -a 256 -c SHA256SUMS` 核验。[现场盘点](protected-after.log) · [VM 盘点](final-running-inventory.log) · [清理](cleanup-summary.log)

R249 核证的是更换独立 PID 1 和 D-Bus 后的同 Root 原号直接续配。真实跨 Linux boot、其余 provider/launcher 发行矩阵及当前四网关终验继续按原台账核证。
