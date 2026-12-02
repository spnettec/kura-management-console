# R168 · MQTT 延迟工厂与原回执跨 Main 重启

父项 #4 原第 4、6、7 组，关联 #12。2026-12-03 在独立 Debian 13.7 ARM64 systemd 容器 `86739da5ffd1…`、Root `229:11959366` 验收。正式 Agent 先于 Core，随后安装 Networking、GWT、Deployment、Wires 和 Cloud，七包均为 `ii`。使用已有登记制品。Core `7cbf79b` 到工作树 `0491dee4d4` 只有脚本引擎的测试改动，Agent `7c049a5` 后是文档，Cloud `3fe51ee` 后是 `.gitignore`，其余四件与当前提交对应。JDK 21 编译的观察 bundle 运行在正式 Main 内。共核对 273 件已安装载荷，包含两处同摘要的 API JAR 和 Core 的 Paho JAR。[正式包及 SHA-256](stage.log) · [已安装版本](installed-manifest.txt) · [实际载荷](installed-payload.tsv) · [登记 HEAD](current-heads.tsv) · [探针编译](probe-build.log)

## 有效配置的实装结果

- 已装 GWT 的具名创建后端接收新原号 `op-dd0836b8-e305-488f-af53-518d93f57e35`，创建生产 MQTT transport 工厂 PID `r168-bfa03271600b`。Core 回执是 `CORE_COMMITTED`，同一回执明确表示业务健康另行验证。操作经实际 GWT 服务端共享入口提交。[创建时回读](live-create-typed.log)
- SCR 描述为延迟组件。显式业务消费前，OSGi 记录已取得该注册的唯一 bundle 为 `org.eclipse.kura.core`，实例已 `ACTIVE`。Core 的 SSL 管理器持有跟踪该组件所公开的 `SslServiceListener` 的服务跟踪器。测试观察者取得服务前没有握手，显式连接后才向独立、回环专用的 Mosquitto 发出 QoS 1。独立订阅者收到带原号的精确字节，broker 同时记录转发及 PUBACK。测试消费过程中 CM `changeCount` 保持 1。[探针](MqttFactoryProbe.java) · [实收](create.subscriber) · [broker](broker-delivery.log)
- 停止正式 Main 至 PID 0 后在同 Root 启动。新 Main PID、systemd InvocationID 和底层 CM 生成实例号均变化，逻辑 PID、选定 broker URL、原操作回执和三份快照的摘要保持。再次接收的测试报文带 `cold` 后缀。两次 Main 都有合法 Java 进程身份、NNP 1、FD 9 写租约和恢复 HTTPS 200。[前](main-before.log) · [后](main-after.log) · [原号冷读](live-cold-typed.log) · [实收](cold.subscriber)

## 失败和证据范围

首次安装准备在夹具 hostname 断言处退出 1，修正后安装完成。broker 首次因测试配置文件权限退出 3，修正文件读取权限后启动，尚无业务派发。首次探针对未带 `op-` 前缀的编号只读被拒，尚未调用创建。另一新号使用了将 `in-flight.persistence` 错设为 Boolean 的探针输入，GWT 记录为 `CORE_COMMITTED` 并返回，实际 MQTT provider 激活日志显示 `ClassCastException`，连接前失败。该原号及原数据原地保留。后续用符合已装 metatype 的字符串 `memory`、新 PID 和新编号验收有效配置。该直接服务端入口的类型错误准入仍有缺口。首个运行时断言将产品已消费的 `ACTIVE` 误判为失败，修正后用 `getUsingBundles()` 区分真实消费者。[原失败](live-create-canonical.log) · [原号续读及连接失败](live-cold.log) · [类型堆栈](invalid-type-provider.log) · [命令退出码](exit-codes.tsv)

历史 12 项来自另一套运行集。当前七包静态声明验证 8 个同包匹配的延迟工厂，源树同条件扫描记有 11 个。后两数有各自的边界，不能补齐缺失的历史逐 PID 原清单。本轮实证覆盖生产 MQTT transport，其他 provider 的运行消费和动态 PID 仍按原第 6 组核验。实际浏览器点击以及整机换内核启动代未验。完整父项仍为 **3/12**。[源码声明](source-declarations.tsv) · [已装声明](installed-payload.tsv) · [原第 6 组](../original-groups-current.md)

测试网关和 broker 已正常停止，均退出 0，无挂载。入场与停放清单一致，R21 作为唯一运行测试 VM 保留。清理三个与保留 JAR 逐字节相同且无打开者的探针编译文件，共 48 KiB。整轮保留容器数据后，宿主可用空间减少 567,588 KiB。完整现场在工作区 `.management-restart-20261201/factory-lifecycle-r168/`。[停放](park.log) · [空间](cleanup.tsv)

冷核在证据目录运行 `python3.12 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS`。
