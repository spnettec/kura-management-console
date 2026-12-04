# R280 · kura-cloud 正式实装、Cloud 组件工厂、直接 purge、包缺席冷启与保留重装

推进父项 #3、#12，关联 #4。补 R270/R271 登记的 #3/#12 矩阵空白格之一。用当前六件配对正式包建新 Debian 13.7 ARM64 现场，从登记提交 `6344527` 正式构建 Cloud 包并实装，经正式 REST 读回该包贡献的 Cloud 组件工厂，随后从已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装，每一步核对 dpkg 载荷、`dpkg --audit`、合法 Main、原快照与工厂去留。**本轮未创建 CloudService 三成员栈，因此不主张任何 broker 连接或消息投递通过。** 完整父项仍为 **3/12**。[R279](../opcua-retention-r279/README.md) · [R185](../cloud-stack-r185/README.md)

## 现场与制品

新隔离 Debian 13.7 ARM64 容器 `e10483526ccf…`（`yofc-cloud-retention-r280-20261205`），无外部网络或宿主挂载，私有 cgroup。六包与 R278/R279 相同（Core `cc8b30d`、Networking `9ef768b`、Agent `9f54d9e`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff1`），Agent 先于 Core，首次登录改密并写入 LAN/WAN 与两族 NAT 后合法 Main 启动。[输入清单](evidence/input-pins.tsv) · [安装](evidence/r280-install.log) · [原 Main](evidence/r280-original-main.log)

Cloud 包由 `kura-cloud` HEAD `6344527e27b5baaf239693e208b9fc01029365b0` 的独立 worktree 正式构建（`package -DskipTests`）：`kura-cloud_3.0.0+api2~git20261204232134.6344527-280_all.deb`，SHA-256 `fae9ac04777622fbdcd98e26bb8653fb46c4c1cb3c2ce905c960784df158d2c8`。dpkg 记录 12 个普通文件（`siblings/cloud` 下 Raw、Sparkplug、Eclipse IoT、CloudCat、CloudService 的 JAR 与 `libexec/addons/cloud` 脚本）。[提交谱系](evidence/r280-cloud-lineage) · [构建命令](evidence/r280-build.command) · [摘要](evidence/r280-deb-sha256s.txt) · [包元数据](evidence/r280-staged-cloud.log)

## 生命周期

| 步骤 | 核对 | 退出码 |
| --- | --- | --- |
| 实装 `dpkg -i` → 重启 Main | `installed 3.0.0+api2~git20261204232134.6344527-280`，12 文件逐一 SHA，`dpkg --audit` 为空，原快照不变；新合法 Main 恢复 HTTPS。正式 REST `factoryComponents/ocd` 中该包的 7 个工厂全部出现（RawMqttCloudEndpoint、RawMqttPublisher、RawMqttSubscriber、SparkplugCloudEndpoint、SparkplugDevice、CloudService、CloudCat），工厂总数 41 | [载荷](evidence/r280-installed-payload-check.log) · [Main](evidence/r280-installed-main.log) · [工厂](evidence/r280-factories-installed.log) · [OCD 原件](evidence/r280-cloud-factory-ocds-installed.json) |
| 从已装态直接 `dpkg --purge` → 重启 Main | 包条目消失、`siblings/cloud` 不存在、audit 空；新 Main 合法。7 个 Cloud 工厂全部消失，工厂总数 24 | [purge](evidence/r280-purge-direct.log) · [Main](evidence/r280-purged-main.log) · [工厂](evidence/r280-factories-absent.log) |
| 包缺席冷启 | poweroff 退出 0 后重启：同 Root、新 PID 1，包缺席，audit 空；新 Main `839` 合法，工厂总数 23，无 Cloud 工厂 | [冷启](evidence/r280-cold-absent-check.log) · [Main](evidence/r280-cold-absent-main.log) · [工厂](evidence/r280-factories-absent-cold.log) |
| 原包保留重装 → 重启 Main | 同一 deb，12 文件 SHA 逐一相同；7 个工厂回来，总数回到 41；策略两族 4 条 MASQUERADE 不变 | [重装](evidence/r280-reinstall-retained.log) · [载荷](evidence/r280-reinstalled-payload-check.log) · [工厂](evidence/r280-factories-restored.log) · [策略](evidence/r280-policy-final.log) |

本轮 30 条记录退出码全部为 0。[退出码](evidence/r280-exit-codes.tsv)

## 登记

CloudService 三成员（CloudService/DataService/MqttDataTransport + Endpoint）由 GWT 的 `createCloudServiceFromFactory` RPC 成组创建（R185 经浏览器验收并连上独立 Mosquitto），本轮没有经 REST 逐个建组成员连本地 broker，所以只核到包与组件工厂的去留；三成员连接与消息投递沿 R185 原件，仍是本格子的剩余验收。

## 停机冷读、保护点与空间

R280 正常关机退出 0，三类 VM 列表与建场前一致。从停机容器冷读机器标识、实装 deb、快照与十二份载荷，摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 逐字节一致；R21 仍为唯一运行 VM。清理 worktree 10 个 `target` 目录，目录减少 33,068 KiB。[关机](evidence/r280-park.log) · [冷读](evidence/r280-cold-material.log) · [保护点](evidence/r280-protected-after.log) · [清理](evidence/r280-cleanup.tsv)

## 剩余验收

Container 的直接 purge/保留重装/包缺席冷启仍是 #3/#12 矩阵空白格；Cloud 三成员经本地 broker 的连接沿原验收。`kura-cloud` 本地分支比 fork 多 5 个提交，本轮未改动该仓也未推送。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/cloud-retention-r280/`。
