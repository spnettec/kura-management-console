# R283 · Raw MQTT 三成员经产品 cloudconnection REST 建立、连上独立 Mosquitto，并跨 purge/冷启/重装

推进父项 #4（云三成员实际连接），关联 #3/#12。R280 只核到 kura-cloud 的组件工厂；本轮用**产品自己的 REST**（`/services/cloudconnection/v1`，即 GWT "Connect" 背后的同一路径）建立 Raw MQTT 三成员栈、改写传输配置、连接独立 Mosquitto 2.1.2，并走完 kura-cloud 的直接 purge、包缺席冷启与保留重装。完整父项仍为 **3/12**。[R280](../cloud-retention-r280/README.md) · [R185](../cloud-stack-r185/README.md)

## 现场与制品

新隔离 Debian 13.7 ARM64 容器（`yofc-cloud-stack-r283-20261205`），六包与 R280 相同，Cloud 包复用 R280 同一 deb（SHA-256 `fae9ac04…`）。独立 `eclipse-mosquitto:2`（2.1.2）以 `--network container:` 共享网络命名空间，只在回环 28385 监听、允许匿名、全量日志到 stdout。[对端配置](evidence/r283-mosquitto.conf) · [对端身份](evidence/r283-broker-identity.txt) · [输入清单](evidence/input-pins.tsv)

## 产品 REST 做法（已核实）

1. `POST /services/cloudconnection/v1/cloudEndpoint`，体 `{"cloudConnectionFactoryPid":"org.eclipse.kura.cloudconnection.raw.mqtt.cloud.RawMqttCloudEndpoint","cloudEndpointPid":"r283-raw2"}`，产品生成 `org.eclipse.kura.cloudconnection.raw.mqtt.MqttDataTransport-<ts>` 与 `org.eclipse.kura.data.DataService-<ts>` 两个成员并用 `DataService.target`/`DataTransportService.target` 交叉引用。
2. `POST …/cloudEndpoint/stackComponentPids` 读回成员 PID。
3. `PUT /services/cloudconnection/v1/configurations`，体 `{"configs":[{pid,properties}],"takeSnapshot":true}`（字段名是 `configs`，写成 `componentConfigurations` 会 500 NPE）：传输 `broker-url=mqtt://127.0.0.1:28385/`、`client-id=r283-raw-fixture`、`keep-alive=31`；数据服务 `connect.retry-interval=5`。
4. `POST …/cloudEndpoint/connect` / `isConnected` / `GET …/instances`。

另记一条：先用 `factoryComponents` 手工逐个建三成员（R185 快照给出的交叉引用格式）虽然能注册，但 DataService 的 `connect.auto-on-startup=true` 没有自动连上 broker；两套栈共用同一 client-id 时 Mosquitto 记 `session taken over` 反复互踢，手工栈删除后产品栈稳定。手工栈及其删除过程保留在证据中，不作产品判定。[创建](evidence/r283-product-create.log) · [配置并连接](evidence/r283-product-configure-2.log) · [稳定读回](evidence/r283-product-connected-settled.log) · [手工栈删除](evidence/r283-manual-stack-delete.log)

## 结果

| 步骤 | 观察 | 证据 |
| --- | --- | --- |
| 建栈并连接 | `isConnected` → `{"connected":true}`；`instances` → `r283-raw2 CONNECTED`；Mosquitto：`New client connected from 127.0.0.1 as r283-raw-fixture (p4, c1, k31, u'username')` | [broker](evidence/r283-broker-settled.log) |
| 已装态直接 purge `kura-cloud` | · [对端配置]点工厂消失，**连接保持**（由 Core 的 DataService/传输持有，`isConnected` 仍 true） | [purge](evidence/r283-purge-direct.log) · [读回](evidence/r283-product-purged.log) |
| 包缺席冷启 | 新 PID 1（00:06:13），audit 空，包缺席；端点实例无法建立，`isConnected` → 404 | [读回](evidence/r283-product-cold.log) · [冷启核对](evidence/r283-cold-evidence.log) |
| 原包保留重装 → 重启 Main | 12 文件载荷与 R280 首装逐一相同；端点实例回来（重启后 DISCONNECTED，产品默认不自动连），REST `connect` 200 → `CONNECTED`，Mosquitto 再见 `k31` 客户端；策略 4 条 MASQUERADE 不变 | [载荷](evidence/r283-payload-identical.txt) · [重连](evidence/r283-product-reconnect.log) · [broker](evidence/r283-broker-final-2.log) |

本轮 41 条记录中 rc≠0 的八条均为夹具脚本问题（首轮建场把 identity.tar 放错目录致容器未启动、`configs` 字段名、冷启脚本未推入、两份 rc≠0 的旧标签），不作产品判定。[退出码](evidence/r283-exit-codes.tsv)

## 现场与空间

容器两次正常退出 0，broker 容器移除，三类 VM 列表一致，R190/R21 保护点逐字节一致，R21 仍唯一运行 VM；无新制品。[关机](evidence/r283-park.log) · [保护点](evidence/r283-protected-after.log)

## 剩余验收

消息发布/订阅（PubSub 实例）与断线重连、Kapua/Sparkplug 栈沿原验收；Container 真实引擎仍待补。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/cloud-stack-r283/`。
