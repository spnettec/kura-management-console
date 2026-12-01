# R63 直接 ConfigurationAdmin 写入及非 DS 注册更替

父项 #4 原第 7 组。Core 提交 9b76757599686fa0df44b071feadb37e0a1a6323。宿主 Temurin 21 在独立工作树 .management-restart-20261201/direct-cm-r63/source/kura 上启动隔离 Equinox。两个 Maven 阶段均实际取得 org.eclipse.equinox.cm 和 org.eclipse.kura.core.configuration，执行以下同一个场景。夹具提供系统路径和组件；本轮未启用网关 VM。

1. 保存 Core 读出的原修订。使用 ConfigurationAdmin 直接把已注册组件的 field.test 改为 63，确认 CM change count 增加。用旧修订向 Core 提交 64 得到 CONFLICT。检查 CM change count、原值及重新读取的修订，证明拒绝没有覆盖直接写入。
2. 程序化注册独立 ManagedService 并观察 CM 值 1，撤销注册后把原 PID 的配置改为 2，再注册替代实例。替代实例收到 2，原实例的队列没有收到 2，注册恢复全过程 CM change count 保持。该程序化服务被 OSGi 注册，原台账中未注册业务所有者的识别、审计与所有权移交仍待实证。

[探针实现](DirectWriter.java) · [测试入口差异](controller.patch) · [两次实际执行回执](receipts.txt) · [载荷和测试 bundle SHA-256](inputs.sha256)。API 与配置服务的摘要均与 [R61 Debian 包逐件比对](../config-api-r61/pairing.log) 相同。

## 复核环境

在独立 Core checkout 应用 controller.patch（git apply --unidiff-zero）。以本目录 DirectWriter.java 和 MANIFEST.MF 构建 control/writer.jar，javac 的 classpath 使用 R50 Equinox 3.21.0、R61 的 org.eclipse.kura.api.jar 和 org.osgi.service.cm.jar。R63_ROOT 指向本轮独立工作目录，实际测试框架使用 kura-osgi-tests 的打包依赖。以下命令从该 checkout 执行，settings 和 cache 分别指向 R51 Maven mirror 配置和 R50 Maven 仓库。

```sh
mvn -s "$settings" -Dmaven.repo.local="$cache" -Posgi-it -pl :kura-osgi-tests \
  '-Dtest=ConfigurationServiceRuntimeIT#directWriterOwnership' \
  '-Dit.test=ConfigurationServiceRuntimeIT#directWriterOwnership' verify
```

javac、jar 与 Maven verify 退出码均为 0。测试进程已退出。目录清理量 0，保留本轮工作树、原运行日志与构建输入用于复验。对照原 14 项的独立证据见 [逐项表](../original-groups-current.md)。
