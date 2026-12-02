# R144 · Debian 移除 NetworkManager 配套包时保护在途写入

父项 #3 最小权限与发行、#6 网络与接管、#9 R017、#12 发行门禁，本轮完整父项仍为 3/12。

## 原因与修复

R143 的只读检查器已能识别首次写入的独占锁。配套包旧 prerm 在正式 remove/deconfigure 入口直接停止并禁用两个 socket 和启动防火墙服务。原生写者持有原锁时，实装 R143 的 dpkg --remove 仍退出 0，包状态退到 config-files，两个 socket 被停用。只读检查器未参与这次维护。[旧包实装失败](prior-removal.log)

Agent 提交 ec03073 将包维护接入原 setup 锁和各已建立 Root 的 system-change.lock。固定维护程序在确认原事务、所有权租约、启动恢复和已知围栏后，持锁执行停止及禁用。原锁被独占、事务未收口、证据不能核定或原租约仍在时拒绝移除。空的已配发 Root 首次维护可按实际写者身份创建普通锁文件。程序沿用 Agent 的原事务读取器。

第一次打包在普通场景也拒绝 purge。该机 Agent 的登录主组是 993，正式 unit 的运行组是 995，运行目录属主为 996:995。提交 3846d5d 改用原 unit 的 kura-management 组，并提供按 Root 区分的持锁诊断。首版两次表面正确的拒绝未计入通过。[首版失败](first-candidate.log) · [账号与 unit](account-diagnosis.log)

## 正式包与现场

使用登记的源码归档、锁定协议 crate、Rust 1.95.0 ARM64 和 R130 共享编译缓存离线构建。Agent runtime profile 为 native-nonroot-v1。两个候选分别经实际 dpkg 版本比较高于其前身。配套包精确依赖同版 Agent。逐件比较包内 ELF、桥接 JAR、运行时脚本、loader 输入摘要、防火墙启动 unit、新 prerm 与维护程序。[各代 SHA-256](artifacts.tsv) · [最终打包记录](agent-package.log)

最终包版本为 `0.1.0~r144.2.3846d5d-1`。每个实装现场使用新的 machine-id、初始化 ID 和独立可写层。没有卷、宿主挂载或外部网络。Debian ARM64 systemd 作为容器 PID 1，原生 NetworkManager 和非 root Agent 均实际运行。正式包可在工作空间 `.management-restart-20261201/nm-companion-removal-r144b/{agent-deb,observer-deb}` 冷读。[安装记录](current-install.log)

| 现场条件 | 正式操作与结果 |
|---|---|
| 原生写者独占锁 | remove 退出 1，明确报告 writer 正忙。两只 socket、启动服务、Agent、NetworkManager 状态及调用代逐项保持。 |
| Agent 运行目录独占锁 | remove 退出 1，明确报告 runtime 正忙。同样核对服务和原锁。 |
| 两个 /etc/kura 围栏或两个 Core framework 围栏 | 四个固定路径用新测试标记逐一检查。每个 purge 退出 1，原标记 inode、写入 socket 的活动和启用状态保持。 |
| 无在途事务、无围栏 | purge 退出 0，维护程序与 socket 载荷移除。重新安装退出 0，socket 及启动服务保持默认禁用。Agent 和 NetworkManager 调用代连续，四个原文件摘要连续。 |

[原生写者锁](current-writer.log) · [Agent 运行锁](current-runtime.log) · [围栏与清洁重装](fences-clean.log)

Debian root 环境的正式打包测试 101 项通过。macOS 普通用户运行同套测试时有 1 项 CA 导入恢复测试失败，暂存文件属主不满足生产读取器的 UID 0 要求。用 R143 上一版在同一宿主独立复现；其余 100 项通过。[Linux 打包测试](linux-packaging.log) · [宿主结果](host-packaging.log) · [前版对照](host-prior.log)

## 持锁停机与原日志冷读

在可移除现场，为原观察 socket 安装仅存在于该容器 /run 下的一次性 systemd ExecStopPost 观察器。正式 dpkg --remove 执行中，PID 1 启动的独立进程尝试独占 setup、原生写者及 Agent 运行目录三把原锁，均返回忙。去除测试观察器后正式重装并显式重新启用 socket。[实际停机期间核对](stop-boundary.log)

用同一登记源码编译的协调器在独立测试进程生成新的 PREPARED 意图和事务日志。测试输入使用受控后端，未向真实网卡发起写入。将该组输入置于这台隔离机此前无事务的原生写者 Root。已安装二进制核定 networkManager=PENDING、nmOwnership=ABSENT。正式 dpkg --purge 退出 1，包仍处于 installed，dpkg 保留用户请求的 purge 选择。服务进程、socket 调用代和设置，以及原日志、意图和锁的身份与内容保持。再次正常停机、启动后，只读复核同一操作号及三份原件，仍为 PENDING。机器最后正常停放。[原日志拒绝](journal-pending.log) · [冷读](cold-read.log)

第一次冷启动核对发现容器 overlay 的设备号由 191 变成 200，原先按“设备号:inode”比较的检查退出 1，尚未执行包维护。核对原容器完整 ID、独立可写层、machine-id 摘要、根 inode 和两把原锁 inode，并通过正式 kura-agent-setup inspect 对原初始化号和持久 Root 的校验；运行状态为 READY。随后从核验后的同一现场继续。[原预检](cold-precheck.log) · [Root 观察](cold-identity.log) · [原初始化核定](cold-native.json)

本轮覆盖检查器、真实包脚本和 systemd 停机时序。四个标记使用隔离测试数据。已提交的实际租约、真实 firewall 冷启依赖、正式交还后的允许移除，以及 prerm 在 stop 和 disable 之间中断后的恢复继续留项。R139 的跨内核启动代交还与合法 Main 待实机核验。R21 保持原 boot。

ARM64 协调器回归 137 项通过、5 项需要专用环境而跳过；系统变更锁 8 项通过。本轮前后确认 18 仓分支、三个测试容器已停放、原 VM 与运行中容器清单保持。清理两份可从正式包还原的重复 ELF，目录减少 45.84 MiB。清理窗口宿主可用量变化 +45.80 MiB。包含两轮打包及保留验收现场的整轮宿主可用空间为 171.42 → 169.75 GiB。[回归](regress.log) · [制品与现场复核](finish.log) · [现场身份](identities.tsv) · [退出码](exit-codes.tsv) · [磁盘计量](disk.tsv)
