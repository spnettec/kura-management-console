# R153 · 网关安装制品与四网关终验的证据归属

父项 #12 的部署和发行核验。脚本提交 `eb2f01df1ee431bbed27b7115720271275360700`，起点为 `ff8a731`。原十二项中完整通过 3 项。

## 缺陷与修复

原 04 入口按 Core 的修改时间决定是否一起复制两份 DEB，再从分享目录计算交给网关的摘要。Core 文件保持、Agent 从 R143 换为 R144b 时，实际仍选中了 R143 的字节和摘要。运行原脚本的暂存步骤复现；该探针以“网关已存在”结束，未创建 VM。[两次源与暂存摘要](old-pairs)

新版按两个源文件各自的 SHA-256 发布，复用相同字节，临时文件校验后原子发布。一键部署开始即固定本轮配对，安装入口在创建机器或还原快照之前复核。源文件变化时保留已发布的配对并退出。网关校验实际下载，分别核对 DEB 的 Package 字段，每次 apt 后核对 dpkg 的配置状态和候选版本，然后记录配对。[漂移拒绝](cohort-drift.log)

原归档脚本把四条相同的网关状态行计作 4/4，已用独立构造的反例复现。现行 06 和归档脚本按四个指定 ID 分别核验，每个 ID 必须有唯一的在线、Kura 可用记录。归档还校验必要成功步骤、新运行的四份下载回执和安装步骤，一旦提供发行清单便与新配对比对。旧格式的报告单独说明逐机摘要缺口。[旧报告](old-review.log) · [相同输入的修正结果](duplicate-now.log) · [并发发布、四个身份和报告回归](committed-tests.log)

## Debian 13.7 ARM64 同 Root 实测

独立 systemd 容器 `yofc-release-pair-r153-20261203`，Root `191:11763478`，新 machine-id。容器采用 private cgroup、network none，无宿主挂载，机内 HTTP 只监听 loopback。使用提交内 vm-install.sh 的下载、核验及按顺序安装段；依赖预置，未运行登记和绑定。机器身份见[停机清单](parked)。

| 输入 | 源码 | 制品 SHA-256 |
|---|---|---|
| 固定 Core R152 | 7cbf79b3dc | d9b72cf3ef94628c61fa792d120d7dbee3e60ae2a74bc109ed00d8d19020bea9 |
| 初装 Agent R143 | 2e83707 | fc68c3afd1a8e33a9be9b0a38569907b2f8b5a84c3c771140af65ebda8839c56 |
| 后继 Agent R144b | 3846d5d | df83d7c9b07a849208c6a3f6ef181dad68d5130ff5367c3d71a1a027f360e51c |

正式包经 HTTP 到达网关，先配置 Agent 再配置 Core，随后仅替换 Agent。两个版本和摘要均如实记入回执。同一 Root 的原快照保持，dpkg audit 为空。另比对已安装 Core API、Agent 可执行文件、Java 管理桥接和 runtime_setup.py 的字节。将旧 Agent 的真实下载地址配上后继摘要时，校验退出 1，未进入 apt，宿主和机内均保留原件或摘要相同的可用来源。[安装过程](native.log) · [已装载荷和拒绝证据](readback.log) · [退出码](exit-codes.tsv)

历史 2026-11-27 的四条原 verify 记录使用新版身份检查仍通过。[原件冷读结果](historical-status.log)。未启动网关 VM，本轮没有四网关上线、正式 Main、双浏览器或四机新配对回执的实测。R152 已保留 Core 配置完成后续装 GWT 的正式证据；R37 六组件入口使用独立的 Core 和附加组件安装阶段。

完整原始日志位于工作空间 `.management-restart-20261201/release-pair-r153/evidence/`。保留隔离 Root、旧版选择证据和两个 Agent 源包。只清理了已核对来源的暂存/下载副本。容器关机后运行清单恢复入场状态，R21 保持原 boot。[工作区与宿主空间](local-cleanup.tsv) · [机内下载目录](guest-cleanup.tsv)

后续仍需当前六组件候选的正式 Main、双浏览器和最终四网关联验。独立现场的部署工具回归只计入 #12 的局部证据。
