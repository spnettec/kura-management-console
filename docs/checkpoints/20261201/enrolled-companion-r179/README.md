# R179 已绑定网关的 Core 与 Networking 配套升级

2026-12-03。补父项 #3、#9、#12，关联 #4、#7、#8。独立 Debian 13.7 ARM64 systemd 容器 Root `240:12155150`，同一 boot 完成维护闭环。Agent `cd6c083` 按 `native-nonroot-v1` 先装，随后正式安装 Core、Networking、GWT、Deployment、Wires、Cloud 和 Cockpit 安装器。中心镜像对应 `bb9f3c6`，独立 PostgreSQL 和独占卷同场运行。沿用 R177、R178 的正式后继档案并逐件核对 SHA-256。Core 由 `74ac9271a9` 升至 `c9f65134ed`，Networking 保持源码 `017fe03`，从 Debian 构建版 `-121` 升至 `-178`。来宾对两个版本执行 Debian 顺序比较。[现场](scene.log) · [入场制品与 Git](stage.log) · [后继制品 SHA-256](companion-sha256.tsv) · [中心镜像与卷](center-identity.txt)

1. GWT 后端生成独立私钥和 CSR `d12037e6-fe40-4aa7-8703-98aae11b549e`，外部签发机构只收到公开 CSR。中心先完成 setup pair→operations，再登记公开证书。GWT 绑定后网关通过 mTLS 在线，状态、快照和网络三笔任务成功。经 GWT 关闭远程通道，中心确认离线，本机 Agent 仍运行。[CSR 和证书](leaf.txt) · [绑定](bound-center.json) · [停用通道](maintenance-off-center.json) · [三笔原任务](before-task-rows.txt)
2. Cockpit R017 生成原停机号 `7b3b704a-0c7b-461e-9a1f-9357320dcd6e`。四个原单元均停止后，正式入口沿原材料授权和 enrollment 准备配套号 `9e0451b2-12da-4ec5-a525-58541c9c9b91`。已安装 Agent 检查器以 UID 996、NNP 1 对受保护副本读取原 SQLite 和 WAL，原三笔执行均为 SUCCEEDED，零未决、零重放。只配置 Core 时完成命令退出 1，原号仍 UNKNOWN。Networking 配置后，沿原号完成 APPLIED，本机 peer、材料读取和远程开关三份原授权均 READY，远程仍 OFF。Core 签名交接核对原 Root、boot、原数据目录 inode 及本次原子交换时间，原 CSR、执行库、WAL、快照和停机回执保持。[Cockpit 停机](gateway-stopped.png) · [配套准备](companion-prepare.log) · [解包及续配](companion-core.log) · [缺一包拒绝](companion-incomplete.log) · [Networking](companion-networking.log) · [配套完成](companion-complete.log) · [签名交接](handoff.log)
3. 经 Cockpit 沿原 R017 号显式激活一次。原停启回执均为退出 0，状态 ACTIVATED。Java Main 持 FD9 写租约，恢复 HTTPS 200。非 root Agent 的有效能力为零，NNP 为 1。GWT 读回原绑定，再显式打开通道。中心在新连接代保持原网关 ID、绑定代 1 和同一证书 SHA-256。三笔原任务的 PostgreSQL 行和加密负载摘要保持，两笔新的状态与快照任务成功。七包共 273 件已装载荷逐字节核对，API2 已配对，实际 Java Main 加载 Core 的脚本 provider，Wires 包目录没有 provider 副本。[R017 原号](r017-receipt.json) · [合法 Main](legal-main.log) · [复连界面](reconnect.png) · [中心和任务连续性](continuity.json) · [任务界面](mixed-browser.png) · [已装载荷](installed-payload.log)

## 失败和恢复

登记后的第一次测试脚本仍引用旧退出码文件名，退出 1，未进入 GWT 派发。修正引用，继续同一新网关。激活已返回原号成功，随后采样在 Java 打开 provider JAR 前退出 1。读原回执确认 ACTIVATED，再读取已就绪的原 Main，本次只执行一次激活。连续性脚本曾把 PostgreSQL 的连接代 UUID 当整数，退出 1。修正检查表达式后用原只读证据复验，未重发任何任务。[退出码](exit-codes.tsv)

三个本轮容器均正常退出 0，两份独立卷与证书、配套档案、原件保留。R21 原 VM 继续运行。清理 118 件已确认可从原档案重建且无消费者的来宾暂存副本，目录减少 293,088 KiB。清理窗口宿主可用空间减少 208 KiB，全轮减少 992,280 KiB，包含保留的隔离现场和同期宿主变化。[现场停放](park.log) · [目录计量](cleanup.log) · [宿主计量](host-available-KiB.tsv)

完整闭环仍为 **3/12**。本轮结算已绑定网关保留原身份、原执行库和原中心任务的配套升级路径。旧防火墙 v1 原 Root 连续性、其余发行生命周期和最终候选的四机终验继续保留。完整本机原件位于 `.management-restart-20261201/enrolled-companion-r179/`。运行 `python3 -B verify.py` 与 `shasum -a 256 -c SHA256SUMS` 核对归档。
