# R169 · 工厂计划在派发前拒绝错误类型

父项 #4 的第 4、6、7 组，关联 #12。R168 的已装 GWT 具名入口接收了 Boolean `in-flight.persistence`，直到生产 provider 激活时才发现类型错误。Core 本地 `74ac9271a9` 在具名和普通条件计划的派发前核对当前静态工厂的 metatype，拒绝显式值的类型、容器及元素形态不匹配。同 PID 的替换沿新工厂的 metatype 校验，整批校验先于删除、创建、更新及快照。programmatic provider 继续使用现有验证路径，未声明的动态字段仍沿用原处理方式。[R168 错误原件](../factory-lifecycle-r168/invalid-type-provider.log) · [Core 提交](core-revision)

## 回归、制品与实装

两个新增回归在旧代码分别失败，同 PID 的替换、混合计划、容器上限及空数组类型经修复后通过。JDK 21 以登记 Git 提交和专用 Maven 写缓存复验 Core configuration，311 项全部通过。随后通过正式 build-support、Core reactor 和 ARM64 distrib 入口。候选 Core `6.0.0+api2~git20261202213739.74ac927-1` 的 SHA-256 为 `06dffb13281755e63cfd09ced4bda849b6d4a8238cb2b778f475c43cf1c626b3`。Debian 核对版本高于 R168，提供 API2。Maven 产物、DEB、两处实装的配置服务 bundle 摘要均为 `2ccda25a2d25d57b36b4e3d2483e92a1835808df0303222ccd071c5e60453b75`。[构建与退出码](build-results.txt) · [Debian control](debian-controls.txt) · [正式七包及摘要](stage.log) · [配置 JAR](configuration-jar-pair.tsv)

独立 Debian 13.7 ARM64 systemd 容器 `65dc463d573b…`，Root `229:11961733`。先装 Agent，再装 Core 及 Networking、GWT、Deployment、Wires、Cloud。七包 `ii`、`dpkg --audit` 空，273 件已安装载荷与正式包一致。GWT 与 Cloud 沿用 R168 的原摘要。同一个正式 Main 内用两个新操作号验收。[现场](scene.log) · [版本](installed-manifest.txt) · [273 件载荷](installed-payload.tsv)

| 正式 GWT 服务端入口 | 实际结果 |
| --- | --- |
| Boolean 错值，`op-54ee6a81-dcc3-4bef-94a8-258fcf30ae88` | GWT `ILLEGAL_ARGUMENT`，Core 原号 `REJECTED`，原因 `INVALID_ARGUMENT`。CM 行和服务注册均缺席，快照集合及每份 SHA-256 保持，无派发意图。 |
| 合法字符串 `memory`，`op-0751b0cd-d06e-4956-8706-37849d308f80` | `CORE_COMMITTED`，生产 MQTT provider 可用。独立回环 Mosquitto 订阅者收到精确消息，broker 留有 QoS 1 PUBACK。 |
| 停止并启动正式 Main | 在同 Root 只读核对拒绝原号，仍为 `REJECTED`。合法配置逻辑 PID 和原操作保持，新 Main 重新连接，另一条消息送达。两次 Java Main 有不同 InvocationID，使用原 FD9 合法写租约，原快照摘要保持。 |

[创建和拒绝](live-create-typed.log) · [原号冷读](live-cold-typed.log) · [拒绝持久回执和无派发意图](journal-readonly.log) · [真实投递](broker-delivery.log) · [Main 前](main-before.log) · [Main 后](main-after.log)

外层核验脚本在冷读探针已退出 0 后返回 127，原因是脚本读取中被修改。此后只执行最后的 Main 与回执读回，两者均退出 0。两台测试容器均已正常停止，原 R21 boot 保留。仅清理本轮可重建独立缓存、已在正式制品目录保留的同摘要 DEB 副本、保留探针 JAR 内的编译类。工作区实测减少 201,880 KiB，宿主该清理窗口可用空间增加 200,928 KiB。原现场及制品目录为 `.management-restart-20261201/factory-types-r169/`。[失败和续验](finish-wrapper.log) · [所有实装退出码](exit-codes.tsv) · [停放](park.log) · [磁盘读回](cleanup.tsv)

本轮覆盖实际 GWT 服务端创建、静态 metatype 类型准入、R168 失败的正反例及正式 Main 重启。其他 provider 的业务消费和更广的值约束仍按原 14 组逐项核验。完整父项 **3/12**。[14 组](../original-groups-current.md)

冷核运行 `python3.12 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS`。
