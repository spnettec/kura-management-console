# R138 Core 换版保留 framework 原目录和写者围栏

2026-12-03。父项 #3、#5、#6、#12 增量，完整闭环 **3/12**。本轮验证 R137 发现的 Core 包升级缺陷。真实 NM 交还仍待独立 VM 验证。

## 提交与制品

Core 本地提交 ee09d8166bb3ae81f39a37f5588d10d4fbd16c0e，直接后继于 9f73769264。preinst 将原目录设备号、inode 及每个已存在围栏的内容摘要和 ctime 纳入原维护号的签名捕获记录。postinst 在正式配置和数据还原后保留原围栏目录，把后继文件移入原目录并原子交换。接续用原记录判定移动进度；缺失原件、文件被替换或目的地另有占用时保留现场。包维护监督进程在原生写者锁已存在且有围栏时持锁。退休副本在原目录身份核验后清理。

JDK 21 从登记提交构建公共支持、Core reactor 和 ARM64 Debian 包。沿用 R137 的隔离 Maven 仓库，核对 Debian 版本递增、API2、缓存 API JAR、配对 loader、两份包维护脚本和已安装载荷。本轮 Core 正式包为 `6.0.0+api2~git20261202161350.ee09d81-1`，SHA-256 为 `77fb1411b74227b72ab67c196010f7d7d1509a7948761c44a4b17ecde7b48ed8`。Agent 与观察包沿用 b58b456 的 R137 ARM64 配对版本。112 项 Linux ARM64 回归通过，包括三个中断位置、同字节异 inode 拒绝、监督进程锁和退休目录被替换后的拒绝。[构建](build.log) · [回归](focused.log) · [包内 SHA](package-audit.log) · [安装载荷对照](installed-pair.log) · [前代及 Agent 制品](../nm-native-handback-r137/artifacts.tsv)

## 隔离实装和三次正式续配

现场为 Debian 13.7 ARM64、systemd PID 1、Docker 私有 cgroup 和无外部网络的独立容器。容器 044020937e2189cafdd1e2bcc6b4dc2b582dc3ee2f90a5071579a1d6c96ea454，Root 191:11705118，新测试号 8c68738b-8f0e-4033-b20e-8ea086aa2c33。先装正式 Agent 和观察包。第一次观察包依赖检查缺 nftables，退出 1；核实 dpkg 状态及 Debian 索引 SHA 后离线补入该包，沿正式 configure 恢复，再安装前代 Core。两个标记是为包生命周期创建的专用文件，没有生成或代用 Agent 接管令牌或回执。[新 Root](create.log) · [首次失败](install.log) · [依赖核实](dependency-diagnosis.log) · [来源 SHA](dependency-download.log) · [正式恢复](install-resume.log)

Core 由 9f73769 解包升级到 ee09d81，dpkg 进入 iU。原 framework 在暂存位置，目录 inode 11706514，防火墙围栏 11707374，网络围栏 11707375。维护号 f8a96577-a5e9-482c-8f2e-7c32dde237d2。原交接意图 SHA-256 为 `3bc4fd4cafd1c2c0e4005554e2cdb061e477f041742e898824a1d58cc9a33a3f`。[解包](unpack.log) · [测试数据与指纹](payload.py)

| 实际故障位置 | 正式结果 | 留存状态 |
|---|---|---|
| 移走前代专用文件时，测试命名空间内的挂载点占用该文件 | EBUSY，dpkg 退出 1、iF | 原围栏和签名意图保留 |
| 后继 config.ini 移入原目录时，同种挂载点占用后继文件 | EBUSY，退出 1、iF | 原维护号、原意图 SHA 不变 |
| 原目录交换完成后，独立空目录占用退役目的地 | EEXIST，退出 1、iF | 原围栏已回到正式路径；核对仅清除自建空目录 |
| 解除上述故障后再次运行 dpkg --configure kura-core | 退出 0、ii，dpkg 审计为空 | 原两份围栏及目录身份连续，前代专用文件已退出正式路径 |

[初次中断](interrupt-park.log) · [后继文件中断](interrupt-incoming.log) · [交换后中断](interrupt-exchanged.log) · [正式续配与 errno](actual-continued.log) · [挂载测试脚本](interrupt.sh) · [交换后验证脚本](after-exchange.sh) · [各入口退出码](exit-codes.tsv)

## 重启与边界

第一次 Docker stop 结束码 137，OOM 为 false。用同一容器重新启动 systemd 后，实测 Root、machine-id 摘要、目录 inode、两份围栏的 inode、ctime、内容、安装状态均连续。容器共享内核的 boot ID 保持原值。最后通过 systemd poweroff 停机，退出码 0。原 R21 与 R35 运行集保持，Parallels 全程未开机。清除本轮已核实无消费者的包构建 target，保留正式 DEB、失败现场、私有缓存及原 R133 的前后两套证据。[第一次停止](first-stop.log) · [重启实测](restart.log) · [最后停机](systemd-off.log) · [目录及宿主空间实测](cleanup.tsv)

下一轮在独立测试 VM 上生成自己的接管号、NM 事务、验证快照和暂存号，用真实写者复核升级、退役、交还发布、中断续接及合法 Main 冷启。R37 关机源快照已只读核对。[后续基线身份](next-base-readonly.json)

R139 已从该源快照建立独立链接克隆 4497cfca-66e2-4da5-a41f-906f6d3d770d，在完全关机状态还原新克隆自己的快照 c70fbf12-5899-4fb6-ac2e-e1e895810693。已核对前代四份包和后继 Core 的 SHA，准备了新的接入密钥。克隆保持关机，尚未签发网关身份或执行实机操作。[克隆与快照](next-clone-verified.json) · [运行集复核](next-clone-parked.log)
