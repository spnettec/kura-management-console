# R108 新 writer Root 的 Kura 接管预览与导出入口

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

Agent 本地提交 `65585bff8ea840cbe30889953b0d71eaf77a7ea5` 从 Git 归档用 Rust 1.95、已发布协议 crate 和 `native-nonroot-v1` 构建正式 ARM64 Agent 及同版本配套包 `0.1.0~r108.1.65585bf-1`。配套包明确依赖实际使用的 `nftables`。版本顺序高于 R107。先装 Agent，再装已登记的 R37 Core 和 Networking。核对实际 JDK 21、Agent ELF、Java bridge、Core loader、API2 以及已注册 JVM 与合法 Main 持有的原写租约。[制品与源码](artifacts.tsv) · [实装](guest-core.log) · [退出码](exit-codes.tsv)

独立 Ubuntu 26.04.1 ARM64 Parallels `d8b7cc55-5c3c-405c-9a9a-846459b9db9e`，4 GiB，Root `2050:2`，boot `f37fc787-303a-4e4e-8387-5af613c55cca`。保留 R37 原关机快照，使用新克隆专用关机快照还原后更新机器和 SSH 身份。用新副网卡配置 `192.0.2.10/24`，主网卡和主路由保持。[身份](new-identity.txt) · [还原核对](parallels-clone-after-restore.json) · [源 VM 前](parallels-source-before.json) · [源 VM 后](parallels-source-final.json)

- 正式 `provision-nm-writer-root` 使用已登记 Native 初始化号校验并建立模式 0700 的 Root 专用目录。实机错误初始化号退出 1 且没有创建目录，使用原初始化号成功。普通 Agent 和 Root broker 接入新本机管理入口 `network.nm.writer.handover`，进行接管预览、原号准备和原号核定。
- 复用原协调器的一次性导出规则。Agent 从实际注册的 Kura JVM 获取角色、存储防火墙来源和 writer 模型。Root worker 在新 Root 下重新核对 D-Bus 和内核，再先写导出意图。释放原锁后由 JVM 生成密文。只有原注册的 Java 回调可以沿原号、修订和 nonce 提交分片，由原 Transfer 组件核验。原号查询不再调用 JVM 重新导出。[正式探针](commissioning-probe.py) · [实机入口](commissioning-live.sh)
- 实机预览返回 `UNSUPPORTED`。定向通信跟踪确认 JVM 完成 `kura.network.roles` 和 `kura.firewall.source`，在 `kura.firewall.origin` 明确返回 `UNSUPPORTED`。该请求未连接 Root writer socket。实际 nft 规则集只含元数据，仍缺少 Kura 的可核验原 writer 模型。此轮未形成导出或接管事务。原目录保持，未产生围栏或检查点，主路由不变。原通信跟踪留在隔离 VM，公开投影仅含方法名与错误码。[实际预览](guest-commissioning.log) · [通信投影](guest-trace-projection.log) · [内核与目录](guest-review-diagnostics.log)
- ARM64 定向回归 **164 项通过，5 项忽略**，包括原模板、原号、密文分片、角色、协调器及 broker。实机缺口为原 writer 模型来源，真实加密导出及接管未计通过。[回归](linux-tests.log)

本轮唯一启动的新 VM 已正常关机。原 R37 快照、R21、R35、R102 和此前未决证据保留。仅清理本轮已确认无消费者且可重建的目录，保留正式包、源码与验证器。[关机](parked.txt) · [末次实装](final-installed.log) · [空间](cleanup.tsv)

下一步核定现行 capability-free Kura 的正式防火墙来源，补足 writer 模型缺席情况下的明确首次初始化授权，再走真实 Kura 的一次性导出、围栏、租约与经 broker 的实际写入和恢复。
