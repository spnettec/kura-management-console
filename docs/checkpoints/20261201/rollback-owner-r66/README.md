# R66 正式 Core 的回滚预检与单次会话通知

父项 #4 原第 2、7、8、9 组和 #12 的局部证据。R65 实装 Core 的回滚持有配置监视器，读取普通或休眠 PID 的自配置定义时获取延迟服务，服务激活又等待相同的配置监视器，最后预检返回 CONFLICT。[R65 原始线程栈](../config-deb-r65/settled-trace.txt)

Core 提交 7d4543724590adde27860f28f5ea3f67cfaba29d 在已登记的单例及工厂元数据缺席时，仅向已跟踪的 SelfConfiguringComponent 查询实时定义。正常元数据、源代际、原有的两秒 provider 预算和派发前的检查继续适用。新增用例在前代观察到无归属服务被获取；候选在相同操作中跳过它，两个有归属的自配置 provider 仍被读取。模块 309 项通过，无跳过。[旧版反例](baseline-regression.txt) · [模块结果](module-results.txt)

## 正式发行载荷

前代 R65 的 18 仓和全量 build-all.sh 基线已保留。本轮仅 Core 两个受跟踪文件变更。Temurin 21 和 Maven 3.10.2 使用 R50 缓存的隔离 APFS 副本，固定 qualifier 202612010833。以当前提交 detached 工作树先从 kura/pom.xml 用 -pl :org.eclipse.kura.core.configuration,:kura-offline-recovery -am clean install，再走 kura/distrib/pom.xml clean install。首次切换 detached 提交时 Git 拒绝覆盖已测试的工作树改动；确认差异与目标提交逐字节相同，暂存后完成切换和正式构建。

与 R65 的 720 条 DEB 载荷比较，路径、类型、权限、属主、链接目标一致。内容变化只有配置服务运行与离线恢复 JAR 和绑定其新摘要的清单。新包与隔离 Maven 制品、编译 class、来宾实际四份载荷配对。正式包版本 6.0.0+api2~git20261201220124.7d45437-1 高于 R65。[制品 SHA-256](artifacts.sha256) · [逐条差异](package-delta.tsv) · [已安装核对](installed.txt)

## Debian 13 ARM64 实际结果

新隔离 OrbStack VM 的 Root 为 150:257，使用自己的盘、boot 和测试数据。APT 首装后 dpkg audit 为空，原生 READY/configured 签名配对通过。systemd 启动 Java 21 Main，UID 995、NNP 1、能力 0x400、FD9 写租约，NetworkManager 活动。框架 ACTIVE 且 bundle 状态连续稳定后，通过真实配置服务创建两份快照并执行无参数回滚。返回的 ID 与第一份快照相同，两次快照和成功回滚各收到一条属于本会话的 EventAdmin 通知。[现场身份](native-identity.txt) · [READY](ready.txt) · [Main 和事件回执](native-probe.txt)

此项补齐 R65 的成功回滚用例。本轮使用新的独立首装环境。完整恢复矩阵仍需分别核证外部 PID、部分 CM、全空库与产品配置实际变化后的恢复。后续应补齐新恢复 JAR 对已发行前代清单的正式兼容绑定及同 Root 升版。完整父项仍为 3/12。

保留前代失败现场及本轮包、快照、运行集与原日志。测试 VM 核对实例 ID 后正常停放。去除隔离 Maven 缓存内与保留来源 SHA 相同且未被进程打开的 1014 份 JAR；目录减少 134376 KiB，同期宿主可用空间减少 3416 KiB。[停放](parking.txt) · [退出码](exit-codes.tsv) · [空间计量](cleanup.tsv)
