# R195 独立未派发历史容量与原号归档

父项 #7，关联 #1、#12。使用当前 ARM64 正式包核证独立未派发历史的 64 条上限、正式归档释放、跨操作类型补位和同 Root 只读对账。固定交接容量沿用 [R192](../handoff-capacity-r192/README.md)，备份容量沿用 [R59](../gwt-backup-capacity-current.md)，中心 TLS 沿用 [R193](../console-published-identity-r193/README.md) 和 [R194](../console-active-tls-r194/README.md)。

## 制品与现场

新建独占 Debian 13.7 ARM64 systemd 容器 `181140cebbee1453d7b84437c38de2859ef8bc4982f55982783f42763e9e5600`。系统 Root `1048610:12590705`，GWT 数据 Root `1048610:12591738`，网络为 `none`，无外部挂载，HTTPS 经仅绑定宿主回环的中继访问。未增开 VM。先安装 Agent，再走正式 Core 与 sibling 安装入口。Core `5a188710ed`、GWT `8899f7d` 对应当前干净 HEAD。正式七包 273 件实装载荷逐项核对。作为配套的 Cloud 制品与当前分支之间只有 `.DS_Store` 忽略规则变化。 [现场](scene.log) · [制品版本、提交与摘要](package-lineage.tsv) · [Cloud 差异](cloud-baseline-delta.txt) · [实装载荷](installed-payload.tsv)

为隔离容量来源，测试只在本轮 GWT 私有数据中放入一条元数据格式合法、未进 Root 的生成意图，模拟本地意图落盘后尚未派发的中断。此锚点使用专用编号，保留原 inode 和 SHA-256。未模拟任何业务回执、归档签名或容量数据。64 条未派发记录均由正式浏览器操作产生。 [夹具](anchor.json) · [注入实现](anchor.py)

## 实测结果

| 条件 | 结果 |
| --- | --- |
| 独立容量达 64 | 真实 GWT 逐项提交 64 个新的备份操作号，各出现 `NOT_DISPATCHED / SERVER_NO_DISPATCH`。原件为 64 份完整 GWT 私有回执；Root 业务记录、预约、归档均为零。没有实质备份、密钥变更或生成代发布。 [逐号响应](dispatches.tsv) · [满额核对](full-native.json) |
| 第 65 号原样保留 | 原号 `0c299df2-1aa1-4f20-982c-2c66dceedc7d` 返回 `UNKNOWN`。界面锁定当前操作并提示按原号查询；正式读回仍是 `UNKNOWN`。独占 Root 未发现该号的业务、预约或未派发回执。后续冷读继续显示 `UNKNOWN`，未重发、未补写原号。 [原号读回](browser-limit-read.json) · [界面](limit-original-read-only.png) |
| 签名归档释放 1 条 | GWT 查看首个原号 `ee677f2e-32cf-444b-a9c2-48438247c8bc` 后确认归档。Root 持久化原私有围栏 `02b8fd80-74e6-4c0f-9c95-19a0a7e56d73` 为 `NOT_ADMITTED`，确认信息绑定首号和原回执 SHA-256。64 条物理原件完整，活动数由 64 降到 63。 [界面](proof-after-archive.png) · [Root 与全部原件](archived-native.json) |
| 独立生成代准备补位 | 使用正式生成代准备入口提交独立意图 `f56d5baa-f7d9-4109-b562-a9173678c5b5`，共享名额新增一条 `NOT_DISPATCHED` 元数据。活动数恢复 64，物理记录为 65，Root 仍无业务写入。该准备操作与第 65 号备份分别使用各自的原号。 [新号界面](independent-generation-receipt.png) · [原件和归档](readmitted-native.json) |
| 同 Root 冷读 | 正式 Main 由 3046 重启到 4720，FD 9 写租约、Agent invocation、原密钥与配置、65 份回执摘要和 inode、独立围栏全部保持。新浏览器只查询首号、原归档、第 65 号和独立生成代的未派发证据。 [冷读](browser-cold.json) · [界面](originals-cold-read.png) · [原件](cold-native.json) |

首次校验器把 GWT 数据路径软链接当成了实际目录，修改观察器后对同一首号通过。第 65 号返回后，浏览器脚本因期待另一条提示文案退出 1；实际页面已保存原号并锁定提交。保留截图，随后只按原号读回。宿主缺 `dpkg-deb`，版本字段由已确认的 ARM64 场景读取。 [退出码](exit-codes.tsv) · [浏览器失败现场](failure-fill.png)

## 剩余范围与资源

本轮结算独立未派发活动容量、归档释放和补位。满额原号的 `UNKNOWN` 保留；产品界面未提供明确的容量终态回执。生成代业务历史的独立容量、其他已配置中心证书缺件和续期故障、R55 以前首次 TLS 的原现场及其余部署故障继续验收。完整父项仍为 **3/12**。 [当前台账](../current-parent-audit.md)

正式关机后保留 R195 原容器、Root 和未决编号。R190 原容器进程、Root `246:12555351` 与 R21 原 boot 逐项保持。复核宿主原件和文件描述符后清理 9 份可重建、无消费者的来宾中转包，来宾目录减少 255,372 KiB。清理测量窗口宿主可用空间变化 −16 KiB，本轮净变化 −582,844 KiB。 [停机](park.log) · [R190](r190-after.txt) · [R21](r21-after.txt) · [清理](staging-cleanup.tsv) · [宿主测量](space.tsv)

证据可用 `shasum -a 256 -c SHA256SUMS` 校验，`python3 verify.py` 复核全链断言。
