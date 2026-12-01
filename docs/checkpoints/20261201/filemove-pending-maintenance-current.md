# 现行 FileMove 未决作业与 Debian 维护

## 发行版本和独立身份

R29 使用 Debian 13 ARM64、systemd 257、无网络和无宿主目录绑定的 Docker 容器 `ad2cacb3649107da69faabcea8cf353c2375dcbb226cae61fc459d57ffa695dd`，Root `1048640:11057144`。独立的 machine-id 摘要为 `26825dcb5173953f7c2c938439e02b76f2d897e4524e0c09b5ca02216730ad50`。首个候选 Root 的预检发现 D-Bus 基础镜像继承了旧 machine-id。在任何 FileMove 批准前停放该现场并保留记录。验证了首次分配新身份的引导路径，再另建本轮现场，使正常重启时也校验并保留本机身份。 [最终身份](filemove-pending-r29/native-initial-root.txt) · [继承诊断](filemove-pending-r29/inherited-machine-id.log) · [停放的首次候选](filemove-pending-r29/rejected-fixture-state.txt)

正式 Debian 入口实装 R24 的 Core `6abcb4f9bd` 与 Deployment `be44884fcc`。匹配 SHA-256、两个实装 API2 JAR、Core 清单、loader、两个 Deployment OSGi JAR、两个维护脚本和 units。本轮未安装 Agent。JDK 21 编译的测试 bundle 通过真实 OSGi 服务派发，Core 实际写租约和恢复 HTTPS 200 均有回读。 [Git](filemove-pending-r29/current-lineage.tsv) · [制品摘要](filemove-pending-r29/two-candidate.sha256) · [实装校验](filemove-pending-r29/maintenance.log) · [探针源码](filemove-pending-r29/FileMoveCheck.java)

## 实际未决与维护拒绝

给新的合成文件设置临时且指向原 inode 的文件挂载，在原源清理时触发 Linux rename `EBUSY`。写租约有效的 Java Main 以 `kurad` 经实装 FileMove provider 对作业 `29253262794051` 单次派发 MOVE。目标和发布回执已落盘，源目录项保留，调用者实际收到 `UNKNOWN`。broker 原号回读 `DESTINATION_APPLIED_SOURCE_PENDING`。 [实际派发](filemove-pending-r29/actual-dispatch.log) · [原源摘要](filemove-pending-r29/original-source.txt) · [待结算文件摘要](filemove-pending-r29/pending-original.txt)

在 Main 明确停止后，通过正式 dpkg 分别发起 remove、purge 和同版解包。三个命令均由现行维护入口按原作业号拒绝，退出 `1`。包保持 installed，`dpkg --audit` 为空，真实目标、原源、已装载荷及 13 份未决业务文件的 SHA-256、inode、属主、mode 和 mtime 精确。 [三种拒绝](filemove-pending-r29/pending-gate.log) · [退出码](filemove-pending-r29/exit-codes.tsv)

## 同 Root 续接和维护完成

正常停止并启动同一独立容器。D-Bus 实例 ID 已变化，共用 Linux 内核的 boot ID 相同。复核原 Root、machine-id 摘要、原目标、源 inode、作业回执及未决状态，临时文件挂载随容器停机结束。以 `kurad` 运行包内原作业恢复入口，得到 `SOURCE_REMOVED`。目标在原 inode 保留。Root 通过正式 `ack-source` 确认 `MOVE_COMPLETED`，broker 从原号只读返回 `ALREADY_APPLIED`。未决时期的 13 份目标与回执精确，正式源恢复和确认新增 3 份文件。 [同一 Root 冷启动](filemove-pending-r29/cold-before-recovery.log) · [原号续接](filemove-pending-r29/recover-source.log) · [结算后摘要](filemove-pending-r29/settled-manifest.txt)

已结算后，正式 remove、独立 purge、同版解包和 configure 依次退出 `0`。16 份已结算文件在每阶段均精确，实际 Main 和 FileMove provider 回归，原号仍为 `ALREADY_APPLIED`。未重新派发 MOVE。最终两包 installed，Core READY 回执保持，恢复 HTTPS 200。测试容器正常停放，保留原 Root、制品和证据。 [包维护](filemove-pending-r29/maintenance.log) · [最终现场](filemove-pending-r29/final-runtime.log) · [停放](filemove-pending-r29/native-final-state.txt)

## 父项与余项

补父项 #3、#9、#12。现行版覆盖原目标已发布、源清理未完成、同 Root 管理器冷启动、拒绝维护和原号恢复后允许维护的链条。完整父项 **1/12**，R24 部署验收 **4/4**。现行制品的独立 VM 完整内核重启、其他中断位点、余下 provider 和发布门禁继续待验。2026-11-25 的跨完整内核重启按原版本和历史现场保留，现场原件缺失已有台账记录。三类外部延期为真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。

清理已验证可重建且无消费者的测试 class 目录，目录计量减少 8 KiB，宿主可用空间采样增加 32 KiB。 [计量](filemove-pending-r29/disk-accounting.tsv)
