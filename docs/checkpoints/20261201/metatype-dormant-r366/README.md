# R366 · 对照：发行集里每个组件定义所在的包是否惰性、是否已激活、定义有没有登记——只有 H2 停在“启动中”

R361 的附带发现是“改 H2 实例的属性回 200 却不生效”。用户要求先看别的组件是不是也这样、不是的话对比着修。本轮在全新的发行集容器上把发行集里**全部**组件定义逐个对齐三处数据，再让一个消费者把 H2 的 provider 激活，前后各取一遍。结论：**别的组件都不是这样，H2 是唯一的例外**；差别不在声明，而在“包醒没醒”。这是 [R367](../lazy-metatype-fix-r367/README.md) 修复的依据。不改签收，完整父项仍 **6/12**。

## 做法

容器 `yofc-metatype-dormant-r366-20261207`，Root `44:14078059`，发行集六包。[diag.py](control/diag.py) 从三处取数并对齐：

1. 解开发行集里每个 jar（`plugins/`、`siblings/`）的清单、`OSGI-INF/metatype/*.xml` 和 SCR 组件声明——得到每个定义在哪个包里、这个包是不是惰性激活（`Bundle-ActivationPolicy: lazy`）、包里的组件是不是 immediate；
2. 产品 REST：bundle 清单（当前状态）、被跟踪的实例及其定义、工厂清单；
3. Kura 日志里的 `Registering metatype pid`——Kura 实际登记了哪些定义。

然后对每个“被跟踪却没有定义的实例”经通用配置 REST `_update` 加一个标记属性（不写快照），读回看是否生效。最后用 R359 的探针 bundle 取走一个新建 H2 实例的服务（探针只接受不带点号的实例名，所以不能直接指定出厂那个实例），这会让 provider 包被激活，再取一遍。

## 结果

| 发行集里的定义文档 | 所在包已激活 | 定义已登记 | 说明 |
| --- | --- | --- | --- |
| Kura 的 38 个 | 36 | 36 | 全部正常 |
| `H2DbService`、`H2DbServer` | **否，`STARTING`** | **否** | provider `org.eclipse.kura.db.h2db.provider` 是惰性包；包里的 `H2DbService` 组件是延迟的（非 immediate），`H2DbServer` 是 immediate |
| （`org.apache.felix.fileinstall`） | 否，`RESOLVED` | 否 | 不是 Kura 组件，包没有启动 |

- **带定义的包 23 个，22 个是惰性激活的；这 22 个里 21 个启动后已激活**，唯一没醒的是 H2 的 provider。把只有组件声明、没有定义的包也算进来，惰性包共 59 个，57 个已激活，未激活的另有一个 `org.eclipse.kura.core.status`（它没有定义）。[基线日志](evidence/diag-baseline-2.log)
- **惰性包里的延迟组件共 22 个，21 个在已激活的包里**——它们被别的组件在启动时取用了（keystore 的两个实现、Deployment 的 hook、各 REST 服务等）。只有 `H2DbService`（和没有定义的 `CloudConnectionStatusService`）所在的包没醒。
- **被跟踪却没有定义的实例有 4 个**，`_update` 都回 200、都没生效：
  - `org.eclipse.kura.db.H2DbService`（出厂默认实例）：定义在包里，包没醒；
  - `org.eclipse.kura.cloud.CloudService`、`org.eclipse.kura.data.DataService`、`org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport`：**任何 jar 里都没有它们的定义，bundle 清单里也没有对应的包**——是出厂快照里带进来、而本版并不发行的组件留下的配置。
- **探针取走服务之后**：H2 provider 变 `ACTIVE`，两个 H2 定义都登记上（38/38），出厂那个 H2 实例的 `_update` 生效，读回带出默认值（`db.user=SA` 等）。三个幽灵配置原样。[日志](evidence/diag-after.log) · [原件](evidence/guest/diag-after.json)

## 这说明什么

- **别的组件为什么没这个问题**：它们的定义都在已激活的包里。惰性包要被激活，要么里面的组件是 immediate，要么启动时有别的组件取用它。H2 两条都不满足：上游把 `H2DbService` 声明成延迟组件（本分支的 XML 与上游注解一致），而本版发行集里启动时没有任何组件取用 H2——上游的 DataService 会取用它的消息存储，本版没有发行 DataService。
- **所以缺陷在框架这一层**：定义的登记取决于“包有没有碰巧被用过”，而实例在包没醒的时候就已经能建、能读。修法是让登记不依赖包是否被用过（R367），不去改 H2 的组件声明——那才是和上游的设计偏离。
- “配置了实例就应该激活”对 H2 **不成立且是上游的设计**：`H2DbServer` 是 immediate，配了就起；`H2DbService` 是延迟的，上游靠 DataService 去取用它。把它改成 immediate 会让每个配了的实例在启动时就打开连接池，这是行为变化，本轮没有做。

## 另外两条待你定

1. **三个幽灵配置**（CloudService、DataService、MqttDataTransport）：出厂快照带着本版不发行的组件的配置，界面和 REST 会把它们列成可配置项，改了回 200 不生效。(a) 从出厂快照里删掉；(b) 保持现状、写进已知问题。
2. **被忽略的更新回 200** 这件事本身：修了定义登记之后，H2 这一类不再发生；但对任何“没有定义”的 pid，上游的通用更新路径仍然是忽略并回 200。要不要让它在找不到定义时回错误（动上游的返回路径），由你定。

## 如实登记

- 两条非 0 退出码都是我的脚本问题：第一次把自签的服务器证书当 CA 用，TLS 握手失败；第二次给探针的实例名带点号，被它自己的格式检查拒绝。都重做取代，原记录保留（[driver-attempts](evidence/driver-attempts)）。
- 探针激活的是一个新建的实例（`r366mem`），不是出厂那个；包被激活后出厂实例的表现一并读回。

## 环境

容器用后删除，其余环境不变。完整 **6/12**。
