# R119 洪泛防护基线与首次受管启动准入

2026-12-02。补父项 #3、#5、#6、#12。完整 **3/12**。

## 源码与正式包

Core `07c16126e5` 增加正式 Main 启动条件，读取已接管现场的启动代及原防火墙链。Agent `66c2b59` 添加固定只读入口。具备原本初始化证据的同启动代走原启动流程。新启动代要求已提交租约及本启动代完成的防火墙 rebind。Core 的正式配对清单同时绑定新增条件与 vendor unit。JDK 21 打包，Core 定向 22 项通过，Agent ARM64 定向 157 项通过、5 项忽略。沿用 SHA-256 相同的 Networking 和 bridge。复核包字段后纠正 R118 制品表，Networking 架构为 `all`。[正式包](artifacts.tsv) · [配对](pair-inputs.log) · [ARM64 回归](linux-tests.log) · [退出码](exit-codes.tsv)

首轮 Core 打包的源归档没有 Git 元数据，正式脚本读取 HEAD 退出 128，Maven 退出 1。补入已登记提交的 Git 元数据并校验所有受跟踪文件后，正式打包退出 0。配对脚本首次找错 deb 内未发布路径，核对包目录后用正确路径重验。[构建失败](core-debian-first.log) · [配对失败](pair-inputs-first.log)

## 实机验证及原件

独立 Ubuntu 26.04 ARM64 Parallels VM `edbef22c-725c-4e5a-b711-212fffe0b41f`，快照 `43158345-d85d-462e-adf4-6b8f21054cc6` 经关机还原校验。Agent 先装，Core 与 Networking 后装。普通 Main 25293 和 UID 995、无能力的实际 Agent 正常配对。[VM](clone-after-restore.log) · [实装](guest-core.log)

用只读规则查询逐条核实 Networking 默认洪泛规则。首轮对 `--syn` 使用了源码拼写和匹配顺序，触发 xtables 查找失败。核定实际 `iptables-save` 对别名和 TCP 标志的表示后，比较规则多重集并逐条查询。IPv4 17 条、IPv6 26 条全部匹配，分布与 R118 冷启缺少的 43 条规则一致。[首次查询](guest-flood-proof-first.log) · [内核回读](guest-flood-diagnosis.log) · [通过记录](guest-flood-proof.log)

原接管 `7001de28-53d7-436f-ade5-62dad4174b54` 完成围栏、原 JVM 停机、配置发布和原启动意图。Core 的新准入以进程默认组读取受保护的原证据，返回 `FORBIDDEN`，PID 1 记录 `exec-condition`，MainPID 为 0。启动控制器保留 `OUTCOME_UNKNOWN`。原意图、原事务及 SHA-256 与首次查询相同，无启动回执、正式租约或 boot 恢复账本。[失败入口](guest-startup.log) · [实际状态](guest-startup-diagnosis.log) · [原件同启动代只读](guest-original-preservation.log)

实机单独读原证据时，首次包装器缺少降能力所需的 SETPCAP。补齐固定组切换并在最终读进程清除全部能力后，原返回 `ORIGINAL_EPOCH`。Core 修正提交 `5be18a5433`。R119 原事务停留于已发出的启动意图，正式合并候选在另外的独立现场初装。R119 已正常关机，保留四个正式包、来宾和未决原件。本阶段删除和回收均为 0 KiB。[首次权限核对](guest-original-preservation-first.log) · [正常关机](hypervisor-stop.log) · [停放](parked.txt)
