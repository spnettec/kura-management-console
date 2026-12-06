# R359 · 发行 Core 自带的两个 H2 工厂的实机实证：`H2DbService`（内存库）与 `H2DbServer`（TCP）

父项 #9（原条件“其余存储覆盖”），关联 #4。[R352](scope-lists-r352/README.md) 指出这两个工厂在发行包里却没有专项实证。本轮在发行集的 Debian 13.7 ARM64 systemd 容器上，经**产品 REST** 各建一个实例，并用两条互相独立的路径验证它们真的在工作。**两个工厂都通过**；另记三条观察。不改签收，完整父项仍 **6/12**。

## 现场与做法

容器 `yofc-h2-factories-r359-20261207`，发行集（Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`）。经 GWT 的会话登录（首登改密、证书公钥固定）后调用 `services/configuration/v2`：

| 实例 | 工厂 | 提交的属性 | 其余取默认值 |
| --- | --- | --- | --- |
| `r359-mem` | `org.eclipse.kura.core.db.H2DbService` | `db.connector.url=jdbc:h2:mem:r359` | 用户 `SA`、空口令、连接池上限 10、checkpoint 900 秒、defrag 15 分钟 |
| `r359-server` | `org.eclipse.kura.core.db.H2DbServer` | `db.server.enabled=true` | 类型 `TCP`，命令行 `-tcpPort 9123 -tcpAllowOthers -ifExists` |

创建后读回：两个实例带着提交值与默认值登记在配置里，并被 Core 跟踪为 `ConfigurableComponent`（[read-verified / tracked](evidence/h2-verify-created-3.log)）。

两条验证路径：

1. **进程内**：一个测试 bundle（`test.r359.h2-probe`，源码在 [probe](probe)，作为夹具 sibling 装入、经 REST 确认 ACTIVE）在 Kura JVM 里取 `r359-mem` 的 `H2DbService` 服务，建表、插入、读回。
2. **进程外**：用发行 Core 自带的 `h2-2.3.232.jar` 在另一个 JVM 里跑 H2 Shell，经 TCP 连 `jdbc:h2:tcp://127.0.0.1:9123/mem:r359`。

## 结果

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 创建两个实例 | `POST factoryComponents` 200（带快照）；读回两个 pid，属性如上；两者都被跟踪 | [h2-verify-created-3](evidence/h2-verify-created-3.log) |
| 服务器首次启动 | **失败**：H2 解析不了本机主机名（见观察 2） | 同上，Kura 日志 `Failed to start server`；异常类型 `java.net.UnknownHostException: yofc-h2-factories-r359-20261207 …` 是当场从 `/var/log/kura-console.log` 读到的，没有单独归档 |
| 补上主机名映射后触发更新 | `PUT …/_update` 200 → Kura 日志 `Starting DB server...done`；`*:9123` 由 Kura 进程监听 | [h2-touch-server](evidence/h2-touch-server.log) |
| 进程内写入 | 探针取到 `org.eclipse.kura.db.h2db.provider` 提供的服务；Kura 日志 `Opening database with url: jdbc:h2:mem:r359`（此前 0 次）；行 `2 \| written inside the JVM via H2DbService` | [h2-inproc-exercise-3](evidence/h2-inproc-exercise-3.log) |
| 进程外读取与写入 | 另一个 JVM 经 TCP 读到行 2；插入行 3；连一个实例从未打开的库 `mem:r359-not-created` 被拒（`Database … not found … allow remote database creation (not recommended in secure environments)`，即 `-ifExists` 生效） | [h2-tcp](evidence/h2-tcp.log) |
| 进程内再读 | 行 2 与行 3 都在：两边操作的是同一个库 | [h2-inproc-read](evidence/h2-inproc-read.log) |
| Kura 重启后 | 两个实例仍在（快照恢复）；服务器回到 9123；`mem:r359` 在实例被再次激活前**不存在**（`Database "mem:r359" not found`）；激活后库是空的（`Table "R359_INPROC" not found (this database is empty)`） | [h2-after-restart](evidence/h2-after-restart.log) · [h2-inproc-activate-after-restart](evidence/h2-inproc-activate-after-restart.log) · [h2-select-empty-after-restart](evidence/h2-select-empty-after-restart.log) |
| 容器冷启后 | 同上，逐项重现 | [h2-after-cold](evidence/h2-after-cold.log) · [h2-inproc-activate-after-cold](evidence/h2-inproc-activate-after-cold.log) · [h2-select-empty-after-cold](evidence/h2-select-empty-after-cold.log) |
| 删除两个实例 | `DELETE factoryComponents/byPid` 200；两个 pid 消失；9123 关闭；合法 Main | [h2-delete](evidence/h2-delete.log) · [main-after-delete](evidence/main-after-delete.log) |

重启、冷启、删除之后 Kura 都是合法 Main（[重启后](evidence/main-after-restart.log)、[冷启后](evidence/main-after-cold.log)）。

## 三条观察（不是签收项，供你判断）

1. **`H2DbService` 的工厂实例是惰性的。** 组件描述里没有 `immediate`，创建实例只产生配置和一条服务登记；直到有消费者取它的服务才激活（日志里 `Opening database…` 出现在探针第一次取服务的那一刻）。每次 Kura 重启后它又回到未激活，所以一个内存库实例的库在第一次被使用前并不存在。产品里实际使用 H2 的组件（DataService、Wires 的 H2 组件）用的是 Core 自带的单例 `org.eclipse.kura.db.H2DbService`，不是工厂实例；工厂实例的“第一个消费者”路径本轮由测试 bundle 代走。
2. **`H2DbServer` 依赖本机主机名可解析。** 实例是 `immediate="true"`，一有配置就启动；H2 起 TCP 服务时解析主机名，解析不了就抛 `UnknownHostException`（异常行当场读到、未归档），实例保持登记但没有监听；补上映射后一次配置更新就 `Starting DB server...done`，原因由此确认。我的容器现场主机名不在 `/etc/hosts`（Docker 用 `--hostname` 建的容器如此，而且每次容器启动都会重写这个文件），所以首启和冷启后的首启都失败，补上映射后一次配置更新即恢复。Debian/Ubuntu 正常安装的网关有这条映射。我没有把它记为产品缺陷，但它是一个真实的环境敏感点。
3. **默认参数把库暴露到所有网络接口，凭据是 `SA` 与空口令。** 命令行默认 `-tcpAllowOthers`，监听 `*:9123`；默认 `H2DbService` 实例的用户是 `SA`、口令为空。本轮的进程外客户端就是不带口令连上并建表写入的。只要有人创建一个 `H2DbServer` 实例并勾选启用，同网段任何人都能以 `SA` 身份打开同一 JVM 里的内存库。是否要在第一版里收紧（例如默认只监听回环，或在文档里写明），需要你定。

另外记一条给以后取证的：**Kura 自己的日志在 `/var/log/kura.log`，不进 journald**；journald 里 `kura.service` 的条目只有启动器脚本（`sh[…]`）的输出。

## 如实登记

[退出码](evidence/exit-codes.tsv)37 条，其中 9 条非 0 都是我的操作或脚本问题，原记录保留：`installed-main`（忘了把 `main.sh` 拷进来宾）、`h2-create` 三次（REST 地址少了主机部分；首登改密码的请求需要先取 XSRF 头而我把顺序写反了；读回体的结构与我写的解析不符，且那一次调试运行被管道中断）、`h2-verify-created` 与 `h2-verify-created-2`（在 journald 里找 Kura 日志；把 JSON 文件当成 Python 脚本执行）、`h2-verify-fixture`（解析）、`h2-inproc-exercise` 两次（以 root 写的触发文件 kurad 读不了；改为先建临时文件改属主再原子改名）。其间按产品自己的会话流程手动完成了一次首登改密。

## 边界

- 只做了 `TCP` 类型；`WEB`、`PG` 两种服务器类型没有做。
- 进程内消费者是测试 bundle，不是产品组件；没有核DataService/Wires 经 `H2DbService` 的业务路径。
- 没有测 TCP 连接的加密与认证方式（只有数据库自身的用户/口令）。
- “冷启”是容器重启（PID 1 与 Kura 都是新的，宿主 boot ID 不变）；主机名映射在容器重启后需要重新补，这是 Docker 的行为。

## 环境

只建了一个容器，结束时删除。运行中的容器、OrbStack 虚拟机、Parallels 虚拟机与建场前逐一相同（[记录](evidence/container-removed.log)）。
