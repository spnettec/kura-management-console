# R115 正式 Agent 准入和 Core 发布助手拒绝

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

复用 R114 Agent `b0e0a17609e9ba4c7095941ec9f84a86d5b0855a` 的正式 ARM64 包 `0.1.0~r114.1.b0e0a17-1`，包 SHA-256 `ed8bbf7239180286f868ff2e6f29d31dc490ca1f70d4dbf95ec350681870f2bb`。核对同版观察包、R37 Core、Networking、桥 JAR、Core loader 与 API2。原 R114 Rust 回归 310 通过、10 忽略，Root Python 回归 41 通过。本轮未重编包。[制品](artifacts.tsv) · [R114 回归](../nm-native-startup-r114/README.md)

R115 为新建 Ubuntu 26.04.1 ARM64 Parallels VM `2139aebd-c9bb-44a2-990e-fdc8d03106e2`，boot `208b7de8-bda9-42f3-8697-31d5e54f71ee`，系统 Root `2050:2`。源 R37 快照原件保留。关机还原自己的快照，换新 machine-id、SSH 主机密钥与访问密钥。身份脚本首次遇到 `getent hosts` 的地址族选择，现场核对回环文件已正确写入。用 IPv4 查询接入，使用同一已生成机器与 SSH 身份完成 pinned 访问。临时 SSH 放行规则安装并读回后才启动防火墙。[现场](new-identity.txt) · [原址核定](identity-recovery-observed.log) · [关机还原](parallels-clone-after-restore.json) · [实机](guest-core.log)

1. 先装 Agent 和同版配套，再正式装 Core 与 Networking。系统实际 Agent `ExecStartPre` 退出 **0**，Kura 通过注册，远程连接保持关闭。Agent PID `25206`、UID 995、cap0、NNP1；Kura 合法 Main `25505` 消费参数文件并持有已安装 writer 锁。主网路由比对相同，NetworkManager 检查点 0。[官方启动及 READY](guest-core.log) · [载荷、身份与末次状态](guest-final-observation.log)
2. Core 的真实防火墙发布在加载参数文件的 opt-in drop-in 后连接重置，实际两族规则文件未生成。读取同代已安装防火墙助手的 cohort，用它的只读 `paired_unit` 检查实际 systemd 配置；因该配置未纳入 Core 自己的单元清单返回 `UNPAIRED_EXPORT`，退出 1。防火墙模型未初始化，NM 写入链尚未生成接管 Root、接管号或围栏。临时 SSH 规则仅存在于本轮隔离现场，用来保留本地诊断连接。[Core 日志](guest-core-failure-detail.log) · [发布助手](guest-firewall-unit-state.log) · [只读核定](guest-firewall-pairing-read.log)

唯一测试 VM 在来宾发起正常关机，Hypervisor 记载 PSCI 请求和 stopped。核对 R37 原快照、其他 Parallels、OrbStack 与 R35 后保留全部原件。本轮复用已构建制品，未生成或删除构建目录。[关机证据](guest-hypervisor-stop.log) · [停放](parked.txt) · [退出码](exit-codes.tsv) · [空间](cleanup.tsv)

下一轮让新的 Core 使用受包发布清单约束的标准启动入口，保持助手的固定单元校验，并复测启动参数、真实两族防火墙、同原号归属和租约。当前尚缺已提交租约下的实际非 root Agent 写入、确认与原号恢复实证。
