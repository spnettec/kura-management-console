# R325 · 六个 sibling 包的同 Root 原位换版（同提交后继包）与换版后冷启（Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）

父项 #3（安装/升级/卸载、包配对），关联 #12。承接 R323/R324 同一容器。为六个包各从**同一登记提交**以新限定符正式构建后继包（`-Dpackage.revision=325`，各包沿用自己场景的离线 Maven 配方），在已装原包的现场原位 `dpkg -i` 换版，再做一次冷启。**六轮全部通过。** 完整父项仍 **5/12**。

## 后继包

| 包 | 原包 | 后继包 | 提交 |
| --- | --- | --- | --- |
| kura-triton | `2.0.0~git20261204142426.7642e95-271` | `2.0.0~git20261206003342.7642e95-325` | `7642e95` |
| kura-yofc-runtime | `1.0.0~git20261204141751.b48f7ea-270` | `1.0.0~git20261206003351.b48f7ea-325` | `b48f7ea` |
| kura-camel | `1.0.0+api2~git20261204225252.9ec44ad-278` | `1.0.0+api2~git20261206003407.9ec44ad-325` | `9ec44ad` |
| kura-opcua | `2.0.0+api2~git20261204231521.31c6363-279` | `2.0.0+api2~git20261206003414.31c6363-325` | `31c6363` |
| kura-cloud | `3.0.0+api2~git20261204232134.6344527-280` | `3.0.0+api2~git20261206003419.6344527-325` | `6344527` |
| kura-container | `3.0.0~git20261204232518.f5e7571-281` | `3.0.0~git20261206003429.f5e7571-325` | `f5e7571` |

构建记录、提交与摘要：[构建脚本](evidence/control/build.sh) · `build-kura-<包>-{revision,qualifier,sha256,log}`（如 [Camel](evidence/build-kura-camel.log)）。每个后继版本经 `dpkg --compare-versions` 确认高于已装版本。

## 每个包的一轮

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 | 已装原包；后继包 SHA 核对；停 Kura 后记录载荷路径/哈希、登记表、快照与 Agent 授权原件 | [日志](evidence/camel-baseline.log) |
| **原位换版** | 停 Kura，`dpkg -i` 后继包：`Unpacking … over (原版本)` → `Setting up …` → addon 安装完成 → Core trigger 受理；退出 0。状态为新版本 `install ok installed`、audit 空、登记表条目集合不变；**载荷路径与链接完全相同**，仅 JAR 字节不同（构建时间戳；非 JAR 文件逐一相同：triton 3/4、yofc-runtime 4/4、camel 5/9、opcua 8/9、cloud 4/12、container 3/5 字节相同，差异项全部是 `.jar`）；快照与 Agent 原件不变；重启 Kura 后 Agent READY | [日志](evidence/camel-upgrade.log) · [Main](evidence/camel-upgraded-main.log) |
| 换版后冷启 | 六个包全部换版后 poweroff 退出 0 再启动：同 Root `1048759:13636433`、machine-id 不变，六个新版本均 `installed`、audit 空、原件不变；启动器最近一次启动 **无 `deferring`**；合法 Main | [终态](evidence/cold-final-state.log) · [启动器](evidence/cold-boot-launcher.log) · [Main](evidence/cold-final-main.log) |

[退出码](evidence/exit-codes.tsv)（32 条全 0） · [停机](evidence/park-state.txt) · [清单](evidence/lists-after)

## 边界

- 后继包与原包**源码相同**，只验证了“同提交换版”的包管理路径（版本比较、原位升级、载荷/登记/配置连续、冷启）；没有源码变化带来的行为差异可核。
- 没有做降级回退与换版中断（R324 做的是首装中断）。
- 现场里没有任何包级业务配置（Camel 路由、Cloud 栈等），配置连续性只核到 Kura 快照与 Agent 授权原件。
- 容器日志按内核 boot 归档，`journalctl -b` 覆盖容器整个生命周期；判定“本次启动”须按时间或尾部行数取。

R21 仍常驻，容器停机。
