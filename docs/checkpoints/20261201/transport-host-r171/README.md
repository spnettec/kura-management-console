# R171 · 已绑定网关迁移同一中心主机名

父项 #7，关联 #3、#9、#12。Debian 13.7 ARM64 systemd 容器 `951b35a30dc0…`，Root `245:11980601`，网关 `yofc-r171-gw`。中心复用源码未变的 ARM64 Rust/React 镜像 `6170835`，单独建 PostgreSQL 和中心卷。Agent 新提交 `cd6c083`，Cockpit 安装器 `530bd8d`。Core `74ac9271a9` 及四组件沿用登记过的发行件。[现场](create.log) · [中心和卷](center-identity.txt) · [六包提交与摘要](live-inputs.tsv)

## 正式入口和结果

1. Agent 由登记源码和协议归档正式打包为 `native-nonroot-v1`。ARM64 Rust 1.95 离线构建、Debian 版本序及 ELF、桥接 JAR、运行脚本核对通过。Cockpit 安装器内容与源码逐字节一致。Python Linux 回归通过 60 和 26 项。ARM64 Rust 端点与登记回归 40 项通过，4 项专用夹具测试按原标记跳过。[Agent 制品](agent-package.log) · [安装器](installer-verify.log) · [Python 回归](contract-regression.txt) · [Rust 回归](arm64-rust-regression.log)
2. 正式网关入口先装 Agent 后装 Core 和其余组件，核对 265 件已安装载荷。原 GWT 生成新密钥和 CSR。独立外部 CA 签发，中心先 pair→operations 并登记，再由原 GWT 绑定。中心实际界面执行 Agent 状态、快照列表和网络检查，三笔均写入 PostgreSQL。[载荷](installed-payload.txt) · [原 CSR](identity-in.txt) · [任务](tasks-before.txt)
3. 从 GWT 关闭远程通道，停妥四个单元。在实际 Cockpit 管理员会话填入 `https://localhost:38444`。该服务端证书由原中心 CA 签发，覆盖 `localhost`，其公钥与原地址不同。TLS 握手在取得网关客户端证书前被拒。前后只读核对显示原连接仍为 `https://127.0.0.1:18444`，无待发布号。[两把公钥](tls-key-inputs.txt) · [TLS 回执](negative-tls.log) · [浏览器](tls-rejected.png)
4. 同一中心经独立回环转发提供 `https://localhost:28444`。Cockpit 发布 `995cc7a3-f235-4c8c-a11a-3286f2225423`，刷新仍读到同号。管理入口回执为 `APPLIED / READY`。原服务恢复后，实际非 root Agent 以同一网关、同一证书和同一绑定代通过新地址连接，中心再次报告 `online=true`、`kuraAvailable=true`。Java Main 重新取得写租约，原 CSR、网关 SQLite 文件和中心原三笔任务保持。[已发布地址](hostname-published.png) · [回执](host-status.json) · [TLS 公钥证明](transport-result-summary.json) · [实际连接](host-socket.txt) · [原任务](tasks-after.txt) · [Main](host-main.txt)

首次正式安装在 Deployment 的机器身份准入处退出。新测试容器中的 `/etc/machine-id` 从宿主归档带入了宿主 UID。在同一 Root 内把文件归还 root，摘要保持，再走完整正式入口成功。测试驱动另修正了浏览器脚本缺项、Docker 对 tmpfs 的文件复制及清场列表过滤。首次失败的日志和退出码留在本轮工作区。仅清理本轮可重建且无进程使用的 macOS Cargo 检查输出，目录少 406,764 KiB，宿主可用空间净增 383,192 KiB。[退出码](command-exits.tsv) · [首次拒绝](initial-install-rejection.txt) · [归属纠正](machine-id-correction.log) · [磁盘](storage-cleanup.txt)

网关、中心和 PostgreSQL 均退出 0，卷及测试 Root 保留。R21 仍是唯一运行的测试 VM。下一步为候选中心发布地址维护及同候选的端到端换址，再按原条件核对遗留恢复、历史界面与四网关终验。完整父项 **3/12**。[关机证据](park.log) · [逐项台账](../current-parent-audit.md)
