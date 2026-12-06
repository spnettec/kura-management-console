# R364 · 发行集上另外六个 sibling 包的换版中断（Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）

父项 #3（purge 组合、安装升级卸载）。与 [R363](../component-upgrade-interrupt-r363/README.md) 同一套做法，补齐剩下六个包；两轮合起来，十一个 sibling 类包的换版中断在发行集上都有了证据。**六个包各走完一整圈，每一步退出 0**；没有发现产品缺陷。不改签收，完整父项仍 **6/12**。

## 现场与做法

容器 `yofc-sibling-upgrade-interrupt-r364-20261207`，Root `44:14059602`，发行集六包 + 六个 sibling 包（Triton `7642e95`、yofc-runtime `b48f7ea`、Camel `9ec44ad`、OPC UA `31c6363`、Cloud `6344527`、Container `f5e7571`，即 R270/R271/R278–R281 用的那几份正式包；登记表 `networking,management-ui,deployment,wires,triton,yofc-runtime,camel,opcua,cloud,container`）。后继包沿用 R325 留存的 `…-325`（SHA-256 与当时的记录一致）。一圈的步骤与 R363 相同：停 Kura → 临时单元独占登记锁 → `dpkg -i` 后继包 → addon 安装脚本等锁超时、dpkg 以 1 退出 → 放锁 → 同 Root 冷启 → `dpkg --configure` → `dpkg -i` 发行包降回。六个包都做完后再冷启一次。

## 每个包的结果

| 包（登记名） | 发行版 → 后继版 | 中断后 | 冷启后（当前这次 Main 启动） | 续配 | 降回发行版 |
| --- | --- | --- | --- | --- | --- |
| Triton（`triton`） | `…7642e95-271` → `…7642e95-325` | `half-configured`，后继版；盘上 4 文件 1 链接；audit 4 行 | 状态、载荷、audit 原样；启动器推迟行 1；合法 Main | 退出 0，登记表不变，载荷与中断时相同，推迟行 0 | 退出 0，载荷与本轮开始时逐字节相同 |
| yofc-runtime | `…b48f7ea-270` → `…b48f7ea-325` | 同上；4 文件 1 链接 | 同上 | 同上 | 同上 |
| Camel | `…9ec44ad-278` → `…9ec44ad-325` | 同上；9 文件 1 链接 | 同上 | 同上 | 同上 |
| OPC UA | `…31c6363-279` → `…31c6363-325` | 同上；9 文件 1 链接 | 同上 | 同上 | 同上 |
| Cloud | `…6344527-280` → `…6344527-325` | 同上；12 文件 1 链接 | 同上 | 同上 | 同上 |
| Container | `…f5e7571-281` → `…f5e7571-325` | 同上；5 文件 1 链接 | 同上 | 同上 | 同上 |

取证：[Triton](evidence/triton-interrupt.log) · [yofc-runtime](evidence/yofc-runtime-interrupt.log) · [Camel](evidence/camel-interrupt.log) · [OPC UA](evidence/opcua-interrupt.log) · [Cloud](evidence/cloud-interrupt.log) · [Container](evidence/container-interrupt.log)，冷启后 [例](evidence/triton-cold-check.log)，续配 [例](evidence/triton-configure.log)，降级 [例](evidence/triton-downgrade.log)。终态：[final](evidence/final.log)（六包都在发行版、audit 空、登记表与本轮开始时相同、当前启动 0 行推迟、Agent READY）· [Main](evidence/final-main.log)。来宾原件：[evidence/guest](evidence/guest)。[退出码](evidence/exit-codes.tsv)71 条，69 条为 0。

与 R363 一样贯穿不变：**登记表**（每包始终恰好一行）、**快照、加密钥与 Agent 的登记文件**、**Agent**（一直 `APPLIED/READY`）。

## 这说明什么

- 换版被打断在 postinst 时的落点、冷启后的稳定性、续配的幂等、降回发行版的逐字节一致，对十一个 sibling 类包都成立；没有哪个包需要特殊处理。
- 后继包与原包源码相同，只验证包管理路径，没有源码变化带来的行为差异可核；没有做各包的业务回读。
- yofc-runtime 的后继包与发行包的载荷**逐字节相同**（它装的第三方库没有重新构建），其余五个包的后继载荷与发行载荷不同（jar 的构建时间戳）。这不影响本轮要验的东西：中断时盘上就是那次解包的文件，续配后不再变。

## 如实登记

- 两条非 0 退出码都是我换场景时漏改脚本里的目录名：`stage.py` 与 `main.sh` 仍写着上一个场景的来宾目录。之后一次续跑因重复标签被取证脚本拒绝。四次驱动都留档（[driver-attempts](evidence/driver-attempts)），安装只做了一次。

## 未做

Core 的安装中断与 purge 中断、发布代路径。容器用后删除，其余环境不变。完整 **6/12**。
