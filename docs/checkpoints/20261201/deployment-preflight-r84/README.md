# R84 四网关部署前核对资源身份

2026-12-02，父项 #9 与 #12 增量。完整闭环仍为 3/12。

原 01 会按固定名称删除网关，调用通用 Compose 项目 down -v，并强制删除固定名称的 PostgreSQL 容器。原 04 在 create 失败后按名称删除，还允许沿用默认的运行态 Parallels 快照。本轮 Console 提交 2a1b950 将 01 改为只读核对；旧目标占用时退出。03 单独执行也核对目标，显式使用本地 OrbStack 上对应的 Compose 项目。工具读取卷标签并列出全部消费者，包含已停机容器。OrbStack 创建失败后重新列出目标，发现已有记录时保留现场。Parallels 还原前校对显式 VM UUID、绝对 .pvm 路径、完全关机状态及该 VM 的 poweroff 快照；还原后再次检查状态与当前快照，再启动。00 要求一个新的或空的验收目录。

本轮实际读取 OrbStack 与 Docker 清单。原 docker_console-data 有通用 Compose 项目标记，当前无容器消费者。R37 的中心卷和独立 PostgreSQL 卷都有已停机消费者，完整容器 ID 见 retained-release-volumes.json。旧 01、独立 03、占用目标、挂起 VM、外来快照、已有验收文件目录均退出 1。模拟部分创建只调用 list、create、list，脚本退出 1。对照 before.txt 和 after.txt 一致。安全的检查未执行清理或快照还原。

候选命名空间 yofc-deploy-r84 尚未分配。清单检查退出 0。R37 专用测试 VM 的实际 UUID、.pvm 路径和 e9802f1a 原关机快照匹配。该 VM 保留已验收的第四网关，原地还原会影响留存证据。后续四网关使用独立测试基线，原 R37 继续保留。2026-12-01 已有真实四网关终验及关机快照还原记录，新版终验仍须核对当前候选。参见 [R37 实装、4/4 与手册](../current-release-e2e-r37.md)。

18 仓现行 HEAD 和 R37 的变化见 source-delta-from-r37.tsv。建立当前候选时，以 R37 的实际 Agent 先装、GWT 生成 CSR、先登记再绑定和独立 PostgreSQL 路径续做。旧 00 仍用于其原两包流程。此次没有构建二进制制品，提交、脚本摘要和逐项退出码见本目录。模拟中间文件的目录变化和宿主即时可用空间分开记录。
