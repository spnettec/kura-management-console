# 父项 #4 原 14 组逐项证据索引

编号与边界取自 [2026-11-08 保留的逐项原文](../../reviews/rollback-preflight-20261108.md) 和 [交付分组](../../management-delivery-status-20261108.md)。下表列出已能定位的证据及其覆盖界限。历史已通过的一次性操作沿用原结论。R184 逐条对照冻结的原范围与实机、系统容器、独立 Equinox 及声明清单的证据范围。旧版按降低粒度签收的记录保留，当前仍按逐条行为验收。七个上游 API2 提交和配置包版本配对分别见 [R62](api-wiring-r62/README.md) 与 [R61](config-api-r61/README.md)。R184 核对这些 API2 源路径至当前提交的差异，另行记录实际安装和 OPC UA 的联验。[API2 对照](asset-csv-r184/api2-source-scope.tsv)

| 原组 | 当前可核证的部分 | 原要求中仍需核证的部分 |
| --- | --- | --- |
| 1 云、Camel 与受限服务生命周期 | [Camel 实际端点](camel-cloud-endpoint-current.md)、[provider](camel-cloud-provider-current.md) [英文原 GWT restricted SSL 与 Raw 成员回读](../../reviews/cloud-stack-readback-20261108.md) 已在历史完整 IDEA 单独验证。 | 英文 Linux 编辑、更多受限栈和失败恢复 |
| 2 截止时间、回滚预检与并发边界 | [R66 回滚预检及实装成功](rollback-owner-r66/README.md)、 [配置与操作回执运行测试](config-api-r61/README.md)、[直接写入冲突](direct-cm-r63/README.md) | 任意 SCC、外部所有者、文件及部分写入的并发与耗时边界 |
| 3 双语 provider 交互 | [实装 GWT 下载失败反馈](wires-download-error-current.md)、[R175 同一 OPC UA Asset 的英文和中文读回](asset-ui-r175/README.md) [R184](asset-csv-r184/README.md) 正式 GWT 同 Root 对错误 CSV 以中文和英文显示同一记录号。 | 各 provider 的其余双语成功、失败和确认后回读 |
| 4 配置完整值与类型 | [现行配置测试](config-api-r61/README.md)包含密码更新、回滚等场景。[R168](factory-lifecycle-r168/README.md) 留有 MQTT 类型错误实际到达 provider 的原件。[R169](factory-types-r169/README.md) 实装修复后，按静态 metatype 在同批计划派发前拒绝错误类型，原号和快照读回通过。 [R184](asset-csv-r184/README.md) 错误类型未拉取暂存或派发更新，随后正确通道导入通过。 | 各 provider 的归一化、容器和空值、增加及移除字段及其余入口的值约束。 |
| 5 专用编辑入口和依赖 | [Wires 实装导出](wires-download-error-current.md)、[通道数值精度](api-wiring-r62/README.md)、[真实 WireAsset、OPC UA 读写和句柄关闭](wire-asset-prepared-r148/README.md)。实装 GWT 创建 OPC UA Driver 与 Asset，配置端口、CSV 导入导出、拒绝错误类型、真实节点读写和同 Root 重启回读。[R175](asset-ui-r175/README.md) [R184](asset-csv-r184/README.md) 实装补错类型中文与英文提示、无派发、修正导入、导出和同 Root 业务读回。 | 云与其余 provider 的专用编辑路径、CSV 克隆和其余依赖组合 |
| 6 延迟及动态工厂、PID 调用者 | [历史 H2 首次消费](../../reviews/gwt-delayed-factory-20261107.md)、[R168 当前七包的 8 项声明及 MQTT 实际消费](factory-lifecycle-r168/README.md)。MQTT 在测试调用前已被 Core 的消费方激活，实际投递和 Main 冷启后重连均通过。 | 原 12 项逐一对证。当前七包和源树扫描范围各自有限。动态业务健康、剩余 provider 和 PID 过滤调用者待验。 |
| 7 直接 CM、非 DS、审计与版本准入 | [R64 直接写入来源与会话事件修复](config-audit-r64/README.md)、 [直接写入冲突及程序化注册更替](direct-cm-r63/README.md)、[历史配置客户端配对](config-api-r61/README.md)、[R149 三版正式载荷的 OSGi 最低导入、换代与冷启](config-api-floor-r149/README.md)、[R152 具名计划审计、UNKNOWN 与 GWT 会话](recorded-plan-audit-r152/README.md) | 未注册 writer 的授权归属、其他入口、正式 Main 浏览器和混版整机门禁 |
| 8 UNKNOWN、回执及业务恢复 | [R61 实际回执服务](config-api-r61/README.md)，历史 [创建与删除恢复](../../management-delivery-status-20261108.md) | 按原业务类型核对迟到、丢回复、部分写入和冷启动后的业务结果 |
| 9 空、部分与不一致 CM 恢复 | [原生冷恢复界面](native-cold-recovery-ui-current.md)、[原钥恢复](key-generation-original-restore.md) [R177 的 SQLCipher 业务连续](r017-sqlcipher-r177/README.md)覆盖已装加密库在原 Root 的选定子项。 | 全空 Core 活动快照、外部 PID、部分或矛盾 CM 的各项策略 |
| 10 NM、NAT 及其他 writer | [三 Debian 网关](current-release-e2e-r37.md)取得实际网络读回。[R116](nm-native-startup-r116/README.md) 实际接管、原号确认回滚与到期恢复。[R128](nm-native-nat-r128/README.md) 实测自动 NAT 在主备 WAN 与冷启保持。 [R130](nm-native-retirement-r130/README.md)已实证正式退役、跨冷启历史及保留 NM 配置。 | 退役后实际逆向派发、恢复及再次接管和剩余多写入方、安装 profile 矩阵。 |
| 11 中心加密防火墙与双语远程编辑 | [历史加密任务实证](../../management-delivery-status-20261108.md)、[当前远程部署](current-release-e2e-r37.md) | 当前候选的完整双语编辑、受影响的管理通道与查询结算 |
| 12 确认态早启、安装升级与交接 | [同 Root 后继升级](core-cold-successor-r39.md)、[启动交接](browser-generation-handoff-current.md)、[R122 已确认 NM 状态跨启动和后继正式写入](nm-native-cold-r122/README.md)、[R158 六包冷续配后的合法 Main](main-cold-r158/README.md) [R179](enrolled-companion-r179/README.md)已绑定网关保持同证书和配对后的合法 Main。[R181](deployment-agent-fence-r181/README.md)补 Deployment 维护门禁下非 root Agent 冷启。 | 其余 confirmed-only 模式、写者交还及独立 VM 的剩余引导矩阵。 |
| 13 一致备份、轮换、迁移与发行 | [数据库恢复](database-recovery-current.md)、[归档与容量](gwt-backup-capacity-current.md) [R173](center-task-key-r173/README.md)已实装实际 Docker 中心的任务数据钥备份、轮换及同卷恢复。 | 数据库、制品、钥匙、日志和浏览器状态的同一恢复点及正式发行 |
| 14 历史证据边界 | [原始未确定的 CONFLICT holder 记录](../../reviews/rollback-preflight-20261108.md) | 原 holder 身份缺少原跟踪，按原第 14 组保留为历史证据缺口。不重放旧操作推定身份 |

完整父项继续按原 12 项计数。此表用于选择下一次验收，组内的局部证据不能推导整组通过。
