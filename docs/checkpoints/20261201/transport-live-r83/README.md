# R83 实装网关在独立连接端口建立 mTLS

2026-12-02，父项 #9 R017，兼补 #3、#7。累计 3/12。

在全新 Debian 13 ARM64 OrbStack 网关中，先装 R82 Agent e7918db 的 native-nonroot-v1 正式包，再装 Core 4322e80、GWT c2e6320 和 Cockpit 安装器 b152586。Core 使用 API2，配对加载器 SHA-256 为 547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033。JDK 21.0.13.1，dpkg 审计为空。现场 Root 163:257，OrbStack ID 和 boot ID 见身份记录。专用 Rust 中心和 PostgreSQL 使用独立容器和卷，经 setup pair→operations 启用。制品版本、SHA-256、中心镜像与卷见 packages.txt 和 center-identity.txt。

真实浏览器在 GWT 由网关后端生成新私钥和 CSR。外部 CA 签发公开客户端叶，先登记再通过 GWT 暂存和绑定，中心原登记为第 1 代。首次 GWT 开启通道后，浏览器未达到 Connected，中心保持 offline。核对实际远程决定已发布，发现 SSH 转发的本地 master 已退出而客机端口还被 R83 的旧测试会话占用。核验属主后停掉旧会话，改用受监督的回环转发，两端口服务端 TLS 校验均成功。保持同一开启决定等待原 Agent 自动重连，中心变为 online 和 kuraAvailable。两个网关端口均转到同一独立中心监听器，套接字证据来自实际 Agent PID。

Cockpit 管理员先在服务运行时读回原登记地址 localhost:28344，配置控件禁用。随后用 GWT 关闭中心通道，在隔离机本地停妥 Main、Agent 和材料 socket。真正的 Cockpit 会话确认并发布 localhost:28345，刷新后读回原操作号 f5ebe0c5-0aaf-43de-a7ef-ab98f829da65，正式 Agent 命令确认 APPLIED/READY。发布时通道关闭，随后启动相关服务并由 GWT 再次显式开启。

原 Agent PID 12704 实际连接 28344，后续 PID 14681 实际连接 28345。中心两次均返回同一网关、同一客户端叶证书指纹和代际 1，online 与 kuraAvailable 均为 true。网关身份回执的摘要、设备号、inode 和权限一致，Cockpit 仍显示原登记 28344。已安装 Main 以非 root Java 进程持有原 writer lease，NetworkManager active。结束时从 GWT 关闭通道，停止本轮服务、两个测试转发和对应专用设施。保留 VM、容器、卷和公开验收证据。R21 和 R35 运行状态已复核。

本轮覆盖真实配置、服务重启和新端口 mTLS。R82 原号续接已在浏览器测试和 Agent 原生回归覆盖。剩余按冻结门禁核对平台覆盖及发行终验。
