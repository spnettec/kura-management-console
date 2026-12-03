# R234 原代归档与同 Root 实际再次接管

父项 #5/#6，关联 #3/#12。完整通过 **3/12**（#2、#10、#11）。沿 R229 Debian 13 ARM64 原容器 `5fbb47f13ab5`，系统 Root `1048610:13086902`、writer Root `1048610:13089544`、Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。R233 的普通来源审查已进入真实归档和新号激活。[R233](../nm-recommission-r233/README.md) · [现场身份](original-container.log)

## 源码、制品和正式维护

Agent 本地提交 `006a840` 实现已完成写者的原号归档和准备门禁。`6479101` 复用七件原启动引用的组合摘要，旧源配置 inode `13089628` 保持。归档后的启动检查发现仍硬性要求现用防火墙目录，退出 1。`72a5f3f` 修复已核准归档后的空槽准入，随后用实际 systemd 门禁和普通 Main 验证。[配置摘要](profile-fingerprint.log) · [首次门禁](archive-ordinary-boot-gate.log) · [复机结果](ordinary-ready.log)

正式阶段的 320 件源文件对应干净 Git HEAD，ARM64 两包用登记协议和 Java bridge、`native-nonroot-v1` 生成。五项定向回归通过，包括部分归档后的原 inode 续接与拒绝新同名槽。原材料维护号 `aca8d393-16a6-4b8d-a121-4728367ad19b` 和 `d7d46b54-1940-4739-a492-c31d202e451b` 均返回 APPLIED、`unitStarted=false`。最终配对为 `0.1.0~r234.6479101.2.72a5f3f-1`，Debian 顺序与 27 件实装载荷匹配，Core 和 Networking 使用相同已登记包。[源码](source-lineage.log) · [构建](build-arm64.log) · [正式换版](formal-upgrade.log) · [实装](installed-payload.log)

| 当前发行件 | SHA-256 |
| --- | --- |
| Agent ARM64 DEB | `82622417cc02dbbf00bb1263d5df051deacad76920fb7bd293cfbf490526e23a` |
| 同版本观察 DEB | `bd437a3979c5574cf962ef4179483689cf8778a44b6b77e42106a6e880e63f0a` |

## 旧代归档

错误的交还摘要被拒，旧 Root 无变更。正式 `handback-archive` 将 `041a7638-1cc5-4549-a45e-a2bdd69fd662` 的 52 个路径在原文件系统保留，inode、权限和文件摘要匹配，正在运行的普通 Main 与内核规则保持。旧回执再次读回相同内容，原号再次调用归档返回同一完成回执。归档 inode 为 `13100248`，完成回执文件 SHA-256 为 `33d39e2b9596df18e701cd1e954e42cd89e605dfb89fe28b5bbb801dee970b0e`。旧交还回执 SHA-256 保持 `6ff965abc550598146c52ee8319fed2a5f8eefae3f219744bd5d1083c490493e`。[实际归档与拒绝](archive-original.log) · [物理原件](archive-physical-records.log)

## 新号、真实写入及业务连续

正式准备前首次来源探针返回 `INTERNAL`。原普通 Main 54657 无重启，来源就绪后从同一入口复验通过，旧号复用在导出前被拒。新号 `f608aa3f-2eab-4e8a-949f-704e2d9b299a` 获得新模板，完成双围栏、120 条原规则实际换代、策略初始化、六步启动文件发布和普通 Main 切换。新 Main 61565 持有写租约、仅 `CAP_NET_BIND_SERVICE`。正式 native 原号读取返回 `COMMITTED`，实际 broker 返回 `CURRENT_CORE_VERIFIED`。旧号用作现行 broker 审查返回 `CONFLICT`。[新号准备](fresh-owner-prepare-ready.log) · [实际内核与围栏](fresh-owner-fence-and-initialize.log) · [启动及激活](fresh-owner-startup-and-activate.log) · [新旧原号核定](active-generation-validation.log)

旧租约 SHA-256 为 `da1a5409b0aa18ce4295753ab3997e96e4a65f90d1ee3a80e4cdcaa60250de6c`，新租约为 `f45c235515bdd15e2c6495518fa98d914b4fdf3713dcd315d7343547b5a42a00`。原 62 份校验材料保持，原普通参数在新代备份槽核对。发布快照 inode `13094463` 和 NetworkManager 原 PID 3695 保持，原 profile 的 `203.0.113.3/24` 同值。再接管后实收 DHCPACK `192.0.2.110`，双栈 UDP/TCP DNS 四笔均命中原上游。[保留原件](old-and-new-originals.log) · [运行身份](final-runtime.log) · [报文](fresh-owner-packets.log)

## 剩余证据与保留现场

正式 native 入口可读新 `COMMITTED` 与旧交还回执。当前本机 UDS 的通用 handover `original` 在激活后对新旧号均返回 `UNSUPPORTED`，保留这个产品缺口。正式归档的实机中断和真实跨 Linux boot 仍待验。R190 和 R21 的原身份已核对，R21 是唯一运行测试 VM。只清理六个可重建包暂存目录，目录减少 80,872 KiB，清理窗口宿主可用空间增加 80,900 KiB。完整包、源清单和原始状态保留在 `.management-restart-20261201/nm-owner-archive-r234/` 和原 R229 容器。[命令退出码](exit-codes.tsv) · [首轮退出码](initial-exit-codes.tsv) · [保护现场](protected-after.log) · [清理计量](cleanup-space.tsv)

本目录证据可用 `shasum -a 256 -c SHA256SUMS` 核对。
