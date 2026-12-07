# R367 · 修复：惰性包停在“启动中”时也登记它的组件定义（kura `9896e3e8`），出包、原位升级复验通过

R361 发现、R366 做了对照：发行集上 H2 的 provider 包是惰性激活、一直停在“启动中”，它的两个定义因此没有登记；实例能建、能读，改属性却回 200 不生效。用户定：这属于 Kura 的缺陷，要修。本轮改 `ComponentMetaTypeBundleTracker`，补回归测试，按发行 Core 的同一套步骤出包，在发行集上原位升级后复验。**修复后的包上，H2 的 provider 仍然停在“启动中”（没有任何东西被激活），两个定义已登记，改 H2 实例的属性生效并带出默认值；其余 36 个定义、244 个 bundle 的状态、被跟踪的实例与升级前逐一相同。** 修复**不在**标签 `v2026.12.0-yofc` 里。完整父项仍 **6/12**。

## 缺陷与修法

- **缺陷**：定义的登记跟着“包是否已激活”走（tracker 只追 ACTIVE）。惰性包要等有类被加载才激活；包没醒时定义不在登记表里，而实例早就可以配置。通用的更新路径找不到定义就放弃，REST 仍回 200。
- **修法**（只动本分支自己的 tracker，不动组件声明，也不动上游的写路径）：惰性包一进入“启动中”就登记它的 XML 定义——打开 tracker 时扫一遍已经在等的包，之后靠框架的 `LAZY_ACTIVATION` 事件（这个事件只发给同步监听器，所以用一个只做转交的同步监听器把包交给 tracker 自己的线程去处理）；包在等待期间被更新就重新登记，被卸载就撤回；包真正激活后走原来的路径，不重复登记。
- **没有做的**：把 `H2DbService` 改成 immediate（上游把它声明成延迟组件，改了就是设计偏离，而且会让每个配了的实例启动时就打开连接池）；让“找不到定义”的更新回错误（上游的返回路径，见“仍需你定”）。

提交：kura `9896e3e83651d90be0f49f6e1fed70bcd9405c7c`（分支 `heyoulin-kura`，在标签提交 `a04b2f5` 之上一个提交）。[提交说明](patch/fix-9896e3e.commit.txt) · [补丁](patch/fix-9896e3e.patch)。改动的两个文件：`ComponentMetaTypeBundleTracker.java`（+38/−3）和新增的 `LazyBundleMetadataTest.java`。

## 单元测试：真框架，去掉修复就失败

`LazyBundleMetadataTest` 起一个真实的 OSGi 框架，装入按清单手写的夹具包（`Bundle-ActivationPolicy: lazy`），覆盖：打开 tracker 时已在等待的包被登记（含内容）、打开之后才开始等待的包被框架自己的事件带上、包被真正激活后不重复登记、eager 包仍走原路径、等待期间更新会重新登记、卸载只撤回一次。XML 解析器是只在运行中的 Kura 里才有的 OSGi 服务，所以在测试线程上用夹具文档代替解析，事件线程那一段只能核对“登记发生了”——内容靠下面的实机复验。

| 运行 | 结果 | 证据 |
| --- | --- | --- |
| 带修复：模块全部测试 | **313 项，0 失败**，BUILD SUCCESS | [日志](evidence/tests/module-tests-with-fix.log) |
| 去掉修复（tracker 还原到 `a04b2f5`）只跑新测试 | 两个新测试都过不去：一个断言失败（打开后什么都没登记，期望 1、实际无），一个因监听器不存在而报错（1 失败 + 1 错误）；BUILD FAILURE | [日志](evidence/tests/module-tests-without-fix.log) |
| 恢复修复再跑 | BUILD SUCCESS | [日志](evidence/tests/module-tests-with-fix-again.log) |

测试写错的地方留了九次尝试记录（[attempts](evidence/tests/attempts)），其中两条是事实而非笔误：Equinox 里不带选项的 `Bundle.start()` 是立即激活，惰性启动要 `start(START_ACTIVATION_POLICY)`（启动级服务就是这么做的）；`LAZY_ACTIVATION` 只发给同步监听器，普通监听器收不到——这两点决定了实现的写法。

## 出包：与发行 Core 同一套步骤

在与 R291 相同的三步（build-support → kura 反应堆 → distrib 的 aarch64 包）、同一条缓存链上，从提交 `9896e3e8` 的独立工作树构建：`kura_6.0.0+api2~git20261207011201.9896e3e-1_arm64.deb`，SHA-256 `a2d7e11b31e03e2c9ddc89b431cf90b6374f40af5dcdc087ea0b3f92274b9d8a`（[core-sha256](evidence/build/core-sha256.txt) · [反应堆](evidence/build/core-reactor.log) 58 个模块全部 SUCCESS · [deb](evidence/build/core-deb.log)）。包留在 `.management-restart-20261201/lazy-metatype-r367/artifacts/`。distrib 的 Python 回归（时钟、DHCP、bind）本轮没有重跑，它们与这次改动无关。

## 实机复验：发行集上原位升级

容器 `yofc-lazy-metatype-fix-r367-20261207`，Root `44:14081942`，发行集六包。R366 的对照脚本在升级前、升级后、再冷启后各取一遍。

| 时点 | Kura 的定义文档 | 已登记 | H2 provider | 改出厂 H2 实例的属性 |
| --- | --- | --- | --- | --- |
| 升级前（发行 Core `a04b2f5`） | 38 | 34（缺 H2 两个；另两个是刚启动、登记稍晚，见“如实登记”） | `STARTING` | 200，**不生效**，读回没有定义 |
| 原位升级到 `…9896e3e-1` 后 | 38 | **38** | 仍是 `STARTING` | 200，**生效**：读回带定义和默认值；检查点间隔 900 → 1000 生效，再改回 900 |
| 冷启后 | 38 | **38** | 仍是 `STARTING` | 同上 |

- 升级本身：停 Kura → `dpkg -i` 退出 0，`UPGRADED in place`，audit 空，围栏与升级恢复副本都不留，加密钥与快照逐字节不变；装进去的配置 bundle 里 `ComponentMetaTypeBundleTracker.class` 的摘要与构建产物相同。[升级](evidence/verify/upgrade.log) · [版本与原件](evidence/verify/versions-after.log)
- 没有连带变化：244 个 bundle 的状态升级前后逐一相同（**没有任何包被这次修复激活**；冷启后唯一不同的是不带定义的 `org.eclipse.equinox.console` 从 `RESOLVED` 变成 `ACTIVE`，R366 里发行 Core 的两次读数它都是 `ACTIVE`，是读数时机）、被跟踪的实例集合相同、定义与所在包的对应关系相同；工厂清单从 24 变 26，多的正是 `H2DbService`、`H2DbServer`。[升级前](evidence/verify/guest/diag-baseline.json) · [升级后](evidence/verify/guest/diag-fixed.json) · [冷启后](evidence/verify/guest/diag-fixed-cold.json)
- Kura 日志：发行 Core 那次启动里有 2 行 `ignored as OCD`（就是改 H2 实例的那两次），修复后的两次启动里 0 行。启动时的 `created before OCD registered` 警告在三个场景之间本来就随启动时序变化，修复后两次启动里出现的那一组，是发行 Core 自己第二次启动（R366）那一组的子集，没有新的类别。
- Main 合法、Agent 就绪（[升级后](evidence/verify/main-after-upgrade.log) · [冷启后](evidence/verify/main-after-cold.log)）。

## 一条与 R338 一致的观察

定义登记上之后，把 `db.checkpoint.interval.seconds` 改成声明下限（5）以下的 1，通用 REST 仍然回 200 并写入（随后已改回 900）。通用配置路径不做范围校验，和 R338 对网络属性的结论相同，不是本次修复的范围。

## 仍需你定

1. **发行怎么处理**：修复在标签之后的一个提交上，标签 `v2026.12.0-yofc` 指向的 Core 没有它。出新标签、移动标签、还是作为补丁包发，由你定。固定的包已构建好。
2. **三个幽灵配置**（CloudService、DataService、MqttDataTransport，R366）：从出厂快照里删掉，还是保持。
3. **“找不到定义”的更新回 200**：H2 这一类已由本次修复消除；对任何没有定义的 pid，上游路径仍是忽略并回 200。要不要改成回错误（动上游的返回路径）。
4. **通用路径的范围校验**（上一节）：归入 R338 那一条一起定。

## 如实登记

- 升级前那一次读数里 `org.eclipse.kura.deployment.agent`、`org.eclipse.kura.wire.AIComponent` 也显示未登记：脚本在 Kura 刚起来时就读，这两条的登记本来就比别的晚一步（R366 稍晚读到的 36 个里有它们）。不是本次修复造成，也不是缺陷。
- 单元测试与复验各分了几段驱动（测试 10 次、复验 4 次，留档在各自的 attempts 目录），原因都记在对应驱动的头注里；容器只建了一次、包只装了一次。
- 复验的升级前脚本里给三个幽灵配置和出厂 H2 实例各发过一次标记属性，升级后的脚本又各发过一次；都不生效（幽灵配置）或按预期生效（H2），H2 实例上留下的 `r.diag.marker` 属性随容器删除。

## 环境

容器用后删除，其余环境不变。构建用的独立工作树（1.69 GiB）与本轮的 Maven 缓存（532 MiB）已清理，宿主可用空间 383.6 → 384.6 GiB（[cleanup](evidence/build/cleanup.txt)）；保留提交、补丁、deb 与构建日志。完整 **6/12**。
