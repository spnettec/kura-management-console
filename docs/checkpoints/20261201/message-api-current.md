# 消息 API 2.0 删除项的实装兼容性

## 源流和编译覆盖

R50 补父项 #4、#11、#12。上游 `e3b1f8bc9bd3163aa041af2463f382846fc0ec47` 的三个废弃入口已由 YOFC Core `ab2537737323796a2f9491701decdd29b4e67071` 删除。三个 Java 文件在这两次提交中的内容一致。Cloud 已由 `ec20a456a3ef35474d590a8702b29c23fbc5f649` 更新依赖范围与消费者。现行 Core `9b76757599686fa0df44b071feadb37e0a1a6323` 和 Cloud `3fe51eea1921c8a4854f78a89857e00696de61b4` 包含原迁移。Kapua 与 EclipseIoT 通过 `KuraApplicationTopic` 解析应用路由，并由 `getApplicationFrameworkVersion()` 取框架版本。 [Git 祖先与提交](message-api-r50/message-api-source-ancestry.txt)

18 个独立 Git 工作树前后 SHA 一致，受跟踪文件保持干净。JDK 21、Maven 3.10.2 使用工作区隔离的缓存副本。PLC4X 97 个模块先由 Git 构建安装，再走 `BUILD_DOCKER=0 RUN_TESTS=0 RUN_IT=0 ./build-all.sh` 的 17 次正式构建，全部退出 0。随后用 `-Posgi-it` 单独编译可选的配置 fixture。首轮 Maven Central 默认主机断开 TLS，保留退出码 1 的诊断。仅切换隔离 Maven settings 至 Maven Central 的 `repo1.maven.org` 端点，依赖坐标保持一致，重试成功。字节码脚本首次把 `message.store` 当作直接导入，下一次检查发现默认构建未启用 fixture。按精确包名和 Maven profile 补核。 [前后 Git 登记](message-api-r50/source-lineage-after.tsv) · [构建状态](message-api-r50/current-build-status.txt) · [初次传输失败](message-api-r50/maven-central-first-diagnostic.log) · [工具链](message-api-r50/toolchain.txt) · [退出码](message-api-r50/exit-codes.tsv)

21 个生产 bundle 和 1 个可选 fixture 的直接导入范围均为 `[2.0,3.0)`。共核对 19,282 个消费者 class 文件和 598 个 API class 文件，三个旧入口的相关字节码引用均为零。Core API 的运行副本和冷恢复副本与本轮 reactor 同一 SHA-256，消息包导出为 `2.0.0`。两种 Cloud provider 的构建 JAR、DEB 载荷和已装 JAR 各自字节一致。 [完整字节码表](message-api-r50/message-api-reactor.tsv) · [载荷匹配](message-api-r50/message-api-reactor-deb-equality.tsv) · [已装 SHA-256 核对](message-api-r50/r50-native-installed-payload.log) · [检查脚本](message-api-r50/audit-message-bytecode.py)

## 正式安装与线上报文

新建 Debian 13 ARM64 OrbStack `yofc-message-api-r50-20261202`，实例 `01M8SGD4NCT14DQR0WT74ABVSV`，Root `62:257`，boot `65ce0c4d-5735-4d17-8965-d372a64576ea`。独立 APT 正式安装 Core 与 Cloud，`dpkg --audit` 为空。实装 Core 使用已正式绑定前代的 R49 包。本轮重编 Core 的两份消息 API JAR 与该实装包相同。Kura 独立运行，测试 VM 没有安装 Agent，NetworkManager 在线。Main 由 systemd 启动，JDK 21、UID 995、有效 capability `0x400`、NNP 1，持原 Root 写租约。原生 `READY` 和 `configured` HMAC 成对通过。 [测试现场](message-api-r50/r50-native-identity.log) · [Debian 字段](message-api-r50/message-api-deb-controls.txt) · [APT 回执](message-api-r50/apt-native-summary.log) · [正式启动读回](message-api-r50/r50-native-readback.log)

| 制品 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| 实装 Core | `6.0.0+api2~git20261201184506.9b76757-1` | `6e069b841f4bc018dcf46441ee1b3ae611f1b4f674372cd34938450de50f4196` |
| 实装 Cloud | `3.0.0+api2~git20261201190952.3fe51ee-1` | `ed8bb628a2536724406b93d8012431f3ba5996d1e77a6b29c93ba7290c557a9a` |
| 本轮重编 Core | `6.0.0+api2~git20261201191231.9b76757-1` | `919432caef31e3a5f64ddc55db6ef721fef99f2f6185e4e28815adeb1f1e15b4` |

安装实际 Cloud bundle 后通过 OSGi 接线确认两个 provider 均从已装 API bundle 解析消息包 `2.0.0`。实际 Kapua 与 EclipseIoT 各建立两套三成员连接栈，分别用 Simple JSON 和 Protobuf 产生 BIRTH。独立回环 Mosquitto 记录四次 QoS 1 发布与四次订阅者交付。Kapua 保持 `EDC/<account>/<client>/MQTT/BIRTH`，EclipseIoT 保持 `e///MQTT/BIRTH`。经生产解码器回读，四条报文均带旧 `kura_version` 与新 `application_framework_version`，两者和实际 SystemService 版本一致。原有旧字段回退、新字段优先和两种应用路由解析均通过。 [OSGi 与线上矩阵](message-api-r50/r50-native-wire-matrix.log) · [独立 broker 原件](message-api-r50/r50-native-broker-birth.log) · [探针](message-api-r50/MessageWireProbe.java)

## 证据保留与剩余范围

VM 按本轮实例正常停放，Main 和本轮 Mosquitto 已停止。探针 JAR 和合成配置留在原隔离盘。本机原件保存已装 Core 来源、重编配对制品、全量构建日志、运行脚本和失败诊断。本轮仅提交证据与台账。已入归档的探针 class 中间目录减少 24 KiB，同次宿主可用空间增加 8 KiB。 [停机身份](message-api-r50/native-stopped.json) · [磁盘计量](message-api-r50/disk-accounting.tsv) · [证据摘要](message-api-r50.sha256) · [本机原件](../../../../.management-restart-20261201/message-api-r50/)

本轮关闭上游消息 API 删除项的消费者证据缺口。完整父项仍为 **2/12**。冻结的其他 GWT 上游改动、整个候选发行组合的后继矩阵及最终四网关复验仍待核证。 [逐父项现状](current-parent-audit.md)
