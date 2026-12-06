# R349 · 范围清单（只读，从发行包与已提交检查点抽出）

2026-12-07。不新增实机证据，不改签收。完整父项仍 **6/12**。两份清单是从发行标签内的包里当场抽出的；其余条目是把已提交检查点里已经写明的清单集中到一处，方便核定范围。

## 1. #1 密钥库工厂：发行 Core 里只有两个

来源：`kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb`（SHA-256 `563cf2f1…`，与 R302/R343/R345/R346 用的是同一份），包内 `plugins/4s/org.eclipse.kura.core.keystore-2.0.0-SNAPSHOT.jar` 的 metatype。[抽出结果](evidence/r349-keystore-factories.tsv)

| 工厂 PID | 形态 | 已有重包实证 |
| --- | --- | --- |
| `org.eclipse.kura.core.keystore.FilesystemKeystoreServiceImpl` | 文件型密钥库（路径 + 口令） | R213/R214 双工厂共享口令库、第三代重包；R260–R263 与 PKCS#11 混用 |
| `org.eclipse.kura.core.keystore.PKCS11KeystoreServiceImpl` | PKCS#11（库路径、PIN、slot） | R260–R263 软件令牌混用、中断与同 Root 冷续 |

包里没有第三个密钥库工厂。建议的 #1 本版范围就是这两类；“全部 provider”不再无界。仍未在发行标签包上单独重做的是：两类工厂的业务数据逐项重包是否都在**本版包**上做过（R213/R260 早于标签），以及“其他中断点”是否以已实测的替换中断、冷续、发布中断为限。R21 原 UNKNOWN 继续按原记录保留。

## 2. #4 第 6 组：延迟工厂清单已经在 R192

[R192](../api2-and-r017-r192/README.md) 从当时的七包实装载荷读出 8 个，加上容器实例、AB PLC、SQLite 共 11 个，PID 与实现类和源码清单相符。11 月报告里的 12 项没有留下逐 PID 清单，按原记录保留，不能补造。

七包实装的 8 个：H2DbService、FilesystemKeystore、PKCS11Keystore、DataService、MqttDataTransport、CloudService（Kapua）、RawMqttCloudEndpoint、SparkplugCloudEndpoint。

另外 3 个：ContainerInstance、ABPlcDriver、SQLiteDbService。

R192 已写明：文件型 H2、SQLCipher、PKCS#11、DataService/Raw/MQTT、Kapua、Sparkplug 有业务原件；**Filesystem Keystore、容器实例、AB PLC 的声明可核，首次消费者与动态 PID 路径未验**。建议本版第 6 组就以这 11 项为清单，不再追那份丢失的第 12 项。

## 3. #4 第 5 组：发行 GWT 包里的编辑面板

来源：`kura-management-ui_3.0.0+api2~git20261203075433.e03c807-1_all.deb`（SHA-256 `6ee7203d…`，R294/R345 用的同一份），`org.eclipse.kura.web2_3.0.0-SNAPSHOT.jar` 里 66 个 `*.ui.xml`。[清单](evidence/r349-gwt-panels.txt)

按面板归类，并标出已有产品界面实证的（不是“整组通过”）：

| 面板 | 已有界面实证 | 本轮没有单独核过的 |
| --- | --- | --- |
| 网络（接口表、IPv4/IPv6、DHCP/NAT、802.1x、硬件、无线、modem/GPS/天线） | #6 签收所引的网络事务与双语防火墙不覆盖这些子页 | 无线、modem、802.1x、天线/GPS 子页没有本版双语回读 |
| 防火墙（开放端口、端口转发、NAT，各含 IPv6 页） | R342 开放端口中英文回读 | IPv6 三页、端口转发、NAT 页没有单独的双语会话 |
| 驱动与资产（列表、配置、数据、CSV） | R51、R175、R187、R282 | — |
| 云连接（实例、配置） | R185、R283、R340 | Kapua/Sparkplug 的失败恢复仍是外部延期（要真实云账号） |
| Wires | R51、R60、R151/R210 | — |
| 包、设置/快照、设备日志 | R53、R330 | 设备面板其余页（线程、属性、容器） |
| 安全（证书、密钥对、篡改检测、威胁管理） | 密钥生命周期走的是恢复页和 REST，不是这些 GWT 页 | 这四页没有本版双语回读 |
| 用户、状态、登录/改密 | R44 改密与会话 | 用户面板其余操作 |

建议：第 5 组本版以这张表为清单。已有实证的行计入；没有单独核过的子页要么补一次双语会话，要么在签收说明里写明不做。

## 4. R224 的“跨 Linux boot”不再单列成 #3 的空白

R224 自己的现场是标签前的 Agent `b5a989b`，而且那一轮明确写了“使用同一台现场、同一 Linux boot”，跨 boot 的 `REBOUND` 留待以后。[R224](../nm-core-boot-r224/README.md)

这个行为后来已经在签收范围里有了：

- #5：[R292](parent5-signoff-r292.md) 同一现场两次受托冷启 `REBOUND`、拒绝 0。
- #6：[签收表](parent6-signoff-r336.md) 把 boot/netns/handle 重建后的合法 restore 记在 R309/R317/R319/R321/R335，并写明 R309 起是发行集。

所以 #3 不需要再为这句话单开一台 VM。R224 那个旧现场本身没有在发行标签包上重跑，签收说明里按“行为已由 #5/#6 覆盖、原现场不重跑”写，不要写成 R224 自己跨过了 boot。

## 5. 仍等核定、本轮没有新证据的

- #4 三个产品决定：R337 读回窗口、R342 未决恢复处置命令、R338/R344“坏值入存储不生效”是否接受。
- #3 包级矩阵是否在发行标签包上重做 GWT、Deployment、Wires、Position 的 purge/冷启/重装/换版（[R347 补记](../remaining-parents-scope-r347.md)）。
- #7 其余部署故障状态、#8 未覆盖的代际组合、#9 其余存储与 launcher：清单仍以 R347 为准，本轮没有扩。

## 现场

没有新建 VM，没有改产品。抽出用的两份 deb 是既有检查点引用的发行包，不复制进本目录；SHA-256 在 [r349-input-debs.sha256](evidence/r349-input-debs.sha256)。
