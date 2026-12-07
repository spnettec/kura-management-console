# R373 · 按用户决定删除三个幽灵配置：从 `9b62139d88` 出 Core 包，发行集全新首装与冷启后复验通过

用户 2026-12-07 决定（R366 留下的两问之一）：三个幽灵配置“删除”。另一问（没有定义的更新仍回 200）没有回答，仍待定。关联 #3、#12；不改签收，完整父项仍 **6/12**。

## 改了什么

kura `9b62139d88`（分支 `heyoulin-kura`，标签 `v2026.12.0-yofc` 的移动见 R375）：从两份出厂快照里去掉 `org.eclipse.kura.data.DataService`、`org.eclipse.kura.cloud.CloudService`、`org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport` 三段 `<esf:configuration>`——

- `kura/distrib/src/main/resources/unfiltered/pkg/user/snapshots/snapshot_0.xml`
- `kura/distrib/src/main/resources/variants/linux-shared/unfiltered/pkg/install/snapshot_0.xml`

各删 150 行，两份文件都是 15 段 → 12 段，其余十二段的顺序与内容不变。没有动任何 Java 源码，也没有动模拟器与开发运行集里另外两份同名快照（它们不进发行包，见“没有做的事”）。

## 出包（[deb-build](deb-build)）

与发行 Core（R291）相同的三个 Maven 步骤和同一条缓存链，在提交 `9b62139d88609a667d60f661d5be66bef8db03c2` 的独立工作树里构建，三步退出码都是 0：

`kura_6.0.0+api2~git20261207045339.9b62139-1_arm64.deb`，SHA-256 `afbe0446562a398f52bc28ca8955083a9123655ae8949a3122d8de052248e6d2`（原件留在工作区 `.management-restart-20261201/phantom-snapshot-r373/artifacts/`）。

**与发行包逐文件对照**（[deb-compare.txt](deb-build/evidence/deb-compare.txt)，发行包 `a04b2f5` / `563cf2f1…`）：

- 两边文件清单相同，各 659 个；610 个逐字节相同。
- 不相同的 49 个里，45 个是 jar：其中 43 个只有 `META-INF/MANIFEST.MF` 不同（构建时间戳），类字节完全相同；只有 `org.eclipse.kura.core.configuration` 一个 jar 的类字节不同，且只差 `ComponentMetaTypeBundleTracker` 的三个 class——就是 R367 的修复。
- 另外 4 个：两份出厂快照（15 段 → 12 段，三个 pid 不再出现），以及随包摘要 `libexec/clock-broker/cohort.json`、`libexec/key-backup/manifest.json`。
- Git 上两个提交之间只有 4 个文件不同：tracker、它的新测试、两份快照。

## 全新首装与冷启（[fresh-install](fresh-install)）

容器 `yofc-phantom-fresh-r373-20261207`，Root `155:14917746`，发行集六包，其中 Core 换成上面这个包。检查脚本只读（登录、读文件、读产品 REST、读 Kura 日志），安装启动后读一次，冷启后再读一次：[安装启动](fresh-install/evidence/phantom-install-boot.log) · [冷启后](fresh-install/evidence/phantom-cold-1.log)

| 读数 | R366 基线（发行 Core `a04b2f5`） | 本轮（`9b62139`） |
| --- | --- | --- |
| 已装 Core | `…git20261205025458.a04b2f5-1` | `…git20261207045339.9b62139-1`，`install ok installed` |
| 出厂快照 `user/snapshots/snapshot_0.xml` | 15 段，含三个幽灵 pid | **12 段，不含** |
| 被跟踪的实例 | 25 个（含三个幽灵与出厂 H2 实例） | **22 个；三个幽灵都不在** |
| 产品 REST 列出的可配置组件 | 含三个幽灵 | **22 个；三个幽灵都不在** |
| 被跟踪却没有定义的实例 | 4 个 | **0 个**（出厂 H2 实例的定义已由 R367 的修复登记） |
| 工厂清单 | 24（R367 修复后 26） | 26 |
| Kura 日志 `Registering metatype pid` | — | 39 个 pid；`ignored as OCD` 0 行；没有任何一行提到三个幽灵 pid |
| H2 provider 包 | `STARTING` | `STARTING`（与 R367 相同：修复不改组件声明） |
| bundle 总数 | 244 | 244 |
| Kura 自己写出的最新快照 | — | 23 段，不含三个幽灵 |
| 合法 Main、`dpkg --audit` | — | 安装启动后与冷启后都是 |

## 如实登记

- 安装后的 `user/snapshots/snapshot_0.xml` 字节摘要（`8b22d2e6…`）与包内同名文件（`3449861a…`）不同，包里的 `install/snapshot_0.xml` 安装后不在树里；本轮只按解析出的配置段核对（12 段、无幽灵），没有逐字节比对安装器对快照做的处理。
- **这一轮的冷启碰上了 R372 的那条故障**：启动期站点防火墙恢复被拒（`Original firewall publication is pending`），该次启动里 Kura 的防火墙与 NAT 发布全部被拒、规则没有生效（[fw-cold-1](fresh-install/evidence/fw-cold-1.log)、[Kura 日志](fresh-install/evidence/kura.log)）。它与本轮的改动无关（同样的现象在未改动的发行集上见 R369、R372），单独记在 R372/R374。幽灵配置的检查项在这次启动里照常通过。
- 容器用后删除，其余环境不变；构建工作树与 Maven 缓存在入库前清理。

## 没有做的事

- 没有处理“没有定义的 pid 经通用 REST 更新仍回 200”（R366 的另一问，待你定）。
- 没有动 `kura/emulator/org.eclipse.kura.emulator/src/main/resources/snapshot_0.xml` 与 `kura-dev-runtime/src/main/resources/snapshot_0.xml`：这两份也带着同样三个 pid，但它们是模拟器与开发运行集的夹具，不进任何发行包；是否一并清理未定。
