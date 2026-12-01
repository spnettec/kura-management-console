# R26 父项 #10 C-Bus 报文和 Go vet 诊断

从 PLC4X `046c0a8b6a2568bde301b628688f463ef65f25b9` 在独立 macOS ARM64 checkout 和专用缓存复现默认 vet 的 30 条诊断。修复提交 `7072744d927deebb0bcae8747d02cbf074a193ee`，用 JDK 21、Maven 3.10.2 和 Go 1.27.4。 [工具链](go-vet-r26/toolchain.txt) · [逐源码 SHA-256](go-vet-r26/candidate-source.sha256)

## 实际缺陷及复验

- C-Bus 测量报文过去以 8 位数移位，高字节在计算中丢失。固定报文 `0e010200021234` 在旧 Go 产物返回 52 和 1040，正确为 4660 和 93200。高低位全为 1、倍率 -2 的报文也重现。修复共享 MSPEC，重新生成 Java 和 Go，两条报文逐字节往返。 [旧 Go 结果](go-vet-r26/cbus-regression-initial.log) · [正式 Go 测试制品运行](go-vet-r26/go-cbus-artifact-runtime.log) · [Java JAR 直接运行](go-vet-r26/java-cbus-runtime.log)
- KNX Go 生成器在穷尽且所有分支均返回时省掉末尾不可达代码。在没有 default 或仍可落到末尾时继续生成错误返回。实测原始字节通用属性、命名结构体以及此前的四种 DPT 回归。校验只有预期的 C-Bus 与 KNX 生成文件发生变化。C-Bus 协议 JAR 内的 MSPEC 与当前源码逐字节相同。

可选生成从根运行 `-Pwith-java,with-go,update-generated-code`，35 个模块成功。两种 Go 协议使用正式 `plc4x:generate-driver` 执行，按项目的 Go 导入排序入口整理。Go 全模块 build 通过，C-Bus、KNX、缓冲区和相关传输短模式记录 6,861 个通过事件、7 个跳过。Java C-Bus reactor 报告 4,093 项、35 跳过、0 失败。 [测试汇总](go-vet-r26/tests-summary.json) · [产物 SHA-256](go-vet-r26/artifacts.sha256)

## 默认 Go vet 的剩余范围

默认命令 `go vet -mod=readonly ./...` 退出 1，诊断从 30 条减少到 27 条。仅运行 `-stdmethods` 得到相同 27 条，运行其余分析器单独返回 0。27 条所指源码逐字节保持，属于已有带字段名和选项的缓冲区方法及测试 mock。JSON、XML、字节和带命名字段的测试均通过。默认门禁照常运行。 [Go 的 stdmethods 说明](https://pkg.go.dev/golang.org/x/tools/go/analysis/passes/stdmethods) · [原样默认输出](go-vet-r26/go-vet-default.log) · [核验对照](go-vet-r26/vet-comparison.json)

首次 KNX 回退探针把可读原始字节类型与另一 Go 接口混淆，通过原类型 `IsRaw/GetRaw` 后复验。Java 直接探针先后补齐实际字节缓冲选项、声明的 Commons Codec 和驱动的 `StaticHelper.OPTIONS`，正式 JAR 读数通过。首个诊断汇总把重复的路径和消息当成唯一项计数，改用多重集合核对已有签名后通过。 [命令退出码](go-vet-r26/exit-codes.tsv)

已验证制品保留于工作区 `.management-restart-20261201/g022-go-vet-r26/artifacts/`。仅移除与已跟踪 Maven 扩展配置逐字节相同且没有打开句柄的隔离副本，目录计量减少 4 KiB，同期宿主实际可用空间减少 20 KiB。 [磁盘测量](go-vet-r26/disk-accounting.tsv)

父项 #10 的真实移位和不可达诊断已修复。剩余 27 条方法签名仍属默认门禁待办，完整父项累计 **1/12**。后续沿原验收台账推进正式发行和其他父项。 [R25 KNX 验收](knx-data-compatibility-current.md)

2026-12-02 当前复验已消除剩余 27 条诊断，全模块默认 vet 返回 0。父项 #10 完整验收证据见 [当前门禁](g022-byte-fields-current.md)。
