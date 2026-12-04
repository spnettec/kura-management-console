# R281 · kura-container 正式实装、ContainerInstance 工厂、直接 purge、包缺席冷启与保留重装

推进父项 #3、#12，关联 #4。补 R270/R271 登记的 #3/#12 矩阵最后一格（Container）。用当前六件配对正式包建新 Debian 13.7 ARM64 现场，从登记提交 `f5e7571` 正式构建 Container 包并实装，经正式 REST 读回该包贡献的 `ContainerInstance` 工厂，随后从已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装。**本轮没有容器引擎，未创建 ContainerInstance，因此不主张任何容器激活或镜像业务通过**（真实引擎业务沿 R206/R207 原件）。完整父项仍为 **3/12**。[R280](../cloud-retention-r280/README.md) · [R206](../container-factory-r206/README.md)

## 现场与制品

新隔离 Debian 13.7 ARM64 容器 `4f6fb3ebe5a0…`（`yofc-container-retention-r281-20261205`），无外部网络或宿主挂载，私有 cgroup。六包与 R278–R280 相同（Core `cc8b30d`、Networking `9ef768b`、Agent `9f54d9e`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff1`），Agent 先于 Core，首次登录改密并写入 LAN/WAN 与两族 NAT 后合法 Main 启动。[输入清单](evidence/input-pins.tsv) · [安装](evidence/r281-install.log) · [原 Main](evidence/r281-original-main.log)

Container 包由 `kura-container` HEAD `f5e7571909a134ccccd4a4531e207114ec8b20eb` 的独立 worktree 正式构建（`package -DskipTests`）：`kura-container_3.0.0~git20261204232518.f5e7571-281_all.deb`，SHA-256 `3aa9d7fa526975221485370eb3e3f437abb7739e6e42dcce7656edf55e0f22ae`，dpkg 记录 5 个普通文件。[提交谱系](evidence/r281-container-lineage) · [构建命令](evidence/r281-build.command) · [摘要](evidence/r281-deb-sha256s.txt) · [包元数据](evidence/r281-staged-container.log)

## 生命周期

| 步骤 | 核对 | 退出码 |
| --- | --- | --- |
| 实装 `dpkg -i` → 重启 Main | `installed 3.0.0~git20261204232518.f5e7571-281`，5 文件逐一 SHA，`dpkg --audit` 为空，原快照不变；新合法 Main。正式 REST `factoryComponents/ocd` 中 `org.eclipse.kura.container.provider.ContainerInstance` 出现，工厂总数 25 | [载荷](evidence/r281-installed-payload-check.log) · [Main](evidence/r281-installed-main.log) · [工厂](evidence/r281-factories-installed.log) · [OCD 原件](evidence/r281-container-factory-ocds-installed.json) |
| 从已装态直接 `dpkg --purge` → 重启 Main | 包条目消失、`siblings/container` 不存在、audit 空；新 Main 合法，工厂消失，总数 24 | [purge](evidence/r281-purge-direct.log) · [Main](evidence/r281-purged-main.log) · [工厂](evidence/r281-factories-absent.log) |
| 包缺席冷启 | poweroff 退出 0 后重启：同 Root、新 PID 1，包缺席，audit 空；新 Main `832` 合法，工厂缺席，总数 23 | [冷启](evidence/r281-cold-absent-check.log) · [Main](evidence/r281-cold-absent-main.log) · [工厂](evidence/r281-factories-absent-cold.log) |
| 原包保留重装 → 重启 Main | 同一 deb，5 文件 SHA 逐一相同；工厂回来，总数回到 25；策略两族 4 条 MASQUERADE 不变 | [重装](evidence/r281-reinstall-retained.log) · [载荷](evidence/r281-reinstalled-payload-check.log) · [工厂](evidence/r281-factories-restored.log) · [策略](evidence/r281-policy-final.log) |

本轮 30 条记录退出码全部为 0。[退出码](evidence/r281-exit-codes.tsv)

## 登记

至此 #3/#12 矩阵中 R270/R271 登记的 Camel、OPC UA、Cloud、Container 四个“直接 purge/保留重装/包缺席冷启”格子都有本轮次（R278–R281）的包级与工厂级证据；各自的**业务层**（Camel 路由器已实证运行并跨重装恢复；OPC UA Asset 读写、Cloud 三成员 broker 连接、Container 真实引擎）仍按原验收范围补证，R279–R281 明确不主张业务连接通过。

## 停机冷读、保护点与空间

R281 正常关机退出 0，三类 VM 列表与建场前一致。从停机容器冷读机器标识、实装 deb、快照与五份载荷，摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 逐字节一致；R21 仍为唯一运行 VM。清理 worktree 4 个 `target` 目录，目录减少 41,488 KiB。[关机](evidence/r281-park.log) · [冷读](evidence/r281-cold-material.log) · [保护点](evidence/r281-protected-after.log) · [清理](evidence/r281-cleanup.tsv)

## 剩余验收

四个包的业务层补证、unpacked/half-configured 门禁与 dpkg 中断注入沿各自原件。`kura-container` 本地分支比 fork 多 4 个提交，本轮未改动该仓也未推送。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/container-retention-r281/`。
