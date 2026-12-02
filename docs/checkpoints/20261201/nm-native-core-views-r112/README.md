# R112 注册 JVM 的原模板和防火墙确认视图

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

Agent `284d165a58f58e0bb3ef2023ab3121a6fbcddd5f` 用 Rust 1.95、发布协议 crate 和锁定离线构建生成正式 `native-nonroot-v1` ARM64 包 `0.1.0~r112.1.284d165-1`，版本高于 R111。新增 native worker 只读查询类型覆盖模板头、原密文分片和确认防火墙视图。实际注册 JVM 经原 socket 发起读，Agent 核对连接 epoch，worker 在原 Root 共享锁内验双围栏、加密回执和初始化结果。从相同原计划选择模板和策略。原遗留读取合同保持。无租约时写接口依旧拒绝。[制品与源码](artifacts.tsv) · [实装载荷](guest-core.log)

独立 Ubuntu 26.04.1 ARM64 Parallels `f2db6a49-a02f-4d6b-8343-8ea6365be3b8`，boot `351c7b17-7f88-4310-9b9d-cd5d989a221d`，系统 Root `2050:2`，writer Root `2050:2884735`。先核对 R37 的原关机快照，再还原独立克隆的关机快照并更新机器及 SSH 身份。先装 Agent，随后 R37 Core、Networking，核对 Core loader、Java bridge、API2、JDK 21、合法 Main 和活动写租约。Agent 专用 UID、cap0、NNP1。[现场身份](new-identity.txt) · [关机还原](parallels-clone-after-restore.json) · [实装](guest-core.log)

1. 初次只读预览遇到 provider 尚未就绪返回 `INTERNAL`，有界重查后通过，随后仅一次准备原操作 `23db1bea-87dd-4ea1-a3b7-2d5249f16887`。实际角色、模型和内核选中 114 条规则。一次正式发布双围栏后为 `FENCED`。第一次探针启动脚本误将 Gogo 的 `Bundle ID:` 输出当作其他格式，退出 1。核对当前 JVM 的同一个 bundle 为 `INSTALLED`，从未调用探针，原接管日志仍无内核或初始化意图。修复探针解析，启动已安装的这一只测试 bundle，未重复准备、加密导出、发围栏。[第一次脚本](guest-core-views-first.log) · [原现场和 bundle 状态](guest-probe-first-diagnosis.log) · [原号续接脚本](resume-core-views.py)
2. 独立未注册的本机 Root 对全部三个视图请求获 `FORBIDDEN`。实际 Main PID `25298` 内从真实 OSGi 取得生产 `LocalAgentService`，使用实际 JVM 注册通道，见证双围栏后未初始化时模板和防火墙都拒绝。随后同原号的正式内核批次返回 `APPLIED`，策略初始化修订 1 返回 `COMMITTED`，分别按原号读回。内核总数保持 157 条，114 条带原号替换标识。[实机全序列](guest-core-views.log)
3. 同一个实际 JVM 通过生产通道读到原 NM 模板头、一段真实密文和原防火墙结构化视图。按接收字节重新计算密文 SHA-256，与原模板回执匹配。错误计划摘要和越界分片被拒绝。防火墙 `projectable=true`、修订 1、`writeEnabled=false`，与同一原计划、策略文件 SHA-256 和实际原批次布局哈希一致。往返两次模板头一致，原日志、密文、策略和两份围栏 inode 与 SHA-256 保持。探针分别在观测后卸载，验收 JAR 仅保留仓外制品和去敏证据。[Java 21 探针](ConfirmedCoreViews.java) · [实际读回](guest-core-views.log) · [末次现场](guest-final-observation.log)

本轮唯一启动的 R112 已正常关机。原 R109、R110、R111、R102、R37 快照、R21 及 R35 前后核对通过，保留全部原号、Root 和未决证据。清理仅限已确认可重建且无消费者的本轮中间目录。ARM64 定向回归 **256 通过，9 忽略**。一个筛选未命中，随即用真实模块名补跑 4 项，计入总数。[回归](linux-tests.log) · [命令退出码](exit-codes.tsv) · [停放](parked.txt) · [空间](cleanup.tsv)

生产读取通道已在真实 JVM 验证。接管主状态仍为 `FENCED`，实际 NetworkManager 检查点为 0，缺少提交租约时业务 broker 返回 `UNSUPPORTED`。后续核证正式外部 PID 启动归属、真正选中的 Core handler 和新 JVM 的原租约，再验证实际 NM 持久写入、确认和恢复。
