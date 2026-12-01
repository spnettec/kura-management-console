# 新 Parallels ARM64 关机基线与冷恢复 HTTPS

新测试机 `YOFC CA ARM64 20261201`，UUID `{e88fb086-5c0d-443f-a0b8-c43a7bbafaa3}`。 Ubuntu 26.04 ARM64，系统 PID 1 为 systemd 259.5，Root `64512:2`，machine-id SHA-256 `c4caa26fd6b9b027095bc84a25210b22e0acf9bd4f849380ff563edb9be55472`。新机 2 vCPU、4 GiB，64 GiB 新虚拟盘，NAT MAC `00:1c:42:07:31:8b` 与客体匹配。原验收机 UUID `{1f0ab40a-c29c-43f3-adfe-7b81c35eeb15}` 保持 suspended，个人虚拟机保持原状态。

原历史基线是开机快照，Parallels 拒绝 linked clone，退出 255。转用官方 Ubuntu 26.04.1 ARM64 安装介质，SHA-256 `af78753c94b924c85c4964c670692a853f7c80299a4064e317edad95462e3168`。

Ubuntu 安装完成后的第一次重启步骤出现 `Attempted to kill init`。截图与虚拟机事件保留；ACPI 停机无响应，之后返回 255。仅对本轮新机执行一次停机恢复，以 `hdd0` 为唯一启动顺序。SSH 严格核对新机 MAC、主机密钥与客体身份，成功进入已安装 Ubuntu。首个身份观察器错误使用裸 `systemd` 命令，退出 127；改为 Ubuntu 的实装路径后核对通过。

安装 Kura 前从客体正常关机。确认新机 `stopped` 后创建快照 `{61254ade-fe03-4129-a77e-590894776825}`，名为 `yofc-ca-r4-before-agent-20261201`，快照状态 `poweroff`。核对 VM、快照名、快照 ID 与完全关机状态后正式还原，确认还原后仍停机，再启动。快照前后同 Root、machine-id、系统和网卡，boot ID 从 `5f63e6e4-391c-4e8a-8ee3-8eb2c1fca9b7` 到 `b328c88a-9492-4206-94b5-815a8491fb65`，两次均无已安装 YOFC Core/Agent。关机、快照、还原及身份复核均退出 0。

以[首轮登记构建](wires-cold-resume.md)的 Agent、Core、Networking、GWT、Deployment、Wires 后继六件配对制品安装。Core `0a47bc7`、Agent `8faf8df`、GWT `7143fe7`、Wires `78a8ddd`，JDK 21.0.13.1。Guest `sha256sum -c` 核对 [六件摘要](../../../../.management-restart-20261201/parallels-fixture/evidence/pairing-deb-sha256s.txt)。依次 Agent、Core、其余四包安装皆退出 0，六包 `ii`，`dpkg --audit` 为空。

冷恢复验证时 `kura.service` Main PID 为 0。已装 `kura-key-recovery.service` 从两个实际 `LoadCredential` 入口加载 TLS 文件，服务 PID 14515，以 `kura-key-recovery` 运行，`DropInPaths` 为空。校验已装证书的 `https://localhost:9443/` 返回 HTTP 200，退出 0。证书 SHA-256 `23B9DB78628691E2F4B14FE5841205585214AF96B9B142CDD39CFE5AD8C3A384`。此前 OrbStack 的全局 systemd 覆盖故障证据仍保留。

随后以正式 native 初始化、Kura peer、enrollment reader 和远程开关授权建立新回执。Agent 和合法 Main 均启动，Agent 远程通道保持 OFF。Agent capability 实际及上限为 0，Main 为 `0x400`，二者 `NoNewPrivs=1`。Auth 和后续登记使用此新测试 Root。

[去敏退出码、VM 清单、实装与 HTTPS 证据](../../../../.management-restart-20261201/parallels-fixture/evidence)。本轮补父项 #1、#3、#9、#12。冷恢复网页的原材料核对、恢复与中断矩阵继续逐项验收。冻结 **0/12**。
