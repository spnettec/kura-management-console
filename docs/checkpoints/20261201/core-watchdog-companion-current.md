# R49 Core 与 Networking 的原 Agent 配对续接

2026-12-02。补父项 #3、#4、#5、#11、#12。R48 记录了 Agent 对未登记 Main 摘要的实际拒绝。R49 在独立新 Root 使用正式两包维护入口，沿原本机授权完成更新。完整父项累计 **2/12**。 [R48 超时恢复及拒绝](core-systemd-watchdog-current.md) · [命令与退出码](core-watchdog-companion-r49/exit-codes.tsv) · [本机原件](../../../../.management-restart-20261201/core-watchdog-companion-r49/)

## 正式包与实机身份

| 包 | 来源 | Debian 版本 | SHA-256 |
| --- | --- | --- | --- |
| 基线 Core | `9f6e625cc7` | `6.0.0+api2~git20261201183006.9f6e625-1` | `f22710560dd8d0008d7db033fc7bedb6d67f22d0a4630f646d05d8804a53f18b` |
| 配对 Core | `9b76757599686fa0df44b071feadb37e0a1a6323` | `6.0.0+api2~git20261201184506.9b76757-1` | `6e069b841f4bc018dcf46441ee1b3ae611f1b4f674372cd34938450de50f4196` |
| 配对 Networking | `3f065f740ec4445898dfddee95fcac303a5c639f` | `3.0.0~git20261201185005.3f065f7-2` | `5323404a8ba1d58a1a90926dfa309c42415c3ef94a619cc6b1ba24ff18538f6d` |
| Agent ARM64 `native-nonroot-v1` | `96c493f9f188402ad729d46d682e18b87ea2d259` | `0.1.0~cohort20261201151032.96c493f-1` | `0c11db8938e88ee93fad55a6ce1c694e69e78072dff5850ca4f8f39bc3f8032c` |

Networking 以 JDK 21、原 reactor、隔离 Maven 副本及 Debian revision 2 构建。本轮使用相同的 Networking 源提交和经配对门禁审定的相同 adapter。两件候选的 Debian 版本顺序在来宾用 `dpkg --compare-versions` 验证。来宾为 Debian 13.8 ARM64 OrbStack `01M8SF5JNZEJ5V1ZGY1MP6Y6J1`，Root `61:257`，待续阶段的 boot 为 `454a43d8-7189-4628-be2e-ee987f51088a`。通过 apt 先装 Agent，再装 Core、Networking、GWT、Deployment、Wires。本机先获得独立初始化、schema 2 peer 和只读材料授权，远程通道保持关闭。以 `kurad` 调用真实 Agent UNIX socket，基线 `agentAvailable=true` 且 `kuraAvailable=true`。 [八件包摘要](core-watchdog-companion-r49/staged-debs.sha256) · [Networking 产物核对](core-watchdog-companion-r49/networking-version-and-adapter.txt) · [基线安装](core-watchdog-companion-r49/baseline-packages.txt) · [身份和本机状态](core-watchdog-companion-r49/r49-agent-baseline.log)

## 原号续接和中断门禁

通过包内 `kura-agent-setup prepare-kura-companion-update` 准备请求 `ca7943ba-a9a7-4594-ae99-233d750cab2a`。第一次缺少已经签发的材料授权号。第二次提供原材料号，仍因 `/var/tmp` 的可写祖先而被拒。两次均确认原包仍为 `ii`、两个服务停止、原素材摘要一致，并且没有产生待续意图。将两份相同字节的档案复制到新测试 Root 的受保护目录后，按同一请求进入 `UNKNOWN`。 [首次拒绝](core-watchdog-companion-r49/r49-companion-first-prepare.log) · [原状态复核](core-watchdog-companion-r49/r49-companion-prepare-refusal-readback.log) · [第二次拒绝](core-watchdog-companion-r49/r49-companion-prepare-with-original-material.log) · [受保护档案](core-watchdog-companion-r49/r49-companion-protected-inputs.log) · [正式准备](core-watchdog-companion-r49/r49-companion-prepare-protected.log)

保持同一 Root 和 boot。正式解包 Core 至 `iU`，维护号 `72669c33-d062-4505-bf2c-29876412910d`，再配置到 `ii`。此时用原配对号调用完成，因 Networking 仍为旧版被拒，原意图摘要保持，状态仍是 `UNKNOWN`。通过 apt 配置同一登记的 Networking 包后，用原号完成，发布 `APPLIED`，Main 与 Agent 仍停止。原初始化、peer 回执、Agent 身份、远程配置、密钥、配置快照、API2 与 Paho 摘要一致。重新验证了 Core READY 和 CONFIGURED HMAC。原 schema 2 peer 指纹仅更新 `coreUnitSha256`，本机材料授权仍为 `READY`。 [Core 解包与配置](core-watchdog-companion-r49/r49-companion-core.log) · [缺一包时拒绝](core-watchdog-companion-r49/r49-companion-deny-incomplete.log) · [Networking 安装](core-watchdog-companion-r49/r49-companion-networking.log) · [原号完成](core-watchdog-companion-r49/r49-companion-complete.log) · [原件与实装载荷](core-watchdog-companion-r49/r49-native-paired-pins.log)

Agent 同源合同测试在来宾以 Root 实际运行 11 项。首次以 077 umask 启动测试，临时测试 Root 内的 `/run` 模式不符合同而退出 1。使用实际来宾 `/run` 的 0755 对应的 022 umask 复验，11 项通过，保留 Python SQLite 资源警告。 [合同测试摘要](core-watchdog-companion-r49/agent-companion-tests.txt)

## 实际服务、冷启和证据保留

配对后先观察 2700 ms 原配置仍为禁用，再经 Config Admin 启用。实际 PID 1 显示 `WatchdogUSec=8100000` 且刷新时间持续递增。Main UID 995、NNP 1、capability 0x400、FD 9 仍持写租约。Agent UID 500、NNP 1、capability 为零，真实 UNIX socket 保持 0660，NetworkManager 正常运行。第一次 watchdog 探针回装用了错误的测试目录，退出前 Main 仍停止，原配对记录已完成。修正测试路径后只续验启动与状态。 [错误路径和现场状态](core-watchdog-companion-r49/r49-watchdog-original-config-refusal-readback.log) · [原配置续验](core-watchdog-companion-r49/r49-native-watchdog-original-config-recheck.log) · [软件监督](core-watchdog-companion-r49/r49-native-watchdog-after-pair.log) · [两项服务与 socket](core-watchdog-companion-r49/r49-native-paired-main-agent-and-uds.log)

配对完成后正常关机，再从同一盘进入新 boot `fb0fb24c-488f-4ae7-9f9e-5c778ae05060`。两服务都自启，配对原号继续 `APPLIED`，本机 peer 和材料读授权继续 `READY`。原 2700 ms 刷新设置、8.1 秒软件计时器、实装权限、六包、密钥和原快照通过同样复核。以 `kurad` 调用旧 socket 契约仍得到 Agent 和 Kura 均可用。远程通道保持关闭。R49 覆盖本机已授权及已有材料读授权的场景，已登记的中心绑定与业务记录仍按其独立维护路线验收。 [同盘新 boot](core-watchdog-companion-r49/published-cold.boot) · [原号和载荷](core-watchdog-companion-r49/r49-native-paired-after-cold.log) · [自启实装状态](core-watchdog-companion-r49/r49-native-original-agents-after-cold.log)

Core 已快进至本地 `9b76757599`。测试探针从自动加载目录移出，R49 虚机已关机，原测试盘、授权及产物保留。R48 原失败现场保持关机，R21 原 boot 和 R35 Docker 运行集不变。清理已核查无消费者且可重建的 R48/R49 Maven 副本，目录计量减少 17,336,300 KiB，宿主同期可用空间增加 48,072 KiB。后续继续消息 API 消费者、冻结 GWT 项和最新候选四网关发布终验。 [停放](core-watchdog-companion-r49/r49-native-parked-orb.txt) · [两项磁盘计量](core-watchdog-companion-r49/disk-accounting.tsv) · [证据校验](core-watchdog-companion-r49/evidence.sha256)
