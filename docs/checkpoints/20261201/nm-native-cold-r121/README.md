# R121 独立防火墙基线与冷启后实际 NM 写入

2026-12-02。补父项 #3、#5、#6、#12。完整验收 **3/12**。

## 正式制品

Networking `017fe03` 从其原双族发布史导出经过摘要核验的原规则模型。独立启动单元先验证该模型能覆盖原共享声明及每条原内核见证，再原子发布基线，独立留下原意图和回执。Agent `c259be3` 的后续启动单元从真实内核验证该基线，发送有代际围栏的 114 条托管规则。两者使用不同的 systemd 单元和回执。现行 Core `5be18a5433` 验证同启动代重新绑定后才启动 JVM。[制品 SHA-256](artifacts.tsv) · [Networking 包内容](networking-package-verification.log) · [Agent 包](agent-package.log)

JDK 21 在隔离 Maven 缓存构建 Networking 新包及 bridge，复用 SHA-256 精确匹配的 Core API2 ARM64 包和加载脚本。Rust 1.95 使用发布协议 crate 和 `native-nonroot-v1` 正式构建 Agent 及同版 observer。Networking ARM64 合同测试 20 项通过，Agent ARM64 定向 23 项通过、6 项忽略。首轮 Networking 因改动已锁定的维护脚本而拒绝组包，保留原脚本字节，在正式组包入口附加新未决记录门禁后通过。首轮 Agent 因直接访问内部 Netlink 函数编译失败，修复可见范围后复验通过。[Networking 回归](networking-tests.log) · [Agent 回归](linux-tests.log) · [首次 Networking 构建](networking-build-first.log) · [首次 Rust 构建](rust-build-first.log) · [退出码](exit-codes.tsv)

## 实机结果

独立 Ubuntu 26.04 ARM64 Parallels VM `82808917-8879-4371-82e3-a3de8785e3ef`，关机快照 `929a8041-5734-4491-a128-c08d7f605880`。先装 Agent，再装 Core 和 Networking。首次 boot `14673f2c-2a01-492f-baab-7155b5c7d942`，合法 JVM 由 25173 换至 28997，原接管 `af0838bf-e45d-4749-84d6-2b21ce51e580` 提交，原 NM 事务 `4c6e579d-f836-4799-a610-454639b96d33` 写入 `.13/24`、确认和归档。[机器身份](new-identity.txt) · [VM 与快照](clone-after-restore.log) · [受管启动](guest-startup.log) · [首次实写](guest-prepare-cold.log)

正常关机再启动至 `e8346786-1e0b-4658-b032-139f98774c1e`。系统 Root `2050:2`、writer Root `2050:2884955`、原租约及原 NM 回执保持。独立发布器、Agent 恢复器、NetworkManager 分别于 4972904、5796624、6704956 μs 启动。发布器和恢复器均退出 0，分别留下 `PUBLISHED` 与 `RESTORED`，同 Root 原号得到 `REBOUND`。实际规则为 6 表、58 链、157 条。正式 Core 条件退出 0，Main 1772 持原 FD9 并向 Agent 注册。实际 Agent UID 995、cap0、NNP 1，中心 OFF。[首次关机](first-hypervisor-stop.log) · [冷启](guest-cold.log) · [终态](guest-final-cold-observation.log)

持久 NM 配置 UUID 和 `.13/24` 保持。隔离口冷启实际处于 externally connected 并持夹具 DHCP 地址，原配置虽 autoconnect=yes 仍未自动被选中。首次冷启探针在这一条件退出 21，未进入 broker 写入。记录实际状态后，用正式 `nmcli connection up uuid … ifname …` 激活原配置。在同 boot、同原接管号下，正式 broker 事务 `1ced9a90-2d3e-4da9-816c-292cfbea2885` 实际写到 `.14`，显式回滚至 `.13` 并归档，checkpoint 回到 0。主路由、原租约和原业务回执均一致。首次诊断的 awk 查询语法错误已纠正，保留首次输出和复验。[连接诊断](guest-profile-diagnosis.log) · [冷启后实写与回滚](guest-cold-write.log)

成功后补调用同启动代发布和恢复入口，分别返回 `NO_PUBLICATION_REQUIRED` 和 `ALREADY_REBOUND`。补充脚本随后在未规范化的 nft JSON 整体哈希比对处退出 1。该探针未证明逐字节相等，保留两次返回和终态读回。独立现场两次均正常关机，R119 原未决意图及原运行现场保留。只删除两份无消费者且可按原 Git 提交重建的首轮源码目录，计量减少 14000 KiB，宿主实际可用增加 13960 KiB。[补探针](guest-same-boot-repeat.log) · [正常关机](cold-hypervisor-stop.log) · [清理](cleanup.tsv)

后续用规范内核见证补证重复调用，核定隔离网口自动激活，并推进 NAT、R017 与原接管退役逆向。正式包、原账本和来宾继续保留。公开夹具日志已遮盖 DHCP 地址和 MAC。
