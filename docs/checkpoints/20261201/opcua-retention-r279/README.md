# R279 · kura-opcua 正式实装、Driver 工厂实例、直接 purge、包缺席冷启与保留重装

推进父项 #3、#12，关联 #4。补 R270/R271 登记的 #3/#12 矩阵空白格之一。用当前六件配对正式包建新 Debian 13.7 ARM64 现场，从登记提交 `31c6363` 正式构建 OPC UA 包并实装，经正式 REST 建立指向独立回环端点的 OPC UA Driver 工厂实例，随后从已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装，每一步核对 dpkg 载荷、`dpkg --audit`、合法 Main、原快照与 Driver 实例的去留。**本轮未驱动 Asset 通道读取，Driver 按产品语义懒连接，因此不主张任何 OPC UA 连接或读值通过。** 完整父项仍为 **3/12**。[R278](../camel-retention-r278/README.md) · [R175](../asset-ui-r175/README.md) · [R147](../asset-driver-replacement-r147/README.md)

## 现场与制品

新隔离 Debian 13.7 ARM64 容器 `f73985bb93cc0d7f074e171707691e6fd2877cfdbec4a565a2aa5635be4a2021`（`yofc-opcua-retention-r279-20261205`），Root `1048745:13442481`，无外部网络或宿主挂载，私有 cgroup。六包与 R278 相同（Core `cc8b30d`、Networking `9ef768b`、Agent `9f54d9e`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff1`），Agent 先于 Core，首次登录改密并写入 LAN/WAN 与两族 NAT 后合法 Main 启动。[输入清单](evidence/input-pins.tsv) · [安装](evidence/r279-install.log) · [原 Main](evidence/r279-original-main.log)

OPC UA 包由 `kura-opcua` HEAD `31c6363c7550fa7b2e61bba642b7d24192714f92` 的独立 worktree 正式构建（`package -DskipTests`）：`kura-opcua_2.0.0+api2~git20261204231521.31c6363-279_all.deb`，SHA-256 `32ff67cb27fdd85f53db3b49d53b95c8f7217817e8e2b83be0dc33694696262c`，`Pre-Depends: kura-core-osgi-api2`。dpkg 记录 9 个普通文件：`siblings/opcua/6s/` 的 Driver JAR、`6/` 的 fsm 与四个 Milo 运行时 JAR，以及 `libexec/addons/opcua/` 下三份脚本。[提交谱系](evidence/r279-opcua-lineage) · [构建命令](evidence/r279-build.command) · [摘要](evidence/r279-deb-sha256s.txt)

独立回环端点：复用 R175 的 `asyncua` 对端，在同一网络命名空间的独立 `python:3.12-slim` 容器 `9bad41fc…` 监听 `opc.tcp://127.0.0.1:17500`（`ns=2;s=sample=17511`、`ns=2;s=readOnly=17512`），独立客户端读回 `{"readOnly": 17512, "sample": 17511}`。[对端](evidence/r279-peer-ready.txt) · [读回](evidence/r279-peer-read.log) · [身份](evidence/r279-peer-identity.txt)

## 生命周期

| 步骤 | 核对 | 退出码 |
| --- | --- | --- |
| 实装 `dpkg -i` → 重启 Main | `installed 2.0.0+api2~git20261204231521.31c6363-279`，9 文件逐一 SHA，`dpkg --audit` 为空，原快照不变；新合法 Main 恢复 HTTPS | [载荷](evidence/r279-installed-payload-check.log) · [Main](evidence/r279-installed-main.log) |
| Driver 工厂实例 | 正式 REST `factoryComponents` 以 `org.eclipse.kura.driver.opcua` 创建 `r279-opcua-driver`（`endpoint.ip=127.0.0.1`、`endpoint.port=17500`、`server.name=R279 loopback peer`、`max.connect.retry=30`，takeSnapshot）返回 200；实例在 `pidsWithFactory` 列出，工厂 OCD 存在。Kura 日志只有 ConfigurationServiceImpl 的建配置记录，**没有 `Connecting to OPC-UA`**（Driver 懒连接，需 Asset/消费者触发） | [请求](evidence/r279-opcua-create-input.json) · [状态](evidence/r279-opcua-create-status.tsv) · [读回](evidence/r279-driver-create.log) · [日志](evidence/r279-driver-connected.log) |
| 从已装态直接 `dpkg --purge` → 重启 Main | 包条目消失、`siblings/opcua` 不存在、`dpkg --audit` 为空；新 Main 合法。**工厂 OCD 消失，`r279-opcua-driver` 的配置仍在**，无连接记录 | [purge](evidence/r279-purge-direct.log) · [Main](evidence/r279-purged-main.log) · [读回](evidence/r279-driver-absent.log) |
| 包缺席冷启 | poweroff 退出 0 后重启：同 Root、新 PID 1（23:17:44），包缺席，audit 空；新 Main `837` 合法（UID kurad、NNP1、仅 443 所需 cap），工厂 OCD 仍缺席 | [冷启](evidence/r279-cold-absent-check.log) · [Main](evidence/r279-cold-absent-main.log) · [读回](evidence/r279-driver-absent-cold.log) |
| 原包保留重装 → 重启 Main | 同一 deb，9 文件 SHA 逐一相同；未重建 PID，原配置由新 Main `2152` 读回，工厂 OCD 回来，实例仍列出 | [重装](evidence/r279-reinstall-retained.log) · [载荷](evidence/r279-reinstalled-payload-check.log) · [读回](evidence/r279-driver-restored.log) · [策略](evidence/r279-policy-final.log) |

本轮 36 条记录退出码全部为 0。[退出码](evidence/r279-exit-codes.tsv)

## 登记

OPC UA Driver 的连接由消费者触发（`OpcUaDriver.connect()`/`ConnectionManager`），本轮只核到工厂实例登记与去留；Asset 通道读取、端点切换与读值沿 R147/R175 各自原件，仍是本格子的剩余验收。

## 停机冷读、保护点与空间

R279 正常关机退出 0，对端容器已移除，三类 VM 列表与建场前一致。从停机容器冷读机器标识、实装 deb、快照与九份载荷，摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 逐字节一致；R21 仍为唯一运行 VM。清理 worktree 5 个 `target` 目录，目录减少 30,924 KiB。[关机](evidence/r279-park.log) · [冷读](evidence/r279-cold-material.log) · [保护点](evidence/r279-protected-after.log) · [清理](evidence/r279-cleanup.tsv)

## 剩余验收

Cloud、Container 的直接 purge/保留重装/包缺席冷启仍是 #3/#12 矩阵空白格；OPC UA 的 Asset 通道读写与端点切换沿原验收。`kura-opcua` 本地分支比 fork 多 1 个提交（`31c6363` LICENSE），本轮未改动该仓也未推送。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/opcua-retention-r279/`。
