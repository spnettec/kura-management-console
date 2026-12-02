# R174 · 中心先换版的协议联合代际

父项 #8，关联 #3、#7、#12。本轮在新 Debian 13.7 ARM64 systemd 容器 `611192d6fcd4…`、Root `240:12089296` 完成旧中心与前代 Agent、后继中心与前代 Agent、后继中心与后继 Agent 的三阶段联合验收。中心替换期间保留同一中心卷、独立 PostgreSQL 实例和原网关 Root。六包先装 Agent，再装 Core 及四个组件，核对实装 265 件载荷。新 CSR 经外部 CA 签发，中心 pair→operations 后登记，再由原 GWT 绑定。[现场](create.log) · [中心和数据库](center-identity.txt) · [六件制品](live-inputs.tsv) · [已装载荷](installed-payload.txt)

## 配对制品

| 阶段 | 中心镜像与源码 | Agent DEB 与源码 |
| --- | --- | --- |
| 基线 | `f4ad90a01c89851e3fe858b403fc252361fab1d8`，`sha256:ca70ef026f8b8c7281b9156810840effac66dea4de82667e3dc31b9bf885063b` | `7c049a5`，`0251f5910cb37a55b9b0b4ddc759652df9c7cc94085b1061fdbfcbc086e40ef8` |
| 两端后继 | `bb9f3c6ba3b04b5b59abc79798a60977e1c17afa`，`sha256:76758d6f3aee03519695fe02760ddeef46ff727f5e82c44ee5118d78d2c51af9` | `cd6c083`，`c95574f8b0f6d552da7154ef9223c0134f834f02cfab19756260e0138f82f79a` |

正式包均为 ARM64，Agent 的 `native-nonroot-v1` 版本按 Debian 顺序前进。两版中心协议目录的 Git 文件与 R9 归档成员逐字节一致，两版 Agent 的 DEB 内源码清单均绑定同一 crate `0.1.0`、历史发行提交及 `8f917123bc3b40aca824cc4fbace587d6582ad650a384d98dfa3c9f76c2587f9`。因此复用已登记归档，未生成同版本的新归档。两个 Agent ELF 和中心运行载荷均已与留存制品核对。[协议源流](protocol-lineage.txt) · [Debian 版本序](verified-agent-artifacts.txt) · [中心当次载荷](center-successor-payload.txt) · [Agent 实装 ELF](successor-installed-elf.txt)

## 三阶段实测

1. 在旧中心实际管理页通过前代 Agent 完成状态、快照列表、网络检查，三笔任务在 PostgreSQL 为 `SUCCEEDED`。中心和网关在同一绑定代使用实际 mTLS。[基线任务](before-task-rows.txt) · [基线绑定](before-registration.txt)
2. 调用正式中心维护入口冻结原号 `641b1ff5-0445-48d8-82fb-7ad5ccb729b9`。旧容器收到一次 SIGINT 后退出 0。Docker 后继按同一卷和 `serve-maintenance` 原号启动，在原围栏仍有效时以受信 HTTPS 核证 READY 和协议主版本 1。完成同一维护号后解除围栏。前代 Agent 原进程未变，重新建立 mTLS，原网关、绑定代和叶证书保持。新中心实读原三笔任务，再实际完成两笔新任务。本轮覆盖中心原生命令、Docker 两代实体和真实管理界面，宿主 Cockpit 冻结编排另按原清单核证。[冻结](center-frozen.json) · [旧进程退出](center-old-stop.txt) · [带围栏就绪](fenced-ready.json) · [完成原号](center-maintenance-complete.json) · [前代进程](mixed-agent-state.txt) · [混代新增任务](mixed-current-tasks.jsonl)
3. GWT 显式关远程并核对中心离线，停妥四个原服务单元。按原初始化号进入保留业务升版，读取原维护号 `e3c0f183-7dd5-456a-8c12-cb5a1c68ce77` 的暂存状态和准入票据，确认候选 DEB 摘要和原五条终态。随后只沿原票据执行正式 `dpkg --unpack` 与 `dpkg --configure`，读回 `APPLIED`。升级过程中维持停机，原加密执行库、SQLite 配套文件、密钥和远程决定的摘要保持。显式启动后，Java Main 取得原类型写租约，恢复 HTTPS 200，实际无特权 Agent 回到同一中心。新浏览器按原号读五条，并完成两条新任务。中心卷配置摘要、PostgreSQL 密钥绑定和前五条任务密文连续，三阶段共七条终态、三个实际连接纪元。[原 Agent 准入](agent-original-admission.json) · [原源维护回执](agent-published-state.json) · [停机数据摘要](agent-stopped-preserved.txt) · [实际 Main](agent-main.txt) · [末代绑定](final-registration.txt) · [原结果摘要](current-originals.jsonl) · [最终七笔任务](final-task-rows.txt)

三个组合、原号、退场和离线核对命令均正常结束。可执行 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS`。原始脚本及更多现场证据留在工作空间 `.management-restart-20261201/protocol-lineage-r174/`。保留两代 Docker 容器、网关 Root、两个卷和原件。四只测试容器均退出 0，R21 保持原启动现场。清理评估前后可用空间均为 158,397,976 KiB，目录删除量为 0。[退出码](command-exits.tsv) · [关停](park.log) · [磁盘](storage.txt)

本轮取得中心先换的跨组件实装证据。其他旧实例组合、真实旧客户库和正式外部 registry 发行仍按原台账验收。完整父项为 **3/12**。[逐项台账](../current-parent-audit.md)
