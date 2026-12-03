# R182 GWT 长历史并发读与原件保全

补父项 #7，关联 #1、#4、#12。独立 Debian 13.7 ARM64 systemd 容器 Root `240:12191484`。正式 Agent `30d02f5` 按 `native-nonroot-v1` 先装，Core `c9f65134ed` 联同 GWT `7880866` 和其余配套实装。新网关在正式 HTTPS GWT 上依次创建 64 份加密备份，每个原号有独立 Root SUCCEEDED 回执。通过正式确认只归档首份，得到原归档号 `772f22fd-71f9-4cf3-a8ee-7f80b437c546`。单会话读到 128 条历史。[现场](scene.log) · [入场制品](stage.log) · [64 次原派发](dispatches.tsv) · [原归档](browser-archive-concurrent-seed-1.json)

## 发现与修复

三个独立登录会话在后台读取“原预约”的同时翻页、预览原归档、查原操作。旧版三个目标请求均在约一秒后返回，HTTP 为 200，但 GWT 没给出有效结果。浏览器时序表明首个后台预约列表未结束。源码核对证实其在全表逐条查 Root 时持续持有准入锁。[并发失败时序](concurrent-diagnostic.json)

GWT 提交 `da26626` 将预约枚举和每条原预约查验分开，让其他读取在 Root 查验之间排队。关闭预约继续在写锁内重新核验。定向回归证明归档读取能在两条预约查询之间完成。第一次后继实装在冷启后的 21 次目标读取均成功，三份后台列表有一份仍达到一秒排队上限。提交 `69c518f` 将本地只读等待上限设为三秒，写锁和跨进程锁保持非阻塞。[定向回归](gwt-targeted-regression.txt) · [首次后继冷启](first-fixed-cold.json)

## 正式配对与复验

用 JDK 21、Maven 3.10.2 和正式 GWT reactor 构建最终包，七份 Core 编译依赖从来宾已安装 JAR 逐个取证并与当前制品载荷摘要比对。全 reactor 550 项测试通过。最终版本 `3.0.0+api2~git20261203004906.69c518f-1` 的 SHA-256 为 `2929a3d3da7b236e3fdfcf8f6463eee04606314049b2d4ef91f33c1df87724dd`。Debian 版本升序，包依赖 API2。沿同 Root 显式停 Main、解包及配置后恢复合法 FD9 Main，Agent 未因 GWT 换版重启。终版换包后的首次浏览器采样在登录控件可用前退出，记录零读取、零写入。确认正式 HTTPS 后从新会话继续。[编译依赖](build-core-dependencies.tsv) · [测试及构建退出](gwt-test-summary.txt) · [后继制品](gwt-successor.tsv) · [同 Root 换版](fixed-upgrade.log)

修复后在运行态和同容器 systemd 冷启后各以三独立会话复验。两轮均完整读取 20、20、20、20、20、20、8 条分页，7 次原归档预览和 7 次原操作读回均成功，三份后台预约列表同时完成。两轮共 42 个目标 RPC，最高用时 641.3 ms。共核到 128 条互异历史，64 份原备份和原归档在同 Root 保持字节及 inode，所有读取阶段零写入。冷启前后 D-Bus 实例 ID 变化，共用内核启动代保持。七包 273 件已装载荷按原 Debian 档案逐件核对。[运行态](concurrent-fixed-warm.json) · [冷启](concurrent-fixed-cold.json) · [冷启截图](fixed-cold-archive-proof.png) · [分页截图](fixed-cold-last-page.png) · [对照汇总](summary.json) · [载荷](installed-payload.log)

现场正常关停，R21 保持原启动现场。来宾清理 9 件可重建中转副本，目录减少 255,368 KiB。宿主清理三个已核对无消费者的 Maven target，目录计量合计减少 408,728 KiB。宿主清理窗口可用空间变化为 +215,748 KiB，全轮为 -881,556 KiB。首次宿主打开文件检查未完成，改用限制到三个目标目录的查询后清理。保留两个后继 Debian 包、源提交、64 份备份和原归档。[关停](park.log) · [退出码](exit-codes.tsv) · [来宾计量](cleanup.log) · [宿主目录](host-build-cleanup.log) · [宿主可用空间](host-available-KiB.tsv)

完整签收仍为 **3/12**。#7 的当前 128 条历史并发读取已结算。其他历史 CSR、首次 TLS UNKNOWN 原现场、主机与容器完整界面维护及生成代和交接容量按原台账核证。所有本机原件和两个正式后继包在 `.management-restart-20261201/gwt-concurrent-history-r182/`。离线复核运行 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS`。
