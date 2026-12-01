# 当前 FileMove 实装沙箱与 Main 维护门禁

## 现场与发行制品

R28 使用独立的 Debian 13 ARM64 Docker Root `1048640:11054315`。容器 `5e1232d136ab328e1c67434b17614e9525a3044be37c5da80394f33625d8bfeb` 使用真实 systemd PID 1、独立 cgroup、无网络和无宿主目录绑定。PID 1 有建立本地 mount namespace 与离线网络栈所需能力，实际 actor 权限按进程测量。以正式 Debian 入口安装 R24 现行 Core `6abcb4f9bd` 和 Deployment `be44884fcc`，校验归档和实装 API2 两份 JAR、loader、Core 清单、Deployment 两份 OSGi JAR、两个脚本及 unit。OSGi 探针以 JDK 21 编译，实际 JVM 为 JDK 21。Core 的原 READY 回执可读。 [现场](filemove-native-sandbox-r28/native-initial-root.txt) · [容器配置](filemove-native-sandbox-r28/native-container-config.txt) · [Git](filemove-native-sandbox-r28/current-lineage.tsv) · [制品 SHA-256](filemove-native-sandbox-r28/two-candidate.sha256) · [实装](filemove-native-sandbox-r28/installed.log)

按 UUID、Root、MAC、machine-id 摘要和固定 SSH 主机公钥，只读核验运行中的 R24 Parallels 网关。当前 Deployment 版本、broker 和 unit 与 R28 相同。原生 unit 无覆盖，配置 `NoNewPrivileges=yes` 和 `ProtectSystem=strict`，socket 正在监听，actor 当时未激活。 [Parallels 只读核验](filemove-native-sandbox-r28/r24-parallels-systemd-readonly.log)

## 诊断与原号处理

离线首次 apt 缺 Debian `ssh` 元包，Core 和 Deployment 尚未解包。按已签 apt 索引下载并记录元包 SHA-256，原容器保持离线。第二次受 `--no-download` 限制，仍未解包。正式入口读取本地归档后安装成功。 [依赖核验](filemove-native-sandbox-r28/offline-install-diagnosis.log) · [退出码](filemove-native-sandbox-r28/exit-codes.tsv)

首次启动被 Core 拒绝。作业 `28862701197209` 已有原批准，broker 同 Root 原号回报 `NOT_DISPATCHED`，原源文件仍在。独立的公开测试凭据也未出现在 systemd 指定目录。核对 Docker 独立挂载树为 private 后，在该容器内建立 shared mount propagation。合成凭据再次走 `LoadCredential`，专用用户从已交付的 tmpfs 文件读得正确摘要。原 Core 恢复 HTTPS 回应 200，Core 经发行 unit 启动。 [启动诊断](filemove-native-sandbox-r28/initial-main-diagnosis.log) · [同 Root 修正](filemove-native-sandbox-r28/credential-handoff.log) · [systemd Container Interface](https://github.com/systemd/systemd/blob/main/docs/CONTAINER_INTERFACE.md#execution-environment)

本机未安装 Agent。合法 Java Main 以 `kurad` 运行，经实装 OSGi `FileMoveHook` 使用原批准完成一次 MOVE。目标字节精确，原源文件移除，原号返回 `ALREADY_APPLIED`。成功启动后的首个观察器无法跨 UID 读 `/proc/PID/fd/9`，退出 1。之后核对同一 PID、起始时钟、boot、UID、锁 inode 和 Root 的原 `LEASE_GRANTED` 登记。内核同时拒绝并行排他锁，证明写租约仍持有。原号再次只读确认，派发累计一次。 [原 PID 与作业](filemove-native-sandbox-r28/authorized-move.log) · [首次观测](filemove-native-sandbox-r28/main-live-readback.log)

## 实际 actor 与维护

参与已批准 MOVE 的 actor 为 PID `2416`，由原 vendor unit 启动，运行在独立挂载命名空间。五组 capability 位图均为零，`NoNewPrivs=1`，`Seccomp=2`。实际 mountinfo 显示根只读，`/dev` 使用私有 tmpfs，Core 安装目录、`/etc/kura` 与 Root 密钥服务目录被不可访问的挂载覆盖，三个业务写入目录可写。unit 仅声明 `AF_UNIX`，drop-in 列表为空。 [进程与实际挂载](filemove-native-sandbox-r28/sandbox-after-actual-filemove.log)

在同一 Main 仍活动时，正式 `dpkg --remove kura-deployment` 由已装 prerm 拒绝，退出 1。Main PID、已装载荷及目标与回执在内的 15 份原作业文件保持精确，`dpkg --audit` 为空。[R27](deployment-filemove-retained-current.md) 已验证停止 Main 后获准 remove、独立 purge 和冷重装。 [实际拒绝](filemove-native-sandbox-r28/active-main-gate.log) · [原作业摘要](filemove-native-sandbox-r28/job-manifest.txt)

## 台账

本轮补父项 #3、#9、#12 的现行 FileMove 沙箱、活跃 Main 维护门禁和 Kura 独立运行。完整父项 **1/12**，R24 独立部署验收 **4/4**。继续核验原生 VM 内实际派发、默认 OrbStack 的隔离覆盖及当前制品的真实未决作业维护。三项外部延期为真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。

R28 按 systemd 正常关机，容器退出 0，Root、原作业、制品与日志保留。清理已核对可重建的本轮测试 class 目录，目录计量减少 8 KiB，宿主可用空间采样减少 12 KiB。 [停放状态](filemove-native-sandbox-r28/native-final-state.txt) · [空间计量](filemove-native-sandbox-r28/disk-accounting.tsv)
