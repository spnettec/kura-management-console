# R278 · kura-camel 正式实装、Camel 路由器业务、直接 purge、包缺席冷启与保留重装

推进父项 #3、#12，关联 #4。R270/R271 登记的 #3/#12 矩阵空白格之一。本轮台账中 `kura-camel` 自 R17/R18 之后未再实装。用当前六件配对正式包建新 Debian 13.7 ARM64 现场，从登记提交 `9ec44ad` 正式构建 Camel 包并实装，经正式 REST 建立一个实际运行的 Camel XML 路由器实例，随后从已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装，每一步核对 dpkg 载荷、`dpkg --audit`、合法 Main、原快照与路由器实例的去留。完整父项仍为 **3/12**。[R270](../yofc-runtime-retention-r270/README.md) · [R271](../triton-retention-r271/README.md) · [R210](../wires-direct-purge-r210/README.md)

## 现场与制品

新隔离 Debian 13.7 ARM64 容器 `cbaaa875cf94b4cdf8fcab53fed7a46c180b6d2a57517fa0812a40c1db066702`（`yofc-camel-retention-r278-20261205`），Root `1048745:13437309`，无外部网络或宿主挂载，私有 cgroup。六包为本轮最新的配对组合：Core `cc8b30d`（R276 正式包）、Networking `9ef768b`、Agent `9f54d9e`（R275 正式包）、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff1`，Agent 先于 Core 安装，首次登录改密并写入 LAN/WAN 与两族 NAT 配置后合法 Main 启动。[输入清单](evidence/input-pins.tsv) · [安装](evidence/r278-install-3.log) · [原 REST](evidence/r278-original-rest.log) · [原 Main](evidence/r278-original-main.log)

Camel 包由 `kura-camel` HEAD `9ec44adeeb5831120ed6a33b083aef2e204130e3` 的独立 worktree 正式构建（`package -DskipTests`，库包惯例）：`kura-camel_1.0.0+api2~git20261204225252.9ec44ad-278_all.deb`，SHA-256 `b69cb702a54bc1c7866c85d5c2b3bb2ee3f07c25f8d16a7a973990950be2913e`，`Pre-Depends: kura-core-osgi-api2`。dpkg 记录 9 个普通文件：`siblings/camel/4s/` 的 `org.eclipse.kura.camel` 与两个公共封装、`5s/` 的 cloud.factory、xml、wire.camel 四个 JAR，以及 `libexec/addons/camel/` 下三份安装、登记、卸载脚本。[提交谱系](evidence/r278-camel-lineage) · [构建命令](evidence/r278-build.command) · [摘要](evidence/r278-deb-sha256s.txt) · [包元数据](evidence/r278-staged-camel-3.log)

## 生命周期

| 步骤 | 核对 | 退出码 |
| --- | --- | --- |
| 实装 `dpkg -i` → 重启 Main | `installed 1.0.0+api2~git20261204225252.9ec44ad-278`，9 文件逐一 SHA，`dpkg --audit` 为空，原三份快照不变；新合法 Main 恢复 HTTPS | [载荷](evidence/r278-installed-payload-check.log) · [Main](evidence/r278-installed-main.log) |
| Camel 路由器业务 | 经正式 REST `factoryComponents` 以 `org.eclipse.kura.camel.xml.XmlRouterComponent` 创建 `r278-camel-heartbeat`（`timer://r278` 每秒 → `log:r278-heartbeat`，`component.prereqs=timer,log`，takeSnapshot）。实例在 `pidsWithFactory` 列出，工厂 OCD 存在；Kura 日志 `Started r278-camel-heartbeat (timer://r278)`，每秒一条 `R278-CAMEL-HEARTBEAT` | [创建](evidence/r278-camel-create-status.tsv) · [请求](evidence/r278-camel-create-input.json) · [路由](evidence/r278-camel-routes.xml) · [读回](evidence/r278-router-created-readback.log) · [运行](evidence/r278-router-running.log) |
| 从已装态直接 `dpkg --purge` → 重启 Main | 包条目消失、`siblings/camel` 不存在、`dpkg --audit` 为空，Core 触发器接受所有权；新 Main 合法。**工厂 OCD 消失，`r278-camel-heartbeat` 的配置仍在**（`configurationPresent=true, factoryOcdPresent=false`），重启后 **0 条**心跳 | [purge](evidence/r278-purge-direct.log) · [Main](evidence/r278-purged-main.log) · [缺席读回](evidence/r278-router-absent.log) · [日志](evidence/r278-router-absent-log-3.log) · [快照](evidence/r278-snapshots-after-purge.log) |
| 包缺席冷启 | `systemctl poweroff` 退出 0 后重新启动：同 Root、同 Linux boot、新 PID 1（23:01:55），包仍缺席，`dpkg --audit` 为空；新 Main `847` 合法（UID kurad、NNP1、仅 443 所需 cap），工厂 OCD 仍缺席，0 条心跳 | [冷启核对](evidence/r278-cold-absent-check.log) · [Main](evidence/r278-cold-absent-main.log) · [读回](evidence/r278-router-absent-cold.log) · [日志](evidence/r278-router-absent-cold-log.log) |
| 原包保留重装 `dpkg -i` → 重启 Main | 同一 deb，`installed` 同版本，9 文件 SHA 与首次实装逐一相同；**未重新创建 PID**，原 `r278-camel-heartbeat` 配置由新 Main `2174` 读回并自行激活，工厂 OCD 回来，心跳恢复（重启后 6 秒内 6 条），属性集合与创建时一致；策略两族 4 条 MASQUERADE 不变 | [重装](evidence/r278-reinstall-retained.log) · [载荷](evidence/r278-reinstalled-payload-check.log) · [Main](evidence/r278-reinstalled-main.log) · [恢复日志](evidence/r278-router-restored-log.log) · [读回](evidence/r278-router-restored.log) · [策略](evidence/r278-policy-final.log) |

## 脚本错误（均发生在任何客户机变更之前或只影响读回）

八条 rc≠0 记录全部是本轮脚本问题，不是产品行为：`install`（未先把 `vm-install.sh` 送入容器）、`install-2`（首次失败留下的瞬态 HTTP unit 已存在）、`staged-camel`/`staged-camel-2`（`bash -s` 下 `cat` 吃掉了脚本 stdin）、`router-create`（`tee` 把状态行写进了被 `$(...)` 捕获的 stdout）、`router-create-2`（`docker cp` 多参数）、`router-create-3`（实例已由前一次成功创建，再次 POST 返回 500，属预期）、`router-running`（`set -e` 下 `grep -c` 零匹配）。首次成功创建的 POST 返回 200，读回以 `router-created-readback` 为准。[退出码](evidence/r278-exit-codes.tsv) · [预期 500](evidence/r278-router-create-3.log)

## 登记

 purge 后路由器配置留在快照中且重新安装后自动恢复，是预期行为；包缺席期间 Kura 日志只有 `ConfigurationServiceImpl` 为该 PID 建配置的记录，无组件激活，也没有报错级别噪声。`kura-camel` 本地分支比 fork 多 3 个提交（`89b93a3`、`9ec44ad` 等，R18 以来），本轮未改动该仓库也未推送。

## 停机冷读、保护点与空间

R278 正常关机退出 0，三类 VM 列表与建场前一致。从停机容器冷读机器标识、实装 deb、五份快照与九份载荷文件，摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot 逐字节一致；R21 仍为唯一运行 VM。只清理 worktree 的 6 个 `target` 构建目录，目录减少 157,456 KiB，清理窗口宿主可用增加 92,792 KiB；整轮宿主可用从 58,558,896 KiB 变为 57,725,224 KiB，主要为新停机容器、Camel 源码与 31.5 MB 包。[关机](evidence/r278-park.log) · [冷读](evidence/r278-cold-material.log) · [保护点](evidence/r278-protected-after.log) · [清理](evidence/r278-cleanup.tsv) · [宿主前](evidence/r278-host-before) · [宿主后](evidence/r278-host-after)

## 剩余验收

未做 unpacked/half-configured 门禁与 dpkg 中断注入（沿 R210/R253 的各自原件）；未安装依赖 Camel 的 yofc-iot DP 与 Cloud 服务联动的路由。OPC UA、Cloud、Container 的直接 purge/保留重装/包缺席冷启仍是 #3/#12 矩阵的空白格。去敏证据和命令退出码可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/camel-retention-r278/`。
