# R87 历史身份导入在空暂存文件中断后原号续接

2026-12-02。父项 #9 R017，#3 和 #12 增量。完整父项仍为 **3/12**。本轮补齐 [R79](../legacy-matrix-r79/README.md) 中“创建配置暂存文件后、写入首字节前终止进程”的证据。R79 原现场保留。

## 正式制品与新现场

Agent 提交 `f57648b`，显式 `legacy-root-v1`。ARM64 Debian 版本 `0.1.0~r87.1.f57648b-1`，SHA-256 `cf533c6e4c3a3f1d38fadc00e202f6894e5d6d3d66ab93e81761f5f03b44ed67`。用正式 Debian 打包入口及 Git 归档，Debian 版本顺序高于 R79 与 R85。R85 的 Rust 输入相对本次提交无变化，复用已验收的 ARM64 ELF、Java 桥和 Core loader 摘要。包内 ELF、桥和新版 Python setup 分别逐字节核对。Cockpit 安装器 `0.1.0~r85.1.0fa6515-1`，正式 ARM64 中心镜像对应 `80897d59`，现有中心源范围与该镜像对应提交无差异。[源码变化](agent-source-diff.tsv) · [包与载荷](package.log) · [制品摘要](installed-inputs.sha256)

隔离 Debian 13.8 ARM64 OrbStack `01M8T4T7NABJWNTHZMPJJ03FTF`，Root `171:257`，配置与状态目录 `171:21037`、`171:21038`。NetworkManager active，JDK 21.0.13.1。先装 Agent，安装器随后装入。安装后服务本地运行、远程关闭。新 CSR 由客机内实际 GWT 后端类生成（此步骤调用后端类）。独立 CA 只接收公开 CSR 并签回。独立 Rust/React Docker 中心以 `setup pair`、`operations` 完成安装。中心登记第 1 代且 PostgreSQL 确认只保存公开叶证书，之后才继续本机身份导入。[实装](installed.txt) · [中心记录](registered.json) · [数据库](pg.csv)

## 同 Root 冷续接

将正式导入进程在配置暂存文件创建后、首次写入前终止，进程退出 137。留下 root:root、0600、单链接、零长度的暂存文件。原本机配置、压缩包、远程决策和四件已发布材料保持原值。正常停机冷启后，原 Root、两处目录和 PENDING 回执一致，boot ID 变化。PID 1 尝试自动启动，启动检查拒绝未完成的导入。显式停妥 Agent 后，用错误操作号确认拒绝且原文件与 inode 未变。[中断](interrupted.log) · [冷启](cold.log) · [启动门禁](cold-autostart.log)

真实 Cockpit 管理员先读取和确认原回执，再完成原操作 `e8e753ad-076e-430a-bac6-9d16b0e936a2`，刷新后回读 COMPLETE 和原登记指纹。程序用同一已验证的文件描述符从原包重建设置，fsync 后发布，最终 `agent.env` 的 inode 与空暂存文件相同。核对原私钥对应的 SPKI、签回证书、配置备份和远程关闭决策。终态重试保持七个文件摘要与 inode 一致。通过 Cockpit Services 启动 Agent，实际 PID 和服务均可见，通道保持 OFF。PostgreSQL 仍显示该网关离线。[原 PENDING](original.png) · [同号 COMPLETE](finished.png) · [Agent 启动](service-start.png) · [原数据](verified.log)

## 失败、复验和保留

- 初次通用打包测试发现 CORE 源目录、完整工作区文件及容器 capability 夹具不满足。当时 350 项退出 1。两项 capability 检查用同一容器在 R85 与当前源各重跑，失败类别一致。完整源码归档下稳定使用的 packaging、native transport、native remote switch 共 143 项通过。本轮新增断言验证非空残片和不安全硬链接保持原状，空暂存可恢复。
- 首次依赖安装使用当前仓无候选的 `policykit-1`，核实后使用 `polkitd`。首次打包因输出目录已存在被拒绝，改用新目录。首次安装 Cockpit 遇到软件源连接失败，实查 Agent 已安装、安装器尚未装入，恢复正常连接后完成安装。首次 CSR 后端调用因演练目录继承宿主所有者被拒绝，核实无先前请求文件后确权私有目录，继续同一预分配请求号。首次公钥导出使用了错误文件名，读回正式生成的 `request.pem` 后继续登记。第一次服务页等待超时，实际服务尚未启动，等页面加载完成后使用同一正式入口通过。
- Agent 通过 Cockpit 停妥，关闭隧道、正常停放新网关，按 ID、镜像与卷核对后停止中心、数据库。保留 VM、容器、卷、正式包、签发端和证据。R21 及 R35 三个容器保持运行。只移除三份可从提交重建的无消费者源码副本，目录计量减少 14,760 KiB，宿主同期可用空间增加 15,112 KiB。[退出码](exit-codes.tsv) · [环境失败](first-failures.txt) · [清理](cleanup.txt)

下一步核证 R017 的组合边界，包括中心叶证书热切换期间既有已登记 mTLS 通道和旧批次授权只读的原件缺口。保留本版单网关方案 A 与信任根双人审批范围。按原台账继续核证最小权限、生命周期及原平台矩阵。
