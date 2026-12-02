# R96 历史 CSR 签回的持久停机和冷续接

2026-12-02。父项 #9 R017 与 #12 本轮增量通过，完整父项 **3/12**。

## 现场和制品

- 新 Debian 13 ARM64 OrbStack `01M8TBM1YQF50E0G6CPFA04TAC`。实装 Agent `28351ad` 的 `legacy-root-v1` 和 Cockpit 安装器 `02c96f8`。正式打包绑定 Git 来源、公开协议制品、Agent ELF 和 Java 桥，Debian 版本均高于 R95，包和已装载荷摘要一致。Rust 源码无差异，复用 R93 的已验 ELF。 [来宾身份](gateway-id.txt) · [构建与制品 SHA-256](build-pair.log) · [已装版本和载荷](final-installed.txt)
- 独立 Rust/React 中心和 PostgreSQL 完成 `setup pair → operations`。来宾内使用 JDK 21 调用 Kura Web2 的 `RemoteIdentityStore` 生成新私钥和 CSR。测试 CA 在宿主外签，先登记证书指纹，再通过实际 Cockpit 下载 CSR、上传 CA 与叶证书并核对。本轮历史现场通过 Kura 后端类生成材料。 [中心和卷](center-identity.txt) · [登记](registered.json) · [审查界面](csr-review.png)

## 原号验收

1. 停机前从实际 Agent 读取本机执行库、事务和远程 OFF。点击停机但未确认时，Agent 主进程保持运行，维护记录为空。提交确认后，正式停机并核对 PID 0，重载页面读回原维护号 `216d207d-300e-4959-a774-6219ac3f44ba`。更换端点后尝试导入返回 1，原停机回执逐字节一致。 [审查](agent-preflight.json) · [停机回执](cockpit-stopped.json) · [刷新读回](csr-stopped.png) · [端点拒绝](foreign-endpoint.log)
2. 用隔离探针运行已装的正式控制器，并在 Agent 创建空配置暂存文件后、首次写入前中断其进程。原来宾生成导入号 `b47217a7-8d9b-44b9-bd86-083dd858e12d`。冷停再开时，boot ID 变化，原 Root、配置和状态目录身份、暂存 inode 和导入回执保持。PID 1 拒绝启动未完成的身份；以正式 systemd 单元停妥尝试后，错误维护号仍拒绝，原记录不变。 [探针](interrupt-installer.py) · [中断前后 inode](partial-before.txt) · [冷启拒绝](cold-start-refusal.log) · [冷启后状态](cold-managed.json) · [错号拒绝](wrong-id.log)
3. 管理员在新 Cockpit 会话按原维护号和导入号续接。Agent 导入回执完成，进程仍停。单独点击启动后，实际 MainPID 486 执行原包 ELF，本机控制 socket 已监听，开机策略仍 enabled。原私钥逐字节匹配，CSR、已安装证书与私钥的公钥摘要一致。远程决定的摘要与初始值一致，中心代际 1、指纹及离线状态相同。 [导入界面](csr-imported.png) · [激活界面](csr-activated.png) · [原维护回执](final-original-maintenance.json) · [原导入回执](final-original-import.json) · [终态中心登记](final-registered.json)

## 验收边界

Agent 119 项和 Console 54 项 Linux 契约通过。真实 Cockpit 覆盖审查、停机、冷启后的续接与启动。首次导入由隔离探针调用正式安装入口，以取得指定中断点。后续仍需当前包不带注入的浏览器签回正向路径，以及其他未决业务和真实 NetworkManager 委托事务。 [测试和退出码](exit-codes.tsv)

本轮测试 VM、中心和数据库均已正常停放，保留卷和原编号。原 R21 VM 和 R35 的三个容器继续运行。临时 Git 导出及宿主可用空间的变化分别实测。 [停放 VM](gateway-parked.txt) · [停放容器](container-parked.txt) · [清理计量](cleanup.tsv)
