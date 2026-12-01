# G022 Go 默认门禁和字节字段 SPI

2026-12-02。父项 #10 的最后一项 Go 默认门禁已实际验证。PLC4X 基线 `7072744d927deebb0bcae8747d02cbf074a193ee`，修复本地提交 `fd5670f184ecc6f1839ed5de9bc6b99c639090b2`。macOS ARM64 使用 Go 1.27.4、JDK 21.0.13.1、Maven 3.10.2。在独立 Git 工作树复现基线的 27 条诊断，Go 测试统一限单一构建任务，本轮未启动测试 VM。 [工具链](g022-go-byte-fields/toolchain.txt) · [基础诊断](g022-go-byte-fields/baseline-default-vet.log)

## 实现和调用范围

PLC4Go 的命名字段缓冲区采用 `ReadByteField(logicalName, ...options)` 与 `WriteByteField(logicalName, value, ...options)`。二进制、JSON、XML、boxed 和 PlcValue 实现调原逻辑，字段名、值和选项沿原路径传递。Go 标准字节流的方法、两项顶层工厂函数、本次协议 MSPEC 和其他语言保持原行为。工作区另外 17 仓在所登记提交上没有跟踪文件直接引用该 Go 模块。外部直接调用或实现这两个 Go SPI 方法的源码需要迁移方法名。 [变更范围核对](g022-go-byte-fields/scope-check.log) · [17 仓依赖核对](g022-go-byte-fields/workspace-consumers.tsv)

首次正式 mock 生成退出 1，开发模块锁定的 `golang.org/x/tools` 无法读取 Go 1.27 导出格式。仅升级开发工具模块的 `x/tools` 至运行模块已采用的 `v0.52.0` 及其依赖，保留原 mockery 入口及版本，复验成功。已通过现有 mockery 指令停止产生无调用者的 ExtendedReader mock，实际运输层 `io.ByteReader` 继续使用。正式生成同步得到 LocalAddressAware mock。 [命令退出码](g022-go-byte-fields/exit-codes.tsv)

从独立 Maven 缓存中使用实建的 Go 生成器和 BACnet、C-Bus、KNX 协议 JAR。Maven Invoker、三个协议生成和 C-Bus 的 `go generate` 通过。首次直接生成后的未整理源码有模板空白，首次导入整理参数不识别子目录通配。用仓库声明的导入整理工具和具体文件清单处理后，通过差异检查。BACnet 的厂商表在正式生成中出现 8 个新增编号和 1 个既有名称变化。该差异已独立保存，本次继续使用原厂商表。 [生成器载荷](g022-go-byte-fields/generator-jar-byte-fields.txt) · [制品 SHA-256](g022-go-byte-fields/artifacts.sha256) · [厂商表差异和公开编号](g022-go-byte-fields/bacnet-vendor-regeneration-unscoped.json)

## 验收

`go build -p 1 -mod=readonly ./...` 与 `go vet -p 1 -mod=readonly ./...` 均返回 0。默认 vet 日志无诊断，全部分析器启用。`go test -p 1 -mod=readonly -short -timeout 5m -json ./...` 返回 0，14,460 个测试通过事件、72 个测试跳过事件。覆盖原 ByteReader、二进制/JSON/XML 字段、boxed/PlcValue 写入以及 BACnet、C-Bus、KNX、OPC UA 等协议。 首轮全量短测只在配置对照失败。原未修改的基线也报告同两项。按对照测试现有约定，登记 Java S7 的 `gap` 控制 DB 块合并及 Java 模拟驱动的 `file`、`data` 参数选择 H2 持久化。Go 继续按原方式批量读取和保存在内存。差异登记后对照包及全模块短测均通过。 [测试原事件汇总](g022-go-byte-fields/test-summary.json) · [原始输出 SHA-256](g022-go-byte-fields/raw-log.sha256)

依照父项原范围，G021 已验证 27/27 LDAP 和 5 个 Config Admin 配置周期。G022 的三类非 Java 模板、KNX/OPC UA 可选生成、11 个 .NET 包、Go 默认门禁及编解码回归均已有原件。本轮关闭父项 #10，完整父项累计 **2/12**。发行候选仍须按其他父项的各自门禁核验。 [G021 与 G022 其余原件](g021-g022-current.md) · [KNX 兼容性](knx-data-compatibility-current.md) · [父项核证](current-parent-audit.md)

仅清理本轮无消费者、可重建的隔离 Maven 缓存。归档日志、已验证制品和原缓存保留。 [分段磁盘计量](g022-go-byte-fields/disk-accounting.tsv)
