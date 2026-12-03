# R213/R214 原发布拒绝与多 provider 三代重包

2026-12-03。补父项 #1、#3、#12，关联 #4 的实际配置与业务读回。完整父项仍为 **3/12（#2、#10、#11）**。正式 Core、Agent、Networking、GWT、Deployment、Wires 在 Debian 13.7 ARM64 原生 systemd 容器实装。Agent 先装，使用 `native-nonroot-v1`。R214 的六包逐件核对 265 份实装载荷。[制品与线索](r214/stage.log) · [实装载荷](r214/installed-payloads.log)

## R213 原拒绝

R213 容器 `5f91611a090305efb3cd6c6fa85d5c1ce204605123aa32f98dd7587c17902baf`，Root `1048610:13000788`。正式 REST 为两个独立的 Filesystem Keystore 工厂生成钥和 CSR。先准备第二代并验证加密备份。夹具提前手动停 Main 后，原发布请求返回 `CORE_NOT_ACTIVE`。同 Root 原号读取显示发件端 `INTAKE`、原生发布记录 `NOT_FOUND`，标准活动钥未变化，keyring 缺席。保留原申请、原 Root 和证据，未重发这笔发布，原夹具已正常关机。[首次实际失败](r213/rotate-generation-confirmed.log) · [原号读取](r213/original-publication-read.log) · [停放](r213/original-parked.log)

## 修复与正式制品

Core `5efc69426557af8723e817b09eaa2a15d1902c79` 在直接本机发布同步返回 `CORE_NOT_ACTIVE` 后，核对同号无原生记录才将本次提交结算为签名的 `NOT_ADMITTED`。既有 INTAKE 和可能已有原生记录的调用保持原状态。Core `3fc651dd0dcec6dbc597761f0a1a5ca78e15fd6f` 将 R181 Agent `30d02f5` 的 ARM64 精确二进制摘要加入同一 vendor unit 的配对，检查实装文件与运行进程确实等于初始化身份绑定的那个摘要。[Core 提交](r213/core-revision) · [R181](../deployment-agent-fence-r181/README.md)

Linux sender/Agent 回归 33 项通过，基于本轮真实 JAR 的发布回归 27 项通过。首次组合测试未向发布套件传入构建 JAR 和 JDK，记录为测试环境失败，补齐正式套件参数后通过。JDK 21 构建支持、Core reactor 与 ARM64 Debian 打包各退出 0。正式 Core `6.0.0+api2~git20261203144156.3fc651d-1` 的 SHA-256 为 `37cacf5fb226c90aba467f96587f6f05b65572ec17ed9379d353ee9e4e690660`。[退出码](r213/exit-codes.tsv) · [发布回归](r213/publication-regression.log) · [正式包](r213/core-sha256.txt)

## R214 原 Root 实装

R214 容器 `a10255c7351d2786185a65cea23c1695b4050d259066e665535e49d14f92738d`，Root `1048610:13012803`，无宿主挂载、network none。保留两个不同的逻辑 PID `test.kura.ProviderKeys.r214-a`、`test.kura.ProviderKeys.r214-b`。实际两份 RSA PKCS12 文件和对应 CSR 在首装、第二代发布后、首次口令库重包后、第三代发布及两项重包后均能签名，两个 SPKI 互异且分别保持原摘要。[原 provider](r214/seed-two-providers.log) · [第三代业务](r214/third-key-provider-business.log)

| 条件 | 实测 |
| --- | --- |
| Main 停止时提交直接发布 | 当前正式包返回 `CORE_NOT_ACTIVE`，同一 sender 读为 `NOT_ADMITTED`，原生记录 `NOT_FOUND`，活动钥未变。 |
| 正式第二代发布及授权启动 | 新发布号 `d37c2cfb-a1b8-4ce9-9625-c5c326a4c0c7` 使用原已验证的准备记录，服务实际完成停机发布。独立正式启动授权后，两个原 provider 仍能签名。 |
| 共享 provider 口令库 | 正式操作 `77cba4ac-4be1-404f-bfd7-fa80c64e9079` 把四条记录重包到第二代，精确旧密文作为 root 0400 原件保留。 |
| 正式第三代发布和 provider 重包 | 正式发布号 `04aa2f80-b721-44bc-8372-11a84716cc44` 对应三键环。操作 `e8cff0e8-ccdb-4360-bb26-e228748979f9` 四条记录重包到第三代，原第二代密文归档并与首次重包产物精确匹配。 |
| 实际加密快照 | 在第二代以已装 REST 写入 `1796309178910`。同 Root 正式操作 `17d0a19c-a9a2-4773-ae89-8a5f4ca44db7` 完成第三代重包，旧密文头仍为第二代，当前密文头是第三代。实装 Main 在第三代使用原两份 PKCS12 完成 CSR。 |
| 低权限与停机冷读 | 两次发布与重包期间原 Agent PID 和 InvocationID 保持，UID 非 root、无有效 capability、NNP 1、原授权 READY。最终合法 Main 持内核写者租约、恢复 HTTPS 200。停机后 24 份现用和归档原件全部与停机前摘要一致。 |

[预检拒绝](r214/inactive-main-denial.log) · [第二代](r214/original-preparation-publish.log) · [第二代口令库](r214/provider-rewrap.log) · [第三代](r214/third-key-publication.log) · [第三代口令库](r214/third-key-provider-confirmed.log) · [加密快照](r214/third-key-snapshot-rewrap.log) · [停机冷读](r214/cold-originals.log)

初次快照重包的输入是正式默认写出的明文 XML，worker 拒绝，原号读取 `NOT_FOUND`，拒绝当时该输入字节保持。随后为独立夹具启用正式加密写入模式，既有明文编号在后续运行中转换成加密格式。本轮留有切换前摘要与拒绝原件，缺少该明文文件的旧字节副本；本轮双侧留存结论适用于明确归档的加密快照和口令库。REST 快照写入 200 后观察器误用 `snapshotId` 字段，按真实 `id` 回读已有文件。第三代首次停 Main 过早，正式重包拒绝 `CORE_NOT_STOPPED`；原号无记录且输入摘要一致。待生产 Main 取得写者租约并可服务后正常停机，再用新号正式复验通过。[明文拒绝](r214/plaintext-refusal-proof.log) · [格式切换](r214/final-originals-after-format-switch.log) · [加密原件](r214/encrypted-original-read.log) · [早停原号](r214/third-key-refusal-proof.log)

两个测试容器均正常关机，R190 和 R21 原现场经只读核验保留。清理 76 个已确认无消费者的专用构建 target 目录，目录计量减少 1461916 KiB，宿主可用空间同期增加 269096 KiB；整轮宿主可用空间净减少 2667112 KiB。带登记摘要的制品、构建缓存、原 Root 与未决记录保留。剩余 provider 数据、更多中断和启动模式，以及候选四网关部署按原条件继续。[保护证据](r214/protected-after.txt) · [清理](r214/cleanup.tsv)
