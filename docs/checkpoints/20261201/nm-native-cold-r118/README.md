# R118 隔离 ARM64 网关冷启核定

2026-12-02。补父项 #3、#5、#6、#12。完整验收 **3/12**。

## 正式包、现场及首次启动

复用经 SHA-256 逐项核定的 R116 Core API2 与 Networking 包，以及 R117 Agent 与同版本 observer 包。隔离 Ubuntu 26.04 ARM64 来宾先安装 Agent，再安装 Core 和 Networking。实际已安装的 Core 脚本、服务单元、API 和 bridge JAR、Agent ELF SHA-256 见终态记录。Agent PID 1258 实际 UID 995、有效能力 0、NoNewPrivs 1，中心通道 OFF。[正式包](artifacts.tsv) · [实装与终态](guest-final-cold-observation.log)

Parallels VM `40475bcb-6229-441e-b7a0-4c8572820ecb`，独立断电基线快照 `bbe77e4c-c24d-4382-9a64-bb35babf31cb`。来宾 `yofc-nm-native-cold-r118-20261202`，系统 Root `2050:2`，native writer Root `2050:2884733`。初次隔离前置脚本仍期待旧命名后缀，退出 1。修正本轮脚本的确切来宾名后，隔离检查退出 0，随后才进行安装和接管。[身份](new-identity.txt) · [快照](clone-after-restore.log) · [首次拒绝](guest-quarantine-first.log) · [退出码](exit-codes.tsv)

首次 boot `4aefe6ca-a117-49a2-b9a2-a38f1f86a7d4` 中，原接管 `f4fbed52-d585-4b1f-a898-2e9af93a7cf0` 达到 COMMITTED。正式 broker 使隔离网口从 `.10` 切换到 `.13`，事务 `e6daf58c-db0f-4aea-8ba2-d1873920c43e` 完成确认和归档，NM checkpoint 回到 0。正式恢复工具的 review 识别 6 张表、58 条链、114 条托管规则、43 条独立基线规则。相同物理启动代的正式 restore 拒绝，退出 1，无启动回执。按正式入口启用开机恢复后，来宾正常关机。[首次实写及冷启准备](guest-prepare-cold.log) · [首次关机](first-hypervisor-stop.log)

## 同 Root 冷启结果

冷 boot `1af34e57-1a68-4382-b09e-3149e881584f`。systemd 的单调时间记录恢复单元于 5013641 μs 执行，早于 NetworkManager 的 5744241 μs 和 Core 的 7070000 μs。冷启实测内核为空。恢复单元以 1 退出，报告独立恢复的共享防火墙声明与原基线不符。读取结果为 `NO_RECORD`，无新恢复意图或回执，复验脚本在运行冷启后写入探针前退出 1。原租约、原历史回执 SHA-256 原样保持，主路由保持。Core 实际 Main 1556 持有正式启动租约，现有 Wants/Before 依赖仍允许它在恢复失败后启动。[冷启](guest-cold.log) · [原号与顺序诊断](guest-cold-diagnosis.log) · [终态](guest-final-cold-observation.log)

来宾持久 NM profile 仍为同一 UUID，`.13/24` 及 autoconnect=yes 均保持。隔离网口这次实际绑定另一个连接，获得夹具 DHCP 地址。原意图中 43 条未选规则全部具有 drop 表达式，分布于三个 mangle 链。实际发布者及其冷启顺序仍需核证。下一步从发布者恢复可验证的基线，补齐有原接管记录时的 Core 启动准入，再复验同原号 rebind、当前 broker 读写和 NM profile 的实际恢复。[基线分类](guest-original-baseline.log) · [冷启探针](cold-observe.sh)

R118 已再次正常关机，关机日志记录来宾 PSCI 请求及虚拟机停止。基线 VM 与快照、其他已保留的 Parallels 和 OrbStack 现场及 R35 数据容器均通过前后比对。本轮清理 0 KiB，四个正式包及原账本、虚拟机和原始日志继续保留于工作区 `.management-restart-20261201/nm-native-cold-r118/`。这里的证据日志遮盖了夹具 DHCP IPv4 地址。[正常关机](cold-hypervisor-stop.log) · [停放](parked.txt) · [清理](cleanup.tsv)
