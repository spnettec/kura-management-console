# R151 · Wires 使用 Core 的脚本实现

父项 #4，关联 #12 的 Debian 生命周期。原 12 个父项完整闭环仍为 3 个（#2、#10、#11）。本轮覆盖 Core 和 Wires 的脚本归属及安装兼容性。R148 的 OPC UA 与 WireAsset 读写结论继续有效；其同名 provider 同字节随两包发布的安排已被本轮取代。

## 源码与制品

本地 Wires 上游跟踪分支 `origin/develop` 将 Graal 依赖嵌入 `wire.script.tools`，并在 Wires 内实现 `EngineProvider`。YOFC 在 R150 前已将语言引擎和脚本校验服务集中到 Core。Wires 提交 `18e375f` 移除了 Debian 重复载荷；本轮进一步迁移执行代码。

| 仓库 | 构建提交 | 变更 |
|---|---|---|
| Core | `7114b609a49c01c3138c27540e014072f559aa55` | 由现有 script.provider 导出版本 1.0.0 的 org.eclipse.kura.script.wire 包，提供 WireScriptEngine 和原有 Kura Wire 绑定，Debian 声明对应能力 |
| Wires | `6e40ef4c6d00dbc9edc48d15ccf82d807bafefac` | 删除 EngineProvider.java 和生产 Graal 编译依赖。Filter/Conditional 直接继承 Core 类。通过 OSGi 包导入和 Debian Pre-Depends 声明需求 |

JDK 21 从两个独立的已登记提交构建。先构建 Core 构建支持、Core reactor 和 ARM64 Debian，再用同一私有 Maven 写缓存构建 Wires，R137 缓存作为后备。Core 打包跳过测试；本轮 Wires reactor 的 399 项测试全部运行并通过。两个 Wires 制品中脚本组件字节相同，均无 provider JAR 和引擎实现类。Core 已打包的 provider SHA-256 与本轮 Core 模块输出及 dpkg 安装文件一致。完整制品名、字节数及 SHA-256 见 [payload.log](payload.log)。

## Debian 13.7 ARM64 同 Root 复验

隔离现场为 Docker 容器 `yofc-wires-script-r151-20261203`，ID `5ed8109ca4324be790bf3d46cf32efab4b0927da88e30786273891eb696d7c12`，Root `191:11757817`。PID 1 为 systemd，network none，private cgroup，无宿主挂载。Agent 先装，随后安装 R147 Core 与 R148 Wires，实测两份旧 provider 摘要相同。

| 步骤 | 现场结果 |
|---|---|
| 旧 Core 上解包新版 Wires | dpkg 按预期退出 1，指出缺少 kura-core-wire-script-engine-v1，旧 Wires 版本保持已安装 |
| 顺序升级 Core、Wires | 两包 configure 成功，dpkg 自动清掉旧 Wires 自有 provider，唯一现行文件由 kura-core 登记 |
| 升级后冷起 Equinox | 使用安装树中的实际 bundle，确认脚本包的 exporter 和两个组件的父类均来自 Core。Filter 与 Conditional 分别执行 JavaScript、读取输入绑定并生成 WireRecord |
| 单独 remove Wires | Core 的同一 provider 摘要保持一致。冷起框架后，实际注册的 ScriptValidationService 接受合法 JS、拒绝错误 JS |
| 单独 purge、重装 Wires | 两项包操作成功，重装后两组件再次使用 Core 执行脚本，dpkg audit 为空 |
| 停机 | 正常关闭测试容器并保留其文件系统。对比前后 Docker、OrbStack、Parallels 运行清单一致，R21 保持原 boot |

功能检查使用装机载荷和独立 Equinox framework storage。本轮没有采集正式网关 Main 的 READY 或四网关部署数据。初次探针在注册已存在的同版 Gson 时退出 1；保留原始失败后，探针增加了对相同 revision 完整字节的比对，对重复 script.provider 仍直接失败，重新冷起通过。

[升级门禁](upgrade.log) · [实际脚本调用](runtime.log) · [探针首次失败](initial-harness.log) · [命令退出码](exit-codes.tsv) · [清理实测](cleanup.tsv)

原始日志、两份 Debian 和 Wires DP 在父工作区 `.management-restart-20261201/wires-script-source-r151/` 的 evidence/ 与 artifacts/。复核脚本存放在 [control](control/)，执行时使用现场同结构的独立根。只清理了 R150/R151 的专用写缓存及 R151 Core 打包中间目录。后续继续 R149 的配置 writer、最低 API 版本和热刷新核验，以及父项 #12 的正式网关门禁。
