# 父项 #11 上游提交核对及按逻辑移植

2026-12-01 实查工作空间 18 仓。11 个 fork 通过各自正式 `origin` 读取 `develop`，其中 7 仓出现 12 个新提交。7 个 nonfork 只核对实际来源及消费者关系。完整父项累计 **1/12**，已通过的是 [#2 单网关方案 A](client-ca-release-scope.md)。本轮补父项 #4、#7、#10、#11、#12。

## 上游提交的实际处置

| 仓库及上游提交 | 本轮处置 |
| --- | --- |
| Core `2646463f9e` | 移植保留量最小为 2，允许数字周围空白。配置服务同时为替代 `SystemService` 守住下限，每次修剪先保留最新项，即使旧文件删除失败。保留 seed 语义。Core 本地 `e7ed828cdf`。 |
| Core `9a2e30bfed` | 现行 Core 本地 `fb6cf875e9` 适配生命周期、同步与验签。文件型 Keystore 已通过在线吊销、旧签名列表拒绝及同 Root 离线冷启。 [FILE 核证](crl-lifecycle-current.md) · [PKCS#11 核证](pkcs11-crl-current.md) |
| Core `08131ff947`、`27784a21bf`、`4677319cf0`、`92f9fbb27b` | 保留现有格式及 Maven 入口。上游 Spotless 配置涉及 46 个 XML，格式化提交涉及 1,385 个 Java 和 97 个 XML。保留本仓现有 `CONTRIBUTING.md` 和 `SECURITY.md`，格式提交对应的 blame 项随格式变更一起处置。 |
| Camel `bad6105` | `c122e2a` 适配命名路由 CloudEndpoint 消费、发送和订阅，实际 Kapua 与认证 MQTT 实测新旧路由、重连和解除订阅。`89b93a3` 适配反向服务、工厂和默认解析。同 Root 冷续配后核证原实例、双 API 消息及实际工厂增改删。 [命名路由实装](camel-cloud-endpoint-current.md) · [工厂实装](camel-cloud-provider-current.md) |
| Deployment `ecb31c2` | 已适配诊断边界。安装提交、云下载和 REST 安装失败记录阶段及错误类型，下载地址继续供原任务相关性使用。携带地址凭据的下载仍需单独核对 TLS 及重定向合同。Deployment 本地 `be44884`。 |
| GWT `5656ea1` | 适配已合并的 FileServlet 和跟踪器。异步安装提交失败只返回原有通用错误并关闭跟踪器，服务注销日志省略包地址。GWT 本地 `65cc7de`。 |
| OPC UA `a97dd44`、Position `b46522e` | 按原提交增加 `LICENSE`，Git blob 与上游一致，两份 SHA-256 都是 `8c349f80764d0648e645f41ef23772a70c995a0924b5235f735f4a3d09df127c`。本地分别 `31c6363`、`9a6c0ea`。 |
| PLC4X `4b610814b9`，历史先决 `c724b6fa5b`、`61e9afe7ea` | 按 STRING → WSTRING → 数组、字符及轮询订阅顺序移植 .NET S7，包含生成器和测试，实际应用 9 个 `plc4net/` 路径。实测源码与提交 tree 一致，本地 `7a9a3dc`。 |

Artemis、Networking、Triton、Wires 的远端 develop 与起始引用一致。非 fork 的实际远端和历史 [源流及依赖关系](../../reviews/nonfork-upstream-relations-20261112.md) 经当前 Git 核对，两个远端别名指向同一 fork 的情况计作一个来源。首次 fetch 还根据配置更新了七个普通 tracking 引用。核对 reflog 与每仓新旧 SHA 后，按预期值比较并恢复原值，全部新取对象保存在 `refs/review/yofc-20261201-r13/develop`。后续审查抓取使用空 `--refmap=`。 [18 仓清单](upstream-r13/repository-lineages.json) · [实际远端提交](upstream-r13/origin-tips.tsv) · [引用恢复核对](upstream-r13/origin-tracking-restoration.tsv)

## 实际源码测试

- 快照基线依赖 JAR 与原 ARM64 Core deb 所嵌的配置 bundle SHA-256 均为 `3d1bd755e2fa0ef1a0c0288307145ce71a7b0504cb921c56ac4597842f758826`。同一修正后的 6 个用例在原件上有 5 项失败，包含旧文件删除失败时保护最新快照。候选完整 ConfigurationService 类 86/86，Core System 两类共 34 项，32 通过、2 项需专用容器文件系统的用例跳过。
- Deployment 云处理器 61、Agent 17、REST 19，共 97 项通过。REST 安装错误仍为 HTTP 500，响应仅含公共诊断，内部服务仍收到原 URL。GWT FileServlet 与 UploadGuard 共 6 项通过，安装提交失败后跟踪器释放，响应不携带原异常。
- PLC4Net 使用 SDK `8.0.428` 和隔离 NuGet 目录，五个程序集共 1,197 通过，S7 为 334。Modbus、S7、SLMP 的 196 份生成件用正式校验入口验证。Release 编译零告警、零错误，11 个 `2.0.0-B-SNAPSHOT` 包产出。 [.NET 制品 SHA-256](upstream-r13/plc4net-nuget.sha256)

## 当前配对制品

JDK 21.0.13.1、Maven 3.10.2 和隔离 Maven 缓存。按 `build-all.sh` 的顺序，用登记过的 Git 树构建 Core bundles、离线恢复 JAR、Core distrib、Deployment 和 GWT。Core 的配置和 System JAR 与各自发行 reactor 输出逐字节一致。 [包内 JAR 摘要](upstream-r13/core-payload-match.sha256)

| Debian 制品 | SHA-256 |
| --- | --- |
| Core `6.0.0+api2~git20261201075653.e7ed828-1` ARM64 | `e529923abb018bd5c863787b4ea4acff962dbe395521dfab11ef9e4f94c72b0a` |
| Deployment `2.0.0+api2~git20261201075745.be44884-1` | `8e971d821ebbdd5cbb27de7f359117032249e79ac3921dc788cad4d0bbb9fac8` |
| GWT `3.0.0+api2~git20261201075752.65cc7de-1` | `eea5069f1950ae9b29211a29d9926aba9cef9875d01e08994423b92b8b44355b` |
| Wires `3.0.0+api2~git20261201031850.78a8ddd-1`，沿用 [已验制品](protocol-release-current.md) | `82d475032515ebaf8930d3ca4b2e8bf3325cab9f5f93c0fd4033c2b952363b7d` |

## Debian ARM64 实装与同 Root 冷启动

- 新 OrbStack `yofc-snapshots-r13-20261201`，ID `01M8R9BP3YFB8CQ0HW78TFXZES`，Debian 13.7 ARM64，Root `78:257`，machine-id SHA-256 `cfba3a70664c78c92a7432322222b1134e6d2a7d576386c20312b51e509f7659`。核对四件摘要和 Debian 正向版本顺序后正式 apt 实装，四件均 `ii`，`dpkg --audit` 为空。实装 Core、GWT 和 Deployment 的相关 JAR 与包内 SHA-256 一致。 [四件包摘要](upstream-r13/candidates.sha256) · [实装 sibling JAR](upstream-r13/siblings-readback.txt)
- 独立 Kura 在该夹具启用加密快照、设置 `kura.snapshots.count=0`。HTTPS Wires 正式 `PUT` 依次保存 2、3、4 秒定时器，三次均 HTTP 200、合成数据保持同一业务标识。三次分别留下最新 `1796112019566`、`1796112019610`、`1796112019669` 及同一 seed。实际 `SystemServiceImpl` 记录有效下限 `2`。第一次观察停在尚未就绪的 launcher，核对同 Root 没有请求后等待 Java Main，并经同一产品入口成功。 [三次实际修剪](upstream-r13/live-snapshot-seed-recheck.json)
- 原 Java Main `13068` 正常退出，关机后同 Root 冷启。boot 由 `d94e60a3-8d5e-46a3-ab10-2ffc7bf9bf5d` 变为 `21b200ae-daf0-4216-abf4-92dbb63131fc`。新的合法 Java Main `913`、UID `995`、`NoNewPrivs=1`、`CapEff=0x400`，同一 HTTPS 证书，实际读取仍为 4 秒并观察到新进程下的 Timer→Logger 交付。原 seed 和最新加密快照逐字节一致。VM 已再次正常停放。 [冷启和业务核对](upstream-r13/live-snapshot-after-cold.json) · [实装 Main](upstream-r13/arm64-live-final.txt)

## 失败与下一步

基线测试第一次指到了 Mockito 源码 JAR，改为实际代理 JAR。旧文件删除失败的夹具第一次在 Mockito 注册回调时调用了实际文件删除，改用静态方法代理后重新在旧包和候选验证。试用 `-DskipTests` 的整组 Core 编译仍进入 SQLite 的测试编译，缺少对应测试夹具。用 `build-all.sh` 的正式生产参数 `-Dmaven.test.skip=true` 重编，配置和系统目标测试单独运行。Deployment 首轮的三个回环测试遇到沙箱限制，允许既有回环用例后复验通过。 [命令退出码](upstream-r13/build-exits.tsv)

Core Debian 打包首轮无法连接 Docker，第二轮编译了 ARM64 helper 后发现正式发行 checkout 缺少本地离线恢复目标。按同一 checkout 的 Core reactor → distrib 顺序工作后，Core、Deployment 和 GWT 三包正式打包都退出 `0`。

只清理已完成且无消费者的基线 Maven 副本。该副本计量 `17,333,684 KiB`，本轮目录总计量减少 `17,348,224 KiB`，宿主同次 `df -k` 可用量增加 `30,600 KiB`。原基线 Maven、复验证据、四个 deb、11 个 NuGet 包和本轮 VM 均保留。 [私有原件](../../../../.management-restart-20261201/upstream-r13/) · [清理测量](upstream-r13/disk-cleanup.tsv)

继续完成 Camel 的现行合同验证、Deployment 地址凭据的正式传输边界、旧台账的 shared SLMP 后继逻辑组及候选正式发行。.NET S7 本地移植和旧 Java 祖先审查分别记录源流。原有三类外部延期口径沿用。

2026-12-02 已按原顺序适配 shared SLMP 的五个提交并完成 Java、Go、.NET 联合核对。新上游三个前移引用和 11 项处置见 [R41 当前证据](slmp-upstream-current.md)。

2026-12-02 R52 实装 Core JWT，重新核对 11 个官方游标、7 个 nonfork、CloudCat 独立来源及原 PLC4X 逻辑组，按原冻结合同核证父项 #11 通过。 [原范围和证据](core-jwt-family-current.md#原父项-11-当前结论)
