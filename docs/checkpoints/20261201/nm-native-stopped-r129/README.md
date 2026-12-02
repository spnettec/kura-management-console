# R129 原接管的停机态来源只读复验

2026-12-02。补父项 #3、#5、#6、#12。完整验收仍为 **3/12**。

R128 原隔离 Parallels ARM64 VM `9022513b-d6bc-4ce2-ae8b-b753bd96e3aa`，系统 Root `2050:2`、writer Root `2050:2884301`，接管 `dd550f7f-6ca7-4fbd-97a3-ee8b456aaeb0`、自动 NAT 确认 `ccac49d2-b2b7-4b33-a27a-1157ef590ebe`。只启动这台测试 VM，核对原机器标识、实际 boot ID、两道围栏、原租约及历史。R127 正式包下，合法 Core 运行时 broker Review 和 Source 导通。正常停掉 Core 后，Agent 与 NM 原进程继续运行，当前 broker 回 `UNSUPPORTED`，已注册 JVM 专用接口回 `FORBIDDEN`。Root 的 `native-nm-startup <原号> original` 仍读回完全相同的 `COMMITTED / STARTUP_VERIFIED`，错误操作号和错误令牌各退出 1。临时探针首次指定了错误的策略文件名，在停服之前即退出。核对实际安装的策略路径后使用原号完成停服、只读和重新启动。[R128 原始身份](../nm-native-nat-r128/case.tsv) · [旧包实测](guest-stopped.log) · [首次探针退出](guest-stopped-path-first.log) · [旧包关机](baseline-park.log)

Agent `b1b016a` 在现行 Root CLI 加入 `stopped-source`。持原共享锁核验原接管号和原令牌，然后复核已停 Core unit 及停止策略、启动回执、原租约、两道围栏、当前物理网络命名空间、已确认的内核源和 NetworkManager cohort，前后重新采样。同一入口读取当前启动代正式 rebind 后的物理来源，返回策略修订和绑定摘要。网络和防火墙维持原权限边界。Rust 1.95 使用正式协议 crate，按 `native-nonroot-v1` 构建 Agent 和同版本 observer，核对 Debian 版本顺序、载荷 ELF、Core loader、API2 配套和内嵌 bridge。[制品及完整提交](artifacts.tsv) · [Arm64 构建](rust-build.log) · [正式打包](agent-package.log)

R128 同 Root 上通过已安装维护入口，用原初始化 `aad34075-cb50-46de-9c6d-a00c9b57c1bc` 和新维护请求 `13ed8ad1-6d62-41ee-9cb6-5a70564c5ef3` 完成两件正式 deb 的保留式升级。意图先返回 `UNKNOWN`，同号正式 dpkg 结束后 `APPLIED / unitStarted=false`。新冷启 `1577a140-63fc-41e1-9ef1-e7e7547ccb48` 核对运行 ELF、Core、Agent、NM、三份 profile 和原业务归档。运行态、错误操作号、错误令牌及非 Root 均退出 1。实际 Core `MainPID=0` 后两次查询均返回完全相同的 `STOPPED_SOURCE_VERIFIED`、当前 boot/netns、确认修订 1 和 `kernelEffect=false / ownerGrant=false`。验收对比原围栏、租约、初始化策略、确认指针、业务归档及本启动代回执的文件身份与 SHA-256，并核对 NAT 内核表、零 checkpoint、原 NM profile 和管理路由。已装非 root Agent 和 NM 进程保持。重新启动 Core 后，合法新 JVM 持原 FD9，正式 broker 恢复 `CURRENT_CORE_VERIFIED`。[同号升级](guest-approved-upgrade.log) · [实机正反例](guest-candidate.log) · [命令退出码](exit-codes.tsv) · [最终关机](candidate-park.log)

Linux ARM64 启动、初始化、只读观察和内核谱系定向回归 126 项通过、3 项忽略，退出码 0。[定向回归](linux-nm-stopped-lineage.log) · [测试 ELF 摘要](nm-linux-test.sha256)

正式退役与逆向仍沿原台账。现行 native commissioning 命令包含 `NativeApply`、`NativeOriginal`、`Initialize` 和 `InitializationOriginal`。现有存储层原 inverse 仅准入当代 `FENCED`、初始化尚未占用且无启动子单的原计划，要求旧物理代与当前一致。R128 现场已 `COMMITTED`，具备初始化、启动和冷启历史。后续必须先定义已结算子记录与启动门禁的可审查退役状态，沿当前合法 rebind 核验可逆的精确代际批次，保留原初始化、启动、回执和同时存在的他方规则。原现场没有派发逆向。

已保留原 VM、原配对发行包、工作区最新可复用构建缓存及其他既有现场。只清理打包暂存中与原发布 ELF 逐字节相同、无消费者的一份可重建副本。目录计量减少 23272 KiB，同次宿主可用空间增长 23268 KiB。[清理计量](cleanup.tsv)
