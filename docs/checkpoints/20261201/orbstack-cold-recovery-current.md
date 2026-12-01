# 父项 #1、#3、#12 OrbStack 独立 HTTPS 双代原钥冷恢复

2026-12-01 本地 Core `408fed301e470a2d650627eb1fd2f09edbdb155a`。在新 Debian 13 ARM64 Root `87:257` 正式升级 Core，复验 Wires 触发器、独立 HTTPS、双代原钥缺失冷启、恢复后显式启动和普通冷启。完整父项累计 **1/12**，已通过 #2 单网关方案 A。 [Git 和工具链](cold-recovery-r19/lineage.txt)

## 启动原因和正式修复

在 R18 原 ID `01M8RD2JV0VT58RM9GGJQWSNNH` 和 Root `86:257` 只读复核当前 boot。根所有的 TLS 证书和私钥已存在。OrbStack 的全局 `zzz-lxc-service.conf` 清空了 systemd 凭据并修改多个沙箱设置。实际 `/run/credentials/kura-key-recovery.service` 缺失，进程退出 2，9443 缺席。只读核完后正常停放原测试机。 [R18 现状和核对](cold-recovery-r19/r18-orbdiag.log)

新 Root 用合成文本分别实测全局覆盖下失败和单元作用域恢复原设置后成功。实验配置让已装正式包以实际 TLS 返回 200，但 Wires 触发 Core 重配置时被原包拒绝。核清当时 Core `iF`、GWT/Wires `ii`，按摘要保留实验配置，再通过一次正式 `dpkg --configure kura-core` 恢复三包 `ii`。 [合成验证](cold-recovery-r19/platform-probe.log) · [实验实装](cold-recovery-r19/installed-profile.log) · [正式续配](cold-recovery-r19/baseline-trigger-recovery.log)

新版 Core 只接受已审查的 LXC 运行时和匹配原 SHA-256 的全局配置。在包发布或重配置时，为恢复单元单独补回原 vendor 的凭据、只读系统及相关沙箱参数。默认服务帐户与两份 root-owned TLS 原件保留，其他覆盖仍被拒绝。四网关安装步骤已加证书验证后的 9443 就绪门禁，在启动 Main 前校验。 [systemd 单元覆盖](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html) · [systemd 服务凭据](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html#Credentials)

## 配对制品

| 正式包 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| 起点 Core | `6.0.0+api2~git20261201083439.91e68da-1` | `3ff2a8e6032e1ae0d93245dee01bca3e2bba15b656f120026d6003b2934dc2ca` |
| 后继 Core | `6.0.0+api2~git20261201092154.408fed3-1` | `0fce703b79ca66168f4585e34743cb39082eafc06a1a1a2f1c01ec88f6644047` |
| GWT | `3.0.0+api2~git20261201031958.7143fe7-1` | `fbea556ac6123aacfb63ef16706df63c9f3cf43b0adcb5313340dd5269c918cc` |
| Wires | `3.0.0+api2~git20261201031850.78a8ddd-1` | `82d475032515ebaf8930d3ca4b2e8bf3325cab9f5f93c0fd4033c2b952363b7d` |

使用 JDK 21.0.13.1、Maven 3.10.2、独立 Maven 缓存和干净的 detached checkout。按正式 distrib 构建顺序重编离线恢复 JAR 和打包 reactor，复用已核对的基线 Java bundles。GWT 实装沿用登记过的 `7143fe7` 包，本地 GWT HEAD 为 `65cc7de`。候选版本通过 Debian 升序比较并提供 API2。实际安装的生命周期实现、vendor unit、密钥 manifest 和 API JAR 与归档摘要逐项一致。Linux ARM64 隔离容器以候选源码及对应配对 JAR 通过 160 项回归和 25 项代际测试。 [源码和工具链](cold-recovery-r19/lineage.txt) · [包内载荷](cold-recovery-r19/package-payload.sha256) · [Linux ARM64 测试](cold-recovery-r19/core-linux-regressions.log)

## 同 Root 实装与原号

新 VM `yofc-cold-recovery-r19-20261201`，ID `01M8RE1BJNH67X7C0EG4P9WX7A`，Root `87:257`，machine-id SHA-256 `fd952a711de8a4dd572e0009457a481847d8d076e5671c5d616ad52981d60ec7`。Core 独立运行，首装 GWT 和 Wires。 [来宾身份](cold-recovery-r19/guest-identity.txt) · [OrbStack ID](cold-recovery-r19/vm-id.json)

1. 基线正式 REST 保存合成 Timer→Logger 图并观察实际投递。停机后正式解包及续配 Core，从 `iU` 到 `ii`。原加密快照和 Root 所持的恢复 TLS 原件摘要与 inode 保持，Core Main 为 0 时的 9443 使用原证书返回 200。独立服务实际 UID 994、有效及边界 capability 都为零、`NoNewPrivs=1`，两个 systemd 凭据权限为 0400。 [升级](cold-recovery-r19/candidate-upgrade.log)
2. 已装候选经 Wires 正式重装再次进入 Core trigger。三包保持 `ii`，Core 包发布的专属配置 inode 保持。重新启动的 Main 读取原图并实际投递，原加密快照一致。 [重装及实装载荷](cold-recovery-r19/candidate-sibling-trigger.log)
3. 通过正式本机入口准备、核验并发布双代，生成加密备份 `1ba15f46-ade5-4716-8de5-96c5fbd67650`，随后显式启动并实际投递。健康时，9443 验证备份属于本机且双代就绪，同时拒绝恢复。正常停止 Main 后，只将本轮活动钥和 keyring 移入同文件系统的 Root 私有保留区。 [发布](cold-recovery-r19/generation-publish-and-start.log) · [健康门禁和原件](cold-recovery-r19/generation-cold-park.log)
4. 同一 VM、同一 Root 正常关机后冷启至 `ad8b10e3-eb93-4368-915b-93090718c6cd`。两份 canonical 钥文件均缺失，Main 仍为 0。真实 HTTPS 独立服务在原证书下验过原备份，仅提交一次恢复 `da532d14-4af7-4b9a-b389-56160ba2603b`。Root 回执为 `SUCCEEDED/ROOT_ORIGINAL`。恢复出的两件文件与原保留区逐字节匹配，原 provisioning 和 generation 回执摘要保持。 [原 Root 冷启](cold-recovery-r19/generation-cold-boot.log) · [实际恢复回执](cold-recovery-r19/generation-https-restore.log)
5. 只重启独立恢复服务并以新客户端只读回查同一恢复号。另号 `bb41af7f-7b41-42ad-a521-da194257c340` 取得 `SYSTEMD_JOB_ACCEPTED`。实际 Java Main UID 995、`CapEff=0x400`、`NoNewPrivs=1`，FD 9 持写租约。HTTPS 原证书及原 Wires 图可读，Timer→Logger 实际再次投递。按同一启动号结束，恢复 pending 清除。 [独立服务重启及业务续跑](cold-recovery-r19/generation-resume-main.log)
6. 恢复原 Core 自启设置，正常关机并冷启动至 `669990e7-3d04-43d4-abe1-345e3716e608`。自动启动的 Main、独立 9443 和原 Wires 实际投递同时通过。原快照 `snapshot_1796116889627.xml`、Core READY 摘要和空 `dpkg --audit` 已留证。正常停放 VM。 [普通冷启及停放](cold-recovery-r19/ordinary-after-recovery.log)

## 留证与余项

保留本轮正反例、测试平台差异、Core trigger 首次失败和正式续配。只清理无消费者且能从保留 DEB 重建的临时解包目录，目录计量减少 201,316 KiB，宿主可用空间同次采样变化 0 KiB。原始制品、控制脚本、隔离缓存、加密备份和原钥保留区继续留存。 [退出码](cold-recovery-r19/exit-codes.tsv) · [空间](cold-recovery-r19/disk-cleanup.tsv) · [本机原件](../../../../.management-restart-20261201/cold-recovery-r19/)

下一轮已核证双代固定操作交接浏览器闭环及两条写请求的响应丢失。写入过程的中断矩阵和当前四网关终验继续按台账推进。 [固定交接与 GWT 同 Root 冷换版](browser-generation-handoff-current.md)
