# R165 已有任务记录的已绑定网关换端口

父项 #7，关联 #3、#9、#12。同一个已绑定的网关在有三条已结算任务时，从 Cockpit 发布该中心的新端口，实际重新建立 mTLS。旧版入口只接纳空执行库。新版本通过包内只读检查器以原 native UID 认证数据库副本，记录逻辑摘要和原 SQLite/WAL 字节摘要，检查所有执行已终结再落原意图。续接重查原输入和结果，同一操作号只完成缺失发布。旧 v1 的已发布和待续接回执继续可用。新发布意图用 schema 2，Agent 使用的公开配置仍为 schema 1。[代码与制品](package.log) · [48 项 ARM64 回归](contracts.txt)

## 正式安装与原身份

新 Debian 13.7 ARM64 systemd 系统容器 `8dbcc6f63c69…`，Root `229:11888732`。本轮使用 Git `610763a0b682bbd5f21c3e881ffb16033c9c9be6` 生成正式 `native-nonroot-v1` 包，SHA-256 `87069d750a5cf047592fc28a4ab2c647ec8ac1bcc588774b1b07aa1451b776cb`。Rust 输入未改，复用按原 Git 核定的 ARM64 ELF，打包后逐字节比对 ELF、运行时 Python 和 Java bridge，Debian 版本确比 R144b 高。按 Agent→Core→Networking/GWT/Deployment/Wires 安装，入口核对已装载荷。Cockpit 安装器为 R164 的正式包 `0.1.0~r164.eea56bc-1`。中心镜像对应 Git `617083589ecf90b5f7e4ab898d7e3f6cdd7e5c8d`，独立 PostgreSQL。中心设置按 pair→operations；原 GWT 生成新私钥及 CSR，外部 CA 签发后先登记再绑定。[网关身份](create.txt) · [六件制品](live-inputs.tsv) · [中心及卷](center-identity.txt) · [登记回执](registration.json) · [GWT 暂存](staged-manifest.json)

## 实际操作结果

1. 中心真实 React 页面依次发出 Agent 状态、Kura 快照列表、网络读取。三条任务的原编号在 PostgreSQL 均为 SUCCEEDED。Cockpit 实查服务运行时禁止换端口。用 GWT 关闭中心通道，服务仍活动，等中心实测原网关离线后，停止 Main、Agent 与两个材料 socket。[界面任务原件](gui-tasks.jsonl) · [停机前控件](browser-running.json) · [关闭通道](before-maintenance-center.json)
2. 管理员在实际 Cockpit 输入 `28444`、勾选确认并发布。刷新后读回原操作 `a62d465d-7ade-42f7-98fe-f6974ed18ba3`，正式 Agent 状态 APPLIED/READY。发布前后原回执、SQLite、WAL、SHM、日志保护密钥、OFF 决策六份文件摘要一致。保存的低权限检查结果为 `SUCCEEDED: 3`、未决数 0。[页面截图](port-published.png) · [操作状态](transport-status.json) · [数据库检查回执](transport-result.json) · [文件核对](payload-preserved.txt)
3. 显式启动服务后实际 Java 持原 writer lease，Core 提供脚本 provider，恢复 HTTPS 200。经 GWT 再次开启，中心以同一网关 ID、同一证书和代际 1 报告在线且 Kura 可用。Agent PID 7786、UID 996 的 socket 实际连至 `127.0.0.1:28444`。同一隔离网络中的 TCP 转发把该端口连到原中心 gRPC 监听端口。[主进程](post-migration-main.txt) · [套接字归属](migrated-sockets.txt) · [中心在线原件](migrated-center.json)
4. 从 GWT 再次关闭后按原编号读回中心三条 SUCCEEDED；网关停服后检查原执行历史的逻辑摘要和身份回执摘要，均与发布时一致。中心、PostgreSQL 与网关正常停止，唯一运行测试 VM 为 R21。[数据库原结果](tasks-after.txt) · [停服后历史](post-history.json) · [停放](parked.txt)

## 失败、修复与留存

首次依赖复制只取得旧 tmpfs 的符号链接。确认未安装后改由有摘要的原留存包复制。GWT 两次过早读取时 443 尚未监听，确认原 Main 和 443 后复读。Cockpit 准备遇到宿主数组下标、tmpfs 复制、缺正式依赖以及 apt 的本地安装参数问题。确认未装载后，从同 Debian ARM64 基础镜像取得完整依赖，按 SHA-256 核对，最终离线安装退出 0。中心任务脚本首次在浏览器启动前仍校验旧网关名，PostgreSQL 确认任务为 0 后改成新 ID。停机验证首次用了错误状态路径，查证无原发布意图后修正。最终核对把 HTTP 202 和终态记录一起计入，以及只读检查脚本误用模块入口，两处均修正并通过。[各步退出码](exit-codes.tsv)

删除从 Git 或正式 deb 精确复原的构建中间目录，以及与完整依赖集逐文件一致的复制目录。无进程及容器挂载消费者，目录减少 41,492 KiB，宿主测量窗口可用空间增加 41,632 KiB。[磁盘采样](cleanup.tsv) · [本机完整原件与正式包](../../../../../.management-restart-20261201/transport-business-r165/)

按原合同，跨主机名、再次迁移、已续期代际以及中心自身发布地址维护继续验收。独立内核和候选四网关复验继续沿原门禁执行。完整通过 3/12。在本目录运行 `python3 verify.py` 和 `shasum -a 256 -c SHA256SUMS` 可冷核。
