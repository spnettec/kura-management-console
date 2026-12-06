# R360 · 发行集上 Core 的 remove → 冷启 → purge → 冷启 → 重装（按包自带的移除协议）

父项 #3（purge 组合、安装升级卸载、凭据连续性），关联 #12。此前这一格只有标签前的文字记录，原件所在的 `.management-close-20261116` 工作区已不在本机（[R358](../20261116/OPEN-TASKS.md)）。本轮在发行集的 Debian 13.7 ARM64 systemd 容器上，按 Core 的 `prerm`/`postrm` 与 `removal-home.py` 自己规定的顺序走完整条链条。**每一步的退出码都是 0，状态与脚本的设计逐项相符**；两处因我操作顺序不当留下的记录如实保留。不改签收，完整父项仍 **6/12**。

## 现场与顺序

容器 `yofc-core-purge-r360-20261207`，Root `44:14015657`，machine-id `183f231c…`，发行集（Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`）。顺序来自脚本本身：依赖 Core 的包先移除；Core `remove` 时 `prerm` 把用户数据封存到 `/var/lib/kura-retained` 并立下维护围栏；`purge` 要求这道围栏仍在；重装时 `postinst` 结算维护号。

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 | 六包 installed；加密钥 `dbe8ac42…`；`snapshot_0.xml`；无封存目录、无围栏；Agent `APPLIED/READY` | [baseline](evidence/baseline.log) |
| 移除四个依赖包 | 一条 `dpkg --remove` 退出 0，audit 空，四包到 `config-files`。**包脚本把 Kura 停了（退出码 143）且没有重启**；手动启动后四个包缺席下仍是合法 Main | [remove-dependencies](evidence/remove-dependencies.log) · [停止状态](evidence/kura-state-after-dependency-removal.log) · [Main](evidence/main-after-dependency-removal-2.log) |
| **Core `remove`** | 退出 0，`config-files`；`/opt/eclipse/kura*` 消失、`kura.service` not-found、443 关闭；用户数据封存在 `/var/lib/kura-retained`（`addon-data, console, data, encryption, framework, log, packages, systemd, user` 与 `removal-home.json`，132K，快照在其中）；围栏 `/var/lib/kura-key-service/maintenance.json` 为 `MAINTENANCE`/`remove`，操作号 `aa9042f0…` 与封存记录一致；加密钥不变；**Agent `APPLIED/REFUSED`** | [remove-core](evidence/remove-core.log) |
| 冷启 | D-Bus 标识已变；Root 不变；以上各项原样保持 | [cold-removed](evidence/cold-removed.log) |
| **Core `purge`** | 退出 0，包不再登记；封存目录被清除，`/var/lib` 与 `/opt` 下没有任何快照文件；**围栏仍在**（同一操作号）；**加密钥逐字节不变**；Agent 仍 `REFUSED` | [purge-core](evidence/purge-core.log) |
| 冷启 | D-Bus 标识再次变化；Root 不变；状态原样 | [cold-purged](evidence/cold-purged.log) |
| **重装 Core**（同一份发行 deb） | 退出 0；围栏消失；`kura.service` 回到 enabled；加密钥仍逐字节不变（安装器：`Kura encryption key is provisioned privately; existing encrypted data was not reencrypted.`）；启动后合法 Main；**Agent 自动回到 `APPLIED/READY`**，登记与密钥服务的 socket 都在 | [reinstall-core](evidence/reinstall-core.log) · [Main](evidence/main-after-core-reinstall.log) · [Agent](evidence/agent-after-core-reinstall.log) |
| 联合重装四个依赖包 | 第一次在 Kura 运行时执行，`kura-deployment` 的预装脚本拒绝：`Deployment Main maintenance: the installed Main must be inactive before changing Deployment code`（产品规则，见“需要说明”第 2 条）。按安装器的顺序恢复：停 Kura → 续配三个已解包的包 → Main 停止状态下装 Deployment → 退出 0、audit 空 → 启动后合法 Main | [第一次](evidence/reinstall-siblings.first-attempt-main-was-active.log) · [恢复](evidence/recover-siblings-install.log) · [Main](evidence/main-after-siblings.log) |
| purge 之后的身份 | `admin/admin` 登录 200 且 `passwordChangeNeeded: true`——控制台身份回到出厂默认；新出现一份 `snapshot_0.xml`，内容与本场景未改动过的初始快照相同（基线的快照同样是初始快照，所以摘要相同，不能读成“恢复了”） | [identity-after](evidence/identity-after.log) |
| 终态 | 六包 installed、audit 空；Root 与 machine-id 不变；加密钥 `dbe8ac42…` 不变；登记表为 `management-ui,networking,wires,deployment`（重装顺序与首装不同） | [final-state](evidence/final-state.log) |

来宾里拷出的原件：[evidence/guest](evidence/guest)（基线摘要、两次冷启前后的 D-Bus 标识、各步 dpkg/apt 日志、Agent 状态 JSON）。[退出码](evidence/exit-codes.tsv)27 条。

## 这说明什么

- **purge 的语义是清楚的**：Kura 的用户数据（快照、部署包、控制台用户库）全部清除，控制台回到 `admin/admin` 首登；**AES 凭据文件刻意保留**，所以之前用它加密过的东西仍然解得开。这和 `postrm` 头部的注释一致。
- **凭据连续性**：加密钥在 remove、purge、两次冷启、重装之后逐字节不变；重装后的 Kura 以它启动为合法 Main。
- **Agent 与 Core 的关系**：Agent 全程保持 `APPLIED`；Core 不在时就绪状态是 `REFUSED`，Core 重装后**自动**回到 `READY`，不需要重新授权，登记 socket 与密钥服务也都在。
- **围栏的生命周期**：`remove` 时立起，purge 不碰它，重装的 `postinst` 把它结算掉；在它存在期间 `kura.service` 的断言不允许 Kura 启动。

## 需要说明

- **与 11-26 标签前那几轮的差别**：那几轮在“已发布代 / 暂存恢复输入”的现场上做，核了围栏与发布代记录跨 purge 的保全和 HMAC 配对。本轮是**普通路径**：没有暂存恢复输入、没有已发布代，围栏只维护到重装为止。两者的共同点是同一条包脚本链；发布代那条路径本轮没有做，原件也不在本机。
- **两条产品规则在本轮里各生效了一次**：(1) 移除 sibling 包会停掉 Kura 且不自动重启；(2) 改 Deployment 代码要求 Main 处于停止状态。两条都不是缺陷；它们各自被我的驱动撞上一次，记录保留。
- 没有做：`remove` 之后不 purge 直接重装（封存数据回填）的路径；Core 的安装中断与 unpacked；purge 后再冷启多次的行为（只做了两次）。
- “冷启”是容器重启（PID 1 换代，宿主 boot ID 不变）。

## 如实登记

2 条非 0 退出码都是我的驱动假设错了：`main-after-dependency-removal`（以为移除依赖包后 Kura 还在运行）、`reinstall-siblings`（在 Kura 运行时装 Deployment，被预装脚本拒绝）。两处都已按产品规定的做法重做并取代，原记录保留。中途驱动续跑两次，均为整份手写。

## 环境

只建了一个容器，结束时删除。运行中的容器、OrbStack 虚拟机、Parallels 虚拟机与建场前逐一相同（[记录](evidence/container-removed.log)）。
