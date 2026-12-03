# R258 · 续期网关的 Core 冷续配与 Agent 原号拒绝

父项 #3、#4、#8、#12，关联 #7。R258 已验证真实第二代证书在线和 Core 同 Root 冷续配。后继 Agent 的正式续配退出 1，原维护号保持 UNKNOWN。完整父项 **3/12**。

## 现场和正式制品

Debian 13.7 ARM64 网关 `a8d79a78cd0beb13225ae20666fdeb2905b01dbab65a949ab28cf8f7921ab9df`，Root `1048745:13300283`，Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。正式中心镜像为 `fd1f906`，另用独立 PostgreSQL。网关、中心及数据库使用独占回环网络命名空间，网关关机时中心与数据库各持原进程及原卷。[现场](scene-create-checked.log) · [前继配对](stage.log) · [后继标识和 SHA-256](successor-pins.tsv) · [中心和独立卷](center-identity.txt)

网关先按方案 A 登记首代，再由 Kura 后端生成新密钥和 CSR，通过外部签发和正式中心、GWT 续期。中心续期号 `e1044c8f-0ffb-49ad-bf7f-6b5c2b3a0faa` 与 GWT 原号 `1fc1e7fc-119b-45d4-b6cd-34fe6756d0d7` 均为 APPLIED。证书 SHA 为 `b7e8e35693b91de663ba86babe430267c4df207ad473985cb9b88072034d98b3`，绑定代 2。两代各有一笔实际中心任务成功。[中心续期](center-original-renewal-approval.json) · [GWT 原号](gwt-renewal-original-observation.json) · [第二代实际上线](renewed-before-center.json) · [两笔原任务](before-task-rows.txt)

## 原失败和留存

1. 正式入口拒绝已被取代的首代 enrollment UUID，退出 1，未创建意图或 mask。第二代登记按原号 `d99e1a55-2215-4e39-bf53-64f857bc2418` 准备，正式 Core 解包后正常关机。冷读证实原意图、Core capture、维护围栏和 Agent mask 保持。新 PID 1 与原 Root、machine-id、Linux boot 和回环命名空间配对，中心和 PostgreSQL 原进程连续。Core 正式续配退出 0，Agent 正式解包退出 0。[准备](joint-prepare.log) · [停机冷读](cold-original-proof.log) · [新 PID 1](cold-after-site.txt) · [其他进程](cold-offline-peers.txt) · [Core 续配](joint-core-configure.log)
2. Agent `0.1.0~r257.c31cb18-1` 正式 postinst 的续期历史检查退出 1。原包已装载新适配器元数据，正式发布尚未发生，运行的只读续期检查器仍以旧公开 peer 审查它。沿原 Root 使用 UID 996、primary GID 995、reader GID 993 和 NNP 复核，正式检查器返回 `CONFLICT: authorized Core adapter metadata changed`。原状态仍为 Core installed、Agent half-configured，两端 Main PID 0，原号 UNKNOWN，已存在 admitted 回执，仍缺 result。[正式失败](joint-agent-configure.log) · [检查器原错误](renewal-inspector-authenticated-stderr.log) · [原号只读核对](original-failed-state.log)
3. 网关、中心与 PostgreSQL 正常退出 0。无数据的回环保持容器退出 137、无 OOM。停放脚本首次核对运行列表时，另一个本轮明确标识的 ARM64 回归容器仍在跑，随该回归退出后重核恢复原列表。原现场冷读确认维护 mask、原意图和 admitted 回执，70 个原文件全部匹配。保留两个独占卷和全部原归档。R190 和 R21 的原身份保持。[停放记录](park-original-unknown.log) · [原现场停机核证](cold-original-unknown.log) · [R190/R21](protected-after.log)

初次创建网关时 Docker 拒绝在共享网络命名空间同时指定 hostname，首代安装尚未开始。同一隔离范围下调整宿主名设置后首次正式安装成功。续期后第一条浏览器自动化在转发端口占用时退出，经数据库确认无任务派发，释放本轮转发后第一次正式执行成功。[退出码](exit-codes.tsv) · [创建失败](scene-create.log) · [任务失败](renewed-task.log) · [业务未派发](renewed-observation-before-replay-guard.txt)

原始文件与现场位于工作空间 `.management-restart-20261201/renewed-loader-transition-r258/`。原号只读保留，仍使用原核准归档。
