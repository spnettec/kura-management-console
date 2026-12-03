# R205 · Filesystem Keystore 实际工厂生命周期

父项 #4 原第 6、7、8 组，关联 #12。本轮补第 6 组具名 provider 的业务原件。正式 GWT 服务端具名入口创建和删除 Filesystem Keystore，实际生成私钥、签名、生成 CSR，并核对同 Root 两次 Main 冷启动后的持久结果。完整父项仍 **3/12**。R193 及后续已经通过的中心故障场景未重跑。

## 本轮通过的条件

| 原条件的本轮范围 | 实际结果 |
| --- | --- |
| 正式具名创建与真实 provider | 安装后的 `GwtComponentServiceInternal.createFactoryComponentRecorded` 创建逻辑 PID `r205-f93dde098db3`。原号 `op-406ad2fd-fc24-47f1-b0ee-b92a3ce4cd94` 为 CORE_COMMITTED，创建映射与实际工厂相符。配置回执的 businessHealthVerified 为 false，业务另行实测。[创建](create.log) |
| 私钥、证书、CSR 与文件读写 | 实际 `org.eclipse.kura.core.keystore` 提供 KeystoreService，生成 RSA 2048 私钥，使用该私钥签名并验证。独立打开实际 PKCS12，再次核对私钥签名和证书。后端生成的两个公开 CSR 均经 OpenSSL 验签，公钥与原证书相同。[公开材料](public-check.log) · [测试调用源码](control/FilesystemFactoryProbe.java) |
| 密码配置与动态 PID | 原始 CM 密码为加密字符串，ConfigurationService 解读为原 Password。业务调用前后 CM changeCount 不变，快照中不存在本轮明文密码。Main 冷启动后物理 CM PID 改变，逻辑 PID 与原创建回执保持。[冷读](cold.log) |
| 同 Root 冷启动保留 | 正常停止 Main 并确认 PID 0，再正式启动。Main 从 3923 变为 4902，InvocationID 改变；Root、机器身份、原两份快照、PKCS12 内容和 inode 保持。实际 provider 仍可签名并生成 CSR。[冷启动](restart-cold.log) · [合法 Main](main-cold.log) |
| 正式删除与业务文件保留 | 用当前 revision 调用已装 GWT 的 `deleteFactoryConfigurationRecorded`，新删除号 `op-8b1d5dff-4a2f-4034-9b3a-03a079248b28` 为 CORE_COMMITTED。CM 和服务均消失，原 PKCS12 保留，独立文件 reader 的真实私钥签名通过。[删除](remove.log) |
| 删除后冷启动不复活 | 再次确认 Main PID 0 后启动至 5708。原创建与删除回执冷读仍成功，工厂配置与服务均未出现。保留的密钥库、证书及原 inode 不变。[删除后冷读](absent.log) · [冷启动](restart-absent.log) |

四阶段密钥库 SHA-256 均为 `26a468087fdd56d0b2090062e184226bc92af0404d921e8dff938756a786ea30`，原 inode 为 `1048610:12955458`。原证书指纹为 `c9f0c681b92afeaf409d9c10cab05491115df6c51c1d286d591818e328ed10f5`。创建和删除的 request、dispatch、intent、complete 共八份原件已保留，离线核对计划范围、原号及两级摘要绑定。[原始记录](journal/) · [关机后冷读](cold-read.json)

Filesystem Keystore 在通用 GWT 工厂菜单中按产品定义隐藏。本轮经实际安装的 GWT 服务端入口调用，未增加测试专用产品 API，未将此计作可见浏览器交互。它声明为延迟服务，但创建时已被 `org.eclipse.kura.core.certificates` 和 `org.eclipse.kura.rest.keystore.provider` 消费，测试前状态已为 ACTIVE。冷启后实际 NM 也消费它。本轮证明实际消费者、业务与逻辑 PID 连续，不声称证明第一次消费者使 SATISFIED 转为 ACTIVE。

本轮使用隔离显式密码、`randomize.password=false` 和 `crl.management.enabled=false`。随机密码更新、CRL 模式和其余首次消费者条件没有由本轮签收。

## 正式制品与源流

复用已登记且 SHA-256 未变的正式包，不重复构建。六仓均在 `heyoulin-kura`，入场 HEAD 与各包登记提交相同且工作树干净。Agent 明确使用 `native-nonroot-v1` profile。[原正式包回执](agent-package.json) 安装入口按 Agent→Core→Networking/GWT/Deployment/Wires 执行，无共享 Maven 缓存参与本轮。探针用 JDK `21.0.13.1` 和从本轮实际安装位置复制出的 API、Equinox、CM、SCR 四个 JAR 编译。[实际安装命令与回执](install.log)[输入 SHA 与提交](input-pins.tsv) · [六仓核对](source-lineage.tsv) · [安装版本](installed-versions.tsv) · [编译及 classpath SHA](probe-build.log)

| 制品 | 源提交 | SHA-256 |
| --- | --- | --- |
| Core ARM64 DEB | `e15d27c9aec5f07c1a75a77b963f01fcca53718e` | `9ef02780a165f1f7c2030e1cbc4123545a5d9f30ca39ffcca2bdcd2f5909dbeb` |
| GWT DEB | `e03c80742607d65e2ee4d8eec08873defb81d1e2` | `6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176` |
| 本轮独立探针 JAR | [保留源码](control/FilesystemFactoryProbe.java) | `972c12bf763a68e1a7a1c2ddb74d943a2e6862f6409a3a8b1ec57115e02e73e9` |

六包选定 JAR、Agent ELF 和 runtime_setup 共 265 份实际载荷逐件与原 DEB 比对。实际配置包导出 1.9.0、keystore 包 1.2.0，与探针导入范围一致。原七项 API2 的 34 个消费者、43 条接线及 11 个工厂声明沿用 R192 包级原件，不把这些配置与 keystore 包版本误记为 2.0.0。[已装载荷](installed-payloads.tsv) · [R192](../api2-and-r017-r192/README.md)

## 现场与失败记录

新 Debian 13.7 ARM64 systemd 容器 `c14ba1713c7e53e0be2367646b2d23368ba6f6e58da196e6ad2642ca7042b4c2`，Root `1048610:12953207`。独立机器身份、无外部网络、无宿主挂载，内存上限 1700 MiB。使用隔离测试数据和新请求号，未增开测试 VM。[现场](scene.log)

脚手架失败均已保留。首次 shell 用 zsh 的 `path` 变量导致 PATH 改变，退出 127，当时尚无工厂派发。首次编译把 `readRevision` 的 Read 当作 String，退出 1，改为 `.revision()` 后用同一组实际 API 编译成功。关机后冷读脚本误假定 GID 与 UID 都为 993，退出 1；读取原账户确认 `kurad` 为 UID 993、GID 990 后，按实际且严格的权限条件完成原件冷读。最后生成清单时子仓默认 `/usr/bin/python3` 为 3.9.6，缺少 `hashlib.file_digest`，退出 1，改为显式 Python 3.12.15 后完成。相关服务端业务四阶段均退出 0，未修改原件来适应断言。[首次编译失败](probe-compile-first-failure.log) · [原账户](guest-accounts.tsv) · [宿主工具链](host-python.tsv) · [退出码](exit-codes.tsv)

Main 全程由 kurad 运行，NNP=1，仅 CAP_NET_BIND_SERVICE，持有实际 FD9 写租约。两个冷启动前后恢复 HTTPS 均为 200，Agent 保持运行且远程 OFF。结束时先正式停止 Main、Agent、恢复服务及本轮包服务器，再正常 poweroff。外层退出 0、PID 0、无 OOM。[合法 Main](main-create.log) · [服务停止](services-stopped.log) · [现场停放](outer-parked.tsv)

R190 原 Root `246:12555351`、原 PID 29706 与 StartedAt 保持。R21 原 Root `96:257`、原 boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 保持，仍占唯一运行测试 VM 名额。只读身份核对，没有查询或重发其未决业务。[前后保护](protected-after.txt)

## 父项结算与下一步

#4 第 6 组的 Filesystem Keystore 具名业务原件已补上。该组仍缺 ContainerInstance、AB PLC 的实际业务原件，以及未覆盖的首次消费者、动态工厂和健康路径。2026-11-07 历史 12 项逐 PID 原清单仍缺失，当前制品只能核实 11 项，二者继续分别登记。[原 14 组](../original-groups-current.md)

#9 的已核证 R017 路径不重跑。R192 之后至本轮 Core 仅增加生成代准备准入及对应测试，configuration、keystore、crypto 的上述源目录无差异。R163/R170/R176/R177/R179 各自的产品界面、launcher、H2、SQLCipher 和已绑定配套维护原件继续有效。旧 v1 Root 连续性和正式续接依据、原范围其余存储与 launcher 组合及候选跨平台终验继续按冻结台账核证。[源差异](core-delta-from-r192.tsv) · [R017 原条件](../parent-review-r162.md)

#7 的 R193 已发布半凭据拒绝、同 Root 原证书归位和原 CSR 续接继续计入。R194、R200–R202 已补活跃 TLS 相关故障；R191–R199 已补各自容量范围；R188/R189/R203/R204 已补各自 Docker 维护范围。当前未决项为 R195、旧 R197、R199 的原号正面证据，R203 缺 stopTarget 的原 UNKNOWN，早于 R55 的首次 TLS 原现场，以及冻结范围其余部署故障状态。新 Root 的通过结果不能结算这些旧原号。[当前 12 父项](../current-parent-audit.md)

下一步按第 6 组的 ContainerInstance 实际业务范围推进，保留本轮已验收场景，继续服从一台测试 VM 上限。R139 的跨内核启动代与真实 NM 交还仍需要原隔离 VM，未改记为系统容器通过。

## 空间与复核

仅删除无打开者、可从保留源码和已安装正式 JAR 重建的四份编译 classpath 副本及一个 class 文件。目录减少 2304 KiB，清理窗口宿主可用空间增加 2,342,912 字节。容器、密钥库、私有密码、原配置、原包和全部记录保留。全轮宿主可用空间净减少 806,856 KiB，本轮工作区现场目录计量 408 KiB；Docker 留存数据在该目录之外计量。全轮净变化包含安装与留证，不等同清理释放量。[清理对象与计量](cleanup.json) · [全轮空间](space.tsv)

运行 `python3 verify.py` 核对原记录、实际业务、冷启动、载荷与现场保护。运行 `shasum -a 256 -c SHA256SUMS` 校验去敏证据。原始私有现场保留在工作空间 `.management-restart-20261201/filesystem-factory-r205/`，本目录不包含私钥、测试密码或快照明文。终端原日志保留 CR，dpkg 状态和空字段 TSV 保留尾随空白，JAR manifest 保留规范要求的末尾空行。全量 Git 空白检查因这些原始格式退出 2，另对本轮编写的文档、Java、Python 和 shell 单独执行空白检查。
