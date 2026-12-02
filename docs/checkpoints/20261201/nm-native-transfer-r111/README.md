# R111 实际 Kura 排空、内核转交和策略初始化

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

Agent `e1bf0aebdf90f97a701c10dc63d222e5f9d3e378` 以 Rust 1.95、发布协议 crate 和锁定离线构建生成正式 `native-nonroot-v1` ARM64 包 `0.1.0~r111.1.e1bf0ae-1`，版本高于 R110。正式根权限 writer 通过 PID 1 单独只读映射本次 boot ID，保留 `ProcSubset=pid` 和既有 capabilities。独立实测映射为 read-only、与来宾 boot ID 一致、线程网络命名空间可读取。新增阶段调用限定接管原号。实际注册 JVM 在派发前后通过原双 writer 排空调用。Coordinator 核对原围栏、角色、双族 writer 模型、已应用 NM 配置、物理 epoch 和实际内核规则。新建内核批次和策略文档各有独立原意图及回执。[构建与制品](artifacts.tsv) · [只读挂载实测](boot-id-sandbox.log)

独立 Ubuntu 26.04.1 ARM64 Parallels `9b990cb3-5797-4cc6-80a5-6f1772e6e7d8`，boot `c67f9cb6-337c-4430-bbbe-f833ad45a359`，系统 Root `2050:2`，writer Root `2050:2884733`，独立 NM 副网卡配置 `9fbdf695-3d12-4317-90a0-bb6e1415bfb9`。从已核对的 R37 关机快照克隆，先还原本轮独立关机快照再生成独立机器和 SSH 身份。先装 Agent，再正式安装 Core 与 Networking。核验 JDK 21、API2、bridge、loader、实际 ELF、Core 合法 Main 及原活动写租约。Agent 实际 cap0，NNP1。正式防火墙启动服务仍 disabled，临时 SSH 规则已按原规格移除。[环境身份](new-identity.txt) · [克隆快照](parallels-clone-after-restore.json) · [实装载荷](guest-core.log)

1. 首次探针在预览收到 `INTERNAL`，退出 1。检查 writer Root 仍空、无原号、无意图或围栏，并核对两族实际 provider 启动。定向通信跟踪随后证实角色、存储和 writer 原模型两轮均完成，正式 broker 预览读为 `UNMANAGED`。只从现有副网卡和正确新 Root 重新执行探针入口，保留初次原件。这次预览选中 58 条链、114 条规则，过期摘要被拒绝。原号 `5d99a1da-a3fd-4ddb-83e2-3e82068d8e31` 准备一次，加密模板读回一致。[首次预览](guest-transfer-first.log) · [实际现场](live-review-diagnostics.log) · [定向通信](live-review-wire.log)
2. 双围栏前实际 Java 排空拒绝，未产生 native 意图。随后通过正式固定 Root 发布器一次发布两份原围栏。初始化在缺原内核回执时拒绝，核对未生成策略。正式非 root Agent 的受托调用排空原 JVM，实际 netlink 批次读回 `APPLIED`，批次摘要 `c0045100e644d87ad27f2976d57e92a260e84de299b423e5e2c9b58d0f0ed593`。内核前后均为 157 条规则，本原号添加 114 条对应的规则标记。独立 `nativeOriginal` 读回原批次和同一 Boot/网络命名空间。[双围栏和真实内核回执](guest-transfer.log)
3. 按同一原号初始化所导入策略，读回修订 1、`initialization.state=COMMITTED`。实际策略文件 SHA-256 `36c79f4b8fba1550a19bc142726a37c05d6aa84ab84606f3f56dd82dc69918df` 与回执一致。重新提交 native 和初始化均在准入拒绝，原模板、双围栏、策略文件和原日志 inode 及哈希保持。接管主状态仍为 `FENCED`，缺少所有权租约时业务 broker 返回 `UNSUPPORTED`。主路由、副网卡配置和零检查点已核对。R017 只读维护检查仍显示 `UNVERIFIED`。[重新提交拒绝](guest-repeat-negative.log) · [末次现场](guest-final-observation.log)

ARM64 九组定向回归 **249 通过，9 忽略**。[测试日志](linux-tests.log)。R111 是本轮唯一启动的测试 VM，已正常关机。原 R109、R110、R102、R37 快照、R21 和 R35 前后核对通过。保留所有原号、Root、密文和去敏证据。清理仅限本轮已确认可重建且无消费者的编译目录，目录减少和宿主实际可用空间分别记录。[关机](parked.txt) · [原 R37](parallels-source-final.json) · [退出码](exit-codes.tsv) · [空间](cleanup.tsv)

下一步将原加密模板和已初始化防火墙策略接入正式确认视图，核对启动归属和真实 Core 所有者，再验证 `COMMITTED` 接管租约及 broker 的持久 NM 写入与恢复。R111 原批次受本次物理 epoch 约束，跨 boot 继续沿原号核定。
