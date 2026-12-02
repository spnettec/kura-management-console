# R97 历史 CSR 签回的完整 Cockpit 正向流程

2026-12-02。补齐父项 #9 R017 的无故障注入签回路径及 #12 的制品使用证据。完整父项 **3/12**。

## 现场和制品

- 独立 Debian 13 ARM64 OrbStack `01M8TC8TP1V3B8FBVXX695TFZW`。正式安装 R96 的 `legacy-root-v1` Agent `28351ad` 和 Cockpit 安装器 `02c96f8`。两包与 R96 发布摘要逐字节相符，当前包装源码与其 Git 提交无差异。新的中心和 PostgreSQL 独立使用卷，先完成 `setup pair → operations`。 [来宾身份](gateway-id.txt) · [安装输入](install-inputs.sha256) · [中心和数据库](center-identity.txt)
- 网关生成新 CSR 和私钥。JDK 21 调用从现行正式 GWT Debian 包提取的 `RemoteIdentityStore`，Core 和 GWT 包及依赖都按 R85 的 Git 来源和摘要核对。来宾以公开 CSR 供宿主隔离 CA 签发，中心先登记，再通过 Cockpit 上传公开证书。此场景执行实际 Kura 后端类，历史待签落盘结构由隔离夹具准备。 [Java 来源](java-package-lineage.tsv) · [Java 包 SHA-256](java-package.sha256) · [中心登记](registered.json)
- 最初的直调 Java 类路径缺少 GWT RPC 的 `IsSerializable`。先确认两个 Debian 包已配置、Agent 仍运行并且没有生成私钥或 CSR，再从原 `Bundle-ClassPath` 提取配套内嵌 JAR。在同一来宾、同一新编号下继续成功。 [首轮失败](first-classpath-failure.log) · [核对现场](post-failure-scope.log) · [复验](install.log) · [退出码](exit-codes.tsv)

## 实际浏览器

1. 普通账号选择公开材料后，特权审查被拒。管理员下载的原 CSR 与来宾公开 CSR 逐字节相同，并核对登记指纹、远程 OFF、空执行库和事务结算。未勾选确认时停机按钮把焦点交回复选框，原 PID 3988 保持且无维护回执。 [权限拒绝](ordinary-denial.json) · [确认界面](review.png)
2. 确认后经 Cockpit 停机，PID 变为 0。刷新后读回原维护号 `c3a543cd-e683-40ea-ad26-86da695415a6`。以不同端点审查时导入按钮保持禁用，停机回执逐字节一致。 [停机回执](stopped.json) · [端点不符](other-endpoint.json) · [刷新读回](stopped.png)
3. 重新选择已审查的 CA 和叶证书，在同一页面直接点击导入。Agent 原导入号 `e9a3adb0-c19d-47af-a183-f8cfa62c4101` 完成，Agent 仍停机。再次刷新后同号回执保留，旧导入和续接按钮禁用。点击单独的启动按钮后，PID 6335 执行包内 Agent ELF，本机控制 socket 已监听。原钥字节与已装文件一致，CSR、证书、私钥的公钥摘要匹配。远程 OFF 决定的摘要、中心的代际 1 和登记指纹保持。 [导入回执](final-import.json) · [导入时停机](imported.png) · [激活](activated.png) · [原维护回执](final-maintenance.json) · [最终实装](final-installed.txt) · [中心回读](final-registered.json)

R96 的中断冷续接与本轮完整正向证据分别保留。R017 的真实未决业务和 NetworkManager 委托事务仍需实装核证。

本轮 VM、中心和 PostgreSQL 已正常停放，测试卷和来宾证据保留。R21 VM 和 R35 三容器继续运行。清理的宿主文件为可由原包重建的传输副本，目录减少 77,068 KiB，宿主实测可用空间增加 77,048 KiB。 [停放 VM](gateway-parked.txt) · [停放容器](container-parked.txt) · [清理计量](cleanup.tsv)
