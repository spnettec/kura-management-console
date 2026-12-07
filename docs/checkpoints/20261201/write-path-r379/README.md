# R379 · 配置写路径的两处修复：没有定义的更新报错、自配置组件的更新等到生效（kura `1a23894fa9`）

用户 2026-12-07 对 #4 的决定：“没有定义的更新仍回 200”——**要报错，修掉 200**；R337 读回窗口——**修复**，不只写现场规则。关联 #4；不改签收，完整父项仍 **8/12**。

## 改了什么（kura `1a23894fa9`，分支 `heyoulin-kura`，在标签之后）

1. **没有定义的更新不再被接受后静默忽略。** 对外的两个更新入口（`updateConfiguration`、`updateConfigurations`）在派发之前先看每个 pid 有没有定义：没有 bundle 提供定义、也不是已激活组件在服务的 pid，直接拒绝——REST 回 **404** 并点名 pid；GWT、Agent 桥等其他调用方拿到 `NOT_FOUND`。已激活但元数据定义未登记的组件照旧经 Config Admin 更新；启动时装快照的路径不经过这里，未安装组件的 pid 仍被容忍；条件更新与计划更新走同一个公开方法，但它们的目标已由修订服务准入，不重复检查；受控恢复被阻断时仍然先回那一条。
2. **自配置组件的更新等到组件生效再返回。** 这类组件的读回值来自它自己上一次 `updated()`，而 Config Admin 的投递是异步的，所以 PUT 之后约 0.5–1 秒里 GET 还是旧值，窗口内原样写回会把刚提交的改掉（R337）。现在写入方在**服务锁之外**等组件报出提交的那些键，最多两秒；读不到它的视图就不等也不报错。

单元测试：`UndefinedPidUpdateTest`、`SelfConfiguringUptakeWaitTest`。模块 319 项、REST 模块 16 项全过（[构建目录里的日志](build/evidence)）。`LazyBundleMetadataTest`（R367 的真框架测试）对宿主负载敏感：矩阵同时在跑时它失败过两次，单独跑通过（[lazy-test-alone.log](build/evidence/lazy-test-alone.log)）；与本次改动无关。

## 出包

按发行 Core 的三个 Maven 步骤与缓存链，从提交 `1a23894fa9` 的独立工作树构建：`kura_6.0.0+api2~git20261207121054.1a23894-1_arm64.deb`，SHA-256 `fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535`（[摘要](build/evidence/core-sha256.txt)，原件留在工作区 `undefined-pid-r379/artifacts/`）。第一次构建基于改到一半的提交（之后改了错误码并补了测试），日志以 `first-build-` 保留，不作证据。

## 发行集上的实证（[release-set](release-set)）

发行集六包、Core 换成新包，全新容器 `yofc-write-path-r379-20261207`，Root `140:15322467`。读数脚本只读（登录、REST、读内核规则）。

| 场景 | 结果 | 证据 |
| --- | --- | --- |
| 更新一个谁都不跟踪的 pid | **404** `No configuration definition for pid no.such.pid; nothing was updated`（14 毫秒）；之后它不在跟踪表里 | [undefined](release-set/evidence/verify-undefined.log) |
| 一批里一个好 pid 加一个没定义的 pid | **404**，好 pid 也没有被改（H2 的检查点间隔前后都是 900）——派发之前就拒绝，整批不落 | 同上 |
| 有定义的 pid（出厂 H2 实例）照常更新 | 200，读回 1000，再改回 200/900 | [regression](release-set/evidence/verify-regression.log) |
| AB PLC 包卸载后留下的 Driver 实例（被跟踪、没有定义） | **404** `No configuration definition for pid r379-ab…`，不写入；同一轮里 Asset（Core 自带、有定义）的更新 200 且生效 | [orphan](release-set/evidence/verify-orphan.log) |
| 包重新装上之后 | 同一个实例的更新 200 且生效 | [back](release-set/evidence/verify-back.log) |
| **R337 窗口，小批量**（加一个端口） | PUT 0.21 秒返回；**返回后 0.027 秒的第一次 GET 已含新端口**；把读回体原样写回 200，端口没有被回退；内核里有该规则；还原 200 | [window-b](release-set/evidence/verify-window-b.log) |
| **R337 窗口，大批量**（再加 61 个端口，R337 用来把窗口拉长的变体） | PUT 0.28 秒返回；第一次 GET（0.035 秒后）已含新端口；写回不回退；还原 200 | [window-c](release-set/evidence/verify-window-c.log) |
| 冷启之后 | H2 的更新照常 200/1000/900（这次启动的根设备号从 140 变成 85，配置写路径不受它影响） | [regression-cold](release-set/evidence/verify-regression-cold.log) |

对照 R337 在发行集上的量测：第一个含新端口的 GET 在 PUT 返回后 **+1.086 秒**（第 2 次）。现在是 +0.03 秒。

## 如实登记

- 读数脚本改了四次才对（没有建会话、整数值按文本传、规则字段的形状照错了、一个变量名没改），原记录在 `release-set/evidence/attempts-*`；产品步骤的日志是最终脚本跑出来的。
- 最后一步 `park` 的 Docker 清单比对失败，原因是矩阵第三阶段同时在跑它自己的容器；本轮容器在核对状态（已关机、退出 0、无挂载）后手工删除，OrbStack 与 Parallels 的 VM 清单与入场相同。[退出码](release-set/evidence/exit-codes.tsv)
- 没有在 GWT 或 Agent 的远程配置入口上实测“报错”：那两条路径与 REST 共用同一个服务入口，错误码相同。
