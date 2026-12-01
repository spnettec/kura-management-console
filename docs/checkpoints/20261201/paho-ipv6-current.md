# R47 共享 Paho IPv6 MQTT 与同 Root 冷续配

2026-12-02。补父项 #3、#4、#11、#12。Cloud 和 Sparkplug 实际通过 TLS 与 WSS 的 IPv6 正反对照，补齐 R46 遗留的共享 Paho SNI 缺口。完整父项累计 **2/12**。 [实机矩阵](paho-ipv6-r47/verified-matrix.tsv) · [命令与退出码](paho-ipv6-r47/exit-codes.tsv) · [本机原件及制品](../../../../.management-restart-20261201/paho-ipv6-r47/)

## 修复与发行载荷

Core 从 `76226c0495b0a4fcb3946f8dde37a3df7af7a507` 到 `9f6e625cc74d0c570460a76eef5fa9df6954ce23`。Kura 共同使用 `p2.osgi.bundle:org.eclipse.paho.client.mqttv3:1.2.5-yofc.1`。在构建时校验固定的源码、二进制原件，仅重编 `SSLNetworkModule.class`。DNS SNI 保持，字面 IPv4 和 IPv6 由 JSSE 验证 IP SAN，保留同一套 TLS 参数和 Kura 主机名校验策略。OSGi bundle 版本为 `1.2.5.yofc1`，原 BSN、包导入导出、普通资源及 SPI 注册保持。首次产物少了 Maven JAR 默认排除的三份 `package.html`，经修正重建后逐项恢复。 [Paho 1.2.5 源码](https://raw.githubusercontent.com/eclipse-paho/paho.mqtt.java/v1.2.5/org.eclipse.paho.client.mqttv3/src/main/java/org/eclipse/paho/client/mqttv3/internal/SSLNetworkModule.java) · [RFC 6066 §3](https://datatracker.ietf.org/doc/html/rfc6066#section-3) · [逐项比较](paho-ipv6-r47/package-readback.txt)

JDK 21 和隔离 Maven 仓先构建共享 JAR 与正式离线恢复工具，再经 `:gateway -am -Parch-aarch64` 构建，绑定八份精确前代清单。Core DEB 数据中的路径、权限、所有者和链接经逐项比较。发布清单及共享 Paho 载荷更新，两份 API2 JAR 保持相同。IDEA 开发运行集按生成清单重新生成 POM，隔离数据目录的开发装配中只存在一份同 SHA-256 的 Paho JAR。该步骤核对装配载荷，实机行为经下节验证。 [工具链](paho-ipv6-r47/toolchain.txt) · [前代清单](paho-ipv6-r47/predecessors.sha256) · [开发装配](paho-ipv6-r47/dev-isolated-runtime-readback.log)

| 制品 | 版本 | SHA-256 |
| --- | --- | --- |
| R46 Core ARM64 | `6.0.0+api2~git20261201180628.76226c0-1` | `a82258a2e56dc5285bacb5bd22e2ff04bf8198592367bc8987c0dc68205ff2c6` |
| R47 Core ARM64 | `6.0.0+api2~git20261201183006.9f6e625-1` | `f22710560dd8d0008d7db033fc7bedb6d67f22d0a4630f646d05d8804a53f18b` |
| R45 Cloud 实装包 | `3.0.0+api2~git20261201175112.0cbaaa6-1` | `3835a134400d53b7c3249eba26a2d007e88ed3f0a61953c2ffd137807f727339` |
| R47 Cloud 回归构建包 | `3.0.0+api2~git20261201182359.3fe51ee-1` | `6d7988dda1fe6212300a9799e90863247c637489d0e566097dfbc1df166edf08` |
| Agent ARM64 `native-nonroot-v1` | `0.1.0~cohort20261201151032.96c493f-1` | `0c11db8938e88ee93fad55a6ce1c694e69e78072dff5850ca4f8f39bc3f8032c` |
| Paho JAR | `1.2.5-yofc.1` | `668f207607222514a2b048ec56ebb8ba331669e0dc7410a05d49c42cbd9c9c85` |

## 实机冷续配与业务回读

单台隔离 Debian 13.8 ARM64 OrbStack 的 ID 为 `01M8SDACBVM7TQ16P9YAS17BGZ`，Root `59:257`。先装 Agent，再装 R46 Core 和 R45 Cloud，Agent 完成正式本地初始化及授权，远程通道保持关闭。基线从原 Kura 配置正式写入两种 provider 的测试实例，DNS WSS 和 IPv4 TLS 两条对照已投递。原虚拟机按内存清理要求先停放，候选载荷验明后重新启动。 [现场身份](paho-ipv6-r47/native-root.txt) · [Agent 本地授权](paho-ipv6-r47/native-agent-profile.log) · [基线投递](paho-ipv6-r47/native-seed-probe.log) · [停放后恢复](paho-ipv6-r47/native-resume-preflight.log)

核对 Debian 版本递增，停 Main 后正式解包 `iU`，完全关机，再启动至新的 boot `dfe6acf7-5361-4cfd-a1b5-0679fb0f8bf6`。同 Root、维护号 `c4f18395-1fa0-4081-9b02-8ba0a9900553` 和原围栏续配至 `ii`，READY 和 CONFIGURED 均验签。原钥、原 provisioning、原快照、原信任库和两份 API2 JAR 的摘要保持。Java 21 Main UID 995、NNP 1、capability 0x400，FD 9 持写租约。Agent UID 500、NNP 1、零 capability，正常自启。NetworkManager 为 active。 [正式解包](paho-ipv6-r47/native-r47-unpack.log) · [原号续配及载荷](paho-ipv6-r47/native-r47-configure.log) · [实装进程权限](paho-ipv6-r47/native-r47-main-readback.log)

通过原配置运行两种 provider。在 DNS、字面 IPv4、字面 IPv6 上，TLS 与 WSS 共 **12 条 QoS 1** 业务消息由独立订阅端接收。使用 DNS-only 证书访问字面 IP 的 **8 条** 对照均因证书身份不符失败，broker 没有对应 MQTT 会话。IPv6 WSS 两个匹配场景各经三次 PING 后继续投递。实装 Paho SHA-256 对齐正式制品。该矩阵覆盖 IPv6 回环上的业务协议，网络接管矩阵仍按原台账验收。 [完整用例](paho-ipv6-r47/verified-matrix.tsv) · [实机探针](paho-ipv6-r47/native-r47-candidate-probe.log) · [独立 broker 记录](paho-ipv6-r47/native-r47-broker-traffic.log)

## 回归和现场保留

Cloud 从 `0cbaaa606fdc1c0c0cc45e9e22252a38e7a8c51f` 到 `3fe51eea1921c8a4854f78a89857e00696de61b4`，只增加回归与测试组装变更。正式全量 437 项单测、18 项 Equinox 用例通过。全量阶段的 Equinox 使用较早组装的 JAR，TLS 类和 SPI 相同，最终 JAR 补回三份上游资源。最终 JAR 单独复验四项新增 IPv6 Equinox 场景，证书匹配、拒绝和实际消息均通过。R47 与实机 R45 Cloud DEB 的八个 JAR 逐件核对，内部差异仅为生成的 `Bundle-Version` 时间后缀。 [全量结果](paho-ipv6-r47/cloud-formal-results.txt) · [最终 JAR IPv6 回归](paho-ipv6-r47/cloud-final-paho.txt) · [Cloud DEB 比较](paho-ipv6-r47/cloud-deb-payload-readback.txt) · [Cloud 实机载荷](paho-ipv6-r47/native-r47-cloud-installed.log)

R47 实机和 broker 已正常关闭，测试探针移出自动加载路径，Core 原自启设置恢复。保留虚拟盘、实装和构建原件。R21 原 boot、R35 原容器身份与启动时间保持。当前待办为 Core systemd watchdog、消息 API 消费者和冻结 GWT 后继，再进行完整配对发行门禁与当前候选四网关验收。 [最终停放](paho-ipv6-r47/native-r47-park-units.log) · [证据核验](paho-ipv6-r47/evidence.sha256)

清理本轮经过无消费者核查、可重建的 Maven 副本，目录计量减少 17,336,712 KiB，宿主同期可用空间增加 49,488 KiB。首次默认路径装配后检查原快照的创建和修改时间，均早于本轮，最终验证改用显式隔离数据目录。 [两项磁盘计量](paho-ipv6-r47/disk-accounting.tsv) · [尝试与复验](paho-ipv6-r47/verification-notes.txt)
