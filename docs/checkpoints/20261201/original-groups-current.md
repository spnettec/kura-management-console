# 父项 #4 原 14 组逐项证据索引

编号与边界取自 [2026-11-08 保留的逐项原文](../../reviews/rollback-preflight-20261108.md) 和 [交付分组](../../management-delivery-status-20261108.md)。下表列出已能定位的证据及其覆盖界限。历史已通过的一次性操作沿用原结论。七个上游 API2 提交和配置包版本配对分别见 [R62](api-wiring-r62/README.md) 与 [R61](config-api-r61/README.md)。

| 原组 | 当前可核证的部分 | 原要求中仍需核证的部分 |
| --- | --- | --- |
| 1 云、Camel 与受限服务生命周期 | [Camel 实际端点](camel-cloud-endpoint-current.md)、[provider](camel-cloud-provider-current.md) | 英文 Linux 编辑、更多受限栈和失败恢复 |
| 2 截止时间、回滚预检与并发边界 | [R66 回滚预检及实装成功](rollback-owner-r66/README.md)、 [配置与操作回执运行测试](config-api-r61/README.md)、[直接写入冲突](direct-cm-r63/README.md) | 任意 SCC、外部所有者、文件及部分写入的并发与耗时边界 |
| 3 双语 provider 交互 | [实装 GWT 下载失败反馈](wires-download-error-current.md) | 各 provider 的双语成功、失败和确认后回读 |
| 4 配置完整值与类型 | [现行配置测试](config-api-r61/README.md)包含密码更新、回滚等场景 | 各 provider 的归一化、容器和空值、增加及移除字段 |
| 5 专用编辑入口和依赖 | [Wires 实装导出](wires-download-error-current.md)、[通道数值精度](api-wiring-r62/README.md) | 云、Driver、Asset、通道、CSV 导入克隆以及端口的完整编辑路径 |
| 6 延迟及动态工厂、PID 调用者 | [配置场景和工厂](config-api-r61/README.md) | 12 个生产工厂逐一映射，动态业务健康与 PID 过滤调用者 |
| 7 直接 CM、非 DS、审计与版本准入 | [R64 直接写入来源与会话事件修复](config-audit-r64/README.md)、 [直接写入冲突及程序化注册更替](direct-cm-r63/README.md)、[历史配置客户端配对](config-api-r61/README.md)、[R149 三版正式载荷的 OSGi 最低导入、换代与冷启](config-api-floor-r149/README.md)、[R152 具名计划审计、UNKNOWN 与 GWT 会话](recorded-plan-audit-r152/README.md) | 未注册 writer 的授权归属、其他入口、正式 Main 浏览器和混版整机门禁 |
| 8 UNKNOWN、回执及业务恢复 | [R61 实际回执服务](config-api-r61/README.md)，历史 [创建与删除恢复](../../management-delivery-status-20261108.md) | 按原业务类型核对迟到、丢回复、部分写入和冷启动后的业务结果 |
| 9 空、部分与不一致 CM 恢复 | [原生冷恢复界面](native-cold-recovery-ui-current.md)、[原钥恢复](key-generation-original-restore.md) | 全空 Core 活动快照、外部 PID、部分或矛盾 CM 的各项策略 |
| 10 NM、NAT 及其他 writer | [三 Debian 网关](current-release-e2e-r37.md)取得实际网络读回 | 自动 NAT、多写入方接管、退役与安装 profile 的矩阵 |
| 11 中心加密防火墙与双语远程编辑 | [历史加密任务实证](../../management-delivery-status-20261108.md)、[当前远程部署](current-release-e2e-r37.md) | 当前候选的完整双语编辑、受影响的管理通道与查询结算 |
| 12 确认态早启、安装升级与交接 | [同 Root 后继升级](core-cold-successor-r39.md)、[启动交接](browser-generation-handoff-current.md) | confirmed-only 早启、Core 引导与实际所有者接管的连续证据 |
| 13 一致备份、轮换、迁移与发行 | [数据库恢复](database-recovery-current.md)、[归档与容量](gwt-backup-capacity-current.md) | 数据库、制品、钥匙、日志和浏览器状态的同一恢复点及正式发行 |
| 14 历史证据边界 | [原始未确定的 CONFLICT holder 记录](../../reviews/rollback-preflight-20261108.md) | 原 holder 身份缺少原跟踪，沿用证据缺口；不重放旧操作推定身份 |

完整父项继续按原 12 项计数。此表用于选择下一次验收，组内的局部证据不能推导整组通过。
