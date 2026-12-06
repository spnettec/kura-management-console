# R363 · 发行集上五个组件包的换版中断（postinst 等登记锁超时）→ 半配置态冷启 → 续配 → 降回发行版

父项 #3（purge 组合、安装升级卸载）。组件包的首装中断（R355、R356）、unpacked（R333、R355、R356）、换版与降级（R354、R356）都有发行集证据，**换版被打断**这一格此前没有任何一轮做过——R354、R356 的说明里写的是“没有做换版中断”，而 R356 的台账小结把它写成了已覆盖（见下方更正）。本轮补 GWT、Wires、Position、Artemis、Deployment 五个包。**五个包各走完一整圈，每一步退出 0**；没有发现产品缺陷。不改签收，完整父项仍 **6/12**。

## 现场与做法

容器 `yofc-component-upgrade-interrupt-r363-20261207`，Root `44:14050962`，发行集六包 + Position `9a6c0ea` + Artemis `29af8b9`（八个包，登记表 `networking,management-ui,deployment,wires,position,artemis`）。后继包沿用已留存的两批：GWT/Wires/Position/Deployment 为 R354 从发行提交构建的 `…-354`，Artemis 为 R356 的 `…-356`（SHA-256 与当时的记录一致）。对每个包：

1. 停 Kura；让一个临时单元独占登记锁 `sibling-install-order.lock`；`dpkg -i 后继包`。
2. dpkg 解包新版本、进入 postinst，addon 安装脚本等锁超时 → `Kura … addon installation failed.`，dpkg 以 1 退出，包停在 **`install ok half-configured`，版本已是后继版**。随后放开锁。
3. 同 Root 冷启一次。
4. `dpkg --configure`，启动 Kura，确认这次启动里没有推迟行。
5. 停 Kura，`dpkg -i 发行包` 降回原版本（`dpkg: warning: downgrading …`），启动 Kura。

五个包都做完后再冷启一次核对终态。

## 每个包的结果

| 包（登记名） | 发行版 → 后继版 | 中断后 | 冷启后（当前这次 Main 启动） | 续配 | 降回发行版 |
| --- | --- | --- | --- | --- | --- |
| GWT（`management-ui`） | `…e03c807-1` → `…e03c807-354` | `half-configured`，后继版；盘上 9 文件 1 链接；audit 4 行 | 包状态、载荷、audit 原样；启动器推迟行 1 行；合法 Main | 退出 0，登记表不变，载荷与中断时相同，推迟行 0 | 退出 0，载荷与本轮开始时逐字节相同 |
| Wires（`wires`） | `…36b6aff-1` → `…36b6aff-354` | 同上；16 文件 1 链接 | 同上 | 同上 | 同上 |
| Position（`position`） | `…9a6c0ea-1` → `…9a6c0ea-354` | 同上；7 文件 1 链接 | 同上 | 同上 | 同上 |
| Artemis（`artemis`） | `…29af8b9-1` → `…29af8b9-356` | 同上；10 文件 1 链接 | 同上 | 同上 | 同上 |
| Deployment（`deployment`） | `…a893fa5-1` → `…a893fa5-354` | 同上；11 文件 1 链接 | 包状态、载荷、audit 原样；**Main 被生成器断言 `AssertPathExists=!/` 拦住**：`enabled、inactive`，MainPID/ControlPID/NRestarts 都是 0 | 同上（续配后断言消失） | 同上 |

每一步的取证：[GWT](evidence/management-ui-interrupt.log) · [Wires](evidence/wires-interrupt.log) · [Position](evidence/position-interrupt.log) · [Artemis](evidence/artemis-interrupt.log) · [Deployment](evidence/deployment-interrupt.log)，冷启后 [GWT](evidence/management-ui-cold-check.log) · [Deployment](evidence/deployment-cold-check.log) · [门禁下的 Main](evidence/deployment-cold-main.log)，续配 [例](evidence/management-ui-configure.log)，降级 [例](evidence/management-ui-downgrade.log)。终态：[final](evidence/final.log)（五包都在发行版、audit 空、登记表与本轮开始时相同、当前启动 0 行推迟、Agent READY）· [Main](evidence/final-main.log)。来宾原件：[evidence/guest](evidence/guest)（每包的载荷摘要、登记表副本、D-Bus 标识、dpkg 输出、Agent 状态 JSON）。[退出码](evidence/exit-codes.tsv)61 条，60 条为 0。

贯穿全程不变的三样：**登记表**（每包始终恰好一行，续配不会追加第二行）、**快照、加密钥与 Agent 的登记文件**（每步比对）、**Agent**（一直 `APPLIED/READY`，包括 Deployment 把 Main 拦住的那次冷启）。

## 这说明什么

- **升级被打断在 postinst 时，系统落在“新版本已解包、尚未配置”的状态**，与首装中断的差别只是盘上原本就有这个包。这个状态跨冷启是稳定的：启动器按 dpkg 状态判定“未配置”并推迟该包的 bundle（Deployment 则直接拦住 Main），不会加载半配置的代码。
- **续配是幂等且干净的**：登记表不重复、载荷不再变化、audit 清空。
- **降回发行版是把原包再装一次**，载荷与本轮开始时逐字节相同。

## 更正一处台账表述

R356 的小结里有一句“换版中断与安装中断为 R324/R333 同批六个包”，其中“换版中断”不成立：R324 是安装中断、R333 是 unpacked，换版中断当时对任何包都没有做过（R354、R356 自己的说明写的是“没有做”）。审计表把这一格只列在 Artemis 名下也不完整——GWT、Wires、Position 同样缺。本轮补齐这五个；另外六个 sibling 包（Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）另开一轮（R364）。

## 如实登记

- 唯一的非 0 退出码（`installed-main`，127）是我没有先把 `main.sh` 拷进容器；之后两次续跑因重复使用标签被取证脚本拒绝（它拒绝覆盖已有记录），也各留下一条。四次驱动都留档（[driver-attempts](evidence/driver-attempts)），安装只做了一次。
- 后继包与原包源码相同，只验证包管理路径，没有源码变化带来的行为差异可核；没有做各包的业务回读。
- 本轮的身份文件用了 32 位十六进制，容器的 machine-id 这次是我放进去的那个（文件摘要 `65bcb78f…`）。

## 未做

Core 的安装中断与 purge 中断、发布代路径、另外六个 sibling 包的换版中断（R364）。容器用后删除，其余环境不变。完整 **6/12**。
