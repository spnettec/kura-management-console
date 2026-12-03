# R210 Wires 直接 purge 中断、同 Root 续接及保留重装

2026-12-03。补证原父项 #3 的 Wires 直接 purge 中断和冷续接，关联 #4 原第 6–8 组及 #12 的正式发行门禁。完整闭环仍为 **3/12（#2、#10、#11）**。本轮复用已登记的正式制品，提交仅包括验收台账、夹具与去敏证据。

## 现场与制品

独立 Debian 13.7 ARM64 systemd 容器 `yofc-wires-direct-purge-r210-20261203`，容器 ID `9f8bbfaf2664860c66b1c5898b0bf33016725596695649f0318b781c55770bd9`，Root `1048610:12990691`，网络模式 none、私有 cgroup、无宿主挂载。JDK 21.0.13.1，Agent 为 `native-nonroot-v1`，按正式入口先装 Agent，再装 Core、Networking、GWT、Deployment 和 Wires。Core 产品提交 `e15d27c9aec5f07c1a75a77b963f01fcca53718e` 到当前 `e6dd6a93fc` 仅有 `build-all.sh` 构建后缀变化。Wires 为 `36b6aff1105f608e6114fef1373f8735905fcb80`。完整提交、SHA-256 和保留的源制品位置见 [制品表](input-pins.tsv)，265 份安装载荷逐一匹配。[安装原件](install.log) · [实装摘要](paired-installed.log)

Core Debian `6.0.0+api2~git20261203080604.e15d27c-1` 为 ARM64，提供 `kura-core-osgi-api2` 与 `kura-core-wire-script-engine-v1`；Wires Debian `3.0.0+api2~git20261202191014.36b6aff-1` 声明两项为 Pre-Depends。实际 OSGi 接线和两个 DS 接收器的父类均来自 Core 中唯一的 `org.eclipse.kura.script.provider`。两 JAR 摘要和三个实际 class 摘要逐一核对。[Debian 准入](baseline.log) · [类归属](loaded-class-match.log)

## 结果

| 条件 | 实际结果 |
| --- | --- |
| 原配置和脚本 | 在正式 Main 用产品 ConfigurationService 对独立的 `r210-script-filter`、`r210-script-conditional` 各创建一次。冻结快照 `1796307056136`。实际 Filter 接收 41 产出 42；Conditional 对 41、42 分别返回 false、true。 |
| 已安装态直接 purge 中断 | 停下正式 Main，在现场独占实际 sibling 登记锁后只派发一次 `dpkg --purge kura-wires`。正式 postrm 超时返回 1。包为 `purge ok half-installed`，Wires JAR 已移除，原登记仍有 Wires，Agent READY。 |
| 同 Root 冷续接 | 正常 poweroff，原十份记录按摘要冷读。同容器、同 Root 和机器身份重启，D-Bus ID 换代，半安装和登记原样保持，原 Agent 授权号 READY。直接以 `dpkg --purge kura-wires` 续接退出 0，dpkg audit 空，其他登记行保持原顺序。 |
| 包缺席的正式 Main | 新 Java Main `1289` 持写者锁，UID kurad、NNP1、只保留 443 所需 cap；恢复 HTTPS 200。两 Wires DS 接收器缺席，正式 ConfigurationService 仍读原快照与双脚本，Core 实际验证服务接受合法 JS、拒绝错误 JS。 |
| 原包保留重装 | 用原 SHA-256 的 Wires deb 执行 `dpkg -i` 退出 0，只恢复一条登记。新合法 Main `2342` 读取两个原 PID 的快照与活动配置，脚本结果和 class 摘要与初始核证一致，未重新创建 PID。 |
| 最终停放 | 正常 poweroff，容器 exited、PID 0、无 OOM，十份原件再次冷读一致。R190 原容器、Root、PID、启动时刻及 R21 原 Root 和 boot 保持。Parallels 和 OrbStack 运行清单前后相同。 |

[中断](interrupt.log) · [冷续前状态](cold-before-resume.log) · [续接](resume-original-purge.log) · [缺席时回读](observer-absent.log) · [恢复回读](observer-restored.log) · [全部退出码](exit-codes.tsv) · [同 Root 冷读](poweroff-final-confirmed.log) · [原现场核对](protected-after.txt)

## 失败与处理

初次观测探针编译漏引用 WireAdmin API，换用 Core 实装 API 后通过。初次探针按 `WireReceiver` 查 Conditional，实际 DS 以 `WireComponent` 等接口登记。查询正式 Equinox 现场确认两个原配置已建立后，只更新测试 observer，保留原 Main 和原 PID。第二次观测找到真实服务，但最初用通用配置夹具创建时漏了 Wire Graph 提供的端口数，Conditional 激活日志显示只得到一个输出。通过正式 ConfigurationService 对同一个 Conditional PID 补上 `receiver.port.count=1`、`emitter.port.count=2`，保留首次快照 `1796306992852`，再取得上述验收快照。正式制品无需修改。脚本检查向实际 DS 接收器注入测试 WireEnvelope，覆盖 Filter 变换和 Conditional 两个布尔结果。完整图的接线和下游路由另有各自的验收条件。[首次服务原件](live-osgi-original-pids.log) · [激活日志](conditional-original-activation.log) · [合格初态](observer-qualified.log)

最终停机包装器第一次因为冷启后临时制品 HTTP unit 已不存在而退出。现场三项正式服务均已停止。按实际 unit 状态修正停机检查后，同容器完成 poweroff 和冷读。[首次停机](poweroff-final.log) · [最终容器状态](final-state.json)

源码、包和夹具原件保留于工作空间 `.management-restart-20261201/wires-direct-purge-r210/`。仅清理已核实无消费者的探针编译目录，目录减少 2756 KiB，宿主可用空间同步增加 2756 KiB；计入新现场和本轮其他变化，整轮宿主可用空间减少 1315924 KiB。[清理记录](cleanup.tsv)

下一步按原 #3/#12 核对其余组件、provider、launcher 和 typed broker 的独立 purge 与中断矩阵。最终候选四网关部署仍保留独立验收回执。
