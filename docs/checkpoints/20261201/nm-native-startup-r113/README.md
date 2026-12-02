# R113 正式启动控制器的实机准入

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

Agent `c1dda6fe16747d7ab40b93c096a2c51d8a72004a` 为 native writer Root 加入按原号调用正式 Core 启动控制器的本机 Root 入口。读取当前角色、关联、所有者和 JVM 注册使用专用本机方法，并校验实际 Agent 与 Kura Main。ARM64 离线回归覆盖协调器、启动文件恢复、正式控制器、委托和确认视图，共 310 通过、0 失败、10 忽略。首次构建 `8322a81` 遇到 Rust 可见性错误 E0624，退出 101。修正后，Rust 1.95 生成正式 `native-nonroot-v1` ARM64 Agent `0.1.0~r113.1.c1dda6f-1` 和严格同版配套包。安装版本及实机 ELF 哈希与打包记录一致。[制品](artifacts.tsv) · [包元数据](agent-build.json) · [ARM64 回归](linux-tests.log)

独立 Ubuntu 26.04.1 ARM64 Parallels VM `1661df86-3a51-4682-adb7-40a23d0de47f`，boot `af9e47dc-b105-41f8-b66d-58ef6d971d3d`，系统 Root `2050:2`。从核验过的 R37 快照克隆后，在关机状态还原本轮自己的快照，再更新机器和 SSH 身份。正式顺序先装并启动非 root Agent 和观察配套包，再装 R37 的 Core、Networking。记录 Core loader、Java bridge、JDK 21、API2 和软件包状态。[现场身份](new-identity.txt) · [关机还原](parallels-clone-after-restore.json) · [实装核验](guest-final-observation.log)

1. 为正式 launcher 提供固定 JVM 参数位置时，本轮在隔离 VM 增加了 Root 持有的 `60-yofc-native-nm-source.conf`。Core PID `25317` 正常启动，并持有原 writer 锁，实际命令行采用该参数文件。Agent 的正式 `ExecStartPre` 对新 drop-in 拒绝准入，退出 1。对相同已安装检查入口的单独只读调用复现 `Unreviewed effective Core unit; preserve its configuration`。正式检查只认可指定的 Networking 和密钥代际 drop-in。[安装脚本](core-live.sh) · [服务状态](guest-core-failure-detail.log) · [拒绝原文](guest-admission-diagnosis.log)
2. 停在准入处。末次核验确认 Agent MainPID 为 0，NetworkManager 活动，主路径比对一致，检查点为 0。writer Root、所有权围栏和接管 ID 都未生成。本轮的新原件保留原 VM。启动控制器验证脚本已准备，未实际执行其接管阶段。[末次观察](guest-final-observation.log) · [待实测入口](native-startup-probe.py)

本轮唯一测试 VM 已用来宾正常关机。首次轮询在 42 秒超时，随后 Parallels 记录收到来宾 PSCI 请求并正常进入 stopped。原 R37 快照、其他 Parallels VM 状态、运行中的 OrbStack VM 和 R35 三个容器身份全部比对。已确认无消费者的本轮可重建中间目录减少 567324 KiB，宿主实际可用空间增加 568752 KiB。[停放](parked.txt) · [关机日志](shutdown-hypervisor.log) · [使用空间](cleanup.tsv)

下一轮补上由正式包提供、可按固定路径和摘要配对的启动配置准入，并继续拒绝其他 drop-in 或变更后的有效 systemd 参数。随后实测老 JVM 关联与停机、发布、新 JVM 所有者、同原号提交租约及非 root Agent 经 broker 的 NetworkManager 写入与恢复。[退出码](exit-codes.tsv)
