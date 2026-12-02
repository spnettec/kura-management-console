# R107 非 root Agent 的正式 NetworkManager 受托执行入口

2026-12-02。父项 #3、#5、#6、#9、#12 补证，完整验收 **3/12**。

Agent 本地提交 `96626007ee0f296059290e1fef3c8c8649f8ad62` 使用 Rust 1.95、已发布协议 crate 和 `native-nonroot-v1` 从 Git 归档构建正式 ARM64 Agent 与同版本配套包 `0.1.0~r107.1.9662600-1`，版本顺序高于 R106。先装 Agent，再装已登记的 R37 Core 和 Networking，另装 R94 Cockpit 安装器。JDK 21 实装核对合法 Java Main、READY、原写租约、已注册 OSGi bridge、API2、运行 ELF、writer 单元权限和关闭的远程通道。[源码和制品](artifacts.tsv) · [实装](guest-core.log) · [配套包](observer-build.json) · [退出码](exit-codes.tsv)

独立 Ubuntu 26.04.1 ARM64 Parallels `65823501-2fc7-468d-9b15-ff3958192221`，4 GiB，系统 Root `2050:2`，boot `8a986cdf-465d-410e-a36b-e39228aca23d`。使用 R37 原关机快照的新克隆。独立关机快照还原核验后更新机器和 SSH 身份。NetworkManager 管理隔离副网卡，主网卡与路由保持。[新身份](new-identity.txt) · [快照核对](parallels-clone-after-restore.json) · [源 VM 前](parallels-source-before.json) · [源 VM 后](parallels-source-final.json)

- 正式 Agent 的本机 Root 管理员入口 `network.nm.writer.execute` 接受固定事务请求。Root worker 通过独立 PID 1 socket 接收原锁描述符，使用新受保护 Root 中已提交的原接管租约、实际注册 JVM 凭据、CM 角色和防火墙来源校验。源读取、准备、应用、确认、回滚、状态、核定和归档使用已有协调器，沿同一持久事务。网卡范围来自原租约。五种 D-Bus 副作用及 NAT 仍由已有类型化协调器派发，派发前复核原锁和新 Root 的锁。历史 Root 继续提供审查。Agent 保持 cap0/NNP1，执行 nft 所需的 `CAP_NET_ADMIN` 仅配置在独立 Root worker。
- 实机具备 Kura JVM 和运行中的 NetworkManager，缺少已提交接管租约时，正式 Source 与 Prepare 均返回 `UNSUPPORTED`，没有创建写入 Root 或检查点。拒绝调用者指定 Root、伪造所有者、零原号和传入原始 D-Bus 动作。定向 Linux ARM64 **153 项通过，5 项忽略**，Python 维护回归 **6 项通过**。[正式入口](guest-delegated-denial.log) · [Linux 回归](linux-tests.log) · [Python 回归](python-tests.log)
- R017 通过正式 Cockpit 安装器的实际停机入口复验。在新专用 writer Root 装入当前协调器验证器生成的 `PREPARED` 夹具事务 `dac05a41-cab1-424a-9130-25dddebc0189`。CLI 核对原意图，Cockpit 审查由 `ABSENT / canStop=true` 转为 `PENDING / canStop=false`。用旧审查摘要及当前审查摘要分别提交停机，两次均退出 1，均无停机意图。保留原日志和意图，Main、Agent、NetworkManager、路由、检查点、执行库及远程开关前后相同。[夹具来源](fixture.log) · [拒绝前](clean.json) · [拒绝后](pending.json) · [停机退出值](refused.tsv) · [原件摘要](fixture.sha256)

唯一启动的新 VM 已正常关机，原 R37、R21、R35 和各未决现场保持。制品、正式源码、验证器和新 R017 夹具留存。仅清理本轮无消费者的可重建目录，分别记录目录计量和宿主可用空间。[关机](parked.txt) · [末次载荷](final-installed.log) · [空间](cleanup.tsv)

当前实机证据覆盖正式执行入口的授权拒绝和 R017 对写入侧原日志的停机门禁。真实 Kura 仍需通过正式流程形成新 Root 的接管租约，再验证非 root Agent 经此 broker 的实际五种写入、NAT、期限恢复和后续正式停机。
