# R239 · Networking 正式卸载期间的 Agent 冷启动

修复 R238 发现的非 root Agent 常驻缺口，补父项 #3 和 #12，关联 #6。正式 ARM64 deb 在 Networking 半安装与完成 purge 两个状态下，均在首次启动进入 active，自动重启次数为 0。随后原包重装及 Main 恢复通过。完整父项仍为 **3/12**（#2、#10、#11）。[R238 原失败](../networking-direct-purge-r238/README.md) · [本轮退出码](exit-codes.tsv)

## 提交、制品与现场

Agent 本地提交 `4a2a099155bb167359dd61a8c5a2964cada57c76`。仅对已审查且只声明服务依赖的 Networking drop-in 处理正式移除。Root 检查核对原 Core 单元、loader 和有效 capabilities、已装包状态及 Root 移除回执，保持原 peer grant。非 root 进程读取本次 systemd 启动的 Root 证明，核对原 peer/native identity 摘要、Root、Linux boot 和 InvocationID。正常存在的 drop-in 沿原路径校验，未审查的额外 drop-in 继续拒绝。[未授权缺失](unreviewed-gap-rejected.log) · [未授权追加](unexpected-core-unit-rejected.log)

| 制品 | 版本或摘要 |
| --- | --- |
| Agent ARM64 deb，`native-nonroot-v1` | `0.1.0~r239.4a2a099-1` |
| Agent deb SHA-256 | `941726b5b87366ac76a6678fd464105fcbf572b40555fb5820f169fe0151066d` |
| Agent ELF SHA-256 | `dcfe5c3855deee237211caefbf9f5ee877e715e933b4284dc5e406caf00a8cc4` |
| Agent source manifest SHA-256 | `096c4214addc145c9b86070230640e67348c6ff0a90364e508bf80adb6a28add` |
| 同次构建的 observer all deb SHA-256 | `b36fb552ea8ab0a00d8919c5d1b6f843845cdea826e2b990c6cd2bea4279adbb` |

Rust 1.95 ARM64 离线正式构建，绑定既有协议归档 `8f917123bc3b40aca824cc4fbace587d6582ad650a384d98dfa3c9f76c2587f9`。登记源码的 107 项 Python 回归、20 项 Rust runtime identity 回归通过。实装 Agent 后安装 JDK 21 Core `9351c9739e`、Networking `d8c651b`、GWT、Deployment、Wires。实测 Agent deb 排在 R235 后，已装 ELF、Core API2、Networking 依赖和六组件全套摘要符合登记值。配套 observer 在本轮产出，未纳入本轮六包安装。[正式构建](arm64-formal-build.log) · [Python 回归](registered-source-peer-regression.log) · [六包 Git 与摘要](input-pins.tsv) · [实装校验](debian-lineage.log)

新 Debian 13.7 ARM64 systemd 容器 `289f51332ac7d70065b64dd26f2511fcce0acf04e519a74c733a722d5d75c8f5`，Root `1048735:13115063`，隔离网络模式 `none`，无卷挂载。Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。新 VLAN 239，独立双栈对端，原 NetworkManager profile UUID `48aa524d-637b-4a00-bdbb-27aa41706da4`。[新现场](create.log) · [实际链接身份](interrupted-readonly-continuity.log)

## 正式复验

1. Networking 仍 installed 时临时移走独立夹具的 drop-in，正式启动被拒绝，退出 1。按同 inode 和哈希归回后，原 `kurad` UDS 查询 Agent、Kura 均可用。正式直接 purge 在登记表真实 `renameat2` 前终止，postrm 137、dpkg 1，达到 `purge ok half-installed`。原常驻 Agent、原 VLAN 双栈仍通。[安装态对照](unreviewed-gap-rejected.log) · [正常回读](approved-normal-ready.log) · [中断](interrupted-networking-purge.log) · [原现场回读](interrupted-live-agent-and-packets.log)
2. 正常停机冷读 15 份记录，重启同容器 PID 1。Core Main 仍按正式门禁保持 PID 0，Agent PID 328 首次启动进入 active，自动重启次数 0。实际 `kurad` UDS 返回 Agent 可用、Kura 暂未启动。启动证明逐字段匹配同 Boot、Root、原 peer 与当前 systemd 调用。[半安装停机冷读](cold-stop-half-installed.log) · [独立 PID 1 复机](cold-half-installed-state.log) · [真实 Agent 冷启](cold-half-installed-agent.log)
3. 沿原 dpkg 状态完成 purge，主动重新启动 Agent 再单独启动 Core。缺包期 Agent PID 618、自动重启次数 0；独立 Java Main 954 持写租约，原本机 UDS 两端均可用。缺包期新增未审查 Core drop-in 的检查仍拒绝，退出 1，复原同一夹具文件后原 Agent 进程保持。原 UUID 经 NetworkManager 在重建的测试链路恢复，真实 802.1Q IPv4、IPv6 报文通过。[原 purge 续接](resume-original-purge.log) · [完全缺席时重新启动](restart-agent-without-networking.log) · [未审查追加](unexpected-core-unit-rejected.log) · [缺包期双栈报文](absent-package-packets.log)
4. 原 Networking deb 按原 SHA 正式解包和配置，合法 Main 恢复 D-Bus provider，原 11 个 REST 字段和双栈报文通过。Agent 的 PID、InvocationID 和零自动重启次数在重装前后相同，265 件实装载荷逐项匹配。临时恢复 Main 时 NetworkManager 重写了 keyfile，逻辑 UUID、VLAN 和两族地址保持，其余 14 件原件保留字节和元数据。[重装](reinstall-original-networking.log) · [重装前 Agent](agent-before-reinstall.log) · [重装后 Agent](agent-after-reinstall.log) · [原配置](restored-configuration-values.log) · [原件对照](final-retention.log) · [实装逐件摘要](installed-final.tsv)

首次 GWT 就绪探针返回 404，同一 Main 确认 302 后只读继续。编辑运行中的夹具等待脚本导致宿主包装器退出 127，沿原现场继续剩余检查。中断后首个逐文件探针记录了前一个 Main 恢复产生的 keyfile 重写，基线和重写后的独立停机快照均保留。只读复核确认 14 件原文件和逻辑 profile 连续，未重发 purge 或 VLAN 配置。[GWT 实际状态](early-gwt-main-identity.log) · [包装器记录](seed-wrapper-interrupted.log) · [第一次 profile 差异](interrupted-profile-reconciliation.log)

R239 正常 poweroff，Docker 记录退出 130，末态冷读 15 份记录。R238、R229、R190、R21 原现场保持，未增开 VM。校验原正式包、临时制品端口和进程消费者后，清理来宾包暂存 251,804 KiB；清理窗口宿主可用空间减少 8 KiB。私有原件和执行脚本保留在工作空间 `.management-restart-20261201/networking-agent-retention-r239/`。[关机与冷读](final-poweroff.log) · [R238](preserved-r238.log) · [R229](r229-after.log) · [R190/R21](protected-after.log) · [空间](cleanup-space.tsv)

本轮结算已审查 Networking 配对的半安装与缺包 Agent 冷启动。其他 provider、launcher、组件维护组合及独立 Linux boot 的实机范围继续按原台账验收。

在本目录执行 `shasum -a 256 -c SHA256SUMS` 核对去敏证据。
