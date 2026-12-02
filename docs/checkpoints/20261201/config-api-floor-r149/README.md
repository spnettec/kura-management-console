# R149 · 配置 API 最低版本、热刷新与原配置连续性

父项 #4 原组 7，关联组 12。按 1.2、1.8、1.9 的实际 bundle 做反向准入、原位升级、降级、刷新及停进程重启。R61 的旧客户端调用结果继续有效。R149 初次运行在 R151 源码迁移前进行，最终回执使用 R151 正式 Core。完整父项维持 3/12。

| 配置包导出版本 | Core 配置实现和 Agent 管理桥接 | 按 1.2 / 1.8 接口编译的客户端 |
|---|---|---|
| 1.2.0 | 两者的导入均不匹配，解析失败，显式启动得到 RESOLVE_ERROR | 1.2 可解析；1.8 被拒绝 |
| 1.8.0 | 两者均拒绝解析、启动 | 两者均解析到实际 1.8 导出 |
| 1.9.0 | 两者均解析到同一 API bundle，实际导入范围为 [1.9,2.0) | 两者均解析到实际 1.9 导出 |

历史完整 API 分别从 Core `b7f72c0e64c44156dd4b00783526871281ad096b` 和 `ec8e7d8ae4b86188ae9a6d953853877a32aaeb55` 重编，用 JDK 21、Maven 3 和隔离的写缓存。当前 Core 为 `7114b609a49c01c3138c27540e014072f559aa55`，Agent 为 `3846d5d2beb74b3703dd744e12ae2ec7e345b4ba`。当前输入从两份 Debian 正式包提取。另从已停止的 R151 容器只读复制已安装的 API、配置服务和桥接，三件均和本轮输入逐字节相同。[制品摘要](artifacts.sha256) · [装机摘要](installed.sha256) · [只读来源身份](origin-stopped)

## 动态与冷恢复

独立 Equinox 在同一 framework storage 和 bundle ID 上按 1.2 → 1.8 → 1.9 → 1.8 → 1.2 → 1.9 执行。降级 update 已完成、refresh 尚未执行时，两项已解析消费者仍持有原 1.9 revision。收到 PACKAGES_REFRESHED 且旧 revision 退出 removal-pending 后，按新版本分别复核实际导出、解析、拒绝及恢复。随后结束 JVM，另起 JVM 复用原 storage，两项现行消费者仍连接 1.9。[热刷新全文](cycle.log) · [冷启动](cold.log)

两个独立、无已注册服务的 bundle 写入同一 CM PID。第一个写 alpha，change count 从 0 到 1；第二个写 beta，从 1 到 2。外部监听器两次看到的发布者均为 Equinox CM。每次换代及最终冷启动仍读回相应值和计数，bundle location 为 null。调用点给出了这两次实验写入的来源；标准事件和最终配置不足以认定任意未注册业务调用者的授权归属。

初次探针在 Networking 包里寻找桥接，出现空引用并退出 1。核对包成员后改用 Agent 的 `/usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar`。修正后的 1.8 配对与冷启先行通过，随后用独立目录执行完整三版本矩阵。[初次失败](initial.log) · [命令退出码](exit-codes.tsv)

原件位于工作空间 `.management-restart-20261201/config-api-floor-r149/`，最终 framework storage 位于 full/framework。复验时在工作空间根执行 `bash <本目录>/control/prepare.sh <新目录>`。本轮没有启动网关 VM 或容器。只清理了两份历史 API 的 Maven target，原件和失败现场仍可复读。[空间实测](cleanup.tsv)

## 剩余范围

以上覆盖正式载荷的 OSGi 解析与更新，以及独立 Equinox 的持久化。本轮未运行不同 Debian 版本间的整机回退、网关 Main 的冷热接管或未注册业务所有者的授权移交。下一步核验具名配置计划的审计及 GWT 会话事件，以已提交、拒绝、无变化和部分写入分别验收。
