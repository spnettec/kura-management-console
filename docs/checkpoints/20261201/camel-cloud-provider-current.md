# 父项 #4、#11、#12 Camel 云工厂与冷续配

2026-12-01 从 Camel `c122e2a` 正式升级至 `89b93a37178f2c4970b33b4b69d2c6b9c4d55e11`。此次补全上游 `bad6105` 的反向 Camel 云服务、工厂发现及默认组件解析。父项累计 **1/12**，已通过 #2 单网关方案 A。 [Git 和工具链](camel-provider-r18/lineage.txt)

## 源码与制品

- 现有工厂实例以相同 OSGi service ID 提供 CloudEndpoint 和 CloudConnectionManager。工厂按真实注册服务列举逻辑 PID。现有 CamelCloudService 继续供旧调用使用。默认 Kura Cloud 组件有旧 CloudService 时仍使用它，在它缺席时使用 CloudEndpoint。
- 新旧订阅在同一个 Camel 目标上共用一条消费路由，独立移除监听器，最后一个订阅解除时撤回路由。默认端点使用 Camel 4.22.1 已发行的 SEDA，兼容已配置的自定义目标。
- JDK 21.0.13.1、Maven 3.10.2 从干净的 detached checkout 使用独立 Maven 缓存。正式 `clean install` 通过 Camel 61 项、云工厂 8 项。三个 Camel JAR 在 Maven 缓存、DEB 与实际安装路径的 SHA-256 分别一致。Core 提供 `kura-core-osgi-api2`，Camel 预依赖这一虚包，官方 `dpkg --compare-versions` 确认后继包排序更高。 [测试](camel-provider-r18/test-summary.txt) · [DEB 元数据](camel-provider-r18/package-inspection.txt) · [JAR 摘要](camel-provider-r18/package-load.sha256)

| 正式包 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| Core | `6.0.0+api2~git20261201083439.91e68da-1` | `3ff2a8e6032e1ae0d93245dee01bca3e2bba15b656f120026d6003b2934dc2ca` |
| Cloud | `3.0.0+api2~git20261201031907.0f42bd4-1` | `632b3cfde34309b574253b158c3b167b97de3171e6d289e4ecf2583efe750372` |
| 起点 Camel | `1.0.0+api2~git20261201084728.c122e2a-1` | `2fe8793d8b726537eca67f2534f2ccff8123a684ace606675260c227d7c5a392` |
| 后继 Camel | `1.0.0+api2~git20261201090601.89b93a3-1` | `7dfb8c48400a23f2e7c74d1ad0be54d0acc893362d2c95acc8443270e40c024f` |

## Debian ARM64 同 Root 验收

1. 新隔离 OrbStack `yofc-camel-provider-r18-20261201`，ID `01M8RD2JV0VT58RM9GGJQWSNNH`，Debian 13 ARM64，Root `86:257`。使用起点配对包，经真实 HTTPS 配置 API 创建独立 `r18-seeded-provider-20261201`，读回原 XML 和实际 factory PID 后正常停止 Kura。记录原加密快照及 HTTPS 证书 SHA-256。 [VM 身份](camel-provider-r18/vm-identification.json) · [配置和旧 Main](camel-provider-r18/baseline.json)
2. 正式解包到 `iU`。首次正常关机冷启后，已启用的 Core 在初次采样后启动。下一步前置检查发现 Main PID 891，续配在调用 dpkg 前拒绝。原快照哈希一致。将本轮测试机的 Core 正常停止并临时关闭自启，再次冷启至 `multi-user.target`，核对同 ID、同 Root、同 machine-id 哈希、原 `iU` 和 MainPID 0。 [解包](camel-provider-r18/native-unpack.log) · [首次冷启](camel-provider-r18/native-cold.log) · [重验](camel-provider-r18/native-cold-retry.log)
3. 同一事务通过 `dpkg --configure kura-camel` 一次续配并回到 `ii`，三包实际状态为 `ii`，`dpkg --audit` 为空。Core READY 文件及摘要已采集。实际 Main 为 Java PID 976、UID 995、`CapEff=0x400`、`NoNewPrivs=1`。运行后仍读到原快照 SHA-256 与原 HTTPS 证书。 [续配](camel-provider-r18/native-configure.log) · [实装](camel-provider-r18/native-readback.txt)
4. 真实 OSGi 以原逻辑 PID 注册 `DefaultCamelCloudService`。测试通过两个原生监听器和一个旧 CloudClient 在同一条 SEDA 路由双向收发，核对实际负载、应用主题、QoS、保留和控制属性。移除其中两个监听器后，留下的监听器只收到一次。最后注销时路由撤回。
5. 第二个独立 PID 经工厂版本门禁创建，重复创建返回 CONFLICT。只改名称时服务 ID 保持 `195`，XML 变更后旧上下文停止，新服务 ID 为 `196`。按读回的版本删除后，三个接口均撤回，原逻辑 PID 的 service ID `169` 保持。 [真实 provider 结果](camel-provider-r18/native-readback.txt)

## 失败、现场保留和下一步

首次测试仍检查旧消费队列和清理实现，已按实际共享路由和资源释放更新。随后 68 项测试通过，测试生命周期在 jdeb 打包阶段因 reactor 尚未产出 JAR 退出。第一次 `clean install` 退出 0，Git 的 macOS 沙箱告警污染 Debian 版本，同一提交在正常主机权限下离线复建后通过。正式续配后的即时 Main 观测脚本退出 1，随后只读实查确认合法 Main 和完整 provider 回执。 [命令退出码](camel-provider-r18/exit-codes.tsv)

本机正常冷启时，独立 `kura-key-recovery.service` 退出 2，只记录通用的“cold recovery unavailable”。现场和日志已保留。后继 Core 已复核到 OrbStack 的全局凭据设置，并在独立 Root 通过正式包验证原钥冷恢复。 [恢复单元输出](camel-provider-r18/native-key-recovery-observed.log) · [后继包实证](orbstack-cold-recovery-current.md)

正常停止 Kura，将已核验的临时探针移出加载路径，恢复原 Core 自启配置并停放 VM。只清理能从保留发行包和探针源码重建的临时解包与编译目录，共减少 30,864 KiB，同次宿主可用空间变化 0 KiB。原始包、隔离缓存和控制脚本保存在本轮目录。 [停放](camel-provider-r18/native-parked.log) · [空间测量](camel-provider-r18/disk-cleanup.tsv) · [本机原件](../../../../.management-restart-20261201/camel-provider-r18/)
