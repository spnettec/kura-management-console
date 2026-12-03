# R231 · 原号写入权交还计划通过审查与持久登记

父项 #5/#12 补证，关联 #3/#6。完整 **3/12**（#2、#10、#11）。沿 R230 真实发布回执接通正式交还计划入口，并在原 R229 启动代通过审查、带摘要登记及同号读回。[R230 真实发布](../nm-handback-r230/README.md) · [本轮命令退出码](exit-codes.tsv)

## 正式包及失败修复

Agent `bebea8931a8835299a9f5ffb30f1c1dcc6394e57` 从已发布快照、退役与逆向证据、已确认 NM 来源以及原启动文件生成交还计划。首次 ARM64 实装拒绝审查，错误发生在验证原 JVM 关联时，未产生准备回执。R229 实际使用普通 Main 的 `startup-old-jvm` 回执，计划中的另一个历史关联字段为空。实查原回执绑定 Main 4390、原启动计划与角色摘要，且完成回执已确认。修复 `b75dc63` 校验两类正式关联的回执、原停机及完成证据，保留状态和文件精确核定。[首次失败](original-release-plan.log) · [启动证据](startup-history-diagnosis.log) · [拒绝后原件状态](refused-original-state.log)

以 Rust 1.95、发布的协议 crate、原 Java bridge 和 `native-nonroot-v1` 正式构建，前一提交的 20 项回归通过，最终提交的 3 项专项通过。覆盖错误摘要、原计划禁止覆盖、错误标识及同字节异 inode 替换。首轮编译缺少一处现有 `BoundFile` 的布局初始化，补齐后按正式源清单重打。[编译诊断](arm64-tests.log) · [前版正式构建](build-arm64.log) · [最终正式构建](build-corrected-arm64.log)

原材料维护号 `f8376a72-d515-40e8-a09a-eb1a955af444` 和 `92033a4d-b168-4add-9eba-966c6ed6bc58` 均达 APPLIED，包处理期间 `unitStarted=false`。最终 Agent 与观察包同为 `0.1.0~r231.bebea89.2.b75dc63-1`。核对 Debian 版本递增、配对依赖和 21 件实装载荷。6 件文档按来宾既有 dpkg 排除规则处理。Core 与 Networking 继续使用原 API2 配对制品。[两代制品](artifacts.tsv) · [最终制品 SHA-256](corrected-artifacts.tsv) · [最终换版](upgrade-corrected-original.log) · [实装载荷](installed-payload.log)

## 原号审查和登记结果

原接管号 `041a7638-1cc5-4549-a45e-a2bdd69fd662`，原 NM 事务 `a55b5ad7-5a3f-467a-b2cc-6fc0bef6b8c6`，原 Core 恢复号 `rec-7679553b-064a-4c82-b2fc-27ded642e41a`。完整核对 Core 发布的 intent、ready、receipt、当前最高快照 `snapshot_1796320286122.xml` 及原目录清单。核定普通参数原件 inode `13089044` 和五处安装文件与保留位置，其中包括系统和框架的两对围栏及 Agent 生成的 JVM 参数。[原号实测](prepared-original-release.log)

错误恢复号和错误审查摘要均被拒绝。按正式审查摘要 `00da3f973f75e63bbf8a3bc097fe91392022815dbae4abfa026483e59d95c353` 登记后，同号读回相同 `NM_HANDBACK_RELEASE_PREPARED`。计划 inode `13097200`，SHA-256 `4711d125dac3f8a3757d770363235983b1a58807a6cab5b1fa3e8bb72972c8be`。核对 40 件原静态材料、现场规则和五处文件 inode 保持，Core 启动条件仍按原退役围栏拒绝普通 Main。计划准备回执的 `ownerGrant=false`、`kernelEffect=false` 保持。[命令与计划](prepared-original-release.log) · [原件](retained-originals.log) · [启动门禁](prepared-boot-boundary.log)

## 剩余范围和保留现场

下一段需沿原计划正式交还写入权，恢复普通启动参数并保留原围栏原件。实际内核同时保留旧 `ip nat/postrouting-kura` 和已归档的 Agent `inet yofc_nm`，切换需处理已核定的 Agent 表并保护原 Kura 规则。合法普通 Main、再次接管和真实跨 Linux boot 仍待验。[实际 NAT 规则](original-nat-boundary.log)

R229 继续保持系统 Root `1048610:13086902`、writer Root `1048610:13089544` 与 boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。Core MainPID 0，NetworkManager、DHCP 和 BIND PID 保持，非 root Agent 常驻。R190 和 R21 已核对原身份，未增开测试 VM。仅清理四个确认无消费者且可从包重建的出品暂存目录，目录减少 53,528 KiB，清理窗口宿主可用空间增加 53,548 KiB。包和原始记录保存在 `.management-restart-20261201/nm-handback-release-r231/`。[状态](final-runtime.log) · [保护现场](protected-after.log) · [清理计量](cleanup-space.tsv)

可用 `shasum -a 256 -c SHA256SUMS` 核对本目录去敏材料。
