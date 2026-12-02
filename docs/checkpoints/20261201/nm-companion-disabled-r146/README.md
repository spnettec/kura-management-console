# R146 · 配套包已禁用、包文件尚在时中断 dpkg

父项 #3、#12 的独立配套包移除中断补证。正式 prerm 成功后、dpkg 尚未处理该子进程的成功结果时，dpkg 本身中断。原包保留 deinstall ok half-configured，两只 socket 和启动服务均为 disabled。冷启动保留这个状态，从同一 Root 对原包直接 purge 成功。[六阶段状态](phase-table.tsv)

复用 Agent 提交 `3846d5d2beb74b3703dd744e12ae2ec7e345b4ba` 的 R144b 正式发行对，台账基线 `84b63a7`。Agent 使用 native-nonroot-v1，版本为 `0.1.0~r144.2.3846d5d-1`。新建独立 Debian ARM64 systemd 容器 `yofc-nm-removal-r146`，Root 为 `191:11756401`，初始化号为 `6372e197-1523-49a4-802f-04a5e386d19b`，未使用宿主挂载或外部网络。已先核对 Debian 包 SHA-256，再经 dpkg 正式安装和独立初始化。最终停放后核对已安装 ELF、维护程序和 dpkg 的 prerm 字节。[发行包](artifacts.tsv) · [现场身份](container.json) · [已安装载荷](installed-payload.tsv)

1. 从已启用两只 socket 的现场执行正式 remove。在 PID 1 的一次性停机观察点，验证原 dpkg、原维护程序和 systemctl 子进程身份，只暂停当前测试的 dpkg。放行维护程序完成 stop、disable，等到其实际退出 0。核对两个 socket 已停且 disabled，启动服务 disabled，包文件仍在，再用原 pidfd 中断 dpkg。原进程等待状态为 -9。dpkg --audit 识别出半配置包。[中断记录](interrupt.log)
2. 正常关闭并启动该容器。同一包仍处于 deinstall ok half-configured；原 socket 路径缺席，启用链接保持禁用，Agent 和 NetworkManager 正常启动。正式初始化检查返回原号和 READY，本机协议查询证实 Agent 可用、远程通道关闭。[冷启动与续接](resume.log)
3. 从半配置状态直接执行正式 dpkg --purge；该操作为冷启动后的首个包变更。退出 0，随后 dpkg-query 确认包已消失。重新安装原摘要的配套包，dpkg --audit 清洁。第二次正常启动后，两只 socket 均为 inactive/disabled，启动服务仍为 disabled。原初始化、机器身份、配置、计划密钥和远程决策的五个文件在六个阶段逐份保持 inode、权限、属主和 SHA-256。[原件](snapshots.json) · [重装后冷读](cold-reinstalled.log) · [退出状态](exit-codes.tsv)

R145 在 disable **之前**中断维护子进程，留下 installed 且 enabled 的配置；R146 在 disable **之后**中断 dpkg 父进程，留下 half-configured 且 disabled 的配置。两者采用独立 Root 和初始化号，均以真实包管理器观察。这里验证的是容器 PID 1 冷启动；真实接管租约和交还后卸载、R139 跨内核启动代、真实硬断电仍按原台账处理。完整父项 **3/12**。[R145](../nm-companion-interruption-r145/README.md)

R146 最终正常停放，退出 0，OOM=false。原 OrbStack、Parallels、Docker 运行集和卷逐项匹配。本轮复用制品，无新增编译缓存，清理量为 0。宿主可用量从 172.11 变为 172.07 GiB。[核验](audit.log) · [磁盘](disk.tsv)
