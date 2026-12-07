# 父项 #8 数据库与协议 · 签收核对稿（2026-12-08，**待你签收**）

只把冻结条件逐条对到证据和**你已经定的范围**，不新增实机证据，不代表签收；写法同 [#3](parent3-signoff-audit-r383.md)。签收后累计才会变（现为 8/12）。

冻结条件原文：“客户旧加密任务库及完整 GUI 数据库备份/恢复；协议 0 在线升级、正式发布的校验和协议 crate、跨组件 joint generations。已通过的是合成 schema9 的真实 PG 备份恢复/当前迁移/rekey，不能重放或替代客户场景。”

你定的范围：12-07——不要求兼容旧中心，不兼容时直接报错（“其他旧实例形态”由此出范围）；R272 的 fail-fast 是预期行为，只写进运维说明；三个候选故障状态都不做。逐项清单见 [R352](scope-lists-r352/README.md)。

| 冻结条件 | 证据 | 状态 |
| --- | --- | --- |
| 客户旧加密任务库 | — | **外部延期**（需客户授权，本版拿不到）；按你的决定，旧中心不兼容直接报错：协议主版本不符的 Agent 被中心以 `PROTOCOL_MISMATCH` 拒绝，同一张证书、主版本相符则接受（[R378](protocol-mismatch-r378/README.md)） |
| 完整 GUI 数据库备份/恢复 | 合成 PostgreSQL 库的 GUI 备份与恢复、默认协议 0 的真实受控切换（[数据库](database-recovery-current.md)）；正式 Docker 中心的任务数据钥、实际浏览器加密备份、在线轮换、同卷恢复 [R173](center-task-key-r173/README.md)；首次配置时数据库地址错只提交一笔、原 TLS UNKNOWN 只有一次 REQUESTED（[R55](console-tls-first-current.md)）；状态卷丢失 [R273](console-volume-loss-r273/README.md)；归档与容量 [GWT 备份容量](gwt-backup-capacity-current.md) | **通过**（合成库；客户场景不重放、不替代——冻结原文的边界照写） |
| 协议 0 在线升级 | [协议 0 的受控切换](legacy-protocol-zero-current.md)；旧协议归档与中心先换 [R174](protocol-lineage-r174/README.md) | 通过 |
| 正式发布的校验和与协议 crate | Git 绑定的 crate 在本地 Cargo 仓、真实 ARM64 中心与 Agent 上经过消费验证（[协议制品](protocol-release-current.md)）；镜像与源码配对（[R300](release-tag-r300/README.md)） | 通过；**对外正式发布 crate 是发布渠道的决定，不是证据缺口**（请确认本版记为不做） |
| 跨组件 joint generations | 中心新旧 × Agent 新旧四格都有实证：中心先换的三阶段 [R174](protocol-lineage-r174/README.md)；Agent 先换再同卷换中心、原加密行与绑定代保持 [R237](protocol-agent-first-r237/README.md)；同卷 PostgreSQL 在正式中心跨镜像换版后保留库身份、管理员、数据钥记录 [R188](docker-console-host-r188/README.md)；Cockpit 原生默认实例与具名实例 [R183](native-console-host-r183/README.md) | **通过**；发行标签之后的新一代每出一版按 R174 的做法补一轮三阶段（写进签收说明） |
| 数据库停机时中心的启动 | 数据库不可达时启动中心以退出码 1 结束、数据库恢复后要再启动一次（[R272](console-pg-outage-r272/README.md)） | 你 12-07 决定为预期行为，已写进[运维说明第 1 节](../../releases/v2026.12.0-yofc/operations-notes-zh.md) |

## 需要你定（签收前）

1. 对外正式发布协议 crate：本版记为“不做（发布渠道未定）”？
2. 签收说明里写“发行标签之后每出一版，按 R174 的做法补一轮三阶段”——可以吗？

## 保留与不做

- 经授权的真实客户旧加密库原件与迁移：外部延期，不计为通过。
- 仓库里 11-28 已删除的 Java 基线中心：没有源码，不做（R352 的建议）。

## 没有做的事

没有新增实机证据，没有重跑任何一轮。
