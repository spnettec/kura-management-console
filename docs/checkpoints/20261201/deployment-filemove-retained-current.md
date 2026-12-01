# 当前 Deployment FileMove 保留重装与 Agent 冷启动

## 现场和制品

R27 在新的 Debian 13 ARM64 OrbStack 网关 `yofc-filemove-r27-20261201` 上通过标准 Debian 入口先装 Agent，再装 Core 和四个 sibling。现场 ID 为 `01M8RVZVG6BYAR0911BKHQTH9F`，Root 为 `1048636:257`。六仓 HEAD 与 R24 发行候选一致，只有 Wires 工作树含一个未跟踪的 `.DS_Store`。沿用已封存的 R24 JDK 21、独立 Maven 和 Rust ARM64 构建制品。Agent runtime profile 为 `native-nonroot-v1`。重新校验六包、已装 API2、桥、ELF、loader、Core 清单、Deployment 两份 OSGi JAR 及其 actor、维护脚本和 unit。actor 与维护脚本逐字节匹配当前源码。恢复 HTTPS 返回 200。 [Git](deployment-filemove-r27/current-lineage.tsv) · [六包 SHA-256](deployment-filemove-r27/six-candidate.sha256) · [已装载荷](deployment-filemove-r27/deployment-installed-expected.sha256) · [R24 构建](current-release-e2e-r24.md)

OrbStack 在获取 Debian 镜像索引时等待约八分钟，之后原建机调用退出 0。备用 Debian 13 ARM64 Docker 基础镜像构建成功。默认容器的 PID 1 退出 255，后来以专用 cgroup 命名空间验证了备用容器的 systemd 启动，随后停放。下述六包与 FileMove 结果均来自原定的新 OrbStack 网关。维护门禁原有 9 项源码测试在 Linux ARM64 通过。macOS 首次因缺少 Linux `renameat2` 导入失败，首次 Linux 试跑因夹具所需的 `/var/lib` 为只读而失败，补充独立 tmpfs 后退出 0。 [退出码](deployment-filemove-r27/exit-codes.tsv)

## FileMove 与原数据

在 Java Main 内的独立 OSGi 测试 bundle 找到真实 `FileMoveHook` provider。root 通过已安装 actor 审批新作业 `27486596220455`，由 hook 派发一次保护路径 MOVE。Main 为 `kurad` 并持有原写租约。实际目标字节与输入一致，原源文件移除，从已装 broker 原号读回 `ALREADY_APPLIED`。作业的目标、批准、声明、发布、源回执及探针标记共 15 份文件保存了 SHA-256、设备号、inode、链接数、属主、mode 和 mtime。 [探针](deployment-filemove-r27/FileMoveCheck.java) · [原号核定](deployment-filemove-r27/dispatch-diagnosis.log) · [原件摘要](deployment-filemove-r27/original-job-manifest.txt)

首次派发脚本退出 1。原作业业务已提交，诊断确认失败点是实际 actor 的 `NoNewPrivs=0`。OrbStack 生成的全局 `zzz-lxc-service.conf` 覆盖发行 unit 的 `NoNewPrivileges` 和多项文件系统隔离设置。actor 所有 capability 位图仍为零。随后按同 Root、同作业做只读核定并固化基线。该平台的完整 FileMove actor 沙箱继续作为父项 #3 内部缺口。 [进程与 systemd](deployment-filemove-r27/actor-systemd-diagnosis.log) · [生效配置](deployment-filemove-r27/actor-platform-dropin.log)

在显式停止 Main 后，Deployment 正式 remove 至 `config-files`，再独立 purge。关机、冷启动后，原 Root 与机器身份精确，Linux boot ID 与 D-Bus 生命周期均变化。正式 `dpkg --unpack` 到 `unpacked`，再 configure 到 `installed`。原 15 份文件历次复核一致，真实 Main 和原 FileMove provider 回归。原号只读回报 `ALREADY_APPLIED`。再次冷启动后，同一作业与真实目标再次复核，六包均已安装，`dpkg --audit` 为空，Core 的 READY 回执可读，恢复 HTTPS 返回 200。 [维护过程](deployment-filemove-r27/maintenance.log) · [最终运行](deployment-filemove-r27/final-runtime.log)

## Agent 常驻修复

第一次冷启动时 Agent 的 unit 处于 `disabled/inactive`。网关安装脚本原来只执行 `systemctl start`，一次检查多个 unit 时任一在线即可使原命令退出 0。提交 `a7e49bab359f0f8812a56ea7194500839dd6e9a0` 在本地授权完成后显式启用并启动 Agent、启动 Kura，分别判断两个服务是否运行。直接执行修复后的安装末段，保留同一 Agent 的已授权配置。本机正常停机再启动，Agent 自动运行于 UID 500，`NoNewPrivs=1`、capability 为零。远程开关一直为 0，原配置文件摘要与 inode 精确，NetworkManager 和持写租约的 Main 均正常。 [失败现场](deployment-filemove-r27/cold-agent-diagnosis.log) · [脚本提交](deployment-filemove-r27/deployment-script-commit.txt) · [复验](deployment-filemove-r27/maintenance.log)

## 台账

本轮补父项 #3、#9、#12 的 Deployment 数据保留证据和 Agent 常驻证据。父项完整闭环仍为 **1/12**，R24 的 **4/4** 上线结果保留。下一步在原生 systemd 现场复核 FileMove 沙箱，并在新的独立现场验证仍缺现行证据的未决作业维护门禁与完整中断矩阵。历史已清理的原现场仍按原证据缺口保留。外部延期仍为真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。

新网关正常停放，六包、同 Root 数据和原件保留。仅清除已核对可重建的本轮测试 class 中间目录。目录计量减少 8 KiB，宿主可用空间采样减少 4 KiB。 [停放身份](deployment-filemove-r27/final-orb.json) · [空间计量](deployment-filemove-r27/disk-accounting.tsv)
