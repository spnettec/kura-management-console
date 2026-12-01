# 父项 #4、#11、#12 Camel 命名路由接入 CloudEndpoint

2026-12-01 移植上游 Camel `bad6105` 的 CloudEndpoint 消费、发送和命名依赖逻辑，实测现有 CloudService 路由并行工作。父项累计 **1/12**。

## 源码与制品

Camel 本地 `c122e2a73d639f4d65b5f4173fa6c0d5e013288a` 以 `d829cbf` 为基线。新增 `cloudEndpoint.prereqs`，通过 `name=kura-pid` 或 `name=filter` 选择实际 OSGi 服务。原 `cloudService.prereqs` 继续供已有路由使用。发送按上游合同传递应用 ID、主题、QoS、优先级、保留和控制属性，订阅由选中的 CloudEndpoint 注册和解除。新增相应元数据与手写 OSGi 导入。

从已登记且干净的 checkout 使用 JDK 21.0.13.1、Maven 3.10.2 和独立 Maven 缓存跑完整 Camel reactor。67 项测试通过，其中主 Camel 59 项、云工厂 8 项。源码构建的 Camel 与 XML Router 两份 JAR 与隔离缓存、deb 包内及实际安装载荷的 SHA-256 逐项一致。 [Git 和工具链](camel-endpoint-r17/lineage.txt) · [测试汇总](camel-endpoint-r17/test-summary.txt) · [JAR 摘要](camel-endpoint-r17/bundles.sha256)

| 正式包 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| Core | `6.0.0+api2~git20261201083439.91e68da-1` | `3ff2a8e6032e1ae0d93245dee01bca3e2bba15b656f120026d6003b2934dc2ca` |
| Cloud | `3.0.0+api2~git20261201031907.0f42bd4-1` | `632b3cfde34309b574253b158c3b167b97de3171e6d289e4ecf2583efe750372` |
| Camel | `1.0.0+api2~git20261201084728.c122e2a-1` | `2fe8793d8b726537eca67f2534f2ccff8123a684ace606675260c227d7c5a392` |

## 正式运行

新 Debian 13 ARM64 OrbStack `yofc-camel-endpoint-r17-20261201`，ID `01M8RCFCRY1SYBS2AAE0MRV43G`，Root `85:257`，machine-id SHA-256 `445fbbad3310216f1cce0793f26e5b8e7771a815f113f6300fe822fa964682cb`。三包经 APT 安装为 `ii`，`dpkg --audit` 为空。实际 Java Main UID 995、有效 capability `0x400`、`NoNewPrivs=1`。 [现场身份](camel-endpoint-r17/native-preflight.txt) · [实装回读](camel-endpoint-r17/native-camel-readback.txt)

探针通过真实 Config Admin 和 Kapua 云工厂创建三层云栈，选择实际的 `org.eclipse.kura.cloudconnection.kapua.mqtt.provider` 和 Camel 4.22.1 XML Router。独立 MQTT 客户端连接仅监听 `127.0.0.1:18883` 的认证 Mosquitto。

- 两种命名路由分别经各自接口发出消息，独立 MQTT 客户端在不同主题将负载解码并逐项比对。
- 观察客户端发送消息后，CloudEndpoint 订阅的 Camel 路由回发同一负载。实际 Kapua 断开并重新连接后，原 CamelContext 保持，续订后的回送再次通过。
- 通过 Config Admin 删除本轮路由，观察到 CamelContext 停止、MQTT 取消订阅。再从观察客户端发送消息，无后续回送。正常停止 Kura、Mosquitto，按 SHA-256 将探针 JAR 移出加载路径并保存在本轮原件目录，随后停放 VM。 [实际路由](camel-endpoint-r17/native-proof.txt) · [MQTT 和停机](camel-endpoint-r17/native-final.txt) · [停放状态](camel-endpoint-r17/vm-parked.json)

## 失败、清理和余项

首次添加构造器重载使旧测试的 null 调用出现歧义，改用显式工厂方法并保留原构造器。探针编译核对修正了实际 API JAR 版本和 Unmarshaller 的类型参数。正式安装完成后的观察器遇到 shell 括号转义错误，从同 Root 只读核对三包及两份载荷后继续。 [命令退出码](camel-endpoint-r17/exit-codes.tsv)

仅删除已收入测试 JAR、没有打开文件且可重建的探针编译目录。本轮目录计量减少 24 KiB，宿主同次 df 可用空间变化为 0 KiB。保留源码、依赖、候选、脚本和原现场。 [空间测量](camel-endpoint-r17/disk-cleanup.tsv) · [本机原件](../../../../.management-restart-20261201/camel-endpoint-r17/)

反向 CamelCloudService 发布、CloudConnectionFactory 注册和默认组件解析随后已适配。按原台账继续验收整组发行矩阵。 [新版工厂变更及冷续配实装](camel-cloud-provider-current.md)
