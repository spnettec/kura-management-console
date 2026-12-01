# 现行 SystemUpdate 未决执行与保留重装

## 现场与版本

R31 在 Debian 13 ARM64、systemd 257、无网络和宿主目录绑定的独立 Docker 容器实装。容器 `bbe18ad12d4c921807fa89dfcfdc88354c9496cb0604a61705ee8705c18ed5b4`，Root `1048640:11060036`，独立机器身份摘要 `ebf27f6b29d43ad6ba9e70ab1608045c36954c78ded3c74f66184f3b0576c20b`。R24 的现行 Core `6abcb4f9bd` 与 Deployment `be44884fcc` 两个正式 Debian 制品通过 SHA-256、API2、已装 JAR、脚本与 unit 校验。Core READY 可读，恢复 HTTPS 200。本轮未安装 Agent。 [身份](system-update-r31/native-initial-root.txt) · [Git](system-update-r31/current-lineage.tsv) · [制品](system-update-r31/two-candidate.sha256) · [实装](system-update-r31/maintenance.log)

## 实际派发与原未决状态

JDK 21 编译的 OSGi 探针在实际受写租约约束的 Java Main 内调用已装 `SystemUpdatePublication` 与 `InstallImpl.installSh`。合成更新与 Verifier 成对提交，作业 `31527429082610`、原发布 UUID `71de85c7-c873-49a1-84c6-ee443f844884`，经已装本地 Root 审批入口授权。更新脚本仅记录自身进程观察，然后返回非零。实际子进程 UID 996、PPid 为 Main、`CapEff=0`、`NoNewPrivs=1`。正式 `InstallImpl` 抛出 `SystemUpdateUncertainException`，记录为 `UNKNOWN`，仅保留一份更新领取，零成功回执、零 Verifier 领取或执行。 [发布](system-update-r31/setup.log) · [实际派发](system-update-r31/actual-dispatch.log) · [探针](system-update-r31/SystemUpdatePending.java)

同一 Main 验证四条门禁。原作业只读执行准入因已领取被拒，Verifier 缺原成功回执被拒，同文件名的新下载和原发布退役均因原派发未决被拒。九份原件包含发布回执、载荷、Root 授权和定稿、原领取、`InstallImpl` 安装持久化文档及子进程观察件。采集其 SHA-256、设备号、inode、属主、mode 和 mtime。 [原件清单](system-update-r31/original-unknown.txt)

## 停机维护和冷读

停止并禁用本轮 Main 后，正式 `dpkg --remove`、独立 `--purge`、同版 `--unpack` 和 `--configure` 均退出 0。各阶段前后九份原件精确，包正式配置后 `dpkg --audit` 为空，已装载荷校验通过。Debian 维护允许更换包文件，SystemUpdate 的原作业门禁由持久业务记录继续约束。 [维护过程](system-update-r31/maintenance.log) · [退出码](system-update-r31/exit-codes.tsv)

同一容器正常停机再启动后，D-Bus 实例变更，共用内核 boot ID 一致。核对同 Root 和机器身份，启动新的实际 Java Main，再次只读核定原执行准入、Verifier、新下载和退役，四条门禁均拒绝。九份文件精确，原作业保持未决，更新累计派发一次。测试容器正常停放，退出 0，Root、制品与原件保留。 [冷读](system-update-r31/cold-recheck.log) · [最终运行](system-update-r31/final-runtime.log) · [停放](system-update-r31/native-final-state.txt)

## 父项与余项

本轮补父项 #3、#9、#12 的 `InstallImpl` 未决执行、Debian 保留重装及冷启动回读。完整父项 **1/12**，R24 四网关部署验收 **4/4**。待验项包括实际下载到安装的业务入口、云通知、其他版本及中断点。本轮使用本机原生 systemd 的隔离容器，现行制品独立 VM 的完整内核重启继续按原台账验收。三项外部延期为真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。

仅清理已核实可重建且无消费者的两个测试 class。目录计量减少 16 KiB，宿主可用空间两次采样相同。 [计量](system-update-r31/disk-accounting.tsv)
