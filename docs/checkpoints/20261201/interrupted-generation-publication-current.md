# 父项 #1、#3、#7、#12 部分发布与原号续接

## R21 正式部分发布与缺口

R21 为新建 Debian 13 ARM64 OrbStack `yofc-publication-r21-20261201`，ID `01M8RG4NQQ4MX3X2VCGE9BRFWF`，Root `96:257`，boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db`。Core 从 `408fed301e470a2d650627eb1fd2f09edbdb155a` 正式解包至 `iU`，同 Root 续配至 `ii`。后继 Core `b39318f5165f3bad3eb7c301438fb79db8491678`，DEB 版本 `6.0.0+api2~git20261201095532.b39318f-1`，SHA-256 `adc1172ccb1c3dd60230f519b4e6b94107f11ff81ee85afd06025dbd7d67245c`。实际 Core、GWT、Wires 包与原加密 Wires 投递均核对。Linux ARM64 运行 138 项相关回归。 [现场身份](publication-r21/guest-id.txt) · [Core Debian 合同](publication-r21/core-candidate-control.txt) · [实际载荷](publication-r21/core-absolute-payload.sha256)

OrbStack 清空系统服务通用沙箱设置。候选只在精确匹配已评审 LXC 适配器时恢复 key worker 的相关限制。实装 worker 拥有独立挂载命名空间、`NoNewPrivs=1`、所有 capability 为零。故障只注入该命名空间中测试网关的旧 AES key 路径，PID 1 看不到这次绑定。GWT 下载并验证原加密备份后显式签发固定交接 `b4381b00-760c-4384-b8d6-4aa5482a5061`。浏览器向真实恢复 HTTPS 发送一次发布 `d34bb14f-521c-469c-afde-1a0f2396ffd9`。观察到 Main 停机一次，新 ring 已落盘，旧 key 和 provisioning 原样，发布为 `UNKNOWN`，签名原恢复回执 SHA-256 `778520c858c1315a9dc623537961e960ac5c62f1c5946e128dc0d18ddb397d96`。 [实际 worker](publication-r21/worker-candidate.txt) · [浏览器原号与摘要](publication-r21/gwt-fixed-ids.json) · [发布待续接截图](publication-r21/browser-partial-publish.png) · [Root 原回执](publication-r21/native-unknown.json)

只重启 key worker，测试绑定随其命名空间消失。Root、boot、写租约、原恢复回执和 ring 身份保持。浏览器对原回执发送一次正式 `continue`，结果继续为 `UNKNOWN`。原件已增加 generation receipt 和 Main generation drop-in，仍缺凭据投影目录、正式提交回执和 current 指针。实测 worker 内 `/var/lib` 此时为只读，且候选没有为投影开辟精确可写路径。原现场保持同 boot 和原围栏，Main PID 0，启动原号尚未发送。 [重启后的回查](publication-r21/native-unknown-after-restart.json) · [续接失败截图](publication-r21/failure-continue.png) · [投影故障现场](publication-r21/continue-projection-native.txt) · [退出码](publication-r21/exit-codes.tsv)

## R22 升级中发现普通 Main 的投影选择问题

独立 Debian 13 ARM64 OrbStack `yofc-publication-r22-20261201`，ID `01M8RHR2EA6TVK8X99MX3F4APH`，Root `140:257`，boot `f14f15ba-6bf6-4183-ba3d-0031119f2ab1`。首装 R21 后继 Core、GWT 与 Wires。测试 Timer→Logger 已实际投递，原快照 `snapshot_1796120434893.xml` 有两个加密字段。第一条升级验收命令发现快照校验清单漏登记，确认当时包仍为前代 `ii`、Main 已停机、无新 ring。补齐对同一快照的摘要后执行正式解包和续配。 [现场身份](publication-r22/guest-id.txt) · [首装包摘要](publication-r22/input.sha256) · [首次中止](publication-r22/upgrade-first.log) · [实际旧包状态](publication-r22/upgrade-preflight-native.txt) · [加密快照核验](publication-r22/seed-snapshot.txt)

Core `840c8948d54ae2dc3b482b639c078e62b9627d5b` 仅给已评审的 LXC key worker 开放凭据投影目录，拒绝不安全的目录和未配对的旧覆盖。包版本 `6.0.0+api2~git20261201101905.840c894-1`，SHA-256 `37550f75f6babedde3a79c48e0861f8faa75d1d3b217abf960f9a3abeea96341`。正式解包 `iU`、续配 `ii` 后，实装 Core API2、内嵌和插件 API JAR、系统 unit、原快照和恢复 HTTPS 均核对通过。但普通 Main 为单钥启动时把预建的空目录视为已发布投影，启动前的凭据检查拒绝。停止重启循环后，Main 为 0，快照摘要保持，浏览器发布尚未发出。 [启动拒绝](publication-r22/candidate-main-failure.txt) · [暂停时现场](publication-r22/candidate-main-failure-stopped.txt)

Core `6abcb4f9bdda497fdbfa30c4d39d7f2aafdf399e` 让普通 Main 和安装入口区分 Root 私有的空保留目录与已授权遍历的正式投影。若目录仍私有但已经存在生成代状态，包的 fallback 安装入口会拒绝。JDK 21、Maven 3.10.2、隔离缓存及干净 checkout 构建通过。后继包 `6.0.0+api2~git20261201112835.6abcb4f-1`，SHA-256 `c38b2d6ed57254a3ab68294934d55e49de293d02f7136377fea58546f312c84f`。包内绑定三个精确旧版发布清单，七项来源载荷与已装哈希一致。Linux ARM64 253 项通过。R22 同 Root 正式解包和续配成功，普通 Main 恢复，原 HTTPS 证书、含加密字段的快照及实际 Timer→Logger 投递继续可用。 [候选摘要](publication-r22/core-final.sha256) · [前代清单摘要](publication-r22/predecessor-manifests.sha256) · [七项实装载荷](publication-r22/core-final-payload.sha256) · [Linux 回归](publication-r22/core-final-regression.txt) · [正式升级与普通 Main](publication-r22/upgrade-final.log)

## R22 原号续接、最小权限及原数据

1. GWT 实际准备双代加密备份、下载并上传核验、签发交接 `e1a51c8e-aebe-42c4-b36c-c55bba572cf4`。已装 worker 保持 `ProtectSystem=strict`、独立挂载命名空间、`NoNewPrivs=1` 和零 capability。其投影目录单独可写，`/var/lib` 的父挂载仍为只读。 [签发截图](publication-r22/gwt-handoff-issued.png) · [原号](publication-r22/gwt-fixed-ids.json) · [实际 worker 挂载](publication-r22/projection-worker.txt)
2. 浏览器只发送一次正式发布 `7e312305-bb20-473c-bb70-3a77a758fca6`。在 key worker 命名空间中绑定该测试机的旧 AES key 文件，阻止一次原子替换。实际 Main 停机次数增加一次，ring 落盘，原 key 和 provisioning 原样，Root 回执为 `UNKNOWN`，原签名恢复回执 SHA-256 `9f5b78763d9b851e836777d7420595039415796d4b315664ccb090ac5ab73ea7`。只重启 key worker 后，故障挂载消失，原回执、ring inode 33201、ring SHA-256、写租约 inode 1793 和原加密快照均保持。 [发布截图](publication-r22/browser-partial-publish.png) · [实装部分发布](publication-r22/native-partial.json) · [重启后的原号核验](publication-r22/native-after-restart.json)
3. 浏览器只发送一次正式 `continue`，原发布号转为 `SUCCEEDED`。写租约、原回执和 ring 不变，Main 仍为 0。直接查询普通启动门禁返回 `GENERATION_START_REQUIRED`。三个投影载荷为 root:root、0440，与规范凭据逐项相同，`kurad` 可读，`nobody` 无法读取。 [续接截图](publication-r22/browser-continue.png) · [Root 续接回执和门禁](publication-r22/native-continued.json) · [投影权限实测](publication-r22/projection-acl.log)
4. 浏览器随后单独发送原启动 `75855ff7-ba61-4711-9505-0d0db4e05f49`，Root 记录 `SYSTEMD_JOB_ACCEPTED`。实际 Java Main PID 20071、UID 995、`NoNewPrivs=1`、`CapEff=0x400`，FD 9 持有写租约。HTTPS 证书及含两个加密字段的原快照摘要不变，原 Wires 图继续投递。新浏览器会话确认两个原回执，Root 完成记录 SHA-256 `cfac669c51fa8d391f922cda4a0dc805ed0be61deb01780386aa6a8fe5e9ddaf`。 [原启动](publication-r22/browser-start.json) · [原业务投递](publication-r22/wires-after-start.log) · [浏览器完成截图](publication-r22/browser-complete.png) · [实际 Main 和完成原件](publication-r22/native-finished.json)

首次浏览器导航因暂停期间旧回环代理已退出而失败，服务端还没有准备状态。首次续接脚本因验收证据文件名错误，在取得只读状态后、发送写请求前退出。用原始 Root 回执验证 `continue` 意图确未受理后，从同一原号续接。启动后的首次只读 Wires 探针返回 3，当时 systemd 启动仍在进行。实际 Main 就绪后只重跑读验收。专用代理随各验收命令退出。 [代理失败截图](publication-r22/failure-prepare-proxy.png) · [续接脚本中止截图](publication-r22/failure-continue-path.png)

## 冷启和本轮结论

只对 R22 恢复测试前的 Core 自启设置，正常关机到 OrbStack `stopped`，再启动。同一设备、Root `140:257`，新 boot `ef9ca98b-1be5-4469-9abb-0ef7c7ec8fe5`。实际 Java Main 以 `kurad` 启动并取得写租约。原恢复回执、发布回执、启动回执、current、完成回执、ring 投影以及原加密快照摘要全部通过，HTTPS 证书和原 Wires Timer→Logger 投递再次通过。 [关机身份](publication-r22/cold-stop.log) · [同 Root 冷启动](publication-r22/cold-after.log) · [全部退出码](publication-r22/exit-codes.tsv)

R21 原现场保持原 Root、boot 和围栏，启动未发出。R22 已完成原号验收，保留可供复核的隔离现场与制品。清理仅限确认未被进程或容器使用且旧 DEB 及源码均可核验的构建目录，目录减少 817,204 KiB，宿主同次可用空间增加 400,000 KiB。 [磁盘计量](publication-r22/disk-cleanup.tsv) · [本机原件](../../../../.management-restart-20261201/publication-r22/)

完整父项累计 **1/12**，为已核定的 #2 单网关方案 A。R22 增补 #1 的发布与原数据、#3 的 worker 最小权限、#7 的原号浏览器交接及 #12 的配对包证据。后续验收仍覆盖授权过期与原号续期、撤销、其余密钥与组件矩阵，以及当前四网关部署终验。

2026-12-03 R189 只读复核 R21。上一节中的旧活动 key 和 provisioning 原样是第一次正式续接前的观测。最后一次正式续接已形成 ring、活动 key、provisioning、generation receipt 和 Main drop-in 的持久前缀，原来源副本仍匹配。当前仍缺投影、发布完成与 current 指针，原启动号 NOT_FOUND。已装包普通记录预检因原 UNKNOWN 底稿拒绝。Root、boot、原签名回执、Main 停机和原锁复核一致。 [R189 的原始回读](original-fences-r189/README.md)
