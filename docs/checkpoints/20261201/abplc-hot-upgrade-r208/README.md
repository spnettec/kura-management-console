# R208 · AB PLC 正式 DP 热升级复验

父项 #4 第 6 组的 AB PLC 具名工厂、实际读写、同 Root Main 恢复和本次热升级通过。当前完整父项仍为 **3/12**，已签收 #2、#10、#11。独立 cpppo 对端走实际 TCP/EtherNet/IP CIP，物理硬件仍按原延期口径。

## 原失败与根因

上轮正式 GWT 从 DP `0.0.1.202612031147` 升到 `0.0.1.202612031209`。界面和归档已切到后继，Driver 服务经过停止和重新注册，业务栈仍执行旧版 `ABPlcDriver.readMuti:288`。两代 DP 的内层 JAR 字节不同，Bundle-Version 都是 `0.0.1.SNAPSHOT`。从原安装路径读取的 Felix Deployment Admin 0.9.10 字节码显示，此条件会跳过 `Bundle.update(InputStream)`。包状态前进和服务重新注册都无法证明加载了新字节。[原失败栈](original-pause-provider-errors.log) · [原 SCR 回执](original-observe-upgraded.log) · [现场 Felix 分支](felix-update-command.javap) · [两个原 DP 和框架缓存](cache-before.json)

上轮暂停已正常关机，原 Main 6529 的堆随进程退出。本轮在同 Root 启动后，Main 629 的实际框架缓存和 Asset 对象都指向 1209 修复版 JAR。只读诊断读取 Asset 的 DriverState，核对其 Driver、PreparedRead 外部实例、提供者 Bundle 和类资源 SHA-256。此冷启动观察仅作对照。原热升级失败由当时栈、两个 DP 的同 Bundle-Version、现场 Felix 的分支共同定位。[冷启后运行对象](live-before-hot.txt)

应用层 `9752a779d86e7712ce6ff9df0a9cc54f8651d424` 保留已提交修复。批量读取遇到 CIP 服务错误后仅逐项读取，以保留其他标签结果。新增回归覆盖错误按通道隔离和传输或解码失败的连接错误。打包提交 `1d0a3d2ca46333fb794498dacdd1fea51d212f75` 使八个 YOFC SNAPSHOT DP 与各自内嵌 Bundle 共用同一构建 qualifier。Core 构建入口 `e6dd6a93fc` 将默认 UTC qualifier 改为秒级，显式入参仍可使用。Maven 坐标沿用 `-SNAPSHOT`。

## 正式入口复验

原 Root `1048610:12980865` 上，用两个升序 DP 复现旧业务路径并当场替换。对照提交 `e223d4aef5e5cdc406156efc42cd270394e9944d` 由旧源码加同步版本打包规则单独构建，保留旧 Driver 和 PreparedRead 的确切 class SHA。两次 GWT 正式上传退出 0，DP 归档逐件与构建输入匹配；两次业务检查均沿原 Driver 和 Asset，不重发创建。

| 同一 Main 629 | 升序对照 DP | 正式修复 DP |
| --- | --- | --- |
| DP 与内嵌 Bundle 版本 | `0.0.1.20261203134650` | `0.0.1.20261203134722` |
| Driver 服务 ID / 类加载器身份 | 256 / 1370116208 | 259 / 866599410 |
| Asset 中的 PreparedRead | 外部实例为当前旧 Driver，同一个类加载器 | 外部实例为当前新 Driver，同一个类加载器 |
| GWT 原 Asset 批量读 | CIP 0x05，整批错误对话框 | 仅 `missing208` 失败，四个有效通道成功 |
| 独立对端的有效值 | 原值保留 | Original 208000、Counter 20821、Ratio 208.75、Enabled true |

新 DP 装入同一个 Bundle ID 246 的下一代 revision，实际缓存 JAR、Driver class 和 PreparedRead class 摘要与正式载荷相符。Main PID、systemd InvocationID、写租约、HTTPS 9443 和快照清单在两次业务检查之间完全相同。透明代理保留失败的批量请求以及实际后续逐项请求和响应。先前已通过的独立读写和 Main 冷读沿原件计入，未重跑业务写入。暂停曾停止内存模拟器，本轮只在独立夹具端按停机读回值恢复，使用新的对端历史与报文文件，原记录保留。[旧对象](live-control.txt) · [新对象](live-successor.txt) · [已装摘要](live-package-hashes.txt) · [原 Main](main-successor.log) · [CIP 报文](hot-frames.jsonl) · [失败截图](hot-read-control.png) · [成功截图](hot-read-successor.png)

原逻辑 PID 为 `r208-ab-ea25d5854d` 和 `r208-ab-ea25d5854d-asset`。两个浏览器创建号经正式 GWT 的 DriverAsset 域映射分别对应 Core 原号 `ef86c9cf-d9c3-82f8-bb7f-b78626256f4c`、`783afe5c-b74b-8a46-97be-e221083b53b1`。离线逐字节核证原 request、dispatch、intent、complete 以及全部 18 份配置记录。停放后回读结果与原暂停原件一致。[原件](journal-cold/) · [只读核证](verify.py)

## 2026-12-04 停放原 Root 只读续查

按原容器 ID 核对现场仍为 `exited`、PID 0、退出 130、无 OOM。直接冷读原安装目录中的两份 DP 和 Felix Bundle 246 revision 2 的实际缓存 JAR。三份摘要与热升级记录相符，从缓存 JAR 读取 Driver 和 PreparedRead 两个 class 的摘要，与热升级时同一 Main 里实际对象的摘要逐字节匹配。Driver 新服务 ID 259，PreparedRead 的外部实例为原 Asset 当前使用的 Driver，两者归属同一 Bundle revision 和类加载器。离线核证器退出 0，原 18 份配置回执和 CIP 值匹配。原现场持续停放，未重跑热升级或业务写入。[实装载荷冷读](stopped-installed-cold-read-20261204.log) · [离线核证](offline-readback-20261204.log)

## 制品、现场和缺口

| AB PLC 出品 | SHA-256 |
| --- | --- |
| 升序对照 DP | `30e8bdaf750392d9e3e8d3dd59209acaa5c5d9cd0bf15a42bd5be9ea0e0d1d68` |
| 升序对照 JAR | `2f25e38148f8bd3ac55a19f85ee7ef3f06d8c3bd9d656b443051c4f97a18386d` |
| 正式修复 DP | `e67d47fb8a58cc0fec469bd95cd8ecebb6ceb16f5dd3ce8355247c70fe4c1ecc` |
| 正式修复 JAR | `2756c4f5f1fe1136a61646f3ec65c6e576865fe26cce5f109558dbc50efa0a9e` |

JDK 21 以显式本地 Maven 仓和原机 Core API 3.0.0-SNAPSHOT 精确 JAR 构建，六基础包仍为原登记制品，原 265 份实装载荷继续计入。YOFC 全量 46 通过、6 跳过，包含 AB PLC 新增 3 项回归。工作空间 CI 的 7 项检查通过。8 个 DP 的外部版本、包条目与内层 Bundle-Version 一致，其余七包本轮只核对构建与版本元数据。[正式构建](build-successor.log) · [回归](tests-successor.json) · [八包摘要](artifacts-successor.json) · [原载荷](original-installed-base-payloads.tsv)

首次诊断工具读取 root 专用 staging 目录失败，移到来宾可读的夹具目录后按同一 Main 读取。构建包装脚本首次展开空数组被宿主 Bash 拒绝，修正后全量构建退出 0。[退出码](exit-codes.tsv)

R208 系统容器 `b0328fa53af63ed6796d92662c499142033afc74d8637a3b6b822b08d59b85b0` 已正常 poweroff，退出 130、PID 0、无 OOM。R190 原进程、Root 与 StartedAt 相同，R21 原 boot 相同，仍为唯一运行测试 VM。独立夹具、制品和原现场保留。清理仅涉及两份专用源码工作树的可重建 target，目录减少 36,968 KiB，清理窗口宿主实际可用空间增加 37,364 KiB。[停放回执](parked-state.json) · [保护现场](protected-after.txt) · [清理](cleanup.json)

#4 剩余原范围包括其他动态 PID 和健康路径、其他 provider 模式及 2026-11-07 的原逐 PID 清单缺口。AB PLC 保留配置卸载、重装和删除后的业务并未纳入本次热升级复验。#7 已通过场景沿用既有原件。原始现场和全部出品位于工作空间 `.management-restart-20261201/abplc-factory-r208/`。使用 `python3 verify.py` 和 `shasum -a 256 -c SHA256SUMS` 冷核本目录。
