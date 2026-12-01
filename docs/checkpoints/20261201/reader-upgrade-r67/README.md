# R67 配置 reader 正式发行绑定与同 Root 冷升级

父项 #1、#3、#4、#12 增量。R65 到 R66 的配置服务 JAR 逐成员比较，唯一变化为 ConfigurationServiceImpl.class，源提交 7d45437245 仅限制未登记的自配置元数据读取。旧打包入口用原 R65 清单绑定 R66 时退出 1。Core 4322e80bbd 为这对已审查摘要登记正向转换，同时要求运行与冷恢复目录两份 JAR 完整配对，继续校验调用方实际提供的整个前代清单。28 项打包测试通过，含反向、单侧漂移及未知摘要。正式 Maven 在 JDK 21、隔离缓存、固定 qualifier 202612010833 下构建 Core 配置/恢复 reactor 与 Debian 发行包。后继绑定 R65、R66 两份真实清单，720 条安装载荷与 R66 比较，仅 manifest.json 内容变化。[制品摘要](artifacts.sha256) · [载荷差异](package-delta.tsv) · [测试](cohort-tests.txt)

新 Debian 13 ARM64 隔离 OrbStack Root 151:257。APT 首装 R65，经合法 Main 的配置服务创建原快照 1796162899369，读得 19 个组件。候选 Debian 版本正向，解包后状态 iU，维护号 16d6e057-2d71-4ada-8356-09a51d2aad8f。核定 VM 完全停止后启动同一实例，Root、machine 身份及保留目录不变，boot 已更换。核对原维护记录与捕获/载荷围栏的摘要，然后只执行一次 dpkg --configure kura-core。原号的 READY 和 configured 均通过 HMAC 核验，并链接到原安装记录。最终 ii，dpkg audit 空。[前代 provider](baseline-provider.txt) · [冷续配回执](cold-receipts.txt)

后继正式 Main 读取原 ID 的快照，19 个组件的 PID 集合摘要保持，对原 ID 实际回滚并收到一条会话事件。回滚之后再次核对原快照完整字节、原密钥与预配记录、原测试回执和 API 载荷。实际配置服务来自安装目录，JDK 21、UID 995、NNP 1、能力 0x400、FD9 写租约，NetworkManager 活动。[后继实际回读](successor-provider.txt) · [最终数据连续性](final-readback.txt)

原件保存在独立目录 .management-restart-20261201/reader-upgrade-r67。本轮为独立 Core 单机从 R65 到 R67 的冷升级，R66 清单已入包但没有在此 VM 执行第二条升级。完整父项仍为 3/12。其余六组件和 provider 对应的中断矩阵、最终发行组合仍按原台账推进。测试 VM 核对 ID 后停放。清除 1014 个经 lsof 与原缓存逐件 SHA 核对的独立缓存副本，目录减少 134376 KiB，同期宿主可用空间减少 3380 KiB。[停放](parking.txt) · [退出码](exit-codes.tsv) · [磁盘计量](cleanup.tsv)
