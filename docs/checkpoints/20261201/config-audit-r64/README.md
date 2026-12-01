# R64 快照、回滚与直接 CM 写入的事件证据

父项 #4 原第 7 组。两个独立 bundle 先后直接更新同一个新 PID，CM change count 每次增加 1，保留值依次为 1 和 2。外部 ConfigurationListener 两次收到的服务引用都属于 org.eclipse.equinox.cm。调用者身份来自两个 bundle 在调用点的独立观测，标准事件引用只能证明 CM 来源。同一框架中，一个独立、从未提交的对照号查得 NOT_FOUND，随后正式提交的另一份具名 Core 计划查得 CORE_COMMITTED 和 businessHealthVerified=false。[实际结果](results.txt) · [双写入方探针](Writer.java)

核查 GWT 并发通知时发现，旧审计 facade 在执行快照和无参数回滚前即发出修改事件。恢复门禁实际拒绝两种写入时，两个测试均抓到错误通知。正常路径中，两次成功快照和一次成功回滚触发四条会话事件，原因是回滚入口与实际按 ID 回滚各发一次。Core 修复把快照通知移到保存成功后，无参数回滚沿按 ID 回滚的成功出口通知。首次局部修复还剩一条回滚失败用例，最终配置模块 308 项通过。候选运行两次快照与一次回滚，实际 EventAdmin 对该会话恰好交付三条事件。[Core 提交](core-commit.txt) · [会话探针](SnapshotEvents.java) · [制品 SHA-256](inputs.sha256)

现场为宿主 JDK 21、独立 Equinox 与独立 config-audit-r64 工作树。真实服务为配置 provider、Equinox CM 和 EventAdmin；路径和业务组件由夹具提供。旧版使用 R50 包内相同的配置 JAR，候选使用经源码比对的配置模块打包 JAR。尚需重新构建 Core Debian 并在正式安装组合中复验。没有启动 VM 或容器。

## 退出码及复核

旧版拒绝回归 1；首次局部修复模块 1；最终模块 package/test 0；旧版双写入方探针 0；旧版成功路径事件计数验证 1；候选两个 Equinox 场景 0（Surefire、Failsafe 各跑一次）。旧输入 Core 9b76757599686fa0df44b071feadb37e0a1a6323。候选产品源与测试源均与本地提交逐字节一致。独立现场位于 .management-restart-20261201/config-audit-r64，control 下保留三个 bundle、manifest 和编译源，evidence 下保留各轮日志。使用零上下文 controller.patch 挂入配置 IT，runtime.sh 指定试验方法，R64_PROVIDER 指向候选 JAR；基线使用已登记的 R50 Maven 缓存。构建时使用本轮专用目标目录。目录清理 0，保留红绿现场。

未注册直接写入方的授权归属、Core 计划其他入口的审计覆盖、发行安装与启动交接继续按逐项表核证。
