# R25 父项 #10 KNX 数据兼容性

在独立 macOS ARM64 现场，从 PLC4X 提交 `7a9a3dc84315d75931d67e07d0975c1192b73106` 生成和验证。源码提交 `046c0a8b6a2568bde301b628688f463ef65f25b9`。编译使用 JDK 21、Maven 3.10.2、Go 1.27.4 和单独的工作区缓存。KNX 官方 XML 使用已核对的原始输入。 [工具链](knx-compatibility-r25/toolchain.txt) · [XML SHA-256](knx-compatibility-r25/knx-master-data.sha256) · [逐源码 SHA-256](knx-compatibility-r25/candidate-source.sha256)

## 公开编号和 KNX 编解码

生成器按 KNX 标准标识读已发布的枚举分配。原 356 个 DPT 和 843 个制造商的公开常量、枚举数值、排列和协议标识全部保持。新导入四个 DPT 和 15 个制造商，新增值在原值之后分配。制造商显示名从当前官方数据读取，已经发布的常量名继续有效。倒转 DPT 分组下的子条目顺序和制造商列表后，实际生成 MSPEC 与原顺序逐字节相同。删掉一个登记编号的反例在 `DPST-14-81` 报错，退出 2。 [兼容性核验](knx-compatibility-r25/mspec-compatibility.json) · [重排核验](knx-compatibility-r25/xsl-reordered-proof.txt)

Java 和 Go 实际编译产物均回读 360 个 DPT 和 858 个制造商的数值、映射及协议标识。新 DPT 14.081、251.601、252.601、254.601 的实际编解码均按原输入逐字节往返。首次 Go 实测发现复合值解码覆盖同一键，序列化直接在整份结构上取标量并触发 `GetUint8 not implemented`。修复 Go 模板按字段名读写，在缺字段或类型不符时返回错误。旧 RGB 数据点和 KNX 属性版本定长报文也完成命名字段与字节往返。 [Java 枚举](knx-compatibility-r25/java-runtime-enums.log) · [Java 编解码](knx-compatibility-r25/java-runtime-codecs.log) · [Go 实际核验](knx-compatibility-r25/go-runtime.log) · [首个 Go 失败](knx-compatibility-r25/first-go-codec-failure.txt)

## 正式构建及下游

| 入口 | 实际结果 |
| --- | --- |
| PLC4X Maven 根 reactor 和可选生成 | `-Pwith-java,with-go,update-generated-code` 生成通过，OPC UA 生成目录逐字节一致。实际使用项目的 Go 导入排序入口后，四份 Go KNX 生成源出现预期改动，其余保持。 |
| Java KNX reactor | 29 个模块通过，报告 4,012 项、2 跳过、0 失败，新增两项回归通过。 |
| Go | 全模块 `go build -mod=readonly ./...` 返回 0。KNX 短模式测试通过，共 145 个通过事件和 1 个跳过，包含新增的结构体编解码和错误路径。默认 `go vet -mod=readonly ./...` 返回 1，路径和诊断内容与前次 30 条清单一致。 |
| YOFC-IOT OPC UA 服务 | 独立缓存基于 R24 已核对的 Kura 和 PLC4X 配对件，换入 R25 KNX 驱动和协议 JAR。实际 Maven `install` 通过，6 个模块、43 项测试、0 失败。按部署包清单读回实际 bundle 与独立 bundle 字节相同，内嵌 KNX 驱动 SHA-256 与当前候选一致。 |

YOFC-IOT 源码为 `60d5ec26858b2ce352922cefa10beea72873b248`。该验证覆盖打包和依赖载荷。实际 Gateway 现场沿用 R24 四网关部署检查点。 [Java 测试](knx-compatibility-r25/java-test-summary.json) · [Go 测试](knx-compatibility-r25/go-test-summary.json) · [默认 vet 对照](knx-compatibility-r25/go-vet-comparison.json) · [下游包载荷](knx-compatibility-r25/downstream-artifacts.json) · [产物 SHA-256](knx-compatibility-r25/artifacts.sha256)

## 失败及保留

首次 Maven 缺 `with-go` profile，启用后通过。首次重排夹具意外加了命名空间前缀，改为保持原默认命名空间后得到逐字节一致的结果。Go 格式化离线缺已声明的工具依赖，从公开 Go 模块源补齐后按实际目录运行。模板首次修复产生的 Go 格式错误修正后重生，通过编译和报文复验。暂存源码时缺新测试目录，核对已暂存七个路径后补建目录，并与隔离源码重新逐项核对。首次部署包核验按宿主 JAR 文件名查找失败，随后以实际 `.dp` 清单定位包内成员。MSPEC 保留生成器既有的行尾空白，已对合并内容和实际 JAR 做字节核对。 [命令退出码](knx-compatibility-r25/exit-codes.tsv)

实际制品保存在工作区 `.management-restart-20261201/g022-knx-stable-r25/artifacts/`，编译和验收原始日志保留在同一现场。只清理一份与已提交测试逐字节相同且无消费者的临时副本，目录减少 4 KiB，宿主实测可用空间增加 4 KiB。 [磁盘数据](knx-compatibility-r25/disk-accounting.tsv)

本轮补齐父项 #10 的 KNX 兼容性证据。默认 Go vet 的 30 条诊断仍属该父项内部待办。全目标累计 **1/12**。后续沿原台账继续处理默认 vet，并在正式配对发行时使用该 PLC4X 提交。 [G021/G022 前次检查点](g021-g022-current.md) · [R24 四网关部署](current-release-e2e-r24.md)

R26 修复两个移位诊断和一个不可达诊断，当前默认 vet 保留 27 条既有签名诊断。 [R26 当前证据](go-vet-current.md)
