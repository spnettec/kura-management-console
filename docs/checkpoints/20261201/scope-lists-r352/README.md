# R352 · 范围清单：#7 故障状态、#8 代际组合、#9 存储与 launcher（只读）

2026-12-07。目的：[R347](../remaining-parents-scope-r347.md) 把这三项的缺口都归为“需定范围”。本轮把清单列出来，标出哪些已有实证、哪些没有，供你挑本版范围。不新增实机证据，不改签收。完整父项仍 **6/12**。

三张清单在 `evidence/`，每一行的“证据”列指向 `20261201/` 下的检查点目录或文件，`verify.py` 逐行核对目标存在：

- #7：[r352-parent7-fault-states.tsv](evidence/r352-parent7-fault-states.tsv)
- #8：[r352-parent8-generations.tsv](evidence/r352-parent8-generations.tsv)
- #9：[r352-parent9-storage-launchers.tsv](evidence/r352-parent9-storage-launchers.tsv)

## 1. #7 中心与部署 GUI：故障状态

原始条件：“中心地址、数据库、CSR legacy、半凭据、首次 TLS UNKNOWN、容量与归档；完整主机/实例/容器用户流程及错误恢复”。

共 32 项：已实证 23、已实证但处置待核定 1、待核定 3、外部延期 2、历史缺口 3。

| 类别 | 项数 | 内容 |
| --- | --- | --- |
| 首次配置、半凭据、首次 TLS、CSR | 4 | R55–R57 |
| TLS 材料故障 | 5 | R193、R194、R200、R201、R202 |
| 数据库 | 4 | R55、R272（两项）、R273；GUI 备份恢复另计 |
| 主机、实例、容器 | 5 | R183、R188、R189、R203、R204 |
| 容量与归档 | 6 | R59、R182、R190–R192、R195/R196、R197、R199 |
| 候选，无实证 | 3 | 进程被强杀、数据库数据卷丢失、证书到期 |
| 外部延期 | 2 | 硬断电与磁盘满、amd64 |
| 历史缺口 | 3 | R195、旧 R197、R199 的未决原号；旧 R203 的 UNKNOWN；早于 R55 的首次 TLS |

**建议的本版范围**：

- 23 项已实证计入。
- 需要你定一件事：R272 里数据库停机时启动中心会以退出码 1 结束，数据库恢复后要再启动一次。如果这是预期行为，写进合同即可；不是才需要改产品。
- 三个候选（第 25–27 行）是我提的，台账里没有。建议本版都不做；数据库数据卷丢失归到 #8 的备份恢复。
- 历史缺口三项和外部延期两项按原记录保留。

## 2. #8 数据库与协议：代际组合

共 12 项：已实证 8、外部延期 1、待核定 3。

中心新旧 × Agent 新旧的四种组合都已经有实证：R174 覆盖“中心先换”的三阶段，R237 覆盖“Agent 先换”再换中心。

**建议的本版范围**：

- 以 R174、R237 覆盖的这四格为清单，计为已覆盖。
- 真实客户旧加密库：外部延期。
- 正式对外发布协议 crate：是发布渠道的决定，不是证据缺口。
- “其他旧实例形态”台账里从来没有列过清单。候选四个：Docker compose 中心（现行）；Cockpit 原生默认实例与具名实例（R183 已覆盖）；协议 0 旧中心（已覆盖）；仓库里 11-28 已删除的 Java 基线中心（没有源码，除非留有旧镜像，否则无法实证）。建议前三项计入，第四项不做。
- 发行标签之后的新一代：每出一版都会多出一对新的代际。建议在签收说明里写“每出一版按 R174 的做法补一轮三阶段”，不预先做。

## 3. #9 R017 与文档：存储与 launcher

从发行 Core 包里当场抽出（[r352-release-core-db.txt](evidence/r352-release-core-db.txt)，输入是 R302/R343/R345/R346 用的同一份 `563cf2f1…`）：

- 215 个插件 jar 里，数据库相关的只有两个：`h2-2.3.232.jar` 和 `org.eclipse.kura.db.h2db.provider`。
- 两个工厂：`org.eclipse.kura.core.db.H2DbService`（连接串默认 `jdbc:h2:mem:kuradb`）和 `org.eclipse.kura.core.db.H2DbServer`（WEB、TCP、PG）。
- 没有 SQLite 或 SQLCipher 的 jar。

SQLite/SQLCipher 是 Kura 部署包（`.dp`），不是 deb：[r352-deb-scan.txt](evidence/r352-deb-scan.txt) 扫了本机保留的 116 个 deb，一个都不带；R177 的 `kura-sqlite-dp` 里是 `org.eclipse.kura.db.sqlite.provider` 和 sqlcipher 版的 sqlite-jdbc。这一条依赖本机制品，不能从仓库冷复现，只作旁证。

共 14 项：已实证 10、待核定 3、历史缺口 1。

**建议的本版范围**：

- 存储：文件型 H2 和 SQLCipher 计入。H2DbServer 和 H2 内存库两个工厂在包里但没有专项实证，建议在签收说明里写“未单独验证”，或者各补一轮。
- Launcher：Core 主单元的三种形态（普通 vendor unit、`enabled-runtime`、`linked-runtime`）和 Agent 的两种 profile（`native-nonroot-v1`、`legacy-root-v1`）都有实证，可以收口。
- 平台回执：按你已接受的“Ubuntu 单机独立安装 + Debian 四网关”。
- 旧防火墙 v1 原 Root `229:257`：历史缺口，按原记录保留。

## 4. 需要你定的

1. #7：R272 的 fail-fast 是否为预期；三个候选故障状态做不做。
2. #8：“其他旧实例形态”是否按四个候选划定；新一代怎么记。
3. #9：H2DbServer 和 H2 内存库补证还是写明未验证。
4. 上一轮留下的仍在等：#4 的三个产品决定；GWT、Deployment、Wires、Position 是否在发行标签包上重做包级矩阵。

## 现场

没有新建 VM，没有改产品。两份脚本都只读：`extract_release.py` 读发行 Core deb 的内容清单和 H2 的元数据，`scan_debs.py` 列本机保留的包。
