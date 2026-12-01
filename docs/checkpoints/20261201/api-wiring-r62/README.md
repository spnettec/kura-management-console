# R62 七个 API2 迁移项的当前发行载荷

父项 #4。冻结的七项对应四个 Core 删除提交和三个 sibling 的导入迁移。下表记录各提交在现行包中可以复核的部分。历史配置包 1.2/1.8/1.9 的结果另见 [R61](../config-api-r61/README.md)。

| 上游项目和提交 | 当前发行载荷的证据 |
| --- | --- |
| Core Channel ec72eb7481 | 四参构造器和两个旧 double getter 已移除。两个实际消费者类加载器均以新七参构造器保留超过 double 精确整数范围的 LONG scale 和负 offset。 |
| Core Driver da67451edb | API JAR 中旧 DriverService 类已移除。六条 driver 包接线来自当前 API。业务服务的注册、替换和撤销需要独立核证。 |
| Core CommURI 1c16ee879a | 单一 getTimeout/withTimeout 已移除。通过 Position bundle 类加载器分别往返 open=132、receive=257。 |
| Core Message e3b1f8bc9b | 旧 KuraTopic 和两个 getKuraVersion 已移除。本组合有 12 条 message 接线。正式 Cloud MQTT BIRTH 见 [R50](../message-api-current.md)。 |
| OPC UA 0759102 | 正式 driver.opcua.provider 的 channel、driver 均解析到 API 2.0.0。 |
| Position 8a44474 | linux.position 与 linux.position.spi 实际接入 comm 2.0.0。YOFC REST position 的直接类依赖使用 position，jdeps 未见 comm 直接依赖。 |
| Wires 2906603 | cloudlet、helper、REST 和 wire component 等导入见逐 bundle 回执。上游同提交涉及的 asset.provider 在当前 Core 包发货，实测同时接入 channel 与 driver。 |

Core、OPC UA、Position、Wires 四个 Debian 包均出自 R50 正式构建，分别核对当前 Git HEAD。现场位于宿主隔离目录 .management-restart-20261201/api-wiring-r62。用包内的 238 个唯一 JAR 作为候选，以包内 Equinox 3.24.100 和 Temurin 21 解析。21 个有相关导入的 bundle 共取得 26 条有效接线，均来自 org.eclipse.kura.api 的对应 2.0.0 导出。方法探针通过实际消费者类加载器调用 API。此次覆盖框架解析与 API 行为；设备 I/O、业务 provider 激活和其他发行组合仍按各自原件核证。[七项 Git 身份](lineage.txt) · [四个 DEB 和载荷 SHA-256](payloads.tsv) · [逐条接线与读回](wiring2.txt) · [API 描述符](descriptors.txt) · [REST Position 类依赖](position-deps.txt)

## 复核

创建空输入目录，用 extract.py 传入输入目录和上表四个原 DEB，再用 Temurin 21 执行下面的探针，storage 指向全新路径。没有启动 VM 或 Docker。解包、两次独立框架解析、javap、jdeps 和删除项断言均退出 0。lsof 对输入目录返回 1 且无打开项。逐件比对保留的原包和临时副本摘要后移除 238 个解包副本，目录减少 205540 KiB，同期宿主可用空间增加 205784 KiB。

```sh
java -Xmx256m -cp "$inputs/org.eclipse.osgi-3.24.100.jar" Wires.java "$inputs" "$storage"
```

父项仍为 3/12。下一步沿 7/12 组核对直接 ConfigurationAdmin 与非 DS 所有者生命周期，并追踪四包外的消费者及真实 provider。
