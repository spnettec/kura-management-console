# R180 Deployment 直接 purge 中断与同 Root 恢复

父项 #3、#12，关联 #9。复用 R179 已核验的正式后继制品。独立 Debian 13.7 ARM64 systemd 容器 Root `240:12169689`，先装 Agent `cd6c083`（`native-nonroot-v1`），再装 Core `c9f65134ed`、Networking `017fe03-178`、GWT、Deployment `411256d`、Wires、Cloud。暂停前首装退出 0，恢复后继续同一容器。用于见证 FileMove 的 OSGi 测试 bundle 用 JDK 21 编译，classpath 取来宾实际已装 JAR 并与发行摘要逐个核对。[现场](scene.log) · [Git 与制品 SHA-256](stage.log) · [探针](FileMoveCheck.java)

1. 包内真实 FileMoveHook 对新作业 `1801796257400` 派发一次 MOVE，原文件移除，目标和回执落盘。Main 使用 `kurad` 并持 FD9 写租约，FileMove actor 为 Root 且有效能力为零、NNP 为 1。Main 运行时直接执行 `dpkg --purge kura-deployment`，已装 prerm 拒绝，退出 1。原 PID、发行载荷、作业原件均保持。[作业](dispatch.log) · [运行中拒绝](active-refusal.log)
2. 停妥 Main，从已安装态执行直接 purge。受控进程占用原 sibling 登记锁，正式 postrm 超时退出 1，dpkg 为 `purge ok half-installed`。工具与 JAR 已移除，登记仍含 Deployment，schema 3 原维护回执和 systemd 启动断言保持。正常停启同一容器后，D-Bus 实例 ID 变化，Root、共享内核启动代、原断言和登记摘要保持。两个阶段 Main 显式启动均被断言拒绝。[中断](interrupt.log) · [冷核对](cold-inspect.log)
3. 冷启时旧 Agent 反复以 `Unreviewed effective Core unit` 拒绝 Deployment 正式生成的启动断言。实测 `systemctl is-active` 退出 3，当前候选在该窗口的 Agent 常驻未达标。沿同 Root 使用正式 dpkg 完成原 purge 后，登记仅移除 Deployment，原维护断言正式释放，Agent 自行恢复。没有修改门禁或业务状态来触发恢复。[Agent 原失败](cold-agent-errors.log) · [失败状态](cold-agent-state.log) · [原 purge 完成](finish-purge.log)
4. 在 Deployment 缺席的状态启动合法 Main，恢复 HTTPS 200。停 Main 后从原档案解包，`unpacked` 阶段 Main 仍被新版式的 Deployment 断言阻止。正式 configure 退出 0，去掉阶段门禁。重新启动 Main，实际 FileMoveHook 回归，原号只读返回 ALREADY_APPLIED。15 份目标和作业原件的字节、inode、mode 等前后一致。七包 273 件载荷核对通过，非 root Agent 和 NetworkManager 正常运行。[缺席运行](main-absent.log) · [解包](unpack.log) · [续配](configure.log) · [回归](main-restored.log) · [原件对比](final.manifest) · [载荷](installed-payload.log)

容器正常退出 0。R21 维持原启动现场，原制品及证据保留。清理 9 件可重建、无进程占用的来宾暂存副本，目录减少 255,368 KiB。移除临时 unit 的预检查退出 5，随后证实该 unit 在容器重启时已消失。清理窗口宿主可用减少 200 KiB，从恢复本轮到停放宿主可用增加 236,148 KiB。[退出码](exit-codes.tsv) · [停放](final-park.log) · [清理计量](cleanup.log) · [宿主计量](host-available-KiB.tsv)

完整父项 **3/12**。已核证 Deployment 从已装态直接 purge、postrm 中断、容器冷启门禁、原 purge 续接、缺席运行、保留重装和原件回读。Agent 在配套中断期的冷启动、独立内核启动代、其他发行组合及最新四网关继续待验。完整原件在工作区 `.management-restart-20261201/deployment-direct-purge-r180/`。归档核对入口 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS`。
