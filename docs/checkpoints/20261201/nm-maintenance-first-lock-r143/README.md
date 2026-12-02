# R143 首笔 NetworkManager 写入持锁时的维护查询

父项 #3、#6、#9（R017）、#12 增量。第一次写入已取得原 Root 的独占锁、尚无事务目录时，R137 的已安装检查器把两类状态均报为 `ABSENT`。修复删除了日志目录缺席时的提前返回，沿用原只读共享锁和原事务读取器。

Agent 本地提交 `2e8370731e858bfe78dd0e312eeeeb7f92e9cdec`，直接前身 `b58b45626bad6d7db3a56e10c10001571b09da53`，包含 R102 的 `69765de`。从提交归档用 Rust 1.95.0 在 ARM64 离线构建，复用 R130 编译缓存和 R137 已核对的桥接 JAR、Core loader。正式 Agent profile 为 `native-nonroot-v1`。实际 dpkg 比较确认版本高于 R137，配套包精确依赖同版 Agent。包内 ELF、桥接 JAR、运行时脚本、启动配置和配套 unit 均与输入比对。[制品摘要](artifacts.tsv) · [打包日志](agent-package.log)

在两个新建的无网络、无挂载 ARM64 Debian 容器，各用 dpkg 安装对应的 Agent，再对全新独立 Root 运行同一份探针。首次空读未创建锁或日志。持独占锁期间，独立进程调用已安装入口，另一文件描述符确认共享锁仍被拒绝。锁的设备号、inode 和 ctime 连续。释放后只剩原锁，两项均回到 `ABSENT`。

| 已安装版本 | 原锁正被占用 | 释放后 | 探针退出码 |
|---|---|---|---:|
| R137 | 两项均为 ABSENT | 两项均为 ABSENT | 1 |
| R143 | 两项均为 UNVERIFIED | 两项均为 ABSENT | 0 |

两个现场均已退出，可按完整容器 ID 冷查。R137 的失败断言和现场保留。[旧包记录](prior.log) · [新包记录](current.log) · [现场身份](identity.log) · [实装探针](check-installed.py)

本轮覆盖维护检查器的首次持锁窗口。已接管、在途或存在围栏时的配套包移除及 purge，以及 R139 真实跨 boot 交还与 Main 冷启，继续按台账核验。完整父项 3/12。原始正式包在工作空间 `.management-restart-20261201/nm-maintenance-first-lock-r143/{agent-deb,observer-deb}/`。

ARM64 release 测试二进制中，协调器 137 项通过，5 项标记需要专用现场；系统变更锁 8 项通过。测试内另起子进程的单例计入其父测试一次。结束时运行的 Docker 容器仍为原 R35 三个，OrbStack 只运行 R21，Parallels 的 R139 仍关机。打包完成后比对并清理 1 份重复的构建 ELF，正式包与解包后的同摘要载荷保留。[完整回归](regress.log) · [退出码](exit-codes.tsv) · [重复 ELF 清理](build-cleanup.tsv)
