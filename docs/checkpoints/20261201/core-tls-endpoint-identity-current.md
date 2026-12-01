# R46 Core TLS 端点身份与原号冷续配

2026-12-02。补父项 #3、#4、#11、#12。Core 已修复受管 JVM 的 TLS 端点身份策略。共享 Paho 的字面 IPv6 问题留在内部待办，完整父项累计 **2/12**。 [用例与结果](core-tls-r46/native-final-matrix.tsv) · [命令退出码](core-tls-r46/exit-codes.tsv) · [本机原件及制品](../../../../.management-restart-20261201/core-tls-identity-r46/)

## 受管启动与包载荷

Core 从 `27924e6e31782196ffb48e06742192e802294eba` 到 `76226c0495b0a4fcb3946f8dde37a3df7af7a507`。先核对了 OpenJDK 的端点身份选择，再检查实际已发布代的启动器恢复路径。三份常规启动器及其签名模板在 R38 和 R46 两代 DEB 逐件字节相同。三种入口共用的 `exec-java` 统一关闭 TLS 对反向名称服务的信任，仍由已选 Kura SSL manager 执行证书身份验证。显式备用启动配置同样关闭该属性。默认实机继续使用 NetworkManager。 [OpenJDK 21 实现](https://raw.githubusercontent.com/openjdk/jdk21u/master/src/java.base/share/classes/sun/security/ssl/SSLSocketImpl.java) · [实装进程](core-tls-r46/native-final-process-and-payload.txt)

JDK 21 与 Maven 正式构建离线恢复工具，再按 `:gateway -am -Parch-aarch64` 以七份精确前代清单生成 Core 包。路径、类型、权限、所有者和链接逐件一致，载荷内容差异仅为受管 Java 入口及代际清单。两份 API2 JAR 和共享 Paho 1.2.5 SHA-256 均保持。15 项 Linux/JDK 21 写租约测试、26 项真实 JAR 代际测试、13 项备用配置测试通过。实际 JDK 检查属性为 `false` 并同时验证原 PID 与写租约。 [构建记录](core-tls-r46/build-results.txt) · [实际包载荷](core-tls-r46/package-readback.txt)

| 包 | 版本 | SHA-256 |
| --- | --- | --- |
| R38 Core ARM64 | `6.0.0+api2~git20261201153459.8c06309-1` | `883bfc68a015f779aa26a9c299452f7dcea35c8f91c424e4ac68a4df3e87ffad` |
| R46 Core ARM64 | `6.0.0+api2~git20261201180628.76226c0-1` | `a82258a2e56dc5285bacb5bd22e2ff04bf8198592367bc8987c0dc68205ff2c6` |
| R45 Cloud | `3.0.0+api2~git20261201175112.0cbaaa6-1` | `3835a134400d53b7c3249eba26a2d007e88ed3f0a61953c2ffd137807f727339` |
| Agent ARM64 `native-nonroot-v1` | `0.1.0~cohort20261201151032.96c493f-1` | `0c11db8938e88ee93fad55a6ce1c694e69e78072dff5850ca4f8f39bc3f8032c` |

## 同 Root 冷续配

新 Debian 13.8 ARM64 VM `yofc-core-tls-identity-r46-20261202` 的 ID 为 `01M8SCCEKS0ZB1YXFRKNYTP435`，Root `56:257`。先装 Agent，再装 R38 Core 和 R45 Cloud。Agent 正式初始化、授权并启动，远程保持关闭。只用匹配证书在旧版验证两条业务对照。正常停 Main，正式解包到 `iU`，随后完全关机。冷启 boot 从 `b9d07a17-7d11-4ed1-b61f-0c7d1813c1e3` 变为 `aa9fb5ae-1e9d-455d-801c-a4247f99a9b9`。同 Root、同维护号 `ec3c49ad-b545-4606-8ca2-4de1728670f3`、同围栏续配至 `ii`。原 canonical key、provisioning receipt、活动快照和信任库校验通过，READY 与 CONFIGURED HMAC 均验证通过。 [原号、围栏及验签](core-tls-r46/core-upgrade.txt) · [Agent 初始化与授权](core-tls-r46/native-agent-profile.txt)

实装 Java 21 Main 为 UID 995、NNP 1、capability 0x400、FD 9 持写租约，JVM 实际取值为 `false`。Agent UID 500、NNP 1、capability 为零，在冷开机后自启。NetworkManager 服务为 active。已装 Cloud 两个插件与 R45 制品逐件匹配。 [进程和已装插件](core-tls-r46/native-final-process-and-payload.txt)

## 端点验证和剩余范围

- Cloud 与 Sparkplug 在 TLS、WSS 的 DNS 和 IPv4 正对照合计 8 条 QoS 1 消息送达。四个字面 IPv4 接入 DNS-only 证书的负对照均报证书身份不符，broker 未见这些会话建立。 [矩阵](core-tls-r46/native-final-matrix.tsv) · [broker 观测](core-tls-r46/broker-selected.log)
- 同一 Main 的 Kura TLS 服务直接连字面 IPv6，接受包含匹配 IP SAN 的证书，拒绝 DNS-only 证书。共享 Paho 1.2.5 的 Cloud 和 Sparkplug TLS 各有两个 IPv6 对照在构造 SNI 时中止，四件均列为未通过。完整 MQTT 双族链仍待补齐。 [IPv6 原件](core-tls-r46/native-ipv6-final.log) · [Paho 1.2.5 源码](https://raw.githubusercontent.com/eclipse-paho/paho.mqtt.java/v1.2.5/org.eclipse.paho.client.mqttv3/src/main/java/org/eclipse/paho/client/mqttv3/internal/SSLNetworkModule.java)
- 初次打包缺独立离线工具 target，按正式入口补建。Linux 测试夹具补齐只读源树和独立 `/run` 后复验。Core 冷续配后首次正常 Main 已采用新属性，测试探针随旧安装布局移出，按原哈希重放到测试插件目录后正常启动。随后分别保留 Paho 的带异常因果链和 Sparkplug 的包装错误，补完未执行的用例。 [首次 Main 状态](core-tls-r46/native-first-candidate-main.txt) · [首次矩阵](core-tls-r46/native-candidate-probe.log) · [补跑前矩阵](core-tls-r46/native-candidate-complete-probe.log) · [退出码](core-tls-r46/exit-codes.tsv)

Core 候选已合入本地 `heyoulin-kura`。R46 虚机、broker 和两个测试服务已正常关闭，保留原盘及可核证的前后制品。R21 的原 boot 与 R35 原三容器不变。清理仅涉及无消费者的 R46 Maven 副本，目录计量减少 17,336,056 KiB，宿主可用空间同期增加 27,880 KiB。已发布代的实机换版、Paho IPv6 和 Core systemd watchdog 继续纳入原台账。 [停放与原现场](core-tls-r46/retained-runtime.txt) · [磁盘计量](core-tls-r46/disk-accounting.tsv)

2026-12-02 R47 已补齐实机共享 Paho 的 IPv6 TLS/WSS 正反对照。 [R47 实测记录](paho-ipv6-current.md)
