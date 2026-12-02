# R145 · NM 配套包停用中断与同 Root 冷续接

父项 #3、#12 的独立配套包维护矩阵增补。正式卸载在 stop 成功、disable 尚未执行时中断。dpkg 最终保留包的 installed 状态和 deinstall 选择。此时两只 socket 已经停止，原启用链接仍在，下一次 PID 1 启动会再次监听。待移除现场应以 dpkg 状态、socket 活动状态和启用状态共同核定。八个阶段的实际观测均已保存。[阶段对照](phase-table.tsv) · [快照](snapshots.json)

复用 R144b 的 native-nonroot-v1 正式发行对，Agent Git 为 `3846d5d2beb74b3703dd744e12ae2ec7e345b4ba`，台账基线为 `fd2531ed0861ffc8dad1d4a147476c20d847a0be`。Agent 和 NM 配套包版本同为 `0.1.0~r144.2.3846d5d-1`。安装前在宿主与客体核对 Debian 包摘要；重装并停放后，从冷容器读回 Agent ELF、维护程序和 dpkg 已安装的 prerm，逐件与正式包匹配。本轮没有重编。[制品 SHA-256](artifacts.tsv) · [已安装载荷](installed-payload.tsv)

新 Debian ARM64 systemd 容器 `yofc-nm-removal-r145`，独立 machine-id 和初始化号，网络为 none，无挂载。原初始化号 `84c36608-301a-4ca7-a84f-0f3400d8859c`，八次 Root 采样均为 `191:11755822`。固定容器 ID、原写入层、机器身份与两次正常停机启动逐项核对。Agent 和 NetworkManager 实际运行，远程通道关闭。[现场身份](container.json) · [正式安装](install.log)

1. 新装后显式启用配套 socket 和启动服务。测试在该容器 /run 下增加一次性 socket 停机回调，用它定位实际 dpkg 子进程。在验证进程链、固定程序参数与 pidfd 后，暂停维护进程，等原 systemctl 子进程退出 0，核对两只 socket 均为 inactive/enabled，再终止该维护进程。dpkg 退出 1，状态从 deinstall ok half-configured 回到 deinstall ok installed。三个原锁均已释放，Agent 和 NetworkManager 调用代未变。[中断记录](interrupt.log)
2. 正常关闭并重启同一容器。原启用链接生效，两只 socket 都为 active/enabled。原初始化通过正式检查，Agent 本机 UDS 查询成功。让原写者锁被独占后，正式 dpkg --remove 在续接时重新审查并退出 1。两只 socket、服务进程和原数据保持。释放原锁，再次执行对同一个包的正式 remove，退出 0。[同 Root 续接](resume.log)
3. 包转到 config-files 后单独 purge，dpkg 查询确认包已消失。用原 SHA-256 的配套包重装，两只 socket 和启动服务恢复为 disabled。再次正常停机启动，两只 socket 仍未监听，Agent、NetworkManager 均为 active，原初始化为 READY。机器身份、初始化记录、Agent 配置、计划密钥、远程决策五个文件的 inode、UID/GID、模式和 SHA-256 跨全部阶段连续。[冷启动复验](cold-reinstalled.log) · [退出码](exit-codes.tsv)

选用容器 PID 1 重启，未发生宿主或客体内核重启。本轮覆盖已有启用配置、无生效接管租约时的 stop/disable 中断。窗口内没有自动恢复卸载或回滚服务。真实已接管现场的交还后卸载、disable 完成后的中断，以及 R139 的跨内核启动代交还和合法 Main 仍需核验。完整父项 **3/12**。

唯一新增测试容器已正常停放，退出 0，OOM=false。原 Parallels、OrbStack、运行中 Docker 容器与卷清单均经前后比对，R21 保持运行，R139 保持关机。无新增编译缓存或可释放的工作区构建中间件，删除量为 0。宿主可用 169.76 → 172.11 GiB，属于同期整卷变化。[资源与载荷复核](audit.log) · [磁盘计量](disk.tsv)
