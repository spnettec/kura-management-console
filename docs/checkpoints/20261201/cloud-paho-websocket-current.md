# R45 Cloud 和 Sparkplug 的 MQTT WebSocket

2026-12-02。补父项 #4、#11、#12，完整累计 **2/12**。核对上游 Paho `e89a2237662d1a24b41997f281ef5fa042ad934f` 的依赖、保活和 TLS 主机名合同。 [退出码](cloud-paho-r45/exit-codes.tsv) · [本机原件及制品](../../../../.management-restart-20261201/cloud-paho-r45/)

## 源流和配对制品

Cloud 从 `82ea366642084edc37892c95b78481ad2d21fa8f` 到 `0cbaaa606fdc1c0c0cc45e9e22252a38e7a8c51f`。MQTT 和 Sparkplug 共用 socket factory 配置规则。Kura 包装的 TLS factory 按其已配置的验证策略执行，其他 factory 继续由 Paho 验证。Sparkplug 的 `ssl://` 与 `wss://` 均使用选定的 SSL manager。在正式 Equinox 配置入口，旧版的 Sparkplug WSS 出现 Paho socket 类型冲突，旧版 Sparkplug TLS 在 Kura 配置关闭主机名验证的隔离对照中仍由 Paho 拒绝。两个失败原件均保留。 [基线失败](cloud-paho-r45/baseline-defects.tsv)

| 包 | 版本 | SHA-256 |
| --- | --- | --- |
| R38 Core ARM64 | `6.0.0+api2~git20261201153459.8c06309-1` | `883bfc68a015f779aa26a9c299452f7dcea35c8f91c424e4ac68a4df3e87ffad` |
| R37 Agent ARM64 `native-nonroot-v1` | `0.1.0~cohort20261201151032.96c493f-1` | `0c11db8938e88ee93fad55a6ce1c694e69e78072dff5850ca4f8f39bc3f8032c` |
| R43 Cloud | `3.0.0+api2~git20261201171548.82ea366-1` | `ccaf1f0a9cad0ee9e714aeb339cc472ed379f16c3078b0698afce2c9c7357575` |
| R45 Cloud | `3.0.0+api2~git20261201175112.0cbaaa6-1` | `3835a134400d53b7c3249eba26a2d007e88ed3f0a61953c2ffd137807f727339` |

正式构建使用 JDK 21.0.13.1、Maven 3.10.2 及 R37 已核对缓存的独立副本。共 13 个模块、437 项 Surefire 和 14 项真实 Equinox 集成测试全部通过，含通用和 Sparkplug 的 TLS、WSS、mTLS 及 CRL。Cloud base 与 Sparkplug 均导入 Paho 1.2.5，两个插件不嵌入 Paho 副本，Maven、DEB 和实装 JAR SHA-256 一致。共享 Paho JAR `59914287adac506a28d5e8172eed262a22605f3df4d426b9d92f41dae2448185` 与 Core bundle 同样完成三处匹配。构建前核对 API2 JAR，升级后再次核对 Core 插件及恢复 JAR。 [构建与测试](cloud-paho-r45/build-results.txt) · [两个 Cloud 插件](cloud-paho-r45/cloud-installed.sha256) · [Core 与 Paho](cloud-paho-r45/core-provided-runtime.sha256)

## 实机冷续配与 broker 观察

新建 Debian 13.8 ARM64 OrbStack `yofc-cloud-paho-r45-20261202`，ID `01M8SB8RA0PW1BF942A0E85472`，Root `55:257`，机器身份 SHA-256 `10c66ef975eb2b5da743a05c62b4e59bbe07ab5f4e3e68b550bff1408da9ee9f`。依序安装 Agent、Core 和旧 Cloud，本轮业务链实际调用 Cloud，Agent 仅完成包载荷安装。原 Main 停止后 `dpkg --unpack` 达到 `iU`。VM 完全关机再启动，boot 从 `348439f2-06da-4132-b08a-48eb2db09437` 到 `94d9680b-3471-4410-9d60-6e4c1f9d89db`。同一 Root 的旧配置快照、信任库、API2 和 Paho 哈希不变。保持 Main PID 0 时正式续配到 `ii`，再启动由 READY/CONFIGURED 验签、Java 21 Main 的 UID 995、NNP 1、能力 0x400 与 FD 9 写租约核证。 [冷续配与哈希](cloud-paho-r45/source-and-native-packages.txt) · [READY 与 Main](cloud-paho-r45/native-candidate-ready-main.txt)

仅监听回环的 Mosquitto 2.0.21 使用测试 CA 和固定 DNS SAN。新件沿原配置 PID、原 URL、原 SSL manager 及原信任库连接。在匹配名称时，两类 provider 都只连接一次，各发生 3 次 PINGREQ/PINGRESP，7 秒后各送达一条 QoS 1 报文。严格 DNS 名称不匹配时均拒绝。仅在独立对照配置关闭主机名验证时，不匹配的名称可在相同 CA 信任下完成投递。 [实际监听与证书指纹](cloud-paho-r45/broker-setup.log) · [Mosquitto 监听器说明](https://www.mosquitto.org/man/mosquitto-conf-5.html) · [基线实传](cloud-paho-r45/native-baseline-wire-dns.log) · [候选实传](cloud-paho-r45/native-candidate-wire.log) · [线上断言](cloud-paho-r45/native-wire-assertions.tsv)

首轮 Maven 聚焦选择在聚合模块找不到用例，修正 Failsafe 选项后获得两项真实基线失败。候选首次暴露 Sparkplug Maven 测试 classpath 缺少 Core SSL wrapper。试加 test-scope 时先用了错误的 Core 坐标。按同一 reactor 已登记的 `org.eclipse.kura.core:2.0.0-SNAPSHOT` 修正并重新执行正式构建。包内 MANIFEST 首次文本搜索跨折行漏识别 Paho，使用解折行和实际 JAR 条目校验通过。

实机首次用回环 IP 做负对照时观察到旧通用 WSS 连接被接受。已保留原件，实装 JVM 当时启用 `jdk.tls.trustNameService=true`，系统将回环 IP 反解为证书中的 `localhost`。在原 VM 新建独立 DNS 对照标识，用名称不匹配验证保留现行 launcher 配置后的实际结果。字面 IP 的严格策略另需专门核证。 [原失败与 launcher](cloud-paho-r45/first-native-attempt.txt)

Core 本地 `27924e6e31782196ffb48e06742192e802294eba` 按实际 Paho 1.2.5 JAR 的授权说明更新源仓 NOTICE。R45 的 Core 实装仍使用上表 R38 同一原件，NOTICE 提交将纳入下一次正式候选的源流。 [EPL 2.0](https://raw.githubusercontent.com/eclipse-paho/paho.mqtt.java/v1.2.5/epl-v20) · [EDL 1.0](https://raw.githubusercontent.com/eclipse-paho/paho.mqtt.java/v1.2.5/edl-v10)

Cloud 候选已快进到本地 `heyoulin-kura`。已停 R45 VM 和测试 broker，探针移出自动启动路径并保存，原盘、旧版与候选包及 TLS 测试材料保留。R21 原 boot 和 R35 原三个容器保持。只清理无消费者的 R45 Maven 副本，目录减少 17,336,212 KiB，宿主同期可用空间增加 47,924 KiB。后续继续 Core systemd watchdog、消息 API 消费者与字面 IP 策略，再纳入配对发行。 [现场保留](cloud-paho-r45/retained-runtime.txt) · [两项磁盘计量](cloud-paho-r45/disk-accounting.tsv)
