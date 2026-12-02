# R147 · Asset 在 OPC UA Driver 更替后的真实读取

父项 #4。本轮补齐 R62 之后 Core Asset 与 OPC UA Driver 在注册、更替、撤销和回退时的业务读取证据。完整父项仍为 3/12。其余消费者、真实网关接管和系统安装门禁仍按冻结台账逐项核验。

## 实测结果

正式前序 Core 在真实 OPC UA 服务上复现了断读。Asset 起初从 A 读到 14701，优先级较高的 B 注册后读到 14702。删除 A 的 Configuration Admin 工厂配置后，B 的注册仍在，Asset 随后报 Driver not attached，原包进程退出 1。[原包日志](old-real-peer.log)

新 Core 的同一业务路径得到下列结果。每个值由正式 DS Asset 经正式 OPC UA Driver，从本轮创建的回环 OPC UA 端点实际读取。BOUND 是 Asset 当前选中的 Driver 实例与平台注册引用逐一比较后的服务 ID；ID 仅在该次框架启动期间有效。[新包日志](final-real-peer.log) · [独立冷读及五条 OSGi 接线](wires-verified.log)

| 操作 | 实际读取 | 当前服务 ID |
|---|---:|---:|
| 注册指向端点 A 的首个 Driver | 14701 | 49 |
| 注册指向 B 的高优先级 Driver | 14702 | 50 |
| 撤销指向 A 的旧注册 | 14702 | 50 |
| 再注册低优先级 A | 14702 | 50 |
| 撤销高优先级 B | 14701 | 51 |
| 撤销最后一个 Driver | Driver not attached，符合预期 | 无 |

同一 Asset 还通过独立的受控 Driver 检查，覆盖优先级调高、同优先级时按原 service.id 选择、PID 变更导致离开及重新匹配、缺失 PID 和不相关 PID、含通配符、括号与反斜杠的字面 PID。读取同时检查 ChannelFlag.SUCCESS、整数值及服务实例的调用次数。真实 OPC UA 测试使用两台软件端点的匿名会话；探针为 DS 提供 CryptoService 测试绑定，任何加解密方法调用都会使测试失败。此处证明本机业务服务生命周期，物理设备、证书会话与网关实装各自保留原验收范围。

## 来源和构建

| 制品 | Git 与版本 | SHA-256 |
|---|---|---|
| 前序 Core ARM64 | 5774072 · 6.0.0+api2~git20261202164200.5774072-1 | 17dc35675d72014811c9014c48bb960feb52c974e21dbb14535599f845b7546b |
| 修复 Core ARM64 | fe99316fbd · 6.0.0+api2~git20261202181633.fe99316-1 | 8a899a199e530c3c26f62cae17fac2444584c658b872c2873a8703cdf29b418a |
| OPC UA 正式包（架构 all） | 31c6363 · 2.0.0+api2~git20261201190904.31c6363-1 | f42c821289fc8c0fc1db0335ab0cdc770d0d332f340497989ab953cdd6fed530 |

Core 基线为 4b67a3b78c，修复提交为其直接后继，且包含前序打包提交 5774072。使用 Temurin 21.0.13.1、独立 Git checkout 和 R137 Maven 缓存的私有 APFS 副本。先执行 build-support 和 Core reactor 的 clean install，再通过 distrib/pom.xml 的 arch-aarch64 profile 正式打包。三个 Maven 阶段退出 0。两个变更模块另跑全部单元测试，146 + 38 项通过，跳过 0。Debian 13 的 dpkg --compare-versions 确认新版本高于前序，退出 0。API、util、Asset 的包内 JAR 分别与当前 reactor 和私有 Maven 输出 SHA-256 相同。新旧框架均从正式 DEB 解包载荷启动。[构建结果](build-summary.txt) · [载荷清单](formal-payload.tsv) · [三方摘要](verified-payload.tsv) · [版本比较](version-order.txt)

修复使用按 Driver 类型和字面 PID 匹配的单服务跟踪器。跟踪器使用 OSGi 注册的优先级及 service.id 选择实际实例。替换 Driver 时，Asset 也向使用方通知旧 PreparedRead 已释放。初次离线跑单测缺 Surefire 依赖，使用联网的私有缓存补齐，再次离线运行 184 项通过。初版测试探针误用 Asset 通用字段前缀传递 OPC UA 的 node.id，服务返回 BadNodeIdUnknown，诊断中能看到有效值仍为 MyNode。修正为 Driver 字段后才计入上述成功结果。[诊断日志](opc-diagnosis.log) · [命令退出码](commands.tsv)

## 复核入口

本机正式新包位于工作空间的 `.management-restart-20261201/asset-driver-replacement-r147/artifacts/kura-core.deb`。前序包在同级 nm-handback-publication-r140/artifacts/kura-core.deb，OPC UA 包在 message-api-r50/source/kura-opcua/distrib/target/deb。先按表核对三份文件 SHA-256。下面以工作空间根为当前目录；core、opc 指向已核对的两个 DEB，peer_python 为装有 [锁定版本](peer-versions.txt) 的 Python 3.12，JAVA_HOME 指向 JDK 21。每次用新的目录运行。

```sh
scope=$(mktemp -d)
checkpoints="$PWD/kura-management-console/docs/checkpoints/20261201"
control="$checkpoints/asset-driver-replacement-r147/control"
mkdir "$scope/inputs"
python3 "$checkpoints/api-wiring-r62/extract.py" "$scope/inputs" "$core" "$opc" > "$scope/payloads.tsv"
R147_ROOT="$scope" "$peer_python" "$control/peers.py" "$control/run.sh" candidate "$scope/inputs"
```

在另一新目录改用前序 Core 并设置 R147_OPC_ONLY=1，可独立复现旧包真实 OPC UA 断读。两个端点只监听 127.0.0.1 并在退出时关闭。R21 原 boot 和 R139 关机状态保留。本轮清理了新建、无挂载且无进程打开的私有 Maven 副本，目录减少 17,306,908 KiB，宿主可用增加 51,944 KiB；清理前后两个 Core DEB 摘要一致。[清理计量](cleanup.tsv) · [虚拟机状态](running-vms.txt)

下一步沿 R62 的七个消费组继续核验 Wires 真实 WireAsset 的 prepared read 更替、释放及输出，并复核剩余服务所有者的注册与撤销。
