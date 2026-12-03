# R207 · ContainerInstance 正式产品启动、冷启与禁用恢复

父项 #4 原第 6 组，关联第 7、8 组及 #12。补齐 R206 明确留下的“没有额外测试消费者时，产品是否自行启动 enabled 容器”条件。本轮真实 GWT 创建并启用实例，确认旧正式包在同 Root 冷启后仍不启动；修复后按 Debian 升序正式升级原现场，原创建号和配置不重发，实际业务、冷启、禁用后冷启及重新启用全部通过。完整父项仍 **3/12**。

## 真实失败及修复

GWT 原创建号 `op-08fdeccf-813b-4c0b-ad31-5108fee82067` 只提交一次，正式返回 200 / OK，Root 原件已完成。随后 GUI 保存 `container.enabled=true`，CM 为 Boolean true。原包的 SCR 为 SATISFIED（4）、`descriptionImmediate=false`、消费者为空，实际 Docker 没有业务容器，HTTP 18087 退出 7。同 Root Main 完全停止后冷启仍如此。引擎在两代 Main 都已选定 Docker API 1.44，镜像和原业务卷存在，排除上一轮的 API 不兼容。[启用后](observe-baseline-enabled.log) · [旧包冷启](observe-baseline-cold.log) · [真实 HTTP 失败](baseline-cold-http.log) · [引擎选择](actual-api-selection.log)

Core 的 ConfigurableComponent 绑定只读取 ServiceReference，ContainerInstance 只发布该标记服务，普通产品没有取得其服务对象的必需消费者。生产提交 `f5e7571909a134ccccd4a4531e207114ec8b20eb` 仅将 ContainerInstance 的 DS 描述符设为 `immediate="true"`，让配置实例的实际工作负载生命周期直接跟随配置。默认 enabled=false 和内部启停逻辑保持；没有给所有延迟服务强制激活，也没有增加测试消费者。[生产补丁](source-fix.patch) · [已装描述符](containerinstance.xml) · [R206 原调用边界](../container-factory-r206/activation-consumer-boundary.md)

本轮观察 bundle 仅取得 ConfigurationAdmin 和 ServiceComponentRuntime。对目标只读取 CM、SCR DTO、服务引用与 getUsingBundles，不调用目标 getService，不反射目标实例或调用其方法。修复后的冷启先由独立 Docker CLI 和 curl 读取业务，再开浏览器或发送观察触发。[观察程序](control/ContainerObserver.java) · [业务只读核对](control/business-read.py) · [冷启顺序](control/cold.sh)

## 通过的条件

逻辑 PID `r207-prod-248c4ed945`；业务标识 `3c06ea30-edae-40b2-9197-b43ed96cd07c`。每次冷启的物理 CM PID 可以改变，原逻辑 PID、创建原件和持久配置连续。

| 原条件 | 本轮实证 |
| --- | --- |
| 正式 GWT 创建、启用 | 原创建号为已完成 plan，界面单次启用为已完成 batch，旧包未启动的失败状态先行保存。配置提交与业务健康分别核定。[GWT 创建](browser-create-instance.json) · [启用](browser-enable-instance.json) · [原号原件](journal-before/) |
| 正式后继换版与原配置恢复 | Main 7116 停至 PID 0，`dpkg -i` 按实际升序安装。五份原快照及创建、引擎配置、启用记录保持。新 Main 8384 自动拉起容器，HTTP 返回 20701；SCR ACTIVE（8），目标消费者仍为空。[正式升级](upgrade-container.log) · [业务](http-fixed.json) · [实际 provider](observe-fixed.log) · [原界面](read-fixed.png) |
| 无测试消费者的同 Root 冷启 | Main 8384 完全停止后启动至 9386。未读目标服务对象，HTTP 已返回 20701，新容器 ID 与前代不同。原数据文件 inode、内容和卷保持，启动历史增为两条。[冷启](restart-cold.log) · [实际业务](child-cold.json) · [原数据](data-cold.json) · [界面](read-cold.png) |
| 正式 GWT 禁用及禁用后冷启 | 只修改原实例的 enabled=false，实际容器移除，HTTP 退出 7。Main 再冷启至 10659，CM 为 false，业务未复活，原卷和两条历史保持。DS 仍 ACTIVE，应用启用状态由配置控制。[禁用回执](browser-disable-only.json) · [冷启观察](observe-absent.log) · [数据](data-absent.json) · [界面](read-disabled.png) |
| 原实例重新启用 | GWT 只修改同一实例为 enabled=true，第三个实际容器自行启动，HTTP 20701。原文件保持，历史追加为三条。[GWT](browser-reenable-only.json) · [实际容器](child-reenabled.json) · [数据](data-reenabled.json) · [界面](read-reenabled.png) |
| 原件可冷读 | 关机后从原停止容器只读取回 12 份配置原件和 3 份业务文件，摘要及属主权限与停机前一致。所有创建前后原件逐字节连续。[关机冷读](cold-read.json) · [原记录](journal/) |

原业务文件在 GWT 创建前已独立写入原卷，inode 始终 `12974742`，SHA-256 始终 `16156ef890aa4f72df5c9d3dc5ae441375fdf2c1f745b4d0c6270abd185e1e6a`。三个数据文件在产生后均保持原 inode。实际工作负载使用固定 ARM64 本地镜像、32 MiB 内存、CFS 100000/25000，非 privileged，业务卷为本轮独占的 `r207-business`。[种子](volume-seed.json) · [资源](child-fixed.json) · [停机数据](data-park.json)

## 正式出品及配对

JDK 21.0.13.1、Maven 3.10.2，在 macOS ARM64 构建 Java all 架构 DEB / DP，在 Debian 13.7 ARM64 正式安装 DEB。沿用 Agent `native-nonroot-v1`，首装顺序 Agent→Core→其余组件。七仓源码、初装输入和新 Container 源流已核对，均为 heyoulin-kura、干净工作树。[初装输入](control/input-pins.tsv) · [源流](source-lineage.json) · [源码清单](container-source-manifest.json)

| 出品 | SHA-256 |
| --- | --- |
| DEB `3.0.0~git20261203113148.f5e7571-1_all.deb` | `44a23eeb0bda4fc1b7b407807744f798923a3e1139ca1120d6b49927261b217a` |
| DP `kura-container.dp_3.0.0-SNAPSHOT.dp` | `194350dfdd8bf6d5299c952d7db674dca6c743f72e05c317ac3e07a5612afa02` |

6 模块正式 reactor 的 **137 项测试全部通过**，命令退出 0。DP 两个 JAR 与 DEB 实装载荷相同；DP 安装本轮未执行。七包选定 JAR、Agent ELF、runtime_setup 共 **267 份**逐件配对。包内 API2 声明、DS 与内嵌依赖逐项留存。薄缓存头从实际 Core 复制 API JAR，固定 SHA `848934f92cae06ba8edeb05cf3cd07599e0ecea47fb9404bb46f4d392eb58f34`，构建前后相同；构建显式离线头库和只读尾库，未使用共享缓存里的另一份 API JAR。[构建](formal-container-build.log) · [测试](full-test-summary.json) · [已装载荷](installed-payloads.tsv) · [内嵌元数据](package-metadata.json) · [DP](dp-payloads.json) · [构建入口](control/build-container.sh)

R192 的历史 11 项清单保留。以其余相同输入仅替换本轮 Container 描述符时，延迟项为 10，ContainerInstance 转为 immediate 配置工厂；本轮七包实装范围的延迟项为 3。这是明确限定的描述符变化，未宣称重跑整个候选，也未缩减原第 6 组要求。11 月原 12 个逐 PID 清单缺失继续单列。[计数范围](factory-census-delta.json)

## 现场保护、失败记录和清理

独占系统容器 `7498e5c6e2cb014bbf243ed75f141d25cd42ae25554a74e3ec2544002e09c74c`，Root `1048696:12970533`。外层 network none、无宿主挂载、1900 MiB 上限；privileged 仅用于独占嵌套 Docker，数据路径 `/var/lib/yofc-r207-docker`。业务容器本身非 privileged。各正式 Main 以 kurad / NNP=1 / CAP_NET_BIND_SERVICE 运行，实际持有 FD9 租约，恢复 HTTPS 200。[现场](scene.log) · [合法 Main](main-final.log)

浏览器首次搜索引擎时名称不匹配，读操作退出 1。GWT 创建已经成功后，服务列表异步刷新使旧定位器选到 DeploymentAgent，后续只读面板等待退出 1；保存原号并修正定位器，只读找回原实例，没有重发创建。出品捕获首次假设 shell qualifier 与包插件时间完全相同，实际相差一秒；改读实际正式文件。升级脚本标签沿用旧场景名被入口守卫拒绝，尚未进入来宾；纠正后正式安装。源流脚本首次误用输入列，Git 只读拒绝；按实际列完成核对。离线核验首次把 GWT batch 误当 update，读取原二进制 kind 后修正。另一次 shell 使用 zsh 保留变量 status 在业务读取前退出，改为普通变量后完成原场景只读核对。这些均保留退出码；旧包真实不启动的 HTTP 7 单独保留。[退出码](exit-codes.tsv) · [创建原响应及读超时](browser-create-instance.json) · [原实例恢复读取](browser-instance-fields-exact.json)

R190 原 Root `246:12555351`、PID 29706、StartedAt 保持；R21 原 Root `96:257` 和 boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 保持，仍是唯一运行测试 VM。未新增、启动或重启其他测试 VM。本轮 Main、Agent、恢复服务、包服务器及专用 Docker 正常停止，再 systemd poweroff；原容器 exited、PID 0、退出 130、无 OOM，PID 1 已达 poweroff.target 并卸载文件系统。[保护核对](protected-after.txt) · [服务停妥](services-stopped.log) · [关机状态](parked-state.json) · [PID 1](pid1-shutdown.txt)

只清理经核无消费者的来宾引擎压缩包副本 183496 KiB，保留 R188 同 SHA 原压缩包；本轮薄缓存及 classpath/classes 目录减少 **27456 KiB**，清理窗口宿主实际可用空间增加 **2920 KiB**。源码、正式 DEB/DP、原 Root、原卷、全部业务和配置原件保留。全轮宿主可用空间净减少 1053524 KiB，保留的本轮工作区现场为 20864 KiB；Docker 原现场数据另计，全轮变化包含安装与留证。[来宾清理](guest-cleanup.json) · [宿主目录清理](local-cleanup.json) · [全轮空间](space.tsv)

## 剩余缺口及下一步

#4 第 6 组的 ContainerInstance 普通产品启动/冷启条件本轮结算，不重复 R206 的首次消费者、具名其他字段更新及删除矩阵。下一步推进 **AB PLC 的具名实际协议业务和同 Root 数据连续性**；其余尚未覆盖的首次消费者、动态 PID、健康路径、Container registry/签名等模式及原 14 组其他条件继续按原合同。历史 12 项原逐 PID 原件缺口没有用新场景替代。

#7 的 R193 已发布半凭据拒绝、同 Root 原件恢复与原 CSR 续接继续按已有原件计入，R194、R200–R204 已通过条件不重跑。其剩余为 R195、旧 R197、R199 的未决原号正面原件、旧 R203 缺 stopTarget 的 UNKNOWN、早于 R55 的首次 TLS 原现场，以及冻结范围其余部署故障状态。R190、R21 和所有原 UNKNOWN 保留。R139 的真实 NM 交还与候选四台真实 VM 联验继续待验；仅原三类外部延期保持。

出品及私有原现场保留于工作空间 `.management-restart-20261201/container-startup-r207/`。原始 Maven/PID 1 日志、原字节描述符和 manifest 留存必要的空白，Git 全量空白检查退出 2；手写文档及可执行控制脚本检查退出 0。[范围回执](whitespace-check.json)

本目录去敏证据可执行 `python3 verify.py` 和 `shasum -a 256 -c SHA256SUMS` 独立冷核；均只读。
