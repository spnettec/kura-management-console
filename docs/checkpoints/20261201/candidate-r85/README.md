# R85 当前十八仓候选构建与首台 Debian 网关验收

2026-12-02。父项 #3、#9、#12 增量。完整闭环 3/12。本轮当前候选部署 1/4。

18 个真实子仓从 heyoulin-kura 按登记提交检出到独立源码目录。原 R37 Maven 缓存做 APFS 写时复制。仅在候选副本移除 PLC4X 本地产物，重新安装当前 657e1de，再运行正式 build-all.sh。JDK 21.0.13.1、Maven 3.10.2。PLC4X 和构建均退出 0，17 个 Maven reactor 完成。56 个 PLC4X 生成 JAR 与本轮缓存逐字节一致，包含 C-Bus 与 KNX。构建走生产制品路径，完整 Maven 测试关闭，独立执行当前 Agent 143 项和 Console 39 项契约测试均通过。第一次源仓预检遇到三处 .DS_Store；确认跟踪文件无改动后，以只含登记提交的隔离检出继续。开发运行数据指向独立目录。见 lineage.tsv、plc4x-installed.tsv、reactors.txt、contracts.txt。

对 Core 的初版前代核对中，正式 binder 拒绝输入。将 R67 发行包的恢复 JAR 逐成员比对，四个 JAR 的内容差异限定为 OSGi MANIFEST。按既有 202612010833 限定符从当前源重编四个模块。第一次打包时发现离线恢复工具仍引用原编译轮的 JAR，正式入口拒绝，见 first-qualification-failure.txt。用同一限定符重新构建离线恢复模块，随后正式重新打包退出 0，完整绑定 R65、R66 和 R67 的三个原始清单。已确认 Core Debian 版本高于 R67。R37 的历史包保留供独立路径验证。

当前 Agent 以固定 Linux ARM64 Rust 1.95 镜像从正式源归档离线重编。第一次 rustup 在断网环境尝试通道查询，使用镜像中已装的编译器恢复。两次实际编译均完成。复编使用 /cargo 缓存路径以匹配 R37 的路径形式；R85 与 R37 ELF 摘要仍有差异，未按字节等同计入。两者架构、动态依赖和最高 GLIBC_2.34 要求一致。正式 native-nonroot-v1 Debian 包内 ELF 与本轮新二进制逐字节一致。Networking reactor 的实际 Java 桥在 Agent 包内一致，Core loader 摘要匹配。桥相对 R37 有构建限定符变化，46 个 class 字节相同。正式安装器版本高于 R82，载荷与当前 Console 源一致。中心使用已登记 Docker 镜像，Rust 源、React、Docker 文件与迁移和镜像修订无差异。两包的输入、版本和摘要见 agent-build.json、installer-verified.txt、console-runtime-image.tsv。

新 Debian 13.8 ARM64 测试 VM Root 164:257，先装 Agent，再装 Core 与 Networking、GWT、Deployment、Wires、Cloud。七包均 installed 且 dpkg 审计为空。客机核对 API2 两份 JAR、Core loader、Agent ELF/桥、GWT、Deployment 两个 provider 和 Cloud provider 的正式载荷。恢复 HTTPS 200，Main 以非 root Java 持写租约。Agent 为非 root，CapEff 为 0，NetworkManager active。签发端只接收当前 GWT 后端生成的公开 CSR。独立中心先 pair→operations，登记先于 GWT 绑定。该网关使用自己的新 CSR 和独立证书，中心 API 与独立 PostgreSQL 均核证第 1 代、online 和 kuraAvailable。数据库确认登记只含公开叶证书，真实 Agent 套接字和身份摘要留证。参见 gateway-online.json、gateway-postgres.csv、gateway-peer.txt 和截图。

结束通过 GWT 关闭通道并正常停放测试 VM、中心和 PostgreSQL；容器和独立卷保留。候选包位于工作空间 .management-restart-20261201/candidate-r85/verification/deploy，详细日志及构建缓存同轮保留。清理限本轮从 R67 解出的比较 JAR，目录与宿主可用空间分别记录。后续在同一候选下完成其他两台 Debian 和 Ubuntu Parallels，并复验四台同时在线、三份新增 CSR/证书、截图、手册和 PPTX。
