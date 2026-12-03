# R206 · ContainerInstance 首次消费、实际业务和同 Root 生命周期

父项 #4 原第 6、7、8 组，关联 #12。本轮修复实际 Docker 连接版本不兼容，并走完正式换版、原配置恢复、具名工厂创建、首次消费、实际 HTTP 业务、冷启动、更新、删除及数据保留。完整父项仍 **3/12**。第 6 组此前具名的三个业务缺口，Filesystem Keystore 已由 R205 补齐，ContainerInstance 本轮补上首次消费后的业务原件，AB PLC 和 ContainerInstance 普通产品启动语义继续核证。[R205](../filesystem-factory-r205/README.md) · [原 14 组](../original-groups-current.md)

## 真实失败与正式修复

初装旧正式 Container DEB 后，具名计划 `op-81bba62a-a856-4422-869a-29cdb1edefb1` 已将引擎配置提交为 CORE_COMMITTED。真实 provider 的镜像读取却抛出 `Unable to connect to docker cli`。同一 kurad 身份从专用 Unix socket 查询 `/v1.32/_ping`，实际 Docker 29.1.3 返回 HTTP 400，明确要求最低 API 1.44。此时尚未派发工厂创建号。原配置、快照及四份计划记录先行保存。[实际失败](configure.log) · [引擎拒绝](docker-api132-response.txt) · [原号记录](engine-journal-before/)

生产修复本地提交 `f611b699d2cf55f1d85229491fa6f7e03839848b`。先用 SDK 的 UNKNOWN_VERSION 访问无版本前缀的 `/version`，读取 daemon 的最大和最小 API，再与本 provider 的 1.24–1.44 范围取共同版本。无法交集或版本非法时拒绝，不回落到旧默认请求。发现连接设置 5 秒连接和响应超时，并在使用正常连接前关闭。SDK 继续为 docker-java 3.2.12，包内 Jackson 2 边界保持。Docker 的 API 版本选择及不支持版本的拒绝行为见[官方版本说明](https://docs.docker.com/reference/api/engine/)与 [1.44 规范](https://docs.docker.com/reference/api/engine/version/v1.44/)。

4 项新回归使用实际嵌入 SDK 和 HTTP 传输，覆盖新 daemon、较旧最大版本、旧 daemon 缺最小版本字段，以及六种无交集或非法范围。实际装机使用 Unix socket。旧白名单测试夹具没有提供 `/version` 结果，首次全量构建有两项错误；单独提交 `d4935dc5ac5c6d6f2c5697ea71e424a7df6c1729` 为其区分发现与正常客户端，并保留原白名单断言。随后现行 6 模块正式 reactor 的 **137 项测试全部通过**。[定向回归](negotiation-tests.log) · [首次全量失败](full-test-first-failures.json) · [全量结果](full-test-summary.json) · [正式构建](formal-container-build.log)

修正版按 Debian 实际升序，正式 `dpkg -i` 安装到同一 Root。未重发原引擎配置计划，四份原记录和原两份快照逐字节保持。新 Main 沿原配置读取到三份实际镜像，后续三个 Main 进程代均记录使用 API 1.44。[正式升级](upgrade-container.log) · [原号恢复](engine.log) · [原号换版后记录](engine-journal-after/) · [实际 API](actual-api-selection.log)

## 本轮验收条件

所有操作使用逻辑 PID `r206-f324a82c15bb` 和原业务标识 `6f81ce83-ebc3-4a40-8228-f38076af5f30`。三个业务容器 ID 分别保留于创建、冷启和更新原件中。

| 条件 | 实际结果 |
| --- | --- |
| 正式具名创建 | 已装 GWT 的 `createFactoryComponentRecorded` 只提交一次。原创建号 `op-0cbcb12b-af3f-4e43-b41f-859346d098aa` 为 CORE_COMMITTED，工厂映射、逻辑 PID 和实际 CM 相符。配置回执的 businessHealthVerified 为 false。[创建](create.log) |
| 延迟服务的首次消费者 | 实际 SCR 显示 SATISFIED（4），消费者为空。测试消费者首次 `getService` 后成为 ACTIVE（8），实际类由已安装的 `org.eclipse.kura.container.provider` 提供，并达到 Created。此次实际观察与 R205 测试前已激活的范围分开登记。[调用代码](control/ContainerFactoryProbe.java) · [实际首次消费](create.log) |
| 真实容器业务和资源 | 实际专用 Docker 容器从固定镜像启动，HTTP 18086 返回 20601 和原业务标识。独立 Docker CLI 核对了实际 ID、镜像、非 privileged、32 MiB 内存及 CFS period/quota 为 100000/25000。挂载为本轮独占的 r206-business 卷。[冷启容器](child-cold.json) · [更新容器](child-update.json) |
| 同 Root Main 冷启动 | 正式停止 Main 并确认 PID 0，再启动。Main 6198→7448，原 Root、机器身份、原快照及原创建回执保持。新物理 CM PID 仍映射同一逻辑 PID，再次观察到 SATISFIED、无消费者，首次消费后重新启动实际容器并读回 20601。原业务文件 inode 与内容不变，启动历史追加第二条。[冷启](cold.log) · [独立文件读回](data-cold.json) |
| 具名更新与业务连续 | 当前 revision 下的正式配置计划 `op-eea9da9e-f1f5-49ca-b66a-514e21d09e2e` 为 CORE_COMMITTED。实际 provider 更换容器后 HTTP 返回 20602，CM changeCount 为 2。原卷、原业务文件、三个数据文件 inode 保持，历史追加第三条。[更新](update.log) · [更新数据](data-update.json) |
| 正式删除和保留数据 | 已装 GWT 的条件删除号 `op-57b766e1-8e02-40f4-b656-11b900a5cafe` 为 CORE_COMMITTED。实际 CM、provider 和业务容器均缺席，原卷和三份业务数据保持。[删除](remove.log) · [删除后数据](data-remove.json) |
| 删除后冷启不复活 | Main 再次完全停止后启动至 8939。原创建、更新和删除回执仍可读，配置、服务及容器均未重现，原数据和三条历史保持。[冷启读回](absent.log) · [保留数据](data-absent.json) |

原业务文件 inode 始终为 `12966675`，SHA-256 始终为 `56e6ead2bc60c919a5c92a6eb26ef8be63977db6e42d3ff52f91566e1ed71a0b`。四个配置计划的 request、dispatch、intent、complete 共 16 份原件均按原号保留，离线逐份核对作用域与摘要绑定。配置提交与实际业务健康分别取证。[原记录](journal/) · [关机冷读](cold-read.json)

本轮首个消费者为测试 bundle `test.r206.container-factory`。现有原件证明首次消费后的实际业务，未证明普通产品在无人额外消费时会自行拉起 enabled 容器。Core 的 ConfigurableComponent 绑定使用 ServiceReference，ContainerInstance 本身仅提供 ConfigurableComponent；正式产品调用者与启动、冷启语义须单独核证。[消费者边界](activation-consumer-boundary.md)

本轮经实际安装的 GWT 服务端入口及正式 Core 条件配置 API 验证，产品浏览器交互沿原台账核证。本轮 Docker 访问为隔离引擎的 kurad socket 授权范围，完整 typed broker 和权限组合继续按父项 #3 验收。

## 制品、缓存与源流

JDK 21.0.13.1、Maven 3.10.2，在 macOS ARM64 构建 Java all 架构 DEB 和 DP，在 Debian 13.7 ARM64 正式安装 DEB。Agent 明确沿用 native-nonroot-v1 正式包，六个基础组件沿用 R205 已登记且 SHA 未变的输入。首装顺序为 Agent→Core→四组件，再装 Container。7 仓均为 heyoulin-kura，入场基础包的提交和原摘要、当前源码及新出品逐项登记。[输入](control/input-pins.tsv) · [源流](source-lineage.tsv) · [源码清单](container-source-manifest.json) · [工具链](maven-version.log)

| 制品 | SHA-256 |
| --- | --- |
| 正式 DEB `3.0.0~git20261203104213.d4935dc-1_all.deb` | `1dbcc44ee2e5b0d28bfd9388d65dcf534df9ae13ab5c9df61ff8d564ec19eac7` |
| 正式 DP `kura-container.dp_3.0.0-SNAPSHOT.dp` | `54a3ef20f68c5c358b8da22a329d4ba5cbc648ef72fe3a4ef6d13f7f1f8624f1` |

两件产物均来自登记的 d4935dc，其中生产修复为其父提交 f611b69。DP 的两个 JAR 与本轮 DEB 实装的两个 JAR 摘要一致，DP 的实际安装不计入本轮。七包选定 JAR、Agent ELF 和 runtime_setup 共 **267 份载荷**与实际文件逐件相同。[产物清单](formal-artifacts.json) · [DP 配对](dp-payloads.json) · [已装载荷](installed-payloads.tsv)

本轮薄缓存头使用从实际安装 Core 复制的 API JAR，固定 SHA `848934f92cae06ba8edeb05cf3cd07599e0ecea47fb9404bb46f4d392eb58f34`，显式离线 Maven 路径和只读尾库记录在构建脚本。默认共享缓存的 API JAR 摘要不同，但全部 class 字节相同；本轮仍按实际安装的精确 JAR 配对。构建前后头部 API 摘要保持。[缓存对照](cache-api-comparison.json) · [构建入口](control/build-container.sh) · [精确 API 缓存复建](control/seed-api-cache.py)

## 现场、失败和停放

独占系统容器 `1145acafa21278d1a5155713b6cf4cdb948d2d0e59153f5de804905f68d9c709`，Root `1048610:12956569`。外层网络 none、无宿主挂载，1900 MiB 上限，privileged 用于专用嵌套 Docker。引擎数据路径为 /var/lib/yofc-r206-docker，业务卷标签 org.yofc.kura.fixture=r206-business。宿主 Docker 的个人卷和其他容器没有加入该引擎。[现场](scene.log) · [引擎与镜像](provision-engine.log)

除实际旧版 provider 失败和旧测试夹具外，工作负载预检发现 Alpine BusyBox 没有 httpd，退出 1。尚未派发工厂请求时改用其实际支持的 nc 持续 HTTP 服务，独立 v2 镜像后续实际业务通过，首份镜像保留。关机冷读脚本首次假定外层退出 0 而退出 1，随后只读核对 PID 1 已达 poweroff.target、所有文件系统已卸载、Docker 实际退出 130/PID 0/无 OOM，再按该现场已证实的退出状态完成冷读。失败原件和修复步骤均保留。[工作负载预检](workload-nc-help.txt) · [镜像 v2](workload-image-v2.log) · [关机序列](pid1-shutdown.txt) · [退出码](exit-codes.tsv)

三个正式 Main 均为 kurad、NNP=1、仅 CAP_NET_BIND_SERVICE，持有实际 FD9 写租约，恢复 HTTPS 200。结束前正式停止 Main、Agent、恢复服务和本轮包服务器，再确认无业务容器，停止专用 Docker，正常 systemd poweroff。关机后再次冷读 16 份原记录和 3 份数据均相同。[合法 Main](main-cold.log) · [服务停妥](services-stopped.log) · [外层状态](parked-state.json)

R190 原 Root `246:12555351`、PID 29706 与 StartedAt 保持。R21 原 Root `96:257`、boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 保持，仍是唯一运行测试 VM。未增开或重启测试 VM。[既有现场](protected-after.txt)

## 剩余条件与空间

#4 第 6 组剩 AB PLC 的具名实际业务、其余尚未覆盖的首次消费者、动态 PID 与健康路径。历史 12 项逐 PID 原清单继续缺失，当前制品可核 11 项。本轮的 ContainerInstance 首次消费与已加载本地镜像的实际业务已计入，不重跑。其普通产品启动、冷启语义保持待验；其余 registry、签名等模式继续沿原矩阵核证。其他原 14 组、#7 的旧原号证据缺口、R139 的真实 NM 交还和候选四机终验继续沿冻结范围推进。下一步先核证 ContainerInstance 的正式产品消费者与 enabled 启动语义，再推进 AB PLC 的实际协议读写及同 Root 原数据连续性。

仅清理已核同摘要且无消费者的来宾引擎压缩包副本 183,496 KiB，以及本轮薄缓存和编译副本。工作区目录减少 27,472 KiB，清理窗口宿主可用空间增加 2,924 KiB。源码、正式 DEB/DP、原记录、数据卷和场景均保留。全轮宿主可用空间净减少 1,096,212 KiB，本轮工作区现场为 20,868 KiB，Docker 留存数据另计。全轮净变化包括安装、构建和留证。[逐件清理回执](cleanup.json) · [全轮空间](space.tsv)

运行 `python3 verify.py` 仅读取本目录原件，核对配置计划、首次消费、实际业务、冷启、原数据和现场保护；运行 `shasum -a 256 -c SHA256SUMS` 校验去敏证据。原始私有现场在工作空间 `.management-restart-20261201/container-factory-r206/`。
