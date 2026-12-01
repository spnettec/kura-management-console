# ARM64 中心首次凭据中断续接

R56 修复首次启动期间已生成私钥、证书尚未签发时的续接。生产提交 `80897d59f7d317b9b3b4549f010563798b75386d`。正式 Linux ARM64 镜像 `sha256:55b40d1396e6e43b1a4ff1fdf541b23ad74c088bf963f001632f3922ea2bdd50`。运行中的 PID 1 以 UID 999 启动，ELF SHA-256 `c0541175e136f24d4d5ef8924f0f5c2eee57aaee2c5d82dbe16135adf8d5ab3d` 与镜像内声明一致。 [源码与镜像](console-bootstrap-recovery-r56/image-lineage.txt) · [实装载荷与回执](console-bootstrap-recovery-r56/native-final-applied.log)

新安装在同一私有卷的 `setup-preparing-v1` 按固定顺序准备私钥、请求配置、证书和安装凭据。启动持有原状态租约，重新进入时只补齐已校验前缀的缺件。四件完整且已同步后，整个目录一次发布为 `setup`。已发布目录的缺件、无效准备文件和已有首次操作或 CSR 的现场保持等待核定。准备目录存在期间，凭据读取、旧环境启动方式和维护入口拒绝接管。Rust 工作区共 150 项通过，56 项按既有配置跳过。新增用例覆盖五个准备阶段、损坏私钥和首次记录保护。 [平台合同](../../console-first-setup-platform-v1.md) · [Rust 测试](console-bootstrap-recovery-r56/test-results.txt)

| 场景 | 正式制品的结果 |
| --- | --- |
| 原实现对照 | 用 R55 镜像和独立卷，测试签名辅助程序仅第一次 `openssl req` 退出 91。原实现留下 `setup/bootstrap.key` 和请求配置，重启后保持两文件并拒绝。新镜像在该测试卷同样拒绝，两个 SHA-256 完全一致。 |
| 现行镜像续接 | 新卷同样让签名辅助程序失败一次。中心退出 1，私有准备目录中只有私钥和请求配置，正式目录缺席，安装凭据读取拒绝。再次启动同一容器和卷，发布完整目录，原两文件摘要一致。 |
| 原凭据重启与界面消费 | 发布完成后先停后启，卷 Root `39:11191509`，四个文件和导出的完整凭据逐字节一致。Chrome 核对真实临时证书后，用原安装 ID `0255c550-58a4-46eb-8cb7-7f91e4632cc2` 先配对再一次初始化。实际原号 `41e45843-371b-4f40-bdaa-ea5f7fe52538` 为 `APPLIED`。只有一个组织管理员及一笔初始化提交，初始化后旧安装凭据读取被拒绝。 |

[容器身份](console-bootstrap-recovery-r56/container-lineage.txt) · [旧材料与新镜像拒绝](console-bootstrap-recovery-r56/legacy-candidate-partial.log) · [中断后两文件](console-bootstrap-recovery-r56/candidate-partial.log) · [重启后四文件](console-bootstrap-recovery-r56/candidate-published-after-reboot.log) · [实际浏览器](console-bootstrap-recovery-r56/browser-recovered-setup.json) · [界面截图](console-bootstrap-recovery-r56/r56-recovered-identity-applied.png)

首轮宿主新增测试的临时目录没有采用实际 0700 权限，修正后全工作区通过。候选尚未配置时收到 SIGINT，现有程序按 `setup interrupted; preserve original records` 退出 1，沿核定状态再启动。一次容器观察模板读取错误和一次容器 root 无权读取不同 UID 的 `/proc/1/exe` 均在只读核对中发现。按实际容器资源和服务 UID 完成复验。 [退出码](console-bootstrap-recovery-r56/exit-codes.tsv) · [未配置停机原态](console-bootstrap-recovery-r56/paused-setup-stop-state.txt) · [进程权限观察](console-bootstrap-recovery-r56/native-initial-observer.log)

已配置测试中心与 PostgreSQL 正常退出 0，测试对照卷及原未决证据保留。仅清理与已登记 Git 归档逐件一致且没有打开消费者的构建输入副本。目录减少 77,240 KiB，宿主可用空间采样增加 78,560 KiB。 [停放](console-bootstrap-recovery-r56/parked-containers.txt) · [磁盘核对](console-bootstrap-recovery-r56/disk-accounting.tsv) · [本机原件](../../../../.management-restart-20261201/console-bootstrap-recovery-r56/)

补父项 #7 和 #12，完整累计 **3/12**。既有已发布凭据的恢复或续期、中心发布地址维护、历史原 TLS 和原 CSR 的证据以及各平台完整 GUI 验收继续按冻结台账推进。 [12 父项台账](current-parent-audit.md)
