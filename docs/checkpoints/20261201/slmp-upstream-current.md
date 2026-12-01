# PLC4X SLMP 随机写、多块写与当前上游核对

2026-12-02。补父项 #11、#10、#12。本轮使用新隔离工作树及独立 Maven/NuGet 缓存，macOS ARM64、JDK 21、Maven 3.10.2、Go 1.27.4、.NET SDK 8.0.428。完整父项仍为 **2/12**。 [工具链](upstream-r41/slmp-toolchains.txt)

## 当前上游引用

18 仓在启动时的分支均为 `heyoulin-kura`。从 11 个 fork 的实际 `origin` 读取 `develop`，七个 nonfork 核对各自来源。三个 fork 较上次取样前移，Core 1 项、GWT 2 项、PLC4X 8 项。使用独立审查引用获取新对象，常规 tracking refs 前后内容一致。Core 保留当前有效的本地贡献指南，GWT 当前树已无对应 README 和 CONTRIBUTING。PLC4X 上游代理文档及其 CI 按本地规则成组处置。六个网站开发文档按实际 JDK 21、Maven 3.9+、Wrapper 和 `update-generated-code` 适配，本地提交 `aaff1d794a30e893d14057451a0e6ca76da05a5a`。 [18 仓清单](upstream-r41/r41-repository-lineages.tsv) · [审查引用](upstream-r41/review-refs.json) · [逐条处置](upstream-r41/new-upstream-dispositions.tsv) · [文档与构建合同](upstream-r41/website-build-contract.txt)

## 原台账 SLMP 功能组

当前 PLC4X 基线 `fd5670f184ecc6f1839ed5de9bc6b99c639090b2` 的 Git 祖先已经包含五个上游提交；实际当前树缺少对应的随机写和多块写实现、模型及测试。按顺序应用 `86014b89f0`、`0825c7669b`、`ac8ddb2aeb`、`103cbf90ec`、`bad8657cc8`。五次正式 `git cherry-pick --no-commit` 均返回 0。十一项选定的 C# 和共享 MSPEC 文件逐字节匹配第五个上游提交。保留此前 S7/.NET 和 YOFC Maven 版本合同。 [五个精确提交及退出码](upstream-r41/plc4x-slmp-upstream-application.tsv) · [源文件及补丁摘要](upstream-r41/plc4x-slmp-patches.sha256)

随机写走原协议 `0x1402`，覆盖分散的 word/dword 和结果顺序。多块写走 `0x1406`，分别处理 word 与 bit 设备，补齐局部 bit 范围保留及原测试矩阵。原始共享 MSPEC 从当前 checkout 构建，实际协议 JAR 中的 MSPEC 与源码及隔离 Maven artifact 相同。Java 和 Go 由该入参重生，保留 Go 的三个分派变更与五个新模型，按文件复核后撤回十一处仅 import 格式差异的输出。C# 三协议的 201 份生成文件经正式入口核对通过。PLC4X 本地功能提交 `4c0a4a72d42c04e8086068943845ab56ef7e1015`。 [跨语言制品](upstream-r41/registered-artifacts-cold-read.txt) · [Go 生成差异](upstream-r41/slmp-generated-semantic-delta.tsv) · [当前 Java 载荷](upstream-r41/slmp-java-artifacts.sha256)

## 验证

- .NET 五个测试程序集 **1,226** 项通过，其中 SLMP **154** 项。正式 Maven `-Pcheck-generated-code verify` 产物核对和运行通过。11 个 `2.0.0-B-SNAPSHOT` NuGet 均通过元数据、ZIP CRC 和 SHA-256 检查。首轮 SDK 直打包生成项目默认的 `1.1.0-SNAPSHOT`，登记制品从 Maven 确认的项目版本重新构建后打包。 [测试汇总](upstream-r41/slmp-current-test-summary.json) · [正式 NuGet 摘要](upstream-r41/nuget-registered.sha256)
- Java 模块的 87 个单元测试和 2 个模拟 driver-suite 均通过。原 Go 工作树上的独立检查能复现两个命令均未映射。Java/Go 新增固定报文测试，确认与 .NET 原测试相同的两个 3E 帧读到预期分派、字段及位字块，并完整重编码成原字节。Java driver JAR 包含全部五个新模型。 [基线未映射记录](upstream-r41/slmp-wire-baseline.log) · [生成与测试](upstream-r41/commands.txt)
- Go 模型及 SLMP 驱动实测通过，随后全模块 build、默认 vet 和短测通过。全模块短测记录 14,462 通过事件、72 跳过。 [Go 短测](upstream-r41/go-full-test-summary.json)
- 另外 17 仓的已跟踪 POM 核对 direct SLMP 依赖，下一发行候选仍需整组构建验证。 [跨仓声明](upstream-r41/current-slmp-cross-repo-declarations.tsv)

首轮 Git 补丁证据参数错误时未写入候选。第一次 .NET Maven 离线校验缺 exec 插件，恢复隔离工作树的扩展文件并核对摘要后，用原 Maven 入口补齐依赖，正式验证通过。首次静态核对找错 profile 所属 POM，改查实际 owner 后通过。测试为本地 wire/模拟验证，未启动测试 VM。 [退出码](upstream-r41/exit-codes.tsv)

当前 PLC4X 新上游的 Maven 依赖组、gopacket 后继、BACnet 分段读修复及对应威胁模型仍需源码和产物核证，审查游标保留。只清理本轮已确认无消费者且可重建的 Maven 缓存副本，实际产物与运行证据保留。 [磁盘计量](upstream-r41/disk-accounting.tsv)
