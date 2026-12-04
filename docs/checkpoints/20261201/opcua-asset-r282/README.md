# R282 · 经正式 REST 建立 OPC UA Asset 接线图，实际读取回环端点并跨 purge/冷启/重装

推进父项 #4（OPC UA Driver/Asset 实际读取），关联 #3/#12。在 R279 的 Driver 工厂实例之上，全部经**正式 REST** 建立 Timer → OPC UA Asset → Logger 的接线图，Asset 每 2 秒从独立回环端点读到 `sample=17511`（与独立客户端读回一致）；随后已装态直接 purge、包缺席 PID 1 冷启、原包保留重装，读值随包去留。**本轮通过的是业务读取与包生命周期的组合路径。** 完整父项仍为 **3/12**。[R279](../opcua-retention-r279/README.md) · [R175](../asset-ui-r175/README.md) · [R147](../asset-driver-replacement-r147/README.md)

## 现场与制品

新隔离 Debian 13.7 ARM64 容器（`yofc-opcua-asset-r282-20261205`），六包与 R279 相同，OPC UA 包复用 R279 的同一 deb（SHA-256 `32ff67cb…`）。独立对端是共享网络命名空间的 `asyncua` 回环端点 `opc.tcp://127.0.0.1:17500`（`ns=2;s=sample=17511`、`readOnly=17512`），独立客户端读回一致。[输入清单](evidence/input-pins.tsv) · [对端](evidence/r282-peer-ready.txt) · [对端身份](evidence/r282-peer-identity.txt)

## 正式 REST 接线图做法（已核实）

- Driver：`POST /services/configuration/v2/factoryComponents`，`org.eclipse.kura.driver.opcua` → `r282-opcua-driver`（`endpoint.ip=127.0.0.1`、`endpoint.port=17500`）。
- 接线图：`PUT /services/wire/v1/graph/snapshot`，请求体 `ComponentConfigurationList` 只有 `configs`（带 `takeSnapshot` 即 400）。必须含 `org.eclipse.kura.wire.graph.WireGraphService` 的 `WireGraph` 字符串：`{"components":[{"pid","inputPortCount","outputPortCount"}],"wires":[{"emitter","receiver","emitterPort","receiverPort"}]}`（形状由 `WireGraphJsonMarshallUnmarshallImpl` 决定）。每个组件一个 config，`properties` 内必须有 `service.factoryPid`（外层 `factoryPid` 被忽略）；**组件不要先用 `factoryComponents` 预建**，否则 `updateGraph` 报 `pid already exists`；Asset 由服务先删后建。
- **通道属性键格式（两处夹具错误的根因）**：Asset 自身属性是 `<通道>#+<属性>`（如 `sample#+enabled`、`sample#+type`、`sample#+value.type`，`ChannelProperty.parse` 取 `#` 前为通道名、`#` 后为属性名，而属性常量本身带 `+`）；Driver 专属属性是 `<通道>#<属性>`，OPC UA 的 `node.id` 只填标识符 `sample`，命名空间用 `node.namespace.index=2`。写成 `+sample#type` 或 `ns=2;s=sample` 都会得到"通道不存在/BadNodeIdUnknown"。
- Logger 置 `log.verbosity=VERBOSE`，每条报文记录 `Received WireEnvelope from …` 与 `sample : 17511`。
- Asset 的直接读取：`GET /services/assets/r282-asset`（通道列表）、`POST /services/assets/r282-asset/_read`（`{"channels":["sample"]}`）。[接线图请求](evidence/r282-wire-graph-input.json) · [首次 200](evidence/r282-wire-state.log) · [最终请求](evidence/r282-wire-apply-7.log) · [拓扑](evidence/r282-wire-topology-final.json)

## 结果

| 步骤 | 观察 | 证据 |
| --- | --- | --- |
| 接线图建立 | PUT 200；两条连线 Done；四实例在 `pidsWithFactory` | [状态](evidence/r282-wire-state.log) |
| 夹具修正 | 通道键改为 `sample#+…`、`node.id=sample` 后：`GET assets` 返回 `sample READ INTEGER enabled`；REST `_read` 返回 `SUCCESS value=17511`；日志 `Connecting to OPC-UA...done` 与每 2 秒 `Received WireEnvelope … sample : 17511` | [修正链](evidence/r282-asset-channels-fixed.log) · [成功](evidence/r282-asset-read-success.log) |
| 已装态直接 purge → 重启 Main | 通道配置保留；`_read` 500（Driver 缺席），Timer 仍触发并记 `Driver not attached` 16 次，0 条报文 | [purge](evidence/r282-purge-direct.log) · [读回](evidence/r282-asset-purged-2.log) |
| 包缺席冷启 | 新 PID 1（23:56:45），audit 空，包缺席；通道配置保留，`_read` 500，0 条报文 | [读回](evidence/r282-asset-cold-absent.log) |
| 原包保留重装 → 重启 Main | 9 文件载荷与 R279 首次实装逐一相同；Driver 重新附着后 REST `_read` `SUCCESS 17511`，Logger 恢复 `sample : 17511`（8 秒内 7 条）。对端在容器冷启期间网络命名空间失效导致首次连接失败，重建对端后 Driver 自动重连成功（44 次连接尝试计数含失败） | [重装](evidence/r282-reinstall-retained.log) · [载荷](evidence/r282-payload-identical.txt) · [恢复](evidence/r282-asset-restored-2.log) |

本轮 47 条记录中 rc≠0 的九条全部是夹具脚本错误（接线图格式迭代 5 次 400、restart 脚本两次未执行、以及两份未推入容器的脚本），不作产品判定。[退出码](evidence/r282-exit-codes.tsv)

## 登记

1. 夹具教训已固化：通道键两段格式（Asset `<通道>#+<属性>` / Driver `<通道>#<属性>`）与 OPC UA `node.id` 只填标识符；共享网络命名空间的对端容器在宿主容器 poweroff 后命名空间失效，必须重建对端而不是只 `docker start`。
2. 产品观察（非缺陷判定）：Driver 在 Kura 启动后才附着，Asset 在此前每次 Timer 触发都记一条 `Driver not attached` WARN；Driver 附着后 Asset 不需要重启即恢复读取。OPC UA 包 purge 后 Asset 的通道配置与 `GET assets` 通道列表保持，`_read` 返回 500 `Something went wrong`（无诊断信息）——该错误体的可读性供 #4/#7 核定。

## 现场与空间

容器两次正常退出 0，对端容器移除，log4j 改动已还原（摘要 `da10ce94…` 与原件一致），三类 VM 列表一致，R190/R21 保护点逐字节一致，R21 仍唯一运行 VM。本轮无新制品，无构建目录需清理。[关机](evidence/r282-park-2.log) · [log4j](evidence/r282-log4j-restored.txt) · [保护点](evidence/r282-protected-after-3.log)

## 剩余验收

Asset 的写入通道、listen/订阅与端点切换沿 R147/R175 原件；Cloud 三成员经 broker、Container 真实引擎的业务层仍待补。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/opcua-asset-r282/`。
