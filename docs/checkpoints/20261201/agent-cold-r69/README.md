# R69 已初始化 Agent 跨六组件 Core 冷升级

父项 #3、#4、#12 增量。R68 的 Agent 在冷升级后初始化，本轮改在升级前正式初始化并授权 Kura peer、登记 reader 及远程开关。三项授权返回 READY。新建 Debian 13 ARM64 OrbStack 实例 01M8SVHK5WMH2PN0PZ59GF7SNX，Root 153:257。先装 Agent，再装 Core 和四个 sibling。复用 R65/R67 Core、R65 sibling 与 native-nonroot-v1 Agent，逐包复算 SHA-256 并核对来源提交与桥加载器。安装态复验六份包、37 件选定载荷。原实例已正常关机。[制品](cohort.tsv) · [命令退出码](exit-codes.tsv)

升级前，正式 Java Main 通过 OSGi 服务 org.eclipse.kura.management.bridge 读取远程关闭、未绑定和修订号。原机解包到 iU，停机后在新的 boot、原 Root 上续配；捕获围栏和原操作 3a74eef5-2736-415c-a932-fe2567e0e925 的 READY、configured 签名核验成功。升级后桥读到同一修订号。Agent 单元仍启用、活动，UID 500、无有效能力、NoNewPrivs=1。逐项校验原身份、初始化回执、运行配置、连续性记录、计划密钥与数据库 inode。实际 Wires provider 从 VERBOSE 恢复至快照 1796164168330 的 QUIET，回滚事件一条。[升级前](baseline-provider.log) · [冷续配](cold.txt) · [升级后](successor-provider.log)

后继机再次通过本机 UDS 调用 agent.status 与 remote.status，按运行、停止、重启 Core 的顺序，kuraAvailable 依次为 true、false、true。Agent PID 三次均为 3405，始终可用；远程关闭、未绑定、修订号保持。最终再次核对原快照、密钥及 Agent 资料。[本机通道](service-cycle.log) · [实装载荷](installed.log) · [清理](cleanup.txt)

本次覆盖未绑定网关的本机通道。已绑定场景继续按正式中心登记、原身份和匹配证书核验。父项仍为 3/12，下一项按 #9 的原授权中断及同号图形化补全推进。
