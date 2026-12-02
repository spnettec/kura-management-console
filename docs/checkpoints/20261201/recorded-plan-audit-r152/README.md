# R152 · 具名配置计划的审计和 GWT 会话通知

父项 #4 原组 7，关联 #12 的配对升级。两个产品缺陷已修复。R151 的正式配置 JAR 在一笔同时创建、更新的计划中发出两条事件；在创建已写入 CM、最终快照失败且回执为 UNKNOWN 时也发出一条。原 GWT servlet 在队列中遇到本会话的操作就结束遍历，遗漏该位置之前其他会话的变更。[旧行为与失败断言](before.log)

| 仓库 | 本地提交 | 结果 |
|---|---|---|
| Core | `7cbf79b3dc9f20be7990e01c9e933f2a3b6c9da0` | 具名计划按操作号和当前审计上下文记录方法成功或失败。暂缓同一线程的子步骤变更通知，在整笔计划提交后发布一次通用配置变更。通知传输异常单独记入审计。 |
| GWT | `7880866e8e2c7b506e6efd3996bb10f6d9e3fc6b` | 轮询时跳过本会话自己的事件，再继续遍历队列，保留其他会话的历史顺序。 |

## Equinox 和 servlet 验收

JDK 21、Maven 3.10.2。配置模块 309 项单测通过。正式配置 JAR 在独立 Equinox 中与 SCR、CM、EventAdmin 和持久回执服务一起运行，系统目录由夹具提供。六项由 Surefire 和 Failsafe 各执行一轮，每轮独立 Root。校验两轮 12 次调用的操作号、日志级别、审计上下文及事件数。GWT 的两个测试模块分别 44 和 505 项通过，登录与管理界面各编译六个排列。[实测操作号与摘要](results.log) · [模块与 GWT 编译](tests.log)

| 具名计划调用 | 按号读取的回执 | 提交会话标识的 EventAdmin 变更数 |
|---|---|---:|
| 创建实例并更新组件 | CORE_COMMITTED | 1 |
| 用新操作号提交与现值相同的更新 | CORE_COMMITTED | 1 |
| 空计划 | NOT_FOUND | 0 |
| 修订过期，带删除保护的入口 | REJECTED | 0 |
| 已提交的号再次调用 | 原 CORE_COMMITTED，重复调用失败 | 0 |
| 创建已写入 CM 后快照失败 | UNKNOWN；另以 ConfigurationAdmin 查到唯一新工厂实例 | 0 |

提交会话标识用于排除发起者。回归通过实际 GwtEventServiceImpl 的 handleEvent 和 getNextEvents，使用两个不同的测试 HttpSession。队列顺序为 B1、A2、B3。A 取得 B1、B3，B 取得 A2。浏览器渲染、在线 RPC 和业务健康另行验收。

## Debian 同 Root 后继升级

独立 Debian 13.7 ARM64 systemd 容器 `yofc-plan-audit-r152-20261203`，Root `191:11761051`，容器身份见[停机回执](parked)。禁用外网、私有 cgroup、无宿主挂载。先安装 Agent，再安装 R151 Core 和 R51 GWT。容器镜像使用预设 machine-id，现场以容器完整 ID、Root 和主机名识别。

两包版本顺序均由 dpkg 核验。首次将 Core 与 GWT 同列在一次 dpkg -i 中，GWT 在 Core 尚未 configure 时按 Pre-Depends 拒绝解包，命令退出 1。待该进程结束，确认新 Core 已配置、旧 GWT 仍在、dpkg audit 为空及旧快照摘要保持。随后仅续装新 GWT，成功。五个已安装 JAR 路径核对归属和 SHA-256，包含主运行集和离线恢复副本；最初快照逐字节保持。Core 与 GWT 均由登记提交正式打包。本次 gateway Main 处于 inactive，无 Main READY 结论。[中间状态](partial-upgrade-status.log) · [升级实测](debian.log) · [已安装摘要](installed-expected.sha256)

原件位于工作空间 `.management-restart-20261201/recorded-plan-audit-r152/`。artifacts 含配对 Debian，evidence 含完整分段日志和 UNKNOWN 原始 journal 的留存副本。未对这些 UNKNOWN 重新派发或改判。必要的复核脚本位于 [control](control/)。离线 Maven 首次缺少 Failsafe；改用已有 R50 补充缓存后取得真实负例。首次正式构建的稀疏 checkout 缺 Kura unit-tests 子模块；补齐同一提交后正式 reactor 和发行打包均通过。[各段退出码](exit-codes.tsv)

容器已正常关机，Docker、OrbStack 与 Parallels 的运行清单恢复入场状态，R21 保持原 boot。清理专用 Maven 缓存、Core Debian 暂存及 GWT 编译缓存，记录目录计量与宿主可用空间两个值。[磁盘实测](cleanup.tsv)

完整父项维持 3/12。仍需正式 Main 下的双浏览器通知与其他计划入口核验、未注册业务 writer 的授权归属和交接，以及其他原组及整机发行门禁。
