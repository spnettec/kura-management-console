# R199 GWT 未派发历史与 Root 预约同时满额

父项 #7，关联 #1、#12。延续 [R195 独立 GWT 容量](../no-dispatch-capacity-r195/README.md)、[R196 有 Root 余量时的明确拒绝](../no-dispatch-terminal-r196/README.md) 和 [R198 生成代历史容量](../generation-history-capacity-r198/README.md)。本轮核证 GWT 64 条独立未派发历史与 Root 256 条共享预约同时到达上限时的行为。

## 制品与场景

新建独占 Debian 13.7 ARM64 systemd 容器 `b7435f6e6823166ac5e7b5f4ab115a77d212fbb1875d4622fcf2df747e1ca5b4`，Root `1048610:12605703`，无外部网络和挂载。先装 Agent，再走正式 Core 与 sibling 安装。使用当前 Core `e15d27c`、包 SHA-256 `9ef02780a165f1f7c2030e1cbc4123545a5d9f30ca39ffcca2bdcd2f5909dbeb` 及 GWT `e03c807`、包 SHA-256 `6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176`。七包 273 件实装载荷及两份内嵌 API2 JAR 核对通过。未新增 VM。 [现场](scene.log) · [制品和 Git](package-lineage.tsv) · [实装载荷](installed-payload.tsv) · [API2](api2-installed.tsv)

GWT 的 64 条历史和一份未派发生成代意图是独立测试夹具，所有编号均为新生成。Root 256 份预约由该容器的 `local-admin` 通过真实 Root 套接字逐笔预约并显式关闭，Root 存有真实签名的 `NOT_ADMITTED` 原件。第 257 份独立 Root 对照返回 `CAPACITY`，未留下预约。全程不调用业务写入。 [GWT 夹具](gwt-fixture.json) · [中断夹具](anchor.json) · [256 笔 Root 回执与边界对照](backfill-root.jsonl)

## 实测结果

| 条件 | 结果 |
| --- | --- |
| 双侧满额 | 正式 Chrome 在 64 条 GWT 历史、256 条活动 Root 预约时提交一次备份 `4d833023-e30a-4e19-9da8-bca9eb11a0a9`。浏览器显示 `UNKNOWN`。本地已保存原尝试与对应预约号 `d97aa578-234b-4786-862b-aa5bdcf63605`，原 Root 无此预约或业务记录，GWT 禁用关闭。 [浏览器](browser-seed.json) · [原号界面](dual-capacity-original-unknown.png) · [Root 与原件](saturated-native.json) |
| Root 签名归档只释放一项 | 通过已装 Root 套接字确认归档首个已关闭的独立管理员预约，归档号 `120ccabd-42f4-407b-94fb-707ef5e3731a`。Root 活动预约 256→255，256 份物理原件及 64 条 GWT 历史保持。只读查询原备份依然为 `UNKNOWN`，无可用关闭，未重发。 [归档确认](root-archive.jsonl) · [释放后快照](archived-native.json) · [原界面](original-after-root-release.png) |
| 独立生成代请求取得明确终态 | GWT 使用独立生成代准备号 `82ccf5fd-3dfb-448b-b1d3-3e21d10f6a9e` 验证所释放名额。Root 创建并关闭新预约 `858b55e8-d72a-4b06-9e80-2d0843cef8ab`，GWT 回传 `NOT_ADMITTED / ROOT_ADMISSION_CLOSED`。活动预约 255→256，物理预约增为 257，GWT 独立未派发历史仍 64。没有产生备份、准备或其他 Root 业务操作。 [新号界面](new-generation-closed-original.png) · [原件和新号](probe-native.json) |
| 同 Root 冷读 | Main 3046→4393，原 boot、Root、FD 9 写租约、Agent invocation、原凭据、64 条 GWT 历史和 256 份原 Root 回执的摘要与 inode 均连续。新浏览器只读得到原备份 `UNKNOWN` 和独立新号 `NOT_ADMITTED`。生产只读核证明确报告原预约缺失，原围栏继续保留。Root 原归档签名回执冷读相同。 [新浏览器](browser-cold.json) · [冷读界面](dual-capacity-cold-originals.png) · [生产原件核证](original-authority-cold.json) · [原归档冷读](root-archive-cold.json) |

## 余项与现场

双侧满额保持未决、Root 归档释放一项、独立原号得到明确拒绝和同 Root 冷读已完成实测。R195、旧 R197 和本轮 R199 的历史未决原号依旧保留。R199 首号缺失 Root 预约原件，标准关闭路径不可用。其余证书恢复与部署故障继续按原台账验收。完整父项 **3/12**。 [当前台账](../current-parent-audit.md)

R199 正常关机，保留原容器与回执。R190 原容器进程和 Root、R21 原 boot、R195 至 R198 的既有现场已核对保持。仅清理 9 份核证可重建且无消费者的来宾中转包，目录减少 255,376 KiB，清理窗口内宿主可用空间减少 40 KiB，本轮宿主可用空间净变化 −569,408 KiB。 [关机](park.log) · [原容器](preserved-after.txt) · [R21](r21-after.txt) · [空间](space-deltas.tsv) · [退出码](exit-codes.tsv)

可运行 `shasum -a 256 -c SHA256SUMS` 和 `python3 verify.py` 复核全部证据。
