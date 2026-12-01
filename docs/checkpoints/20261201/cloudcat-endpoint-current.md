# R43 CloudCat CloudEndpoint 迁移与原配置冷续配

2026-12-02。补父项 #4、#11、#12，完整父项仍为 **2/12**。将 Eclipse Kura Apps `ed5861f674666e69026eec13a845a9ac67da2d72` 的 CloudEndpoint 方向适配到 YOFC Cloud。独立上游提交 `f548a23898` 管理 Kura Apps 示例聚合器的发布，YOFC Cloud 继续用自己的 sibling Debian 打包入口。 [上游来源与配置差异](upstream-r42/cloudcat-contract-delta.json) · [本轮退出码](cloudcat-r43/exit-codes.tsv)

## 配置和运行语义

当前 Kapua CloudService 的设备级默认控制订阅负责接收消息，CloudClient 随后按应用 ID 分发。现有 CloudCat 可以在两个控制订阅配置都为空时双向转发。新 CloudCat 在两个具备所需能力的 Kapua 提供者都存在时使用 CloudEndpoint。提供者按应用和消息类型把已经收到的报文交付 CloudCat，broker 订阅仍由提供者默认值及原显式配置决定。CloudCat 保留入站 QoS、retain、载荷和防回环标记，两侧应用继续参与 Kapua 应用声明。已有 CloudService 配对仍沿旧入口运行。原 factory PID、配置键和空控制订阅默认值沿用。 [实际 CloudEndpoint 与旧入口选择](cloudcat-r43/native-cloudcat-selection.log) · [旧／新实机结果](cloudcat-r43/native-cloudcat-results.tsv)

## 配对包与原 Root

- 干净隔离 Git 基线 Cloud `b955d695d43a7040d7874480e020fc628ec182fe`。候选及本地合入 `82ea366642084edc37892c95b78481ad2d21fa8f`。JDK 21.0.13.1、Maven 3.10.2、独立 Maven 缓存，正式串行 `clean install --fail-at-end` 12 模块及 **437 项测试**通过，失败、错误、跳过均为 0。正式包中 Kapua 和 CloudCat 两个 JAR 与 Maven 输出和实装逐件匹配。 [工具链](cloudcat-r43/maven-toolchain.txt) · [测试汇总](cloudcat-r43/maven-test-summary.json) · [两个 JAR 的 SHA-256](cloudcat-r43/maven-deb-payload.sha256)
- Core R38 `6.0.0+api2~git20261201153459.8c06309-1` ARM64 的 SHA-256 为 `883bfc68a015f779aa26a9c299452f7dcea35c8f91c424e4ac68a4df3e87ffad`。Cloud 前驱 `3.0.0+api2~git20261201150436.b955d69-1` 的 SHA-256 为 `35a0120513137c4583bd818b74810fbd6b5331e98fa158841ad14dc7a8c42e05`。Cloud 候选 `3.0.0+api2~git20261201171548.82ea366-1` 的 SHA-256 为 `ccaf1f0a9cad0ee9e714aeb339cc472ed379f16c3078b0698afce2c9c7357575`。Cloud 正向升级排序经原生 dpkg 核对，Pre-Depends 与 Core 的 API2 Provides 相符。 [起始包](cloudcat-r43/baseline-artifacts.sha256) · [候选与 Debian 排序](cloudcat-r43/candidate-deb-native-metadata.txt)
- 新建隔离 Debian 13.8 ARM64 OrbStack `yofc-cloudcat-r43-20261202`，ID `01M8S9PZY88JJGRPC56HKF72N6`，Root `53:257`。旧版经正式 Config Admin 创建两个真实 Kapua 栈和一条 CloudCat 转发，通过仅监听客体回环的认证 Mosquitto 验证双向数据和默认控制、QoS 0/2 及保留消息。首次等待旧 SCR 懒激活到超时，核对已注册配置后通过对应 ConfigurableComponent 触发正式 OSGi 服务激活。第二次控制消息观测发现探针用了错误的前缀，broker 实际收到设备级 `$EDC` 订阅。按实测前缀复验通过。先前退出码及日志保留。 [隔离身份](cloudcat-r43/vm-id.json) · [懒激活失败](cloudcat-r43/native-baseline-wire.log) · [前缀失败](cloudcat-r43/native-baseline-wire-retry.log) · [首次成功基线](cloudcat-r43/native-baseline-wire-final.log)
- 停止旧 Main 并临时停止自启后，正式 `dpkg --unpack` 达到 `iU`。整机正常关机，重启后相同 VM ID、Root、机器身份，boot 从 `31c26986-7cac-4bf6-9676-e37c33048db0` 变为 `cd2b071f-1f10-4a5c-9539-dc88bfa813e8`。Main 仍为 0 时正式 `dpkg --configure kura-cloud` 达到 `ii`。最初活动配置快照、Core 插件及内嵌恢复 API JAR SHA-256 前后相同。Core READY/CONFIGURED 原回执 HMAC 成功。实际 Main 是 Java 21、UID 995、`NoNewPrivs=1`、`CapEff=0x400`，FD 9 持 writer lease。 [正式解包](cloudcat-r43/native-unpack.log) · [关机和同机冷启](cloudcat-r43/orbstack-cold-restart.log) · [续配和载荷](cloudcat-r43/native-configure-and-candidate-wire.log) · [READY 和 Main](cloudcat-r43/candidate-ready-main.txt)

## 已通过的实机业务合同

1. 按原两个逻辑 PID 和原双空控制订阅启动，新候选实际使用 CloudEndpoint。双向数据和默认控制流都通过，原保留消息可读。独立 MQTT 客户端验证报文正文、指标、转发标记及 QoS，真实重连后续订并转发一条新保留消息。
2. 实际关闭一侧 Kapua 默认订阅后，由 broker 验证该侧不会再转发未配置的控制主题。随后用原配置入口配置精确控制主题和新的数据主题，二者通过，原数据过滤订阅撤回。
3. 停用后两个应用注册消失，原转发停止。用两个只注册 CloudService 的测试 OSGi 入口走新版的兼容路径，底层仍为同批真实 Kapua 与 broker，实际投递通过。 [业务结果](cloudcat-r43/native-cloudcat-results.tsv) · [broker 原始观测](cloudcat-r43/broker-wire-r43.log)

测试 VM 已正常停机，虚拟磁盘、基线及后继原件、配置和两次失败记录均保留。验收探针移出自动加载路径，恢复本机原 Core 自启设置。R21 原 boot 保持，R35 原三容器继续运行。清理本轮无消费者的可重建 Maven 副本，目录计量减少 17,336,024 KiB，宿主同次可用增加 51,880 KiB。下一轮继续冻结游标的 Core/GWT 已登记后继和跨仓兼容核证，将本 Cloud 后继纳入正式配对发行。 [现场停放](cloudcat-r43/native-parked.log) · [磁盘计量](cloudcat-r43/disk-accounting.tsv) · [归档摘要](cloudcat-r43/evidence.sha256) · [本机控制脚本及产物](../../../../.management-restart-20261201/cloudcat-endpoint-r43/)
