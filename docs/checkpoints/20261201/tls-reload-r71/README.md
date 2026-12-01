# R71 中心证书续签与 TLS 热重载

父项 #7、#9、#12 增量。本轮新建 ARM64 Rust/React 中心、独立 PostgreSQL、网络和两个数据卷。中心构建提交 80897d59，经比对与本轮 HEAD 的 crates、React、Docker、migrations 及 Cargo 输入一致。正式 setup pair → operations 完成首次配置，仅在宿主回环发布两个监听端口。未启动网关 VM。[镜像与 Git](image.txt) · [容器及卷](identity.txt)

实际管理员在 React 设置页生成中心 CSR，通过浏览器下载公开请求。宿主隔离签发端核验 CSR、用本轮外部服务端 CA 签发新叶证书并验证 localhost，浏览器上传签回的公开 PEM。中心生成和保管新的私钥。管理员先确认指纹并暂存，实际 HTTPS 和 gRPC TLS 握手仍返回旧叶证书。在第二次独立确认后，真实端口都返回新叶证书。检查使用各自新建的 TLS 连接和本轮 CA，核对主机名与指纹；浏览器为本地测试签发端设置了忽略证书错误。gRPC 本项覆盖服务端证书握手，未登记网关业务流。[浏览器写入及监听读回](verified.json) · [暂存截图](staged.png) · [生效截图](applied.png)

中心只收到一次生效 POST。刷新后管理员查询同一原号 5c175bc8-7bea-460d-a412-57066090c45f，返回 APPLIED、observedActive=true，新代等于原操作号。客户端 CA 指纹保持。热切换前后中心和 PostgreSQL 的容器 ID、卷、启动时间相同。随后仅重启中心，核对原卷 Root、TLS 指针、原意图、原回执、原 CSR 与签回证书摘要；两端口重新验证新叶证书。CSR 私钥与活动代私钥逐字节相同，证据只记录权限及比较结果。[重启前](before-cold.txt) · [重启后](after-cold.txt) · [两端口](cold-peers.txt) · [公开材料摘要](public.sha256)

两只专用容器已正常停止并保留，原 R35 容器未参与。父项 #9 仍需历史 inactive 导入与 CSR 升级及其原操作状态一致性；本轮仅验收已配置中心的服务端叶证书续签。下一步核对历史 Agent 导入/CSR 与实际安装顺序。完整闭环仍为 3/12。[退出码](exit-codes.tsv) · [清理](cleanup.txt)
