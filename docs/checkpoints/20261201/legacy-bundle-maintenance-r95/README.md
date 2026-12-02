# R95 历史身份包的 Cockpit 持久维护

2026-12-02。父项 #9 R017 与 #12 本轮增量通过，完整父项 **3/12**。

## 现场和制品

- 独立 OrbStack Debian 13 ARM64 `01M8TAMM1GARDM4GQ597YDAATF`。正式安装 `legacy-root-v1` Agent 和 Cockpit 安装器。中心使用已有正式 Rust/React ARM64 镜像，并核对现行服务端与前端源码；独立 PostgreSQL 和两个新卷先完成 `setup pair → operations`。 [来宾身份](gateway-id.txt) · [中心和卷](center-identity.txt) · [中心安装](center-setup.log)
- Agent 源码 `e11b8fd`，Cockpit 初版 `577b747`，状态显示修复版 `80fab39`。从登记提交建立正式源清单，核对公开协议制品、内嵌 Java 桥和 Agent ELF，三包的 Debian 版本均高于各自前代。Rust 源码与 R93 已验构建一致，复用其 ELF。 [初版包与 SHA-256](build-pair.log) · [修复版包与 SHA-256](console-status-package.log) · [已装载荷](final-installed.txt)
- 使用来宾 JDK 21 执行 Kura Web2 的实际 `RemoteIdentityStore`，生成这台来宾的新私钥和 CSR。外部测试 CA 在宿主签发，签发钥留在宿主。先登记网关和证书指纹，再在来宾放置权限为 0600 的历史身份包。已装私钥、公钥和原 CSR 的 SPKI 摘要相同。 [中心登记](registered.json) · [已装指纹](final-installed.txt)

## 通过的路径

1. 运行中的 Agent 提供真实执行库、远程决定与事务的只读审查。普通 Cockpit 账号读不到特权审查。管理员进入审查后点击按钮但未勾选确认，原 PID 4804 保持，未产生维护记录。 [权限结果](ordinary-denied.json) · [审查结果](current-maintenance-review.json) · [确认界面](cockpit-review.png)
2. 显式确认后，控制器持有原 `system-change.lock`，先落盘维护意图，再正式停机并核对 PID 0。刷新页面后按原维护号 `25f4a504-c718-4710-9c5e-1ed3a6a15960` 读回 `STOPPED`。 [停机回执](cockpit-stopped.json) · [刷新后读回](cockpit-stopped-after-reload.png)
3. 通过同号导入时，控制器核对原锁、安装范围和身份包摘要。Agent 完成原导入 `95ec830b-5670-462c-a698-9afbea05134b`，Cockpit 显示完成，服务继续停机。之后单独启动，PID 6927 执行原包的正式 ELF，系统启动策略保持 enabled，远程决定的字节摘要保持一致。错号激活和旧导入恢复入口均返回 1，两份已存回执未变。 [导入时停机](cockpit-imported-inactive.png) · [激活界面](cockpit-activated.png) · [原导入回执](final-original-import.json) · [原主机回执](final-original-maintenance.json)
4. 修复版在浏览器核对无法核定执行库、远程决定或当前停机时的提示和按钮门禁。用同一来宾冷启动并通过正式 APT 升级安装器，只读核对两份原号回执及现场状态，新安装的 JS 与提交一致。 [浏览器边界测试](cockpit-unverified.log) · [冷启后安装](console-status-installed.log) · [同号状态](console-status-observation.json)

## 失败与补证范围

OrbStack 默认地址池耗尽后，核实网段并为隔离中心指定独立子网。首轮传输将 macOS AppleDouble 文件带入 Java 类路径，续接时改用显式 JAR 列表；核对来宾私有目录为空后修正测试目录所有者，再在原测试编号下生成 CSR。SSH 转发首次拒绝处于锁定状态的专用传输账号，启用后仍只接受测试公钥。安装包测试的关键文件计数落后于新增控制器，更新断言后 Console 54 项和 Agent 118 项通过。 [首轮网络失败](center-setup-pool-exhausted.log) · [测试目录归属修正](csr-source-root-repair.txt) · [退出码](exit-codes.tsv)

本轮使用独立历史 Agent 现场和 Kura 后端类，覆盖本机停机、导入与恢复运行。远程通道保持关闭。历史签回 CSR 的持久停机链、其他未决业务和真实 NM 委托事务继续按原台账核证。中断恢复沿用 R78、R87 的原场景证据，本轮另外验证了导入响应丢失后固定入口禁止再次派发。

R95 VM、中心和 PostgreSQL 正常停放，卷和原证据保留。原运行的 R21 VM 与 R35 三容器继续运行。仅清理无消费者的临时 Git 导出，两次目录减量和各自的宿主实际可用空间变化分别记录。 [停放 VM](gateway-parked.txt) · [停放容器](container-parked.txt) · [原运行容器](docker-after.txt) · [清理计量](cleanup.tsv)
