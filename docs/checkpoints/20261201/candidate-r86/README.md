# R86 当前候选四网关部署通过

2026-12-02 09:00 CST。当前候选 **4/4 同时在线且 Kura 可用**。父项 #3、#7、#9、#12 获得部署证据。完整父项仍为 **3/12**（#2、#10、#11）。本轮沿用 [R85 十八仓登记提交](../candidate-r85/lineage.tsv)及[制品和前代准入](../candidate-r85/README.md)。Core `4322e80`、Agent `e7918db`、GWT `789e6f9`。中心实际镜像对应 Rust/React `80897d59f7d317b9b3b4549f010563798b75386d`。七件 Debian 包均通过 [SHA-256](seven-candidate.sha256) 重校。各新增网关目录保留已安装版本、API2、Core loader、Agent ELF/桥、GWT、Deployment、Cloud provider、READY、恢复 HTTPS 和进程权限回读。

| 网关标识 | 系统 | VM 原 ID | 测试 Root |
| --- | --- | --- | --- |
| `r85-gateway` | Debian 13.8 OrbStack ARM64 | `01M8T3945EM0SX804MBANXAPQJ` | `164:257` |
| `r86-gateway-2` | Debian 13.8 OrbStack ARM64 | `01M8T3JMJFXAZS0WQ1D87EGZY3` | `165:257` |
| `r86-gateway-3` | Debian 13.8 OrbStack ARM64 | `01M8T3R898YPFVFF27K91467GA` | `166:257` |
| `r86-gateway-4` | Ubuntu 26.04.1 Parallels ARM64 | `6c04582d-853b-47d2-bcf9-092d75113bd1` | `2050:2` |

每台先装 Agent，再装 Core、Networking、GWT、Deployment、Wires、Cloud。NetworkManager active。Agent 常驻，由远程开关管理中心通道。Docker 中心使用独立状态卷和 PostgreSQL，先 `setup pair`，再提交 `operations`。[中心首次配置](../candidate-r85/center-setup.txt) · [容器和卷](center-stopped.txt)

四台分别由本机 GWT 后端生成私钥和 CSR。外部 CA 签发后，中心先登记公开叶证书，再在 GWT 按原号暂存、绑定和开启远程。四份 CSR 与对应证书公钥一致。请求号、证书指纹、连接纪元各自唯一。[同屏截图](four-gateways-console-table.png)、[终验 JSON](final-four-gateways.json)和[独立 PostgreSQL](pg-four.csv)来自同一次全在线窗口。四条心跳跨度少于 4 秒。中心 API 核证 `online=true`、`kuraAvailable=true`、第 1 代，独立库同时核定登记仅含公开叶证书。

Ubuntu 使用关机的 R37 测试 VM `b4ab518d-9b17-4e1b-84ee-8a0683ccfe0b` 的原关机快照 `e9802f1a-7226-45f6-8b26-292640a5a1c4` 创建链接克隆。源 VM 操作前后保持关机和同一快照。只在克隆建立并还原其专用关机快照 `2f2e0b6b-d902-45bc-b673-53f3e8b61a4c`。随后更新克隆机器 ID 和 SSH 密钥，冷启回读确认 Root、更新后的身份和密钥一致，boot ID 更新。[原 VM](parallels-source-before.json) · [克隆快照](parallels-clone-after-restore.json) · [冷启](gateway-4/identity-cold.txt)

第三台首次打开 GWT 时 443 尚未监听，签名证书读取失败，退出 1。确认当时尚无该机 CSR，等待监听再走正式入口。两次并行尝试在首台和第二台遇到空白登录页，退出 1。复核身份摘要、远程开关和 HTTPS，保留首台已开启决策。第三次从干净浏览器会话继续，第三台 `/admin/auth` 一度返回 404，回入口 `/` 返回 200。实际登录、mTLS 和三方交叉验证通过，脚本退出 0。Ubuntu 克隆首次 SSH 等待将 ARP 缩写 MAC 与完整格式直接比较，作业停止。统一格式并核对克隆地址和密钥后，沿同一克隆继续。[失败及恢复](browser-retry.txt) · [命令退出码](exit-codes.tsv)

通过 GWT 关闭四台远程通道后正常停机；按 ID、镜像、标签和卷核定后停止中心与 PostgreSQL。现场、独立卷、签发目录和原编号留存。R21 和 R35 三个容器仍运行。本轮目录删除 0 KiB，停止中心和数据库前后 `df -k` 可用量增加 628 KiB，同期内存空闲比例由 64% 升至 68%。并行最低观测为 34%。[宿主度量](cleanup.txt)

[HTML 手册](../../../manual/e2e-deployment-manual-r86.html) · [PowerPoint](../../../manual/e2e-deployment-manual-r86.pptx) · [父项台账](../current-parent-audit.md)

后续按冻结合同继续核证 R017 当前与留存只读项，以及 typed broker、provider、launcher 与六组件的生命周期和中断矩阵。旧现场缺少的原件继续登记证据缺口。外部延期仍为真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。
