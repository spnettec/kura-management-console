# R181 Deployment 门禁期间 Agent 正式冷启动

2026-12-03。补父项 #3、#12，关联 #9。R180 已实证同 Root 完成 Deployment 直接 purge 中断和保留重装，但原 Agent 将正式 Main 启动断言判为未审查配置，在包半安装期冷启失败。R181 在独立 Debian 13.7 ARM64 systemd 容器 Root `240:12189138` 复验修复。Core 为 `c9f65134ed`，Deployment 为 `411256d`，其余 Java 制品沿用原 SHA-256。[R180 原失败及原件](../deployment-direct-purge-r180/README.md) · [现场](scene.log) · [入场制品](stage.log)

Agent 本地提交 `30d02f5` 只接受正式生成路径下 Root 所有、内容精确的限制性断言，同时核对原维护回执的 Root、维护动作、Main 已停、systemd 已同步并实际装载断言。原身份和授权回执照常核对。改变断言内容、原 Root、运行状态和实际装载状态的回归均拒绝。Linux ARM64 的 peer、材料、配套、transport 及源码维护 99 项通过。与 R171 的 Rust 编译输入一致，沿用摘要已核的 ARM64 ELF。从 `30d02f5` 的 Git 归档走正式 Agent Debian 打包，显式 `native-nonroot-v1`，配对原 bridge 和 Core loader。新版 `0.1.0~r181.30d02f5-1` 大于 R171。新包 SHA-256 为 `f7470fcf9c7ba922199786fc3e97b77da4ec502dfae980035ca355fd1d15b5c8`，新检查器逐字节匹配登记源码。首次验证命令引用错误测试模块，修正后重跑。打包入口拒绝宿主预建的目的目录，换全新目的路径后退出 0。[回归](agent-contracts-summary.txt) · [Git 差异](agent-changed-paths.txt) · [打包和配对](package.log) · [初次打包拒绝](package-destination-refusal.log)

1. 正式 Agent 先装，实际 Main 准入并持 FD9，原本机 peer READY。停 Main 后，受控进程占用原 sibling 登记锁。直接 purge 的正式 postrm 退出 1，包达到 `half-installed`，正式生成的启动断言继续阻止 Main。[基线](baseline.log) · [中断](interrupt.log)
2. 正常停启同一容器，原 Root、共享内核启动代和门禁摘要保持，D-Bus 实例切换。Main 显式启动继续退出 1。修正版非 root Agent 在新 systemd 调用中进入 active，自动重启数 0，有效能力为零，NNP 为 1。原初始化、peer、材料和远程开关文件摘要一致，原 peer READY。以实际 `kurad` 经真实本机 socket 读回 `agentAvailable=true` 和 `kuraAvailable=false`。[冷启](cold.log) · [实际本机回读](cold-socket.json)
3. 正式完成原 purge 后解包和保留重装。解包期间门禁仍阻止 Main，配置后恢复合法 FD9 Main，Agent 保持同一个冷启调用。再次经实际 socket 读回 Agent、Kura 均可用，七包 273 件载荷与已核验的 Debian 档案逐件一致。[续接和重装](finish.log) · [重装后回读](final-socket.json) · [载荷](installed-payload.log)

R180 和 R181 两个容器均正常退出 0，R21 启动现场保留。R181 清理 9 件确认可从原档案重建且没有消费者的来宾暂存副本，目录减少 255,368 KiB。清理窗口宿主可用减少 2,644 KiB，全轮可用减少 566,588 KiB。[退出码](exit-codes.tsv) · [停放](park.log) · [目录计量](cleanup.log) · [宿主计量](host-available-KiB.tsv)

完整父项仍为 **3/12**。本轮结算当前 Docker systemd 环境下，由 Deployment 直接 purge 中断形成的 Core 门禁及 Agent 冷启动组合。独立内核启动代、其余发行矩阵和最新候选四机沿原台账验收。完整原件在 `.management-restart-20261201/deployment-agent-fence-r181/`。离线复核可运行 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS`。
