# R130 正式退役和同 Root 冷启

2026-12-02，父项 #3、#5、#6、#12 补证。完整通过仍为 **3/12**（#2、#10、#11）。

## 制品和现场

Agent `5cf54844130c475ddbade43fc2e54ca25211ad3e` 包含 R102 的 `69765de`。Rust 1.95 在 Linux ARM64 上从登记源码构建，正式打包使用 `native-nonroot-v1`。Agent 和 observer 同版 `0.1.0~r130.1.5cf5484-1`，Debian 顺序高于 R129。核对 Core API2、loader、Java bridge、已装二进制和运行 ELF。Core 与 Networking 复用已登记的正式包。本轮独立使用一台 Ubuntu 26.04 ARM64 Parallels，R128 原现场保留。初装前核验新克隆的关机快照、机器和 SSH 身份，随后在同一个系统 Root 与 writer Root 连续观察四次启动。[四包提交与 SHA-256](artifacts.tsv) · [正式构建命令](build-agent.sh) · [已安装载荷](installed-jars.log) · [机器、Root、启动及操作号](case.tsv)

## 接管、退役和冷启

1. 实际 Core 与 Networking 接管 163 条规则中的 120 条，双围栏、Java 排空、原计划初始化和合法 Main 启动完成，原租约达到 `COMMITTED`。一 LAN 双 WAN 的 NAT 通过非 root Agent 的正式 writer 写入、确认与归档。第一次关机再启动后，三份 NetworkManager profile、管理路由、两条 NAT 和合法 Core 的 FD9 均通过核对。[接管](guest-transfer.log) · [实际启动](guest-startup.log) · [NAT 归档](guest-matrix-confirm.log) · [冷启](active-cold.log)
2. Core 运行中、错误令牌、尚无退役回执三项负例均退出 1。经正式 broker 实写一笔新地址，实际出现一个 NM checkpoint。停 Core 后退役仍因未结算的原交易被拒绝。重新启动合法 Core，沿原号回滚并归档，地址恢复且 checkpoint 清零。随后正常停 Core，原号退役成功，历史读取与首次回执逐字节一致。重复退役和再次启动已退役 Core 都被门禁拒绝。Agent 与 NetworkManager 保持原进程。[验收命令及断言](guest-retirement.py) · [实机输出](guest-retirement.log) · [退役回执](retirement-decision.json)
3. 再次正常关机、冷启。Networking 共享基线和防火墙恢复单元成功，三份 profile 和 NAT 延续，原围栏、租约、导入来源、确认指针及历史归档摘要均匹配。Agent 与 NM 活跃，Core 显示 `Result=exec-condition`、`MainPID=0`。同号冷读退役回执与上次完全一致。随后正常关机。[冷验核对](observe-cold-r130.sh) · [冷启输出](retired-cold.log) · [最终关机](final-park.log)

4. 同一台已退役 VM 再次冷启。实际 Agent UID 995、有效能力集为零、NoNewPrivs 为 1，远程开关关闭。通过 Agent 本机控制 socket 用原接管号读 writer review 和 source，两者均返回 `FORBIDDEN`。原退役、租约和确认数据仍匹配，已归档的回滚与提交回执均可沿各自原号读取。完成后 R130 正常关机。[实装查询](retired-rule-evidence.log) · [原回执摘要](retired-input-digests.json) · [最后关机](retired-broker-park.log)

## Linux ARM64 回归

同一候选源码在 Rust 1.95 下离线构建 release 测试二进制并核对 SHA-256。退役、冷启谱系与系统变更锁定向串行回归为 28 通过、0 失败、1 忽略。扩大到全部 `nm::` 和 `system_change::tests` 后为 461 通过、0 失败、26 忽略。两次运行有重叠，忽略项另需各自的专用环境。R102 原提交的单独验收记录已通过其 SHA256SUMS 复核，保留当时 132 项协调器和 7 项 ARM64 锁测试的结论。[候选测试 ELF](nm-linux-test.sha256) · [定向回归](linux-retirement-lineage.log) · [扩大回归](linux-nm-all.log) · [R102 原记录](../nm-lock-r102/README.md)

## 首次失败和修正

- 克隆初次续接使用了错误主机名，脚本在准备客机目录之前退出。核对新 UUID、机器身份和主机名后继续。JDK 夹具打包首次未解析 manifest 的相对路径，修正路径后核对实际 JAR。网络角色首次立即回读时未等到配置回调，随后核对三口角色、持久快照和真实 MASQUERADE 规则。[主机名](wrapper-attempt.log) · [JDK 首次](guest-role-compile-first.log) · [JDK 复验](guest-role-compile.log) · [角色首次](guest-establish-roles.log) · [持久角色](guest-role-terminal.log)
- 初次读取 initramfs 的两个硬链接条目得到了零字节。保留原镜像与候选，解开同一候选、逐字节核验三份限定网口的配置后才启用冷启动。[首次退出](guest-arm-cold-first.log) · [原件诊断](guest-initrd-diagnosis.log) · [复验](guest-arm-cold.log)
- 首次关机后，宿主清单比较退出 1。Docker 事件证实唯一差异是标记为 `r130-build` 的临时编译容器正常退出并自动移除。对照 R129 的三个原容器、其余虚机和 R37 原快照，已关机原机的只读复验退出 0。[初次比较](pre-cold-park.log) · [容器生命周期](docker-build-lifetime.txt) · [只读复验](pre-cold-park-verified.log)

## 逆向验收缺口

原导入记录含 58 组规则、120 条被替换规则和 120 个原转移标签。退役后冷启的实际内核有零个该类标签，已确认的 Agent NAT 表仍在。原始 163 条规则对应已确认冷启来源的 165 条，其中 2 条为新增的自动 NAT。逐链按相对位置核对，43 条共享规则的句柄全部改变，120 条受管规则中有 117 条句柄改变。外方规则的 JSON 语义和顺序保持，冷启来源与实时内核规则列表逐条相符。原始和冷启两份完整原始 Netfilter 参数已留在私有隔离现场。跨启动逆向需依当前恢复回执核定受管规则、共享规则和当前句柄，用原规则内容构造受当前内核代际约束的批次，另行实测逆向、冷恢复及重新接管。R130 在该状态正常关机，后续可沿原 Root 和原接管号复核。[实际内核观察](inverse-source-observation.log)

仅删除打包暂存中已与正式发布 ELF 逐字节比对、无打开者的一份副本。该目录减少 23308 KiB，宿主可用空间增长 23292 KiB。原 VM、发行包、源码、缓存、原租约与回执继续保留。[清理计量](cleanup.tsv)
