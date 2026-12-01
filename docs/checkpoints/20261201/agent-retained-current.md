# 当前六组件下 Agent 保留式独立 purge 和冷续装

2026-12-01。补父项 #3、#7、#9、#12。父项累计 **1/12**。本轮覆盖已初始化、已有本机 peer 与 enrollment reader 授权、未绑定且远程 OFF 的 Agent。完整六组件、已绑定业务、typed broker 及平台矩阵继续按台账推进。

## 正式包与新现场

新 OrbStack `yofc-agent-retained-r6-20261201`，ID `01M8R1R61S6ZP29P6Q9JDBNKHA`，Debian 13 ARM64，Root `74:257`。禁用共享和宿主网络访问。JDK `21.0.13.1`。六包分别来自已登记的 Core `0a47bc7e95`、Agent `8faf8df9e4`、Networking `3f065f740e`、GWT `7143fe728f`、Deployment `cc7e0d8cdc`、Wires `78a8ddd27b`。验收前比对六个仓的 Git HEAD、原构建谱系、归档版本和 SHA-256。Agent 使用 `native-nonroot-v1`，Core 提供 API2，Wires 声明 API2 预依赖。[六份归档和精确源提交](../../../../.management-restart-20261201/agent-retained-r6/evidence/retained-evidence-summary.json)。

Agent 先于 Core 安装，其他四组件依次由正式 APT 接管。三项本机授权对应 `f3cc8c6c-048a-456f-8feb-7ff1481fed8e`、`32ae3ee5-4829-454f-8773-50ef2f18ec56`、`933d045f-ce0a-41bb-9145-01ce3bdc78fa`。初次安装观察器把 `state` 与 `currentReadiness` 混用，失败后先按原号只读核定六包和三项授权，APT 与授权操作各只执行一次。第一次看到 HTTPS 监听时 GWT 尚为 404，确认同 Java PID 的正式 302 后，只派发一次新合成 Timer→Logger 图。

## 原号维护与验证

| 阶段 | 观察与结果 |
| --- | --- |
| 未授权拒绝 | 一次 `dpkg --remove` 被正式 `prerm` 拒绝，dpkg exit 1，Agent 仍 installed，68 条原路径指纹保持，未创建维护意图。 |
| 正式维护 | 使用原归档及新维护号 `207a9c32-da62-455e-907e-de64f60ad0bc`。首次后端拒绝保留了宿主 UID/GID 的归档副本。在确认原号无意图后，仅修正本夹具归档副本为 `root:root`、`0600`，SHA-256 不变，沿原 UUID 到 `PREPARED`。其间一个 dpkg 只读命令的参数展开错误发生在修正归属之前。 |
| 独立 remove、purge | 各一次成功。Agent 从 installed 到 config-files，再到 not-installed 或无包项。Agent 程序、vendor unit、控制 socket 均缺席。68 条原路径指纹保持。 |
| Core 独立运行 | 实际 Java Main PID `15751`、UID `995`、`CapEff=0x400`、`NoNewPrivs=1`，在 FD 9 持有 Root 所有的写租约。Agent 缺席期间，原 Wires 图持续输出真实 `WireEnvelope`，HTTPS 使用原 TLS 公钥。恢复合成角色口令后，原图读取 200，图摘要与维护前一致。 |
| 冷续配 | `dpkg --unpack` 同一归档后为 `iU`，原号 `INSTALL_ADMITTED`。正常关机并确认停止后同 Root 启动，boot 从 `f36943ba-95ac-4bda-ad40-5a91293b5e37` 变为 `147a8a86-78af-4841-ae79-9888c971aa8b`。正式 `dpkg --configure` 一次成功，原号 `REINSTALLED`，五份阶段回执匹配同一意图 SHA-256，三项原授权 READY，六包均 `ii`，`dpkg --audit` 空。 |
| 恢复与停放 | Agent 显式启动时 UID 500、五组 capability 为空、`NoNewPrivs=1`。Main 同原证书、同图摘要，再次投递真实消息。重装后一一核对 23 份 Agent 文件和 4 个 dpkg 脚本，全部与候选归档匹配。Main、Agent 与两个 socket 正常停止并 disabled，VM 已停放。 |

68 条原指纹包括角色恢复前已有的快照、Agent 保留状态、授权原件、Core 目录和注册表。新增的角色快照单独取 SHA-256。三次图摘要均为 `7f7ba833f97eb9d89e9014edc44f5c1c39e4a4ee4f3305e68d314627656268b3`。[原号回执和原图摘要](../../../../.management-restart-20261201/agent-retained-r6/evidence/receipt-and-wire-summary.log) · [退出码](../../../../.management-restart-20261201/agent-retained-r6/evidence/retained-exit-codes.tsv) · [去敏证据 SHA-256](../../../../.management-restart-20261201/agent-retained-r6/evidence/retained-reviewed-evidence.sha256)。

## 首次 REST 改密的持久化缺口

初次合成密码修改返回 204，随后紧接正常停 Main。原图仍可投递，独立 Main 两次拒绝该口令。仅在本轮隔离 Root 验证到旧初始账户仍返回 200 并要求首改密码。沿产品的 HTTPS 首改流程恢复同一合成口令，等待新角色快照 `snapshot_1796103862898.xml` 完成后验证通过。该快照 SHA-256 为 `3a18ca916ee29c7a57dcf303f54665f95417edc2bd441ef349c8cc66d6f647b9`。冷续配后的密码登录仍为 200。角色仓库原路径采用默认 5 秒异步写入，首改 REST 路径需要在返回 204 前确认持久化。此处保留原失败和恢复证据。[现场恢复日志](../../../../.management-restart-20261201/agent-retained-r6/evidence/guest-standalone-role-recovery.log)。

## 修复版 ARM64 Core 实装复验

Core 本地提交 `228e0f2e4d62dec9c1b72dbe99195031a6def657` 让 REST 改密使用已有 `IdentityPersistence`，在同一写入边界校验旧口令并提交角色快照，持久化成功之后才创建解锁后的会话。OSGi 动态绑定由实装包提供。模块测试 151 项全部通过，其中包括正常首改密码、会话保持原身份及持久化失败返回 503。历史 GWT 改密使用同一角色仓库提交边界。[历史 GWT 检查点](../20261116/actual-native-identity-persistence-checkpoint.json)。

JDK 21 按 `build-all.sh` 的 Core 相关三段，在专用 Maven 缓存执行 build-support、Core bundles、distrib 正式入口，三段返回 0。构建出来的 `6.0.0+api2~git20261201055029.228e0f2-1` ARM64 Core deb 的 SHA-256 为 `0d63c4fcb95afb1bf1057099f21531f9adffb19c07488143f7df6716e54c8463`，Debian 版本顺序和 GWT 的 API2 预依赖均通过。第一次制品路径预检引用了错误的输出目录，修正前未向 VM 传输或安装。实际 Main 两次读取的 REST provider JAR 与本轮 Maven 输出 SHA-256 一致，均为 `916f5924d99b5667704dc8a120fad23578e2ab89bdf2e6cad809616c660c63eb`。[构建 Git 指纹](../../../../.management-restart-20261201/agent-retained-r6/evidence/role-core-source.txt) · [Debian SHA-256](../../../../.management-restart-20261201/agent-retained-r6/evidence/role-release-sha256.txt)。

新 `yofc-rest-durable-password-r7-20261201`，ID `01M8R2AGH2V9QDPZK4RGQTMDZ4`，Debian 13 ARM64，Root `75:257`。正式安装新 Core 和配对 GWT。首次 HTTPS 改密返回 204 时，读到新角色快照 `snapshot_1796104370800.xml`，角色配置已变化，快照 SHA-256 为 `505aaccb013f43d05666157943f611ee62d4864286dfa185d5933639c5a9ac43`。收到响应后 6.836 ms 提交正常停止请求，Main 退出后 VM 正常关机。新 boot `00156af3-0a89-432a-86b9-e6dab9efa204` 的同 Root 读回相同快照和原 TLS 证书。合法 Main PID `894`、UID 995、`CapEff=0x400`、`NoNewPrivs=1`，新口令登录 200、初始口令 401，首改标记已清除。Core 在 Agent 缺席时正式启动，VM 最终正常停放。[现场结果](../../../../.management-restart-20261201/agent-retained-r6/evidence/role-proof-summary.json) · [退出码](../../../../.management-restart-20261201/agent-retained-r6/evidence/role-exit-codes.tsv) · [去敏证据 SHA-256](../../../../.management-restart-20261201/agent-retained-r6/evidence/role-reviewed-evidence.sha256)。

清理仅删本轮经核对无消费者的 Core 中间 ZIP 硬链接，Maven cache 持有同一 inode。该副本逻辑大小为 204,357,790 字节，目标目录从 830,640 KiB 减为 617,596 KiB，宿主可用空间实测读数均为 420,000,000 KiB。[清理记录](../../../../.management-restart-20261201/agent-retained-r6/evidence/role-cleanup.tsv)。

两场景各自的包和 Root 独立。后续把新 Core 纳入六组件配对发行验证，继续其余 provider、launcher 和 typed broker 的实际生命周期矩阵。当前候选四网关终验仍按原台账推进。
