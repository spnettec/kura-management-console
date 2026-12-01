# R37 当前候选四网关部署

补父项 #3、#7、#8、#9、#12。完整父项仍为 **1/12**，为用户核定的 #2 单网关方案 A。四网关联合部署已完成 **4/4**。

## 源码与制品

锁定 18 仓当前 `heyoulin-kura` Git 提交到各自干净的独立工作树。相对 R24，Cloud `b955d695d4`、Deployment `411256d780`、中心 `f1f959f149` 和 PLC4X `7072744d92` 有变化。PLC4X Java 先安装到独立 Maven 缓存，核对 C-Bus、KNX 的实际新 JAR。JDK 21.0.13.1、Maven 3.10.2 经现行 `build-all.sh` 完成 17 次 reactor。本轮生产打包使用 `RUN_TESTS=0`，此前台账的功能回归继续单独记录。开发运行集按独立 `KURA_DEV_HOME` 重建，首次构建触达默认目录，元数据核对未发现写入。 [18 仓提交](release-r37/source-lineage.tsv) · [相对 R24 差异](release-r37/source-delta.tsv) · [实际 PLC4X 输入](release-r37/plc4x-current-inputs.tsv) · [构建退出码](release-r37/candidate-exit-codes.tsv)

Core 首次正式前代绑定拒绝了两个私有 JAR 摘要差异。逐成员核对只发现 ZIP 中记录的权限不同。基于本轮完整构建的文件归一两份权限元数据，结果与已发版 JAR 逐字节相同。正式 Core 入口随后绑定全部五份精确前代清单。核心 API2、恢复 API2 与独立 Maven 缓存来源一致。Deployment、FileMove 和 Kapua 的包内 JAR 与各自 reactor 完全相同。 [JAR 元数据差异](release-r37/core-private-jar-members.tsv) · [复现与摘要](release-r37/private-jar-reproduction.tsv) · [Core 清单](release-r37/core-bound-manifest.json) · [发行前代摘要](release-r37/release-predecessors.txt)

ARM64 Rust Agent 用已安装的固定 Rust 1.95 工具链重新构建，ELF 与 R24 字节相同。正式 Debian 打包用 `native-nonroot-v1` 并绑定当前 Networking 桥、Core loader 和源归档摘要。首个打包目标目录已存在，保留现场并换新输出目录后通过。七件 Debian 版本均高于 R24，分别记录包 SHA-256 和 Debian 字段。Rust/React 中心重新构建，实际 Rust 可执行文件、入口和 React 资产与前代逐项匹配。 [Agent 构建](release-r37/agent-provenance.json) · [七包 SHA-256](release-r37/seven-candidate.sha256) · [版本合同](release-r37/package-controls.txt) · [中心镜像](release-r37/console-image-lineage.txt)

## 实装和联合终验

新中心用独立卷及 PostgreSQL，先 `pair` 再执行 `operations`，初始数据库登记为 0。已确认脚本旧删除目标和卷的历史归属，本轮使用独立资源。三台 Debian 从各自 Root 先装 Agent，再装 Core，随后安装 Networking、GWT、Deployment、Wires、Cloud。APT audit 为空，九处关键载荷核对通过，恢复 HTTPS 200，三项 Agent 授权为 READY，Java Main 持写租约。网关 1 已完成实际 Wires 投递、从原 GWT 生成 CSR、外部签发、中心先登记，再以原号绑定并启用。首轮启用遇到 Main OOM，另一次浏览器因旧代理端口文件未开始导航。停放旧现场释放内存后使用本次代理端口，沿原绑定完成操作，中心 `online=true`、`kuraAvailable=true`。另外两台在内存恢复后依次上线，三台均用各自的真实 GWT 新 CSR 与独立叶证书。本阶段实测 3/4，随后补齐 Ubuntu。 [网关 1](release-r37/yofc-r37-gw-1-actual-install.txt) · [网关 2](release-r37/yofc-r37-gw-2-actual-install.txt) · [网关 3](release-r37/yofc-r37-gw-3-actual-install.txt) · [独立中心卷](release-r37/center-volume-consumers.tsv) · [实际 OOM](release-r37/orb1-enroll-restart-observed.txt) · [原绑定截图](release-r37/gwt-scheme-a-bound.png) · [三条中心记录](release-r37/orb-three-online.jsonl)

三台 Debian 的 Rust/React 中心同屏显示 Online、Connected，中心 API 和独立 PostgreSQL 逐行匹配三份叶证书。三个连接纪元、CSR 原号和 SPKI 互不相同。停放后的实装只读复查确认三台 Java Main 均持写租约，NetworkManager 与 Agent 继续运行。 [同屏截图](release-r37/orb-three/three-gateways-console.png) · [实际 PostgreSQL](release-r37/orb-three/postgres-current.csv) · [原申请号和 SPKI](release-r37/orb-three/requests-and-spki.tsv) · [停放后进程](release-r37/orb-three/orb-three-post-parking-runtime.txt)


三台 Debian 分别在实际中心界面发出状态查询、快照列表和网络状态读取，九笔新任务均返回 HTTP 202，中心和独立 PostgreSQL 均按原号记录 `SUCCEEDED`。每台快照列表返回三项，网络检查均返回两个接口、修订号 0、无活动事务，当前远程写入关闭。本机 NetworkManager 设备状态另行留证。首次观察器未在浏览器 TLS 信任范围内轮询，原任务已成功。旧测试会话已从正式入口撤销并验证返回 401。第二次完成九笔中的前六笔回读，观察器退出阶段失败。改用同一浏览器会话内验签的读取和退出接口，保留六个原号回读并返回 0，随后三笔网络读取也返回 0。 [状态与快照回执](release-r37/orb-three/gui-read-task-receipts.jsonl) · [网络回执](release-r37/orb-three/gui-network-read-receipts.jsonl) · [网络任务数据库原行](release-r37/orb-three/gui-network-tasks-postgres.csv) · [命令退出码](release-r37/orb-three/gui-read-tasks-exit-codes.tsv)

第四台使用新建 Ubuntu 26.04.1 ARM64 Parallels VM `b4ab518d-9b17-4e1b-84ee-8a0683ccfe0b`、独立系统盘和网卡。默认地域镜像探测停留时，先核对原盘尚未分区及官方 ARM64 源返回 200，再正常关机、复核 ISO 摘要并改用显式官方 HTTPS 源。安装器正常关机，自动截图识别漏读了最后一帧。随后从系统盘启动，按控制台所示的首启 SSH 公钥、网卡和来宾身份绑定新主机密钥。独立 SSH 密钥登录通过。初次抄录 JDK 摘要出现误差，直接读取来宾的签名 APT 索引后重新校验，正式安装时再次通过签名索引摘要、Debian 包字段和架构核对。 [原镜像阶段](release-r37/parallels-pre-retry-disk.png) · [重制 ISO](release-r37/parallels-iso-https.sha256) · [首次系统开机](release-r37/four/parallels-first-boot-console.png) · [来宾 APT 索引](release-r37/four/parallels-jdk-index-confirmed-result.png)

从系统盘启动后正常关机，创建并在停止状态还原自己的关机快照 `e9802f1a-7226-45f6-8b26-292640a5a1c4`。复启前后 Root 均为 `2050:2`，文件系统和机器摘要一致，boot ID 更新。其后按 Agent、Core、Networking、GWT、Deployment、Wires、Cloud 顺序实装。七包及九处关键载荷通过，恢复 HTTPS 返回 200，实际 Wires Timer 向 Logger 投递。原 GWT 生成第四份新 CSR，外部签发，中心先登记，随后从原 GWT 绑定并启用。 [关机快照](release-r37/four/parallels-new-baseline-snapshots.json) · [复启身份](release-r37/four/parallels-after-baseline-guest.txt) · [已安装载荷](release-r37/yofc-r37-gw-4/installed-payloads-and-authorities.txt) · [第四台原绑定](release-r37/yofc-r37-gw-4/gwt-scheme-a-bound.png)

2026-12-01 23:52 CST，中心 API、React 界面与独立 PostgreSQL 同批确认为四条登记均在线、四台 Kura 可用。四个 CSR 原号、叶证书、SPKI 和连接纪元各自独立。七件产物、失败与修复退出码和每台的原回执已归档。HTML 已通过桌面与窄屏浏览器验证，PPTX 已逐页渲染核对。 [终验 JSON](release-r37/four/final-four-gateways.json) · [中心截图](release-r37/four/four-gateways-console.png) · [数据库终验原行](release-r37/four/pg-final-four.csv) · [命令退出码](release-r37/four/exit-codes.tsv) · [HTML 手册](../../manual/e2e-deployment-manual-r37.html) · [PPTX](../../manual/e2e-deployment-manual-r37.pptx) · [手册 SHA-256](release-r37/four/manual.sha256)

后两台 Debian 的 153 份系统依赖用当前签名 APT 索引逐一核对后预取。清理已完成复制且无消费者的两份中间归档和两份临时索引，目录减少 278,024 KiB，宿主即时可用空间增加 277,948 KiB。旧验收闲置资源正常停放，保留 VM、快照、卷及未决证据。 [依赖摘要](release-r37/debian-dependency-prefetch.sha256) · [目录和宿主磁盘](release-r37/apt-prefetch-disk.tsv) · [停放清单](r37-fixture-parking.md)

联合终验完成后，四台测试网关和专用中心及 PostgreSQL 已正常停放，保留原 Root、实例、快照和两个专用数据卷。 [停放与内存](r37-fixture-parking.md)
