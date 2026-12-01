# 现行 SystemUpdate 成对发布、授权续接与执行

## 独立现场与实装

R30 使用 Debian 13 ARM64、systemd 257、无网络和无宿主目录绑定的 Docker 容器 `d77cfa19d451390a96f0cb604502fe4fbf6de560a8860a48aeb7e74e01aad9a3`。Root 为 `1048640:11058601`，机器身份摘要 `d183a5fe53ff229eb40ae64bf7a9c48427e8e0a1c462a8a08b743096a8b1e3f5`。在首次启动前分配独立机器身份。正式 Debian 入口安装 R24 现行 Core `6abcb4f9bd`、Deployment `be44884fcc`，匹配两个 API2 JAR、Core 清单、loader、Deployment 两个 OSGi JAR、维护程序及 units。Core 原 READY 可读，恢复 HTTPS 200。 [现场](system-update-r30/native-initial-root.txt) · [Git](system-update-r30/current-lineage.tsv) · [制品 SHA-256](system-update-r30/two-candidate.sha256) · [安装](system-update-r30/installed.log)

JDK 21 编译测试 bundle，在实际 Main 内调用已装的 `SystemUpdatePublication` 与 `SystemUpdateExecution`。实验输入为两份只能记录自身 UID、能力和父进程的合成脚本，由本机 Root 审阅，测试产物仅写入本轮专用目录。本轮直接验证发布和执行引擎，真实下载、云通知及 GUI 另有验收项。 [探针源码](system-update-r30/SystemUpdateCheck.java)

## 新授权与同 UUID 续接

成对发布在实际合法 Java Main 内提交，作业 `30668993426267`、发布 UUID `8f62a06a-7baa-4daa-b8bd-f161524ef1f6`，两份发布内容与审阅副本精确。首次申请实际拒绝，因为授权根目录尚不存在。观察脚本原先期待缺失的是内层 authority 文件，退出 1。按原回执与已写入的拒绝结果核对，发布累计一次，执行件和领取记录均为零。 [首次观察](system-update-r30/setup-diagnosis.log) · [发布记录](system-update-r30/attest-publication.log)

Root 在 `umask 077` 下用原发行 JAR 的审批入口签发。受控的 Verifier 目的地类型冲突使首次命令退出 1，保留模式 `0444` 的原签发意图、`0555` 的首份定稿及原发布回执。保留冲突目录的 inode 后移出批准路径，在同 Root、同 UUID 和作业上再次执行得到 `RESUMED`。原意图 inode 成为 `0444` 正式授权，首份定稿 inode、摘要和元数据精确。第二份定稿为 `0555`。同一请求只读复核返回 `ALREADY_APPROVED`，六项批准与发布对象精确。 [审批过程](system-update-r30/issue.log) · [原件摘要](system-update-r30/after-approval.txt)

## 实际执行和跨冷启动证据

第一次正常停机并启动同一容器后，D-Bus 实例变更，原批准和发布文件保持。实装 Core Main 经实际 writer 注册和内核租约核对，UID 为 `kurad`。在更新前调用 Verifier 被拒绝。随后更新和 Verifier 由实际 Main 分别执行一次，两个实际子进程的 PPid 等于 Main PID，UID 为 996，`NoNewPrivs=1`。四组 capability `CapInh`、`CapPrm`、`CapEff` 与 `CapAmb` 为零，`CapBnd=0x400`。重复更新被原领取记录拒绝。四份持久领取及成功记录与原 UUID、作业号匹配。 [运行、拒绝与子进程](system-update-r30/execute.log)

第二次正常停机并启动同一容器，四份回执和两个子进程观察件的 SHA-256、inode、属主、mode 和 mtime 精确。D-Bus 实例再次变更，Linux 共享内核 boot ID 一致。两包 installed，`dpkg --audit` 为空，恢复 HTTPS 200。测试容器最后正常退出 0，保留本轮原 Root 与原件。 [退出码](system-update-r30/exit-codes.tsv) · [回执摘要](system-update-r30/execution.sha256) · [冷读](system-update-r30/witness-after-start.log) · [停放](system-update-r30/native-final-state.txt)

## 父项与余项

父项 #3、#9、#12 补齐当前成对 SystemUpdate 新授权、中断续接、正式执行及原回执冷读证据。完整父项 **1/12**，R24 四网关部署验收 **4/4**。仍需验证正式下载与云端通知、实际执行未决和更换制品时的维护行为，以及原矩阵其他未覆盖项。三项外部延期为真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。

仅清理已核对可重建且无消费者的测试 class 目录。目录计量减少 8 KiB，宿主可用空间采样增加 8 KiB。 [计量](system-update-r30/disk-accounting.tsv)
