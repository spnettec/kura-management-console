# 父项 #10 当前 G021/G022 复验

2026-12-01。G021 当前实装证据齐全。G022 的非 Java 生成、可选 Java 生成和 .NET 制品已经复验，KNX 数据兼容性已在 R25 验证。2026-12-02，默认 Go vet 和全模块短测已复验通过。父项 #10 按原范围闭环，完整累计 **2/12**。 [最新门禁结果](g022-byte-fields-current.md)外部延期仍为原台账的三项。[本轮源码和证据 SHA-256](../../../../.management-restart-20261201/g021-g022/evidence/g021-g022-reviewed-evidence.sha256)。

## G021 实际 OSGi LDAP 与 Config Admin

| 现场 | 身份及运行条件 | 结果 |
| --- | --- | --- |
| Debian 13 ARM64 正式安装 | OrbStack `yofc-g021-r5-20261201`，ID `01M8QZZC56ZBXFK953JCEC56H4`，Root `58:257`，boot `d014ca49-d97c-4665-af51-3e1aa0639cc0`。正式配对 Core `0a47bc7e95`、Cloud `0f42bd494a` 和 JDK `21.0.13.1`。 | 25 次 LDAP 查到预期 bundle、组件和 String PID，启动时 Config Admin 均无匹配项。JSON、XML、Raw MQTT 三个工厂分别通过 absent → present → removed。全过程同一 Main PID `12443` 和 InvocationID `625eabb6cace415790bccd6257fd2c78`。 |
| 独立 ARM64 Equinox | `yofc-g021-emulator-r5-20261201`，容器 `4da6d527a3211871d7055216c285234c427d875149e7925b95236832877855d1`，镜像 `sha256:05e5dc64672d5a2233e7a3c7b527b43d6e7d0bb8231d21582c1729282404d259`。Equinox `3.24.100`，网络 `none`，源挂载和根文件系统只读。 | 34 个 bundle ACTIVE。NetworkService、UsbService 实际 LDAP 查询通过，均为 String PID，两个真实 Config Admin 配置周期通过。 |

Core Debian 的 SHA-256 为 `d4df8e107ef41383bb5086a8666fb5d08c98fa8a354cc76fe5b89caaa127f17c`，Cloud 为 `632b3cfde34309b574253b158c3b167b97de3171e6d289e4ecf2583efe750372`。实际探针 JAR 的 SHA-256 为 `ee22884290a3bb317331d6d0043d4d01ceb716a2d29a041949d42d238dd79adc`，从 Core 已有测试资源重新编译。实装包校验和 `dpkg --audit` 通过。2026-12-02 冷读核对 25 项实装和 2 项独立 Equinox 与描述符逐行对应，27/27 的 bundle 和 PID 匹配，均为 String。三组实装和两组 Equinox 配置合计 5/5 通过，每组保留 absent → present → removed 的原记录。 [描述符和实际观测](g021-runtime/g021-runtime-summary.json) · [实装配置周期](g021-runtime/g021-native-cycles.tsv) · [Equinox 配置周期](g021-runtime/g021-emulator-cycles.tsv) · [制品](g021-runtime/g021-artifact-sha256.txt) · [证据 SHA-256](g021-runtime/evidence.sha256)

25 份原生描述符中 24 份与历史逐字节一致，Configuration REST 的当前描述符新增 `IdentityService` 动态引用，实际 String PID 仍通过。首次描述符检查以文件名精确比对，因 Cloud 的 `Service-Component` 使用 `OSGI-INF/*.xml` 而退出 1。改为按打包清单展开通配符后重新核对，之后才启动 Main。现场 Main UID 995、有效 capability `0x400`、`NoNewPrivs=0`，这组结果用于 G021 PID 和配置合约。测试结束后 Main 正常停机、探针移出加载目录，两处现场均停放并保留。同一历史编号的运行证据沿用历史检查点。[逐 PID 观察和描述符指纹](../../../../.management-restart-20261201/g021-g022/evidence/g021-runtime-summary.json) · [命令退出码](../../../../.management-restart-20261201/g021-g022/evidence/g021-exit-codes.tsv)。

## G022 PLC4X 生成、构建和产物

PLC4X 基线为 `def3dc5ab0c97388dd6f74916a1263dcf68a25ce`，Java 使用 JDK 21 和 Maven 3.10.2，Go 使用 `1.27.4 darwin/arm64`，.NET 使用 SDK `8.0.428 osx-arm64`。从 Git 导出独立源码，有联网依赖的导出目录停用 Develocity 扩展。Maven 使用工作区专用缓存和明确的 reactor，生成任务关闭 Maven 构建缓存。两个修复分别在所属构建切片实测，并按单文件指纹核对至本地提交。[源码指纹](../../../../.management-restart-20261201/g021-g022/evidence/g021-g022-source-pins.json)。

| 项目 | 正式入口和处置 | 当前结果 |
| --- | --- | --- |
| C、Go、Python 模板 | 根 reactor 启用 `with-c,with-go,with-python`，选定三生成器，显式设置 `-Dskip-code-generation-tests=false` 及 `install --fail-at-end`。Python 生成器原先为无判定式复杂可选字段生成非法缩进。`a75df36f0dff5a8698a029b2a68eb1640116e696` 统一序列化和长度的存在条件，解析按 MSPEC 判定式执行，有值的无判定式复杂字段从实际缓冲区读取。 | 三个嵌套 Invoker 均通过。测试帧实际解析和重编码 48 bit，结果字节一致，字段为 `None` 时编码和长度均省去该字段。未实测无判定式字段在读端缺席的恢复。 |
| PLC4Net 生成和测试 | `6405a5ea34` 修正了 Modbus 写文件记录响应的长度单位，原 C# 模型仍按字节读。用仓内生成器重生后仅该模型发生变化，本地提交 `ac79a8d7e9fb9a76104858c3a2c360b90edeb556`。Maven `-f plc4net/pom.xml -Pcheck-generated-code verify --fail-at-end` 通过。 | Modbus、S7、SLMP 共 196 份生成文件通过校验，五个程序集共 1,166 项测试通过。现有双记录 TCP 参考帧独立复测 1/1。经 Release build 后 `dotnet pack --no-build` 成功，11 个 NuGet 包均通过归档完整性和 SHA-256 核验。 |
| KNX 和 OPC UA 可选 Java 生成 | 根 reactor `-Pwith-java,update-generated-code -pl :plc4j-driver-knxnetip,:plc4j-driver-opcua -am -DskipTests install --fail-at-end` 返回 0，34 个模块成功。官方 KNX XML 的 SHA-256 为 `b0abc4c4c47ca37a784ddf60e0d3da248dcbce297927c71bb2cd2964afcaa574`，与插件实际导入件一致。 | 复核 903 份生成输入和输出。OPC UA 字节一致。KNX 四份文件发生变化，新增四个 DPT，133 个既有 DPT 的内部数值变化，另有制造商新增、名称和内部值变化。差异及两个试验 JAR 已归档，KNX 生成件仍为待核候选。 |
| Go 实际构建及 vet | 独立模块缓存 `go build -mod=readonly ./...` 返回 0，默认 `go vet -mod=readonly ./...` 返回 1。对 Apache `4b610814b9a9d833fd6e8ff37e7a1612d85cebc1` 运行同一工具链和 vet 命令。 | 当前分支精确复现 31 条。30 条在 Apache 同样出现。当前分支独有 BACnet `StaticHelper.go` 的不可达代码，Apache `37954815dca071ef3bb36f934bded3dbf681084d` 的 signed integer 修复已消除此诊断，本分支仍需按整组逻辑移植复验。 |

最初 Maven 模板命令默认跳过 Invoker。显式启用后 C、Go 通过，Python 因生成源码缩进失败。第二次 Python 的 setuptools 下载受限，按声明从 PyPI 恢复依赖后，实际嵌套验证通过。最初 .NET 验证分别遇到 Maven 插件、解释器默认值和 Modbus 生成差异。使用实际 Python 入口、完成重新生成后通过。单独协议帧复测首次因 xUnit 回环受限失败，在隔离目录允许回环后通过。首个 pack 命令没有完成，观察后终止，第二次在未完成 Release 编译时返回 1，完整 Release build 和后续打包均返回 0。Java 离线缺 `xml-maven-plugin:1.4.0`，按正式入口从 Maven Central 补齐后通过。2026-12-02 冷读留存的 11 个 NuGet，SHA-256 和 ZIP CRC 均一致，原产物仍在。 [归档回读](g022-release-evidence/archived-nuget-readback.log)

所有失败和复验退出码保留。[完整退出码](g022-release-evidence/g022-current-exit-codes.tsv) · [NuGet SHA-256](g022-release-evidence/g022-nuget-packages.sha256) · [可选 Java JAR SHA-256](../../../../.management-restart-20261201/g021-g022/evidence/g022-java-optional-jars.sha256) · [KNX 差异](../../../../.management-restart-20261201/g021-g022/evidence/g022-java-optional-changes.json) · [Go 对照](../../../../.management-restart-20261201/g021-g022/evidence/g022-go-vet-actual-comparison.json)。

KNX 追加核对覆盖原有 356 个 DPT。原 DPT 的标准主编号、子编号、ID 及值类型一致。当前驱动和 ETS 查找使用标准主子编号。生成枚举的 `getValue()` 及 `enumForValue()` 公开接口仍受 133 个数值重排影响。用实际生成 JAR 和驱动的缓冲区选项，新增 `14.081`、`251.601`、`252.601`、`254.601` 四个 DPT 均通过读值、长度和逐字节重编码。探针前两次各因少带 API JAR 和缓冲区编码选项退出 1，补齐后退出 0。[标准标识对照](../../../../.management-restart-20261201/g021-g022/evidence/g022-knx-dpt-identity-compatibility.json) · [四个编解码结果](../../../../.management-restart-20261201/g021-g022/evidence/g022-knx-data-runtime.tsv) · [探针及退出码 SHA-256](../../../../.management-restart-20261201/g021-g022/evidence/g022-knx-additional-evidence.sha256)。

## 父项 #10 和 #11 的 BACnet 上游逻辑续接

从已审查的 Apache 祖先中按原顺序应用 `37954815dc`、`90fef0cf8d`、`4451e13370`、`40f040dfd7`，在 Go、Java 两个独立导出目录验证。首次从仅有 Go 文件的导出目录检查补丁时发现 `90fef0cf8d` 还修改了三个 Java 生成模型和共享 MSPEC。补齐对应目录后按原顺序完整应用。正式分支的 20 个暂存路径与已测源码逐字节相同，提交 `76c54006e327de3378bc0c0be6b23ac5111631a1`，tree `4ec3c1d97e8e99e447da49ca73e16645639508ea`。

Go 全模块 build 返回 0，BACnet、KNX 和缓冲区三个包测试返回 0，重复运行四个补丁引入的 17 个上游回归全部通过。默认 vet 仍返回 1，当前 30 条与 Apache 对照逐项一致，分别是 27 条签名检查、1 条 KNX 不可达代码、2 条 C-Bus 移位。Java 从根使用 `-Pwith-java -pl :plc4j-driver-bacnet -am test --fail-at-end`。首轮 exit 1，Mockito 测试 JVM 无法自附加。使用 POM 声明的 Mockito 5.24.0 预加载后，45 个模块通过，报告 9,460 项测试、8 跳过、0 失败。该版本待纳入后续发行配对构建。[补丁 SHA-256](../../../../.management-restart-20261201/g021-g022/evidence/g022-bacnet-upstream-patches.sha256) · [退出码与验收 SHA-256](../../../../.management-restart-20261201/g021-g022/evidence/g022-bacnet-port-reviewed-evidence.sha256)。

## 保留与续接

仅删除确认无消费者且字节已收进正式测试 JAR 的探针编译目录，目录减少 24 KiB，宿主实测可用空间读数仍为 428,000,000 KiB。隔离现场、依赖及制品留存。历史现场只保留核证资料，本轮未调度其操作。[清理测量](../../../../.management-restart-20261201/g021-g022/evidence/g021-probe-classes-cleanup.tsv)。

父项 #11 继续按组件和依赖核对其余已登记上游逻辑。四网关部署终验见原台账。 [R37](current-release-e2e-r37.md)

R25 已验证 KNX 公开编号及编解码兼容性。R26 处理 C-Bus 移位和 KNX 生成后余 27 条，2026-12-02 当前复验已归零。 [KNX](knx-data-compatibility-current.md) · [R26 Go 门禁](go-vet-current.md)
