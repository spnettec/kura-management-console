# R148 · WireAsset 更替、PreparedRead 释放与 OPC UA 写入归属

父项 #4。本轮覆盖 WireAsset 的实际 Wires 输入和输出。Configuration Admin 创建正式的 WireAsset 工厂组件，Equinox WireAdmin 建立两条连接，由测试 Producer 发送 WireEnvelope、测试 Consumer 收取 WireAsset 发出的 WireRecord。WireAsset、WireHelper、Equinox 与 OPC UA Driver 都来自正式 Debian 包。每条成功记录同时核对发送方 PID、assetName 和整数值。完整父项仍为 3/12。[完整运行日志](final.log)

## 业务读写

两个独立 OPC UA 软件端点只监听本机回环地址，各自保存一个可写 Int32 节点。WireAsset 处理一次有值的输入时先读取并发出原值，再写入输入值。

| 操作 | Wire 输出或独立读回 |
|---|---|
| 注册 A 并经 WireRecord 写入 14821 | 原值 14811，随后读取 14821 |
| 注册优先级更高的 B 并写入 14822 | 原值 14812，随后读取 14822 |
| 撤销旧 A，重新加入低优先级 A | 两次触发都从 B 收到 14822 |
| 撤销 B，回退到 A | 从 A 收到其先前保存的 14821 |
| 撤销最后一个 Driver，再输入 14888 | Wire 接收端在观测窗口内无输出。全新 OPC UA 客户端分别从 A、B 读回 14821、14822 |

DS 两次换代均核对服务引用和实际绑定对象。回环端点采用匿名会话，CryptoService 为测试绑定。真实证书会话、物理设备和已安装网关上的同 Root 换版另有各自门禁。

## 优化读取的生命周期

使用可计数 Driver，沿同一 WireAdmin 链触发真实业务读取。首次优化读取到普通读取、普通读取到下一优化读取、撤销后回退、同一实例重新注册及组件停用均按预期运行。三次创建的 PreparedRead 共执行三次、关闭三次；普通路径执行三次。重复关闭和关闭后执行的计数均为零。为区别内部缓存遗留与输出结果，探针也只读检查了 WireAsset 的 preparedEmit 字段。旧 Core 5774072 在替代 Driver 已输出 14802 后仍保留前一 prepared emitter，进程退出 1。R147 的 Core 在同一位置已清除引用，随后完成全部序列。[旧包失败记录](old.log) · [当前包计数及输出](final.log)

## 制品配对

| 制品 | 构建提交 | SHA-256 |
|---|---|---|
| Core ARM64 | fe99316fbd | 8a899a199e530c3c26f62cae17fac2444584c658b872c2873a8703cdf29b418a |
| 本轮 Wires，架构 all | b9d063c83f | b5bb21984ee0814a5d951a0b98b133b8a22d3c8584bd8354f50f1938b206355b |
| OPC UA，架构 all | 31c6363c75 | f42c821289fc8c0fc1db0335ab0cdc770d0d332f340497989ab953cdd6fed530 |

历史 Wires 的 78a8ddd 到本轮 b9d063c 仅改 .gitignore。第一次按 basename 解包时发现，历史 Wires 与 R147 Core 在不同载荷目录带有同名、不同字节的 script-provider，旧解包器退出 1。保留两份原 DEB，以完整成员路径区分其内容。随后使用 JDK 21 和 Maven 3.10.2，从独立 checkout 重建 Wires 正式包。私有 Maven 缓存以 41 个同时匹配 R147 正式 DEB 和 Core reactor 的 JAR 为输入，R137 缓存作为 Maven 查找依赖的后备目录。Wires 根 reactor 的 clean install 退出 0，另运行完整模块 test，399 项通过，失败、错误、跳过均为 0。[历史差异](historical-overlap.tsv) · [41 个输入摘要](seed.tsv) · [模块测试结果](tests.tsv)

新包与 Core 共带的 Equinox WireAdmin 和 script-provider 两项逐字节一致。WireAsset 和 WireHelper 的 JAR 各自在 Wires DEB、reactor、私有 Maven 缓存中一致。独立 Equinox 启动时核对七条运行接线，WireAsset 基类来自 Core 的 Asset provider，Wire、Channel、Driver API 来自 Core 的 API bundle。Debian 13 的 dpkg 比较确认新 Wires 版本高于前序包。全部证据来自解包的正式载荷和宿主隔离框架。网关 dpkg 安装、停机及同 Root 冷续配仍沿对应现场验收。[完整载荷](rebuilt.tsv) · [共享项](shared-jars.tsv) · [组件摘要](paired-jars.tsv) · [版本顺序](order.txt) · [命令退出码](commands.tsv)

## 冷读与复验

本机工作空间中，新 Wires 位于 `.management-restart-20261201/wire-asset-prepared-r148/artifacts/`，Core 位于 `.management-restart-20261201/asset-driver-replacement-r147/artifacts/`，OPC UA 原包位于 `.management-restart-20261201/message-api-r50/source/kura-opcua/distrib/target/deb/`。核对表中摘要后，以下命令在新目录执行。core、wires、opc 分别是三个 DEB 的绝对路径，peer_python 指向 R147 已验证的 Python 3.12 和 asyncua 2.1.0 环境，JAVA_HOME 指向 JDK 21。

```sh
scope=$(mktemp -d)
control="$PWD/kura-management-console/docs/checkpoints/20261201/wire-asset-prepared-r148/control"
python3 "$control/extract.py" "$scope/payloads" "$core" "$wires" "$opc" > "$scope/payloads.tsv"
"$peer_python" "$control/peers.py" "$control/run.sh" "$scope/run" "$scope/payloads"
```

旧包反例可用独立目录仅解包 R140 Core 与历史 Wires，直接执行 run.sh，等待 released prepared emitter retained 断言。两份关联系统的原始发行包和本轮最终、前序反例现场保留。首次清理检查检测到 IntelliJ 的 Java 进程，在删除前退出。核实其命令行、cwd、打开文件及 Docker 挂载后，只移除本轮可复原的三份中间解包目录与私有 Maven 缓存。目录减少 1,074,364 KiB，宿主可用增加 840,580 KiB。R21 保持原 boot，R139 保持关机。[清理实测](cleanup.tsv) · [VM 身份](gateways.txt)

父项 #4 下一步按原 14 组核对未注册配置 writer 的归属和审计，以及正式最低版本准入的证据。原 UNKNOWN 仍需在原 Root、原 ID 和原围栏内核定。
