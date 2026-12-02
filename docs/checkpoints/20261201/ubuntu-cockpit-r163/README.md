# R163 Ubuntu 26.04 ARM64 的 Cockpit 历史 CSR 签回复验

父项 #9。正式安装的 Agent 从运行态进入持久维护，经原 CSR 导入，管理员重新打开页面后独立激活。Debian 实机 R97、Ubuntu Parallels 后端 R123 和四网关 R86 的证明范围见 [逐项核对](../parent-review-r162.md)。

## 现场与制品

- 两个 Ubuntu 26.04.1 LTS ARM64 系统容器均由 systemd 管理，实际 Cockpit 360 通过 PAM 登录。首次 Root 为 `1048584:11878859`，复验 Root 为 `1048599:11879405`，容器 ID、测试网关名、CSR、维护号和导入号各自独立。两个容器共享 Docker 宿主内核。R21 是唯一运行的测试 VM。[首次现场](initial/platform.txt) · [复验现场](verified/platform.txt) · [现场清单](verified/park.txt)
- Agent Git `3846d5d2beb74b3703dd744e12ae2ec7e345b4ba` 使用 `packaging/build.py deb` 重新封装出 `0.1.0~r163.3846d5d-1`，显式指定 `legacy-root-v1`。已核对同源码的 ARM64 ELF、来源清单、Debian 版本高于 R96、解包 ELF 与构建输入逐字节一致。安装器沿用 `02c96f8cb5629439848612c6f47b615b0ef79fd3` 的正式包，其打包目录与取证时 HEAD `66c8222` 无差异。[打包记录](package.log) · [Debian 制品 SHA-256](deb.sha256) · [已装版本](verified/installed.tsv)
- 使用 R160 正式 Core/GWT 包提取的 JAR，在容器内调用实装来源的 Java `RemoteIdentityStore` 生成私钥和 CSR，再将它置入旧版待签目录以验证历史导入。签发端只接收公开 CSR，CA 私钥留在网关之外。此轮从该待签状态开始。Git `617083589ecf90b5f7e4ab898d7e3f6cdd7e5c8d` 的 Rust/React 镜像使用独立 PostgreSQL 和卷，经 pair→operations 完成设置后先登记公开叶证书。两个测试网关的远程通道始终关闭。[Core/GWT 制品](java-inputs.tsv) · [提取 JAR 摘要](java-libs.sha256) · [中心及数据库身份](center-identity.txt) · [中心设置](center-setup.txt)

## 操作与结果

1. 普通账户可查看页面，请求审查被拒。管理员下载的 CSR 与原件字节相同；未勾选确认时停机操作只定位到确认框，原主进程继续运行。[普通账户](verified/ordinary-denial.json) · [停机确认](verified/review.png)
2. 勾选确认后获取原停机回执。刷新页面读到原维护号 `d37e6845-e53f-477a-a2d4-f0c4bc7bf1fc`。提交与原意图不符的地址被拒，原回执字节保持，服务仍为 inactive。[停机回执](verified/stopped.json) · [地址不符](verified/other-endpoint.json)
3. 用原地址和签回公开材料导入，在同一维护号下生成 `a02a4903-8f2c-4717-8648-fe61edac7cd1`。导入后仍是 inactive；刷新页面，读取原导入号，单独激活返回 ACTIVATED。原启用状态保持，PID 从 203 变为 871。检查了实际 `/proc/<PID>/exe` 及所装可执行文件。最终私钥公开部分、CSR、签回证书、已安装叶证书和中心登记摘要相互匹配，中心读回代际 1、离线。[导入](verified/imported.json) · [激活](verified/activated.json) · [实际界面](verified/activated.png) · [原号复读](verified/final-observed.json)
4. 第一次真实启动服务成功但容器缺少核对 `/proc/907/exe` 所需权限。浏览器退出 1，原持久激活意图没有回执，观测为 UNKNOWN，容器暂停保留其进程与现场。复验使用独立的容器和原号，为其添加 `SYS_PTRACE` 并在启动前检查了可执行文件核验能力，浏览器完整退出 0。中心和 PostgreSQL 在复验结束后按已核对的容器 ID 及卷归属停止，成功试验网关正常关机。[初次观测](initial/final-observed.json) · [权限错误](initial/process-check.txt) · [复验预检](verified/process-preflight.txt) · [停放](verified/park.txt)

首次 Docker 构建参数冲突、自动子网池用尽及内部网络的宿主端口访问失败均保留退出码。改用已核对不冲突的内部子网及精确指向来宾的本机回环转发后，中心 setup 和登记通过。第二个 Root 的首次脚本在复制 Agent deb 前发现输入路径错误，原容器核实未安装后，按同一容器 ID 从包复制前续接。[退出码](exit-codes.tsv)

仅清理逐文件确认可从留存 deb 复原且无宿主进程、Docker 挂载消费者的复制 JAR 与 Agent 打包暂存目录。目录合计减少 94,720 KiB，同期宿主可用空间增加 94,732 KiB。[磁盘采样](cleanup.tsv)

在本目录运行 `shasum -a 256 -c SHA256SUMS` 和 `python3 verify.py`，冷核原号、回执摘要及公开材料。正式制品及完整执行原件保存在工作空间 `.management-restart-20261201/ubuntu-cockpit-r163{,b}`、`recorded-plan-audit-r152/artifacts`。#9 的 Ubuntu Cockpit 流程已补证。旧防火墙 `229:257` 的原围栏正式续接缺口仍单列，完整父项仍为 3/12。[历史预检](../../20261116/actual-api2-firewall-live-model-20261126-checkpoint.json)
