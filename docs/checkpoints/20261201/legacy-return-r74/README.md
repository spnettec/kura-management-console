# R74 历史 CSR 签回、原钥导入与独立会话回读

2026-12-02，父项 #9（R017）。隔离 Debian 13.8 ARM64 网关的 OrbStack ID 见 native-id，原现场 UNKNOWN 未参与。历史布局由夹具构造。密钥和 CSR 在客机内通过 JDK 21 调用实际 GWT 后端 RemoteIdentityStore.prepare 生成，覆盖范围到后端类，完整 OSGi 调用仍需独立证据。

1. 正式安装 legacy-root-v1 前代 Agent，停机并保留历史待签记录，经 dpkg 向后继 7e26b58 升级，原钥、CSR、远程决策哈希保持一致。Rust 二进制复用既有 ARM64 制品，源和版本记录在 agent-source.json。
2. 由网关外部的隔离 CA 签发，公开文件见 original.csr、signed.pem 和 issuer.pem。中心按 pair→operations 配置后登记 r74-history 第一代。registered.txt、public-check.txt 记录登记指纹、签名链和公钥配对。
3. 运行中的 Agent 拒绝证书导入。正式停机后，管理员在 Cockpit 选择 CA 和签回文件，核对指纹并确认，用 a146a79 的入口执行导入。reviewed.png、installed.png 和 browser.json 记录这一轮操作。
4. 网关正常停机再启动，正式升级安装器到 72f654a。前一次 shell 引号错误使 dpkg 比较收到无效版本。本轮用 dpkg-query 查询版本并用 dpkg --compare-versions 核定严格递增，dpkg -i 退出 0。安装版本与四份包的 SHA-256 见 readback-upgrade.log。
5. 中心和 PG 均处于停止状态。在全新 Chrome 管理员会话只读核验同一网关 ID、登记端点和指纹，导入按钮保持禁用。浏览器断言退出 0，见 readback.json 和 readback.png。客机核对原私钥字节一致，独立运行 check 和 activate 均退出 0，服务 active，远程开关文件哈希保持一致，dpkg 审计为空，见 post-verify.log。
6. 初次 SSH 反向转发失败，隔离网络直连也未成功。历史导入阶段使用绑定到回环的 SSH 转发核验 gRPC 对端 TLS；grpc-peer.txt 记录校验结果。回读阶段只转发 Cockpit。R74 网关已再次正常关机，容器和卷保留。主机留存三份新 deb 与客机包哈希一致，位置为工作空间 .management-restart-20261201/legacy-return-r74/artifacts。目录和宿主空间分别见 cleanup.txt。

父项仍为 3/12。后续核对 R017 历史非 CSR 身份迁移的正式入口及中断证据。此次只验证单网关历史签回，不计四网关终验。父项 #3、#7 和 #12 不据此关闭。
