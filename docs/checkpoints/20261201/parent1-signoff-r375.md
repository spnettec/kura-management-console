# 父项 #1 完整密钥生命周期 · 按用户核定的范围签收（2026-12-07）

范围由用户两次决定核定：**“全部 provider”与“其他中断和启动模式”**按 [R349](scope-lists-r349/README.md) 的清单（发行 Core 的密钥库工厂只有文件型与 PKCS#11 两个；中断点以已实测的替换中断、冷续、发布中断为限）；**标签前的重包证据**用户 2026-12-07 决定“接受，记录即可”（R358 记录过：那批原件所在的 `.management-close-20261116/` 已不在本机，接受即以台账文字为准）。本文件只把冻结条件逐条对到证据，不新增实机证据。签收后累计 **8/12**（#1、#2、#5、#6、#7、#10、#11、#12）。

冻结条件原文：“Root 可恢复轮换事务、原意图/回执及 UNKNOWN 门禁；原/新代双侧持久保留；多代加密备份与严格原钥恢复；安全的停机/启动交接；全部 provider 数据盘点、逐项原子重加密、原文件保留、重启核对和 GUI 下载/核对/确认。”

| 冻结条件 | 证据 | 状态 |
| --- | --- | --- |
| Root 可恢复轮换事务、原意图/回执及 UNKNOWN 门禁 | Root 轮换事务与 UNKNOWN 门禁（审计行 #1 已验收栏）；[R189](original-fences-r189/README.md) 原 R21 的原包、原 boot、锁、签名回执及已写前缀经只读核对保持 | 通过 |
| 原/新代双侧持久保留 | [R260](provider-mix-rewrap-r260/README.md) 两侧原密文及两种原私钥签名；[R261–R263](provider-pair-snapshot-r263/README.md) 保留原密文并恢复合法 Main 和签名；[R213/R214](cohort-rewrap-r214/README.md) 双侧历史与第三代加密快照 | 通过（标签前证据，用户接受） |
| 多代加密备份与严格原钥恢复 | 实装双代加密备份与严格原钥恢复（[冷恢复](orbstack-cold-recovery-current.md)）；[R217/R218](network-key-recovery-r218/README.md) 缺钥时 PID 1 自动重试及单钥正式恢复缺原号启动授权，实际原号恢复、独立启动、原加密快照回读及关闭 | 通过（标签前证据，用户接受） |
| 安全的停机/启动交接 | [发布续接](interrupted-generation-publication-current.md)、[授权续期](fixed-handoff-authority-current.md)：正式发布和启动交接、原号到期续期、部分发布续接 | 通过（标签前证据，用户接受） |
| 全部 provider 数据盘点、逐项原子重加密、原文件保留、重启核对 | [R349](scope-lists-r349/README.md) 清单：文件型 `FilesystemKeystoreServiceImpl` 与 PKCS#11 `PKCS11KeystoreServiceImpl` 两个工厂。逐项重包：PKCS12 两个实际工厂共享口令库（[R213/R214](cohort-rewrap-r214/README.md)）；混合 PKCS12 + PKCS#11 软件令牌的原子替换、中断与同 Root 冷续（[R260–R263](provider-mix-rewrap-r260/README.md)） | 通过（按核定范围；标签前证据，用户接受） |
| GUI 下载/核对/确认 | 实装双代加密备份与严格原钥恢复（[冷恢复](orbstack-cold-recovery-current.md)）；界面流程随上列各轮 | 通过（标签前证据，用户接受） |

## 保留与不做

- **R21 原 UNKNOWN**（`yofc-publication-r21-20261201`）继续按 Root、boot 和原围栏保护，没有被绕过，也不在本签收里主张通过。
- “其他中断和启动模式”不扩展到任意中断点：只计替换中断、冷续、发布中断三类已实测的点。
- 标签前证据的原件不在本机，按用户决定接受台账记录；这不是“可冷读复核”。

## 没有做的事

没有新增实机证据，没有重跑任何一轮。
