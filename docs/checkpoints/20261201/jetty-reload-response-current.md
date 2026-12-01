# 父项 #4、#12 Jetty 连接器重建保留 REST 响应

2026-12-01 修复正式 Kura HTTPS 配置更新在连接器重建时丢失响应的问题，完成原端口返回状态、独立 REST 允许列表及同 Root 冷启核证。父项累计 **1/12**。

## 源码与制品

Core 本地 `91e68da558b4b976bcb9219e85f09d561bff6101`，基线 `fb6cf875e9713cf453ae9dd0595aa9be4fbeb197`。Jetty 在停止旧服务器时关闭监听，由 GracefulHandler 保留在途请求和响应，5 秒为排空上限。

JUnit 首次观察用例未区分旧实现。修正为单次、无自动重试的 TLS 请求，在旧监听关闭后仍暂缓写出响应，旧连接提前结束并使基线回归用例退出 1。候选同用例通过，已提交版本完整 Jetty 管理测试 **16/16**。 [基线与候选测试](jetty-r16/test-summary.txt)

JDK 21.0.13.1、Maven 3.10.2，独立 Maven 缓存，同一干净 Git checkout 依次运行 build-support、Core reactor 和 distrib ARM64 配置。正式 Core `6.0.0+api2~git20261201083439.91e68da-1`，SHA-256 `3ff2a8e6032e1ae0d93245dee01bca3e2bba15b656f120026d6003b2934dc2ca`。Debian 版本顺序高于 `fb6cf87-1` 候选。Jetty Manager JAR 在源码输出、隔离缓存、deb 和安装载荷一致，SHA-256 为 `1d27d9fc36a31a36a3dbacc346c8cb6b07db2873f22008d160ad6b3515f25b93`。 [Git 与构建登记](jetty-r16/lineage.txt) · [制品摘要](jetty-r16/candidate.sha256)

## 两个隔离现场的实装结果

- Debian 13 ARM64 OrbStack Root `84:257`，VM ID `01M8RBMSAP9G5WVR3E4EJ6DEMR`。正式 Core 实装后更新关闭 80 和迁移 HTTPS 至 8447。实际 Main 保持，两个旧监听关闭。首次对 8447 的 REST 访问返回 404。按现行 `IncomingPortCheckFilter` 核定 REST 原允许列表仍是 443、4443。正常冷启后仍拒绝 8447 上的 REST，HTTPS 服务器证书与原加密快照摘要保持。保留该独立现场。 [现场身份](jetty-r16/native-preflight.txt) · [活体拒绝](jetty-r16/denied-before-cold.txt) · [冷启拒绝](jetty-r16/denied-after-cold.txt)
- 第二个 Debian 13 ARM64 独立 OrbStack Root `113:257`，VM ID `01M8RC0TEXWJPZH4BR1Y6C3EF3`，安装相同候选。先从 443 通过正式 API 将 8447 加入 REST 允许列表。关闭 80 和迁移 443→8447 的两个 Jetty 配置 PUT 都在原端口完整响应 **HTTP 200**、curl 退出 0，另两次允许列表变更也返回 200。新端口以同一证书完成登录和配置读取，再正式收敛允许列表为 4443、8447。在线重建期间 Main PID 12236、起始时钟和 InvocationID 保持。 [在线调用及状态](jetty-r16/live-policy-reload.json)
- 正常停机、确认同 VM 后冷启 Root `113:257`。实际 Java Main 迁入 PID 871、新 InvocationID、UID 995、`NoNewPrivs=1`、有效 capability `0x400`。8447 登录和配置读取均返回 200，80 与 443 仍关闭，REST 允许列表、HTTPS 叶证书与加密快照 `1796114369978` 的 SHA-256 均保持。实际已安装载荷再次与候选 SHA-256 一致，两台隔离 VM 已正常停放。 [实装 Main 和包载荷](jetty-r16/native-policy-final-installed.txt) · [通过现场停放](jetty-r16/vm-policy-parked.json) · [拒绝现场停放](jetty-r16/denied-vm-parked.json)

## 证据和余项

首次现场的非零退出来自未经配置许可的端口只读检查。核对监听与允许列表后，第二个隔离现场通过正式入口配置并复验。 [退出码](jetty-r16/exit-codes.tsv)

仅移除可以从本轮发行 ZIP 重建且无打开文件的解包暂存目录。工作目录计量减少 212,940 KiB，宿主同次 `df -k` 可用量变化为 0 KiB。保留正式包、发行 ZIP、Git、缓存、日志和两台现场。 [清理测量](jetty-r16/disk-cleanup.tsv) · [私有原件](../../../../.management-restart-20261201/jetty-r16/)

按冻结台账继续核证原 14 组、上游 Camel 合同、六组件配对生命周期和整组正式发行。
