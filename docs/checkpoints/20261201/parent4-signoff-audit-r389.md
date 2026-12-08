# 父项 #4 原 14 组及 API · 签收核对稿（2026-12-08，**待你签收**）

本文件只把冻结的 14 组逐条对到证据和**你已经定的范围**，不新增实机证据，不代表签收；写法同 [#3](parent3-signoff-audit-r383.md)、[#1](parent1-signoff-r375.md)、[#7](parent7-signoff-r375.md) 的签收稿。签收后累计才会变（现为 8/12）。

冻结条件原文：“原 1–6 核心/编辑语义、7 与 12 直接 CA/非 DS ownership 及生命周期、8 与 9 广义配置恢复、10 与 11 NM/远程管理、13 一致备份/迁移/发行、14 历史边界全部保留；七个 API2、R017、全部消费者与实际 provider 验证未因局部修复关闭。配置 API 历史运行 1.2/构建 1.8、后续 1.9 的正式配对仍需明确。”逐项原文见 [2026-11-08 的 14 组](../../reviews/rollback-preflight-20261108.md) 与 [证据索引](original-groups-current.md)。

你定的范围（逐条出处）：12-06 网络管理的设计方向——第一版按现状发，不经 Core 的写入口、管理中心经 Agent ↔ UDS 是后续版本的目标（[台账](../20261116/OPEN-TASKS.md) “用户核定：网络管理的设计方向”）；12-07 “坏值入存储但不生效”接受为本版状态；12-08 第二批 R374 产品不改、恢复失败的启动放行并记录；12-08 第三批：第 2 组不作为单独范围（REST 调用方 ↔ REST 是上游的，Agent ↔ socket 是我们的路径），第 5 组管理中心复刻一部分控制台功能而依赖不管，第 6、8 组等不需要我们管理，socket 在现有桥上加与 REST 同名同参的调用。

| 组 | 冻结要求（摘要） | 证据 | 状态（按你定的范围） |
| --- | --- | --- | --- |
| 1 云、Camel 与受限服务生命周期 | 实际云、Camel、生命周期及受限栈与失败恢复 | Raw MQTT 栈失败恢复 [R340](cloud-recovery-r340/README.md)；Raw 三成员栈经产品 REST 建立、purge/冷启/重装 [R283](cloud-stack-r283/README.md)；原 GWT 的 Raw、专用 SSL 编辑、两类失败恢复 [R185](cloud-stack-r185/README.md)；Camel 实际端点与 provider（[历史 IDEA 验证](camel-cloud-endpoint-current.md)） | **按已有证据通过**；broker 中断不自动重连写进[运维说明第 7 节](../../releases/v2026.12.0-yofc/operations-notes-zh.md)；需要真实云账号的栈是**外部延期**（请确认其余栈不做） |
| 2 截止时间、回滚预检与并发边界 | 服务端截止、回滚预读/派发分离、任意 SCC/外部所有者/文件/部分写入的并发 | 回滚预检与实装成功 [R66](rollback-owner-r66/README.md)；直接写入冲突 [R63](direct-cm-r63/README.md)；读回窗口按缺陷修（[R337](firewall-readback-r337/README.md) → [R379](write-path-r379/README.md)，R385 起在标签内）；没有定义的更新 404 整批不落（[R379](write-path-r379/README.md)） | **按你的决定结案，不作为单独范围**：REST 调用方 ↔ REST 由上游自己保证；出现“写到一半”按 Kura 的产品缺陷修；Agent 只返回操作错误 |
| 3 双语 provider 交互 | 各 provider 的双语成功、失败与确认后回读 | 防火墙开放端口面板中英文回读（真实 Chrome，[R342](bilingual-firewall-r342/README.md)）；OPC UA Asset 与 CSV [R175](asset-ui-r175/README.md)、[R184](asset-csv-r184/README.md)、[R187](asset-clone-r187/README.md)；云栈双语 [R185](cloud-stack-r185/README.md) | **按已有证据通过**（请确认其余 provider 的双语不做） |
| 4 配置完整值与类型 | 各 provider 归一化、口令、容器、空值、增删字段及其余入口的值约束 | 网络 REST 的畸形值在写入前拒绝 [R266](nm-nat-rest-batch-r266/README.md)–[R269](nm-status-rest-batch-r269/README.md)；读回体可原样回写 [R336](rest-roundtrip-r336/README.md)；通用 Core REST 不做值校验 [R338](config-entry-r338/README.md)，规则行的后果在 Networking 侧修 [R344](firewall-selfguard-r344/README.md)；类型错误在派发前拒绝 [R169](factory-types-r169/README.md) | **通过**：坏值入存储但不生效，12-07 你接受为本版状态（[运维说明第 5 节](../../releases/v2026.12.0-yofc/operations-notes-zh.md)）；Core 下沉的方向已撤回（[R343](boundary-gate-r343/README.md)） |
| 5 专用编辑入口和依赖 | 云/Wire/驱动/资产/通道/CSV/导入/克隆/上传/读写/域名/依赖/端口约束 | OPC UA Driver、Asset、端口、CSV、实际读写 [R175](asset-ui-r175/README.md)、[R184](asset-csv-r184/README.md)、[R282](opcua-asset-r282/README.md)；Raw 专用 DataService 与 PID 依赖 [R185](cloud-stack-r185/README.md)；CSV 合并与替换 [R187](asset-clone-r187/README.md) | **已有入口按证据通过；依赖不管**（缺依赖、延迟加载是 Kura 的产品问题）。其余入口随“管理中心复刻一部分控制台功能”在后续版本做——清单 [R389](center-function-inventory-r389.md) 待你确认第一批 |
| 6 延迟及动态工厂、PID 调用者 | 延迟工厂、未匹配/动态工厂、非 DS 业务健康、其他 PID 过滤调用者 | 11 个延迟工厂的发货描述符与源码对应、43 条 API2 接线 [R192](api2-and-r017-r192/README.md)；Filesystem Keystore [R205](filesystem-factory-r205/README.md)、ContainerInstance [R206](container-factory-r206/README.md)、Wires 直接 purge [R210](wires-direct-purge-r210/README.md)；H2 惰性包停在“启动中”不登记定义的缺陷 [R366](metatype-dormant-r366/README.md) 已修 [R367](lazy-metatype-fix-r367/README.md) | **按你的决定结案**：不需要我们管理，像 REST 一样只拿成功/失败；2026-11-07 的 12 个逐 PID 原件缺口按原记录保留 |
| 7 直接 CM、非 DS、审计与版本准入 | Core 计划审计/事件、直接 CA 与未注册非 DS 写者归属、正式最低 API/安装/升级门禁 | [R61](config-api-r61/README.md)、[R63](direct-cm-r63/README.md)、[R64](config-audit-r64/README.md)、[R149](config-api-floor-r149/README.md)、[R152](recorded-plan-audit-r152/README.md)、[R185](cloud-stack-r185/README.md)；旧版本 SSL 冲突与显式恢复 | **通过**：“其他入口的值校验”与第 4 组同源，按 12-07 的决定接受；混版整机门禁在 #3/#12 |
| 8 UNKNOWN、回执及业务恢复 | 持久的创建/删除 UNKNOWN、丢回复回执、业务结果对账与重启 | [R61](config-api-r61/README.md)、[R152](recorded-plan-audit-r152/README.md)；成功写入后的只读观察故障与新会话恢复 [R185](cloud-stack-r185/README.md) | **按你的决定结案**：不需要我们管理 |
| 9 空、部分与不一致 CM 恢复 | 全空 Core 活动快照、外部 PID、部分或矛盾 CM 的各项策略 | [R341](cm-recovery-r341/README.md)、[R345](cm-partial-r345/README.md)：缺 → 默认；多出来 → 生效或保留；值矛盾 → API 被拒、经快照启动原样装入；读不出 → 改名 `.bad` 回退上一份 | **通过** |
| 10 NM、NAT 及其他 writer | NM 自动 NAT、其他写者归属/采用/退役、安装 profile | [#5](parent5-signoff-r292.md)、[#6](parent6-signoff-r336.md) 的签收核对表；[R336](rest-roundtrip-r336/README.md)、[R337](firewall-readback-r337/README.md) → [R379](write-path-r379/README.md)；[R338](config-entry-r338/README.md) → [R344](firewall-selfguard-r344/README.md)；[R342](bilingual-firewall-r342/README.md) → 处置命令 [R380](firewall-disposition-r380/README.md) → 放行并记录 [R386](firewall-refused-r386/README.md) | **通过** |
| 11 中心加密防火墙与双语远程编辑 | 加密中心防火墙任务、双语远程编辑、受影响的管理通道证明 | 历史加密任务实证（[交付状态](../../management-delivery-status-20261108.md)）；任务数据钥与加密备份 [R173](center-task-key-r173/README.md)；四网关远程部署 [R37](current-release-e2e-r37.md)、[R300](release-tag-r300/README.md)；双语编辑在 Kura 自带控制台上实证 [R342](bilingual-firewall-r342/README.md) | 四机环境已实测（[R398](four-gateway-r398/README.md)）：**本版发行集的网关不向中心开放防火墙事务**——只宣告 11 项能力，`firewall.view` 等回 422 `UNSUPPORTED`，面板只有配置浏览/有线网络/已接管防火墙/转移审批；授权由 Agent 的环境文件决定，没有打包的开启方式，手工开启被 Agent 预启动检查拒绝。早先各轮在各自夹具里手工授权后验过加密防火墙任务与双语读回。**待你定**：按“本版不开放、无入口”签收，还是要求补开启入口后再做远程编辑联验 |
| 12 确认态早启、安装升级与交接 | confirmed-only 实际早启、Core 安装/升级/引导/交接 | [R39](core-cold-successor-r39.md)、[R122](nm-native-cold-r122/README.md)、[R158](main-cold-r158/README.md)、[R179](enrolled-companion-r179/README.md)、[R181](deployment-agent-fence-r181/README.md)；六组件矩阵四个阶段与 Core 的 remove/purge/unpacked/重装 [R360](core-purge-r360/README.md)–[R368](core-purge-interrupt-r368/README.md) | **通过**（与 #3/#12 共用证据） |
| 13 一致备份、轮换、迁移与发行 | 数据库、制品、钥匙、日志和浏览器状态的同一恢复点及正式发行 | 按 #8 已有的证据（[R173](center-task-key-r173/README.md)、[R174](protocol-lineage-r174/README.md)、[R237](protocol-release-current.md)、[数据库恢复](database-recovery-current.md)）；正式发行 [#12](parent12-signoff-r300.md) | **由 #8/#12 覆盖**（#8 的签收核对稿待写）；真实客户旧加密库是 #8 的外部延期 |
| 14 历史证据边界 | 初始 GWT CONFLICT 的确切 holder 与更早证据缺口 | [原未确定记录](../../reviews/rollback-preflight-20261108.md) | **保留的历史缺口**（冻结原文：不重放旧操作推定身份） |
| 七个 API2 与配置 API 1.2/1.8 → 1.9 的配对 | API2 接线、最低导入、旧接口客户端 | [R62](api-wiring-r62/README.md)（四个正式包 21 个消费者、26 条接线）、[R149](config-api-floor-r149/README.md)（三版正式载荷的 OSGi 最低导入）、[R184](asset-csv-r184/README.md)（API2 源路径对到当前提交）、[R192](api2-and-r017-r192/README.md)（34 个消费者 43 条接线）；历史 1.2/1.8 接口客户端在 1.9 API 上完成读取 [R61](config-api-r61/README.md) | **通过** |

## 需要你定（签收前）

1. 第 1、3 组按“已有证据通过、其余云栈/provider 不做（真实云账号外部延期）”签收？
2. 第 11 组（R398 实测：本版发行集网关不开放中心侧防火墙/NM 事务、无开启入口）按此签收，还是要求补开启入口后再做远程编辑联验？
3. 第 5 组的后续版本清单（[R389](center-function-inventory-r389.md)）确认第一批后，复刻的条目记为后续版本的工作，不计入本版签收。

## 保留与不做

- 需要真实云账号的云栈：外部延期，不计为通过。
- 2026-11-07 的 12 个逐 PID 原件缺口、第 14 组：保留的历史缺口。
- 真实客户旧加密库：#8 的外部延期。

## 没有做的事

没有新增实机证据，没有重跑任何一轮。
