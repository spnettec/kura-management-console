# R282 · 经正式 REST 建立 OPC UA Asset 接线图；未观察到报文流（未通过，原因待定）

推进父项 #4（OPC UA Driver/Asset 实际读取），关联 #3/#12。目标是在 R279 的 Driver 工厂实例之上，用正式 REST 建立 Timer → OPC UA Asset → Logger 的接线图并读回对端 `ns=2;s=sample=17511`。**接线图与两条连线已被产品接受并创建，但观察窗口内没有任何 WireEnvelope、OPC UA 连接或样本值；原因未定位，本轮不作通过。** 完整父项仍为 **3/12**。[R279](../opcua-retention-r279/README.md) · [R175](../asset-ui-r175/README.md)

## 现场

新隔离 Debian 13.7 ARM64 容器（`yofc-opcua-asset-r282-20261205`），六包与 R279 相同，OPC UA 包复用 R279 的同一 deb（SHA-256 `32ff67cb…`），对端仍是共享网络命名空间的 `asyncua` 回环端点 `opc.tcp://127.0.0.1:17500`。[输入清单](evidence/input-pins.tsv) · [对端](evidence/r282-peer-ready.txt) · [Driver](evidence/r282-driver-create.log)

## 正式 REST 接线图入口（已核实的做法）

`PUT /services/wire/v1/graph/snapshot`，请求体是 `ComponentConfigurationList`（只有 `configs`，带 `takeSnapshot` 会被当作未知字段而 400）。其中必须含 `org.eclipse.kura.wire.graph.WireGraphService` 的 `WireGraph` 字符串属性，其 JSON 形状由 `WireGraphJsonMarshallUnmarshallImpl` 决定：`{"components":[{"pid","inputPortCount","outputPortCount"}],"wires":[{"emitter","receiver","emitterPort","receiverPort"}]}`。每个组件另给一个 config，`properties` 内必须有 `service.factoryPid`（外层 `factoryPid` 字段被忽略）；**组件不要先用 `factoryComponents` 预建**，否则 `updateGraph` 报 `pid already exists`；Asset 由服务删除后重建。通道属性前缀是 `+<通道>#`（如 `+sample#node.id=ns=2;s=sample`、`+sample#value.type=INTEGER`）。五次 400 的演进见 [退出码](evidence/r282-exit-codes.tsv) 与 [请求原件](evidence/r282-wire-graph-input.json)。[最终 200](evidence/r282-wire-state.log) · [拓扑读回](evidence/r282-wire-topology-final.json)

## 观察结果

| 项 | 结果 |
| --- | --- |
| PUT 接线图 | 200；`WireGraphServiceImpl` 记录 `Creating wire between r282-timer/0 and r282-asset/0` 与 `…r282-asset/0 and r282-logger/0`，均 Done；四个 r282 实例在 `pidsWithFactory` 列出 |
| 报文流 | 约 40 秒观察内 `Received WireEnvelope` 0 条、`Connecting to OPC-UA` 0 条、样本值 0 条 |
| 其他 | 无 `failed to start timer`、无 Wire 相关 ERROR；两条 WARN 来自预建实例的删除阶段 |

## 续查（DEBUG 开启后）

- 把 `log4j.xml` 中 `org.eclipse.kura.internal.wire` 调到 DEBUG 后重启：`Timer` 正常 `Activating...Done`，`WireAsset` 激活，Timer 线程 `WiresTimer_r282-timer_*` 每 2 秒触发；Driver 在 Kura 启动后才 `Activating OPC-UA Driver... Done`，期间 Asset 记录 `Driver:r282-opcua-driver not attached`，随后不再出现。[DEBUG](evidence/r282-debug-after-restart.log)
- 发现并修正通道属性键：`ChannelProperty.parse` 要求 `<通道名>#<属性>`（**无 `+` 前缀**，`+` 只是 metatype 模板前缀）。以正确键 `sample#enabled/type/value.type/node.id` 再 PUT 接线图返回 200，Asset 重新加载配置，`pidsWithFactory` 读回的属性键已是 `sample#…`。[修正请求](evidence/r282-wire-apply-7.log)
- 再次重启 Main 后：Timer 持续触发、Driver 随后激活并附着，但**仍然没有 OPC UA 连接、没有 `Received WireEnvelope`、没有样本值**。[重启后读回](evidence/r282-asset-read-7.log)

剩余假设收窄到：`BaseAssetConfiguration.hasReadChannels` 的计算时机/通道属性解析（`emitAllReadChannels` 在 `hasReadChannels()` 为假时直接跳过读取，与"无连接日志"一致），或 OPC UA Driver 的 `read()` 未被调用。仍不能归因产品或夹具，需在 DEBUG 下核对 `getAllReadRecords()` 为空的原因。log4j 改动已还原（`log4j.xml` 摘要与原件一致），容器再次正常退出 0 停放。

## 现场与登记

容器已 `poweroff` 退出 0 停放，对端容器已移除，三类 VM 列表一致，R190/R21 保护点逐字节一致，R21 仍唯一运行 VM。R282 没有改动任何产品仓库。下一步先在 Kura 日志开 DEBUG 看 Timer 的 `Activating Timer...` 与 `SimpleTimerExecutor`，再决定是否是产品缺陷。[关机](evidence/r282-park.log) · [保护点](evidence/r282-protected-after.log)
