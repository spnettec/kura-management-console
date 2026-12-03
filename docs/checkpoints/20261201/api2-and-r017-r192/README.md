# R192 · API2 消费者与 R017 原件核对

父项 #4、#9，关联 #12。完整签收仍为 **3/12**。本轮同时执行包级解析和历史验收原件复核。

## #4 当前配对的 API2

实际输入为 13 个 Debian 包、8 个 YOFC DP。Core `5a188710ed`、GWT `8899f7d`、Wires `36b6aff` 与 R192 实装场景一致。OPC UA 和 Position 采用 R62 核对过的同提交原 Deb。另五包取登记过的 R85 出品，逐仓核对原构建提交到当前源码差异，只有两个仓的 `.gitignore` 有变化。八个 YOFC DP 与当前 `60d5ec2` 源码对应。全部输入按 SHA-256 登记。[Deb 输入](input-pins-all.tsv) · [另五包源流](extra-lineage.tsv) · [DP 输入](dp-inputs.tsv)

从 Debian 包读取 281 处 JAR 载荷和 279 个唯一摘要。以包内 Equinox 3.24.100 和 JDK 21 实际解析。34 个消费者的 43 条接线均指向 `org.eclipse.kura.api` 对应的 2.0.0 导出。Deb 范围 30 个消费者、36 条接线。四个 YOFC 直接消费者新增 7 条接线，分别为 API Comp、Apps Comp、AB PLC、OPC UA Server。实际类加载器读回 OPC UA 与 Wires 的 LONG scale `9007199254740993`、offset `-3`，以及 Position 分隔的 open/receive 超时 `132/257`。[JAR 清单](payloads-all.tsv) · [实际接线与类加载](current-wiring-dp.tsv)

Core API 源目录树与 R62 相同。正式 JAR 的 Channel、CommURI、CommURI.Builder、KuraBirthPayload、KuraDeviceProfile 公共描述符与 R62 原件逐字节相同。旧 DriverService 类已移除。消息 API 检查实际读取 20 个消费者的 19,267 个 class 文件及 API 的 598 个 class 文件，三项已移除入口的引用为零。该证据用于当前包级接线、描述符与选定类调用。YOFC DP 实际部署和业务保留仍沿各运行场景核对。[源树](api-tree-hash.txt) · [描述符](current-descriptors.txt) · [实际字节码](current-message-bytecode.tsv)

## #4 第 6 组延迟工厂

R192 七包实际安装载荷声明 8 个。13 Deb、8 个 YOFC DP 加 R177 SQLCipher DP 共声明 11 个，PID 和实现类逐项与当前源码清单相符。三个额外条目是容器实例、AB PLC 和 SQLite。11 月报告记载当时有 12 项，原逐 PID 清单依旧缺失。

已有业务证据覆盖 [文件型 H2](../r017-linked-migration-r176/README.md)、[SQLCipher SQLite](../r017-sqlcipher-r177/README.md)、[PKCS#11](../pkcs11-crl-current.md)、[DataService、Raw 及 MQTT 三成员](../cloud-stack-r185/README.md)、[MQTT 实际投递](../factory-lifecycle-r168/README.md)、[Kapua](../message-api-current.md) 与 [Sparkplug](../paho-ipv6-current.md)。这些原件分别覆盖相应行为。Filesystem Keystore、容器实例和 AB PLC 的当前声明可核，当前原条件的剩余业务、首次消费者及动态 PID 路径待验。[当前源码](current-source-factories.tsv) · [七包实装](r192-installed-factories.tsv) · [包中 11 项](artifact-factories.tsv)

## #9 R017 原件

与 #4 一起冷核七组保存的 SHA256SUMS 和各组验收断言，共 269 条校验。R017 五组共 208 条全部通过。

| 已保留的实际行为 | 原件 |
| --- | --- |
| Ubuntu Cockpit 原 CSR、明确停机、导入与显式激活 | [R163](../ubuntu-cockpit-r163/README.md) |
| Debian runtime-only vendor Main 的原号与正式后继换版 | [R170](../r017-runtime-upgrade-r170/README.md) |
| linked-runtime 配对迁移、原号停启及 H2 连续 | [R176](../r017-linked-migration-r176/README.md) |
| GWT 正式部署 SQLCipher DP，R017 停启和 Deployment purge 后原加密业务读回 | [R177](../r017-sqlcipher-r177/README.md) |
| 已绑定网关的同号配套 Core/Networking 升级、三项授权、原证书与原任务回读 | [R179](../enrolled-companion-r179/README.md) |

Core 从 R179 到正式 R192 只改固定交接满额 Root 终态和相关回归。原 R017 证据继续计入各已核范围。旧防火墙 v1 的原 Root `229:257` 与复机 `78:257` 不一致，原件显示两项业务计数均为零。原现场正式续接和当前候选四机终验仍待核。[冷核退出码](r017-cold.tsv) · [Core 差异](core-delta-from-r179.tsv) · [旧 Root 原回执](original-229-guard.json)

SQLCipher DP 包内有两个 JAR，首次离线断言使用了单 JAR 假设。修正为逐件读取，退出 0。核对完成后清理专用解包副本和临时 Equinox 缓存，目录减少 614,780 KiB，宿主可用空间增加 614,984 KiB。原 Deb、DP、现场与回执保留。[退出码](exit-codes.tsv) · [空间计量](cleanup-space.tsv)
