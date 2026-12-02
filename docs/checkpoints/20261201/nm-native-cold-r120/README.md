# R120 Core 冷启门禁正式 ARM64 实机复验

2026-12-02。补父项 #3、#5、#6、#12。完整 **3/12**。

## 制品与首次受管启动

Core `5be18a5433` 的启动条件只在原生 NM 接管证据出现时调用固定 Agent 读者。条件包装器保留切换组和清除能力所需的两项能力，读者使用 `kura-management` 组、无有效或边界能力。JDK 21 从登记 Git 提交在独立 Maven 缓存重做 Core reactor、离线恢复工具和正式 ARM64 包。Core 定向 22 项通过，Agent 沿用 R119 ARM64 的 157 项通过和 5 项忽略，正式 R119 Agent、observer、Networking 逐项校验 SHA-256 后复用。包内 API2、启动脚本、原 bridge 和绑定的有效 systemd 单元与实装一致。[制品](artifacts.tsv) · [配对](pair-inputs.log) · [Core 回归](core-tests.log) · [实装](guest-core.log)

首次只打包时缺少本隔离源码树的离线恢复工具输出。重跑 reactor 后正式包退出 0。第一次配对读到了与最终包大小相同、SHA-256 不同的暂存副本，gzip 校验退出 2，未进来宾。待构建完成并核实正式包 SHA-256 后重新暂存。来宾仍在原首启、未安装 Kura 且 dpkg 审核为空时重新执行首装。[首次打包](core-debian-first.log) · [首次暂存](pair-inputs-first.log) · [摘要核定](core-copy-diagnosis.log) · [退出码](exit-codes.tsv)

独立 Ubuntu 26.04 ARM64 Parallels VM `2a074e4f-6ea6-4063-a13f-69292f475e0d`，关机快照 `39db0439-545e-4940-9e01-92db948df3c9`。先装 Agent，后装 Core 和 Networking。首个正常 JVM 25417 持有正式租约。原接管 `84099915-6810-41c6-8bc3-3882c2fdb116` 完成发布、条件退出 0、JVM 36817 注册，最终 `COMMITTED`。实际 broker 使隔离口切换至 `.13`，原事务 `0a2c1083-ff44-464a-8c37-ea98cd3e8fb1` 已确认归档。Core 条件补充观察第一次日志过滤退出 1，随后直接只读返回 `ORIGINAL_EPOCH`，systemd 保留条件退出 0。独立复核 43 条默认洪泛防护规则与 R119 一致。[身份](new-identity.txt) · [快照](clone-after-restore.log) · [条件成功](guest-first-condition.log) · [受管启动](guest-startup.log) · [实写](guest-prepare-cold.log) · [洪泛规则](guest-flood-proof.log)

## 同 Root 关机后冷启

原 boot `02acd89e-ea97-48b9-918c-19cc67b1f5be` 正常关机，再启动到 `3577b611-3000-4484-b050-12347b98293f`。系统 Root `2050:2`、writer Root `2050:2884964`、原租约和事务回执 SHA-256 全保持。恢复单元在 4649454 μs 执行，先于 NetworkManager 的 5247047 μs，仍按缺失独立基线返回 `CONFLICT`、无原恢复回执及意图。Core 新条件退出 1，PID 1 给出 `exec-condition`、MainPID 和 Main 启动时间均为 0。非 root Agent 和 NetworkManager 正常，中心 OFF，broker 的当前归属和来源均返回 `UNSUPPORTED`，当前 checkpoint 为 0。原租约、事务和主路由保持，持久 NM profile 仍为 `.13`，隔离网口实际保持夹具 DHCP 地址。[首次关机](first-hypervisor-stop.log) · [实际冷启](guest-cold.log) · [终态实装](guest-final-cold-observation.log)

R119 和 R120 串行占用测试 VM，R120 再次正常关机。核对其他 Parallels、OrbStack、源快照及 R35 运行容器。仅清理 R119 已无消费者的 Rust 编译中间目录，目录计量减少 551316 KiB，宿主实际可用增加 551236 KiB。保留原始现场、工单、正式制品及可复验日志。下一步将 Networking 的独立规则发布接入启动路径，再验证核对原共享规则和声明、同原号恢复与 rebind、Core 准入和 broker 冷启后写入。[再次关机](cold-hypervisor-stop.log) · [停放](parked.txt) · [清理](cleanup.tsv)
