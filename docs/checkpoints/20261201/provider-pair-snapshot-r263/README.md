# R261–R263 混合 provider 原加密快照的正式重包

父项 #1，关联 #3、#4、#12。PKCS12 和 PKCS#11 软件令牌已完成正式 Core 后继换版和原加密快照重包。恢复后的合法 Main 用两个原私钥分别完成实际 CSR 签名。此前的混合 provider 口令库原子替换中断和同 Root 冷续接沿用 R260 的原件。完整父项仍为 **3/12**。[R260 口令库和冷续接](../provider-mix-rewrap-r260/README.md)

## R261 配对修复与独立现场

Core `9e93c5093e` 为快照守卫登记本轮实际非 root Agent 的正式 ELF SHA-256 `d858bba57513d6a268097c228f703427efb8d6882bf8a5c82c12c32944d7b05b`。Agent 基于 `45cedea44dc0`，版本 `0.1.0~r260.45cedea-1`，ARM64 DEB SHA-256 `7730505ced3c2a4a87244f78b7471ea61415520ebb39b953687016533f968f7b`。先用当前代码编四个受保护 JAR，门禁发现新 Bundle-Version 并拒绝。用已发行前序的 qualifier `20261203213901` 从登记源码重新编译，四份 JAR 与正式前序逐字节一致，独立 Debian 版本保持递增。Core 测试提交 `24a6c2ba7c` 将历史准入测试固定到历史 writer 过渡。定向 Python 回归 39 通过、2 跳过，真实 JAR cohort 28 通过。[六包输入](evidence/input-pins.tsv) · [JAR 比对](evidence/r261-rebuilt-immutable-readers.log) · [定向回归](evidence/r261-core-arm64-reviewed-regression.log) · [cohort](evidence/r261-core-cohort-regression-reviewed.log)

重新启动 R260 时 Docker 根盘的设备号从 `1048735` 变为 `1048742`，inode `13347787` 保持。Root 校验在复制新包或调用 dpkg 前中止。原容器重新停放并冷读原终态。R262 用新身份和独立数据创建，完成本轮全链期间其 Root、machine-id、Linux boot 和 PID 1 世代保持。[R260 拒绝证据](evidence/r261-changed-root-reopen-proof.log) · [原回执冷读](evidence/r261-unchanged-r260-cold.log)

R262 为 Debian 13.7 ARM64，容器 `756552e73f22c1b43da6d1cd6db5a8fa00a5117fc717ac0536079c064cc7ecb8`，Root `1048735:13361986`，Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`，私有 cgroup、network none、无宿主挂载。用保留的六份正式包首装，完成两个工厂的原签名和正式第二代发布 `94064cf1-746f-4d96-9326-c3b43b4744a8`，两种 provider 的公钥摘要在发布前后各自保持。[现场](evidence/r262-scene-create.log) · [发布](evidence/r262-generation-publish.log) · [原 Root](evidence/r262-before-upgrade-root.txt)

## R262 失败与 R263 修复复验

R261 后继经正式 dpkg 解包与配置成功。旧快照 `1796338183893` 进入已装 worker 后返回 `PROVIDER_STORE_AUTHENTICATION_FAILED`。原操作 `0320859f-2d7f-422e-9b76-7d3c9f407851` 读为 `NOT_FOUND`，CLI 退出 1，无派发意图，原 SHA-256 `043adc30d99fc49a0f51cac1938d1481c7718f923b876771fb47171012316a78` 保持。只读探针用实际安装的 JAR 核对到 `SnapshotTool.decode` 的单 `properties` 节点规则。实际快照有 27 个配置带一个子节点，一个空配置省略子节点。这是 Core marshaller 的正常输出。[拒绝和退出码](evidence/r262-actual-snapshot-rewrap.log) · [原号和原件](evidence/r262-rejected-snapshot-originals.log) · [已装 JAR 原因](evidence/r262-rejected-snapshot-worker-cause.log) · [结构计数](evidence/r262-rejected-snapshot-xml-shape.log)

Core `30f5449f35` 允许经鉴权的快照重包读取这个空配置格式，继续拒绝重复的 `properties` 节点。发行提交 `b72be74ee2` 核定唯一方向的旧 worker SHA 到新 SHA 过渡。独立构建的 JAR 仅两个 class 条目变化，其中内部 `Result` 的可执行字节码与原版一致。正式构建清单绑定两份精确前序清单、原 writer protocol、读者和 Main 单元摘要。JDK 21 离线恢复模块全套 84 项通过。[JAR 核定](evidence/r263-worker-directed-transition.tsv) · [发行清单](evidence/r263-official-manifest-check.log) · [回归](evidence/r263-all-offline-recovery-tests.log)

| 正式 Core Debian ARM64、API2 | SHA-256 |
| --- | --- |
| 前序 `6.0.0+api2~git20261203213932.78cd3f2-1` | `6ce9d054d037900e24975d059bdbf863f01b5d862dc0f09fb726196c468ce26f` |
| R261 `6.0.0+api2~git20261203224631.9e93c50-1` | `adabf34f369c1884d3abed453d60afea03ae450666559c7df73e1f8739d26ec3` |
| R263 `6.0.0+api2~git20261203225448.b72be74-1` | `8a029dc64d16192916eb00c934730c3b4d7b4d51fc7258d64be405f6576ce9a3` |

第二个升序 Core 在 R262 同一 Root 正式解包和配置，退出均为 0，`dpkg --audit` 为空，已装 worker 与正式包内 SHA-256 `81ed79443138958b8363193f35877ff4c68783f996780be90e9d9c4ac4afeaf7` 一致。以新操作号 `04f253ef-3f4d-4101-8495-f57193beef30` 走正式快照入口，两次结果相同，均为 `SUCCEEDED`。原快照归档为 root 0400，当前密文使用第二代活动键。口令库当前 inode 和摘要保持。Agent 在两次 Core 换版之间及重包期间的 PID 2715 与 InvocationID 保持。[解包](evidence/r262-r263-core-unpack.log) · [配置](evidence/r262-r263-core-configure.log) · [已装身份](evidence/r262-r263-installed-identity.log) · [正式重包](evidence/r262-r263-snapshot-rewrap.log)

合法 Main 由 systemd 启动，JDK 21 PID 8279 持写者租约并服务 HTTPS 443，独立恢复端 9443 返回 200。两个原 provider 经正式 REST 各完成 CSR 签名，三阶段六份公开 CSR 逐一校验，文件 keystore 原 inode 与摘要保持。Main 实际装入 Core 的脚本 provider。六基础包共核 265 份 JAR、ELF 和运行 helper，再核对当前 Core 的代际入口及清单共 267 件。正常停机后冷读核对原密文、当前密文、原口令库、签名终态及现场身份。[合法 Main](evidence/r262-legal-main.log) · [原业务](evidence/r262-preserved-provider-use.log) · [公开签名](evidence/public-verification.log) · [载荷](evidence/r262-r263-checked-payloads.log) · [停机冷读](evidence/r262-cold-snapshot-proofs.log)

## 保留与后续

R190、R21 的已记录身份相符，R208 保持停放，R229 原进程保持。R21 为唯一运行的测试 VM。本轮使用独立系统容器。保留正式制品、原现场、证据与两个隔离源码 worktree。只删除两个 worktree 中已核无消费者的 Maven 中间 `target/`，目录合计减少 2,501,720 KiB，清理窗口宿主可用空间增加 487,140 KiB。[保护核对](evidence/r262-protected-after.log) · [停放与进程](evidence/r262-other-protected-state) · [测试 VM](evidence/r262-after-orb) · [清理](evidence/r263-build-output-cleanup.json)

父项 #1 继续按原台账核证剩余 provider 业务数据、其他中断边界和启动模式。混合场景使用 SoftHSM 和同一 Linux boot。R21 原 UNKNOWN 继续沿原编号与围栏保留。命令退出码及完整制品均按 R261、R262、R263 留存，登记根目录为工作空间内的 `.management-restart-20261201/`。[R261 退出码](evidence/r261-exit-codes.tsv) · [R262 退出码](evidence/r262-exit-codes.tsv) · [R263 构建退出码](evidence/r263-exit-codes.tsv)

使用 `shasum -a 256 -c SHA256SUMS` 冷核本目录。
