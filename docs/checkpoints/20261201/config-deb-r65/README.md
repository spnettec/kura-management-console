# R65 正式 Core 包实装与回滚预检冲突

父项 #4 原第 2、7、8、9 组及 #12。Core 7d874063105556f224e32197dcc864175849ae76 的正式包在全新 Debian 13 ARM64 隔离 VM 安装。安装、签名就绪、两个快照通知以及独立显式回滚的拒绝通知语义已有实证。正式 Main 的成功回滚仍待修复和复验。

## 发行载荷与现场

18 仓按提交建立独立工作树，所有 tracked 源均干净。首次盘点因三个工作仓中一个未跟踪 .DS_Store 停止，此后按已登记 Git 提交建树，三个本地文件全部保留。R50 Maven 缓存以 APFS 克隆作为独立输入，PLC4X HEAD 与 R50 构建相同。Temurin 21、Maven 3.10.2、离线 build-all.sh 的 17 次 Maven 构建成功，沿用 qualifier 202612010833 和独立开发目录。使用已在 R64 运行过的配置模块测试证据，本轮构建开关 RUN_TESTS=0。[源流](lineage.tsv) · [分阶段出口](build-summary.txt)

Core 6.0.0+api2~git20261201215324.7d87406-1 比 R50 Debian 版本更新。逐件比对独立 Maven、DEB 与已安装的 API 和配置服务，共四个路径，含离线恢复副本。API 字节保持，配置 JAR 两侧新摘要均为 3f690207a9fcd53d16236896507c95b56893e7c385425a3bef60081246ec0484，和前代逐成员比较仅审计 facade 的 class 发生变化。[制品 SHA](artifacts.sha256) · [载荷](installed.sha256) · [成员差异](provider-delta.txt) · [Debian 顺序](version-order.txt)

现场位于 .management-restart-20261201/config-deb-r65，Orb ID 01M8SSKNYES8SXGYXZQEKVCYK9，Root 149:257，系统盘和数据独立。READY/configured 的 HMAC、维护号和发行清单配对通过，dpkg audit 空。Main 由 systemd 启动，Java 21，UID 995、NNP 1、能力 0x400、FD9 写租约；NM 活动。第一次读取碰到启动过渡期 NNP=0，当时未派发探针，随后按实际 Java Main 身份重新核对。[现场](native-identity.txt) · [签名](ready.txt) · [Main](main-settled.txt)

## 真实事件和失败原件

首次独立会话两次快照各收到一个事件，无参数回滚在 prepareRollback 捕获 provider 读取不可用并返回 CONFLICT。另一次显式 rollback(id) 的预检也拒绝，EventAdmin 屏障确认该会话收到 **0** 个变更通知。独立启动的框架 ACTIVE 用例以及等待 bundle 状态集合连续稳定后的新用例仍可复现。每个探针用独立标记，后来的 Main 不重放已派发的测试。[原失败](native-result.txt) · [显式回滚与事件屏障](explicit-rollback.txt) · [稳定后的失败](settled-result.txt)

稳定后线程样本捕获到双向等待。持配置服务监视器的回滚线程等待 provider Future。provider 工作线程通过 SCR 获取延迟服务时触发 bundle 激活，进入 ComponentMetaTypeBundleTracker.addingBundle，再阻塞于配置服务的 replaceBundleMetadata；该锁的所有者正是回滚线程。原有读预算到期后操作返回 CONFLICT。首次启动阶段的采样曾观察到工作线程等待 main 持有的 tracker 监视器，两份样本分别留存。[稳定期栈](settled-trace.txt) · [启动期栈](wait-trace.txt)

下一步以监视器与延迟激活的顺序构造确定性回归；修复时保留元数据实际所有者、服务撤销语义、原先读预算和派发前拒绝。随后复验正式 Debian 中一次成功回滚、原快照选择与单条会话通知。累计完整父项仍为 3/12。

VM 按实例身份正常停放，原日志和快照保留。清理独立缓存内与 R50 已保留原件逐文件 SHA 相同且无进程占用的 1014 个 Maven JAR。目录减少 134376 KiB，同期宿主可用空间减少 3396 KiB。运行集保留。[退出码](exit-codes.tsv) · [清理计量](cleanup.tsv) · [停放状态](parking.txt)
