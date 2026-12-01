# R61 历史配置客户端与现行 Equinox 服务

父项 #4 保持开放。两份测试客户端分别按 Git 中配置包 1.2、1.8 的历史接口编译，JAR 仅装入客户端类。实际装入 Equinox 后，两个包导入均解析到 org.eclipse.kura.api 导出的 1.9.0。两份客户端通过服务注册表取得 org.eclipse.kura.core.configuration，读取相同的组件 PID 与配置。1.8 客户端另读取修订并核对返回的 PID 和非空 revision。客户端为本轮生成，其他传递类型来自当前包。现有第三方插件、未调用的方法和反向配对仍需分别举证。

## 可复核原件

现场是宿主 JDK 21 和独立工作区 .management-restart-20261201/config-api-r61，测试使用 Equinox、SCR、Config Admin、配置服务和隔离组件，SystemService 路径由夹具提供。无新 VM 或容器。Core Debian 的 plugins 目录内 API 和配置服务均与测试加载的 JAR 逐字节摘要一致。[包与客户端 SHA-256](pairing.log) · [三个 Git 提交及导出版本](lineage.txt) · [客户端 1.2 调用指令](consumer12.javap) · [客户端 1.8 调用指令](consumer18.javap)

第一次带 -am 的 verify 在 SQLite 测试编译时缺少 message.store.provider.test 依赖，退出 1。改用同一 R50 Maven 仓库、仅选择 kura-osgi-tests 模块后，48 个配置场景和 1 个操作回执场景通过。新增历史客户端用例也通过。Surefire 与 Failsafe 各执行一次，同一用例仅计一次。[退出码](exit-codes.tsv) · [实测回执](receipts.txt)

在工作空间根运行 python3 prepare.py（脚本位于本目录），其输入为已登记的 R50 制品和 R61 隔离 checkout 中已准备好的测试 bundle。生成的客户端位于 R61 的 artifacts 下。用 git apply --unidiff-zero 将 controller.patch 应用到干净的隔离 Core checkout，导出 R61_ROOT 为上述隔离工作区的绝对路径。使用 R51 的 maven-central-mirror.xml 和 R50 的 maven 缓存，以 JDK 21 在 checkout 中执行以下命令；settings 和缓存按上述绝对路径传入。

```sh
mvn -s "$settings" -Dmaven.repo.local="$cache" -Posgi-it -pl :kura-osgi-tests \
  '-Dtest=ConfigurationServiceRuntimeIT#historicalConfigurationConsumers' \
  '-Dit.test=ConfigurationServiceRuntimeIT#historicalConfigurationConsumers' verify
```

原 14 组按冻结台账继续追踪。此次新增的配置读与修订兼容性仅覆盖实际调用。后续需把 1–6 核心与编辑、7/12 直接 Config Admin 和非 DS 归属、8/9 恢复、10/11 网络与远程管理、13 一致备份/迁移/发行、14 历史边界及七个 API2 的逐项要求对应到当前证据。目录清理量 0，本轮保留 Maven 失败日志、原客户端 JAR、工作树差异及测试原件；归因于清理的宿主空间变化为 0。
