# R185 · 正式 GWT 云三成员与受限 SSL 的保存和恢复

父项 #4 原第 1、3、4、5、7、8 组，关联 #12。延续历史完整 IDEA 的选定 SSL 与三个 Raw 成员保存证据，在 Debian 13.7 ARM64 的正式 Main 验收英文保存、中文恢复、失败后的原数据读回与实际 MQTT 连接。完整签收仍为 3/12。[历史原件](../../../reviews/cloud-stack-readback-20261108.md) · [原 14 组](../original-groups-current.md)

## 制品与现场

隔离容器 `yofc-cloud-stack-r185-20261203`，ID `98410c70a760c83e06ba35838e4af42aa6e6d4d82a35d3203188c957bc1d8002`，Root `245:12212145`，machine-id SHA-256 `06b7222e4bfdc02b2d45c875de0bc6cf2519d9a1888db4d4fb0ef15ef4a9780b`。网关无外网、无宿主挂载，PID 1 为 systemd。独立 Mosquitto 2.1.2 与网关共享该网络命名空间，只在回环 28185 监听。[现场](scene.txt) · [MQTT 容器及卷身份](mqtt-identity.txt)

先装 Agent，再装 Core 和五个 sibling，逐件复用已登记的正式归档。Core 为 `c9f65134ed`，GWT 为 R184 的 `d18b904`，Agent 为 `30d02f5` 的 `native-nonroot-v1`。Cloud 归档取自 `3fe51ee`，至本轮 HEAD `6344527` 仅变更 `.gitignore`。JDK 21.0.13.1。七包 273 件载荷、两份 Core API2、实际 Raw provider 和正式 GWT JAR 均与归档相同。沿用 R184 的 552 项构建结果，本轮的提交只更新实装证据。[各包源码和 SHA-256](package-inputs.tsv) · [实装载荷](selected-installed-payload.txt)

## 正式浏览器与业务结果

1. 英文 GWT 通过正式工厂创建选定 Raw MQTT 实例 `r185-raw`，界面提供 RawMqttCloudEndpoint、DataService、MqttDataTransport 三个编辑面。快照按根的 `DataService.target` 和对应的 `DataTransportService.target` 查到正式生成的两个子 PID。英文编辑 DataService 重试 60→61，收到成功回执和成对回读。[单次操作轨迹](browser-dispatch.jsonl) · [配置所引用的三个 PID](snapshot-history.json)
2. 在同一根的独立浏览器会话中保存重试 61→62。实际写入 RPC 返回成功，夹具只拦截随后五次只读配置回读请求。页面提示已保存但无法回读，Apply 禁用。首笔成功写入没有再次发送。新中文会话完整读回 62。独立保存传输成员后，同一中文视图读回回环 broker、31 秒 keep-alive 和三个面板。[回读丢失专项](cloud-readback-failure.json) · [实际提示](cloud-readback-failure.png) · [传输保存](transport-save.json) · [中文回读](cloud-read-zh.json)
3. 原 GWT 的 Security→SSL Configuration 创建专用 `r185-ssl`。两个英文登录分别持有原配置，其中一个保存 `PREFER_CRL`。其余会话用旧版本提交 `CRL_ONLY`，正式服务返回 `CONFIGURATION_CONFLICT`，显示要求重新加载的英文提示。之后从新中文会话读回实际的 `PREFER_CRL`，另行明确保存 `CRL_ONLY`。七份快照的选定值只有两次真实 SSL 模式变化，吊销检查始终为关闭。[旧版本拒绝](ssl-conflict.json) · [中文确认](ssl-recover-zh.json) · [快照序列](snapshot-history.json)
4. 选择原 Raw 并点击真实 Connect/Disconnect 一次。实际 RPC 成功，独立 Mosquitto 收到来自 loopback 的 `r185-raw-fixture`，协议 keep-alive 为 31，CONNACK 为 0。首次浏览器断言把整行拼接文本当成独立词界而退出 1。断言失败后从新会话只读核对同一行状态为 Connected，保留原连接调用。该实装连接使用独立的测试 MQTT broker。[原连接调用摘要](connect-rpc.json) · [独立 broker 原件](mqtt-client.log) · [只读界面](raw-connected-observed.png)
5. 执行同 Root systemd Main 重启。Main PID 和 InvocationID 更新，FD9 写租约、Agent InvocationID、所选快照全量摘要与三个 PID 保持。全新中文会话读回云三成员与 SSL 的最后配置。首次登录探针在 HTTPS 监听建立后、登录内容可用前超时。确认实际认证页 200 且有响应体后，仅重新进行只读浏览器核验。[进程与快照](main-continuity.txt) · [云中文重启读回](cloud-cold-zh.json) · [SSL 中文重启读回](ssl-cold-zh.json)

## 已复现的跨字段编辑缺陷

在已装正式 MQTT Transport 表单保留 broker 地址修改，再修改客户端 ID 并恢复其原值。原 broker 编辑仍显示在表单里，Apply 却变为禁用，实际没有更新 RPC。源代码 `AbstractServicesUi.renderTextField` 在任意文本字段恢复原值时调用整个编辑器的 `setDirty(false)`。修复验收应覆盖单字段恢复时清除状态、多字段仅恢复一个时保留其他编辑及最终真实确认。该用例的原图、零派发和原快照留存。[缺陷复现](transport-dirty.json) · [截图](transport-dirty.png)

范围仍保留其他 Cloud 工厂、受限服务及完整生命周期。本轮 SSL 条目没有业务连接消费者。Raw 三成员已证实连接，应用消息投递沿已保存的其他用例核证。首次三个创建定位失败均在提交前发生，核对实际菜单与 Raw 工厂 PID 后创建一次。早期传输表单的自动化未派发，正式保存用真实逐键事件复验。其他只读定位或登录失败保留退出码。[全部退出码](exit-codes.tsv)

## 停放与复核

两只本轮容器均正常退出 0，broker 两个卷按原身份保留。Docker、OrbStack、Parallels 原运行清单核对保持，R21 继续为唯一运行的测试 VM。只清理来宾私有 tmpfs 中六件与保留正式归档逐字节相同、无打开者的中转副本。目录减少 251,056 KiB，清理窗口宿主可用空间减少 12 KiB，全轮宿主可用净减少 832,656 KiB。原配置、日志和正式归档继续保留。[停放](park.txt) · [目录](cleanup.log) · [宿主磁盘](storage.txt)

本机原件、浏览器脚本与现场位于 `.management-restart-20261201/cloud-stack-r185/`。去敏目录执行 `python3 -B verify.py` 校验操作、快照、网络和失败证据。后续先修复跨字段编辑状态，沿正式 GWT 包复验，再继续按 14 组补余项。
