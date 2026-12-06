# R323 · 六个 sibling 包的已装态直接 purge 中断、同 Root 冷续接与保留重装（Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）

父项 #3（purge 组合、包配对），关联 #12。R270/R271/R278–R281 已做这六个包的首装、直接 purge、包缺席冷启与保留重装，但各自登记“未做 dpkg 中断注入”。本轮在**同一台** Debian 13.7 ARM64 systemd 容器上依次对六个包各做一轮：已装态直接 purge 被中断 → 同 Root 冷启 → 续接 purge → 原包重装。**六轮全部通过。** 完整父项仍 **5/12**。

## 现场与制品

容器 `yofc-sibling-purge-interrupt-r323-20261206`（`0379e8549e6b…`，网络 none、私有 cgroup、无挂载），Root `1048759:13636433`，machine-id `15826e9d…`。本版发行集六组件（Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff1`）先装，再装各自已登记的正式 sibling 包（Triton `7642e95`、yofc-runtime `b48f7ea`、Camel `9ec44ad`、OPC UA `31c6363`、Cloud `6344527`、Container `f5e7571`）。[输入清单](evidence/control/input-pins.tsv) · [安装](evidence/install.log) · [安装后登记表与 Main](evidence/registry-installed.log)

## 每个包的一轮（以 Triton 为例，其余五个日志同名）

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 | 已装、登记表含本包；停 Kura 后记录 7 份原件（快照、加密钥、Agent 四份授权/状态）与全部载荷文件 SHA；Agent APPLIED READY | [日志](evidence/triton-baseline.log) |
| **已装态直接 purge 中断** | 停 Kura；用临时单元独占 `sibling-install-order.lock`；只派发一次 `dpkg --purge`。文件已移除、postrm 等锁超时返回 1：`purge ok half-installed`、`dpkg --audit` 列出本包；登记表不变；原件不变；Agent 仍 READY | [日志](evidence/yofc-runtime-interrupt.log) · [核对](evidence/triton-verify-interrupted.log) |
| **同 Root 冷续接** | 正常 poweroff 退出 0 后启动同一容器：Root inode、machine-id 不变，D-Bus ID 换代；半安装态与登记表原样、原件不变、Agent READY；Kura 照常启动（登记仍在、目录为空） | [日志](evidence/triton-cold-check.log) |
| 续接 | 停 Kura，`dpkg --purge` 退出 0；audit 空；登记表去掉本包；原件不变；重启 Kura 为合法 Main | [续接](evidence/triton-resume.log) · [Main](evidence/triton-resumed-main.log) |
| 保留重装 | 同一 deb `dpkg -i` 退出 0；audit 空；登记表条目集合相同（**重装追加到末尾，顺序与最初不同**）；载荷文件/链接逐一与基线相同；原件不变；合法 Main | [日志](evidence/triton-reinstall.log) · [Main](evidence/triton-final-main.log) |

六个包的 postrm 都是同一份 129 行脚本并引用登记锁，中断方式均为 `postrm-registry-lock-timeout`（未用到“直接杀 dpkg”的备用注入）。[退出码](evidence/exit-codes.tsv) · [终态](evidence/final-state.log)

## 需要说明

- **Root 设备号**：OPC UA 那轮冷启后 `/` 的设备号由 `1048759` 变为 `1048761`（inode `13636433` 与 machine-id 不变），与 R241 记录的容器冷启现象一致；其后两轮又回到 `1048759`。本轮以 inode + machine-id + 容器 ID + 原件摘要判定“同 Root”，设备号变化如实记录。
- **登记表顺序**：重装把 sibling 追加到末尾，六轮之后顺序几经重排、条目集合不变。`sibling-install-order` 是安装顺序记录，顺序变化的影响未在本轮评估（最终态各包均已装、Main 合法）。
- 脚本迭代中产生的 rc≠0（循环条件写反、残留 lock 标记、`xargs` 对目录/符号链接、`;&` 语法、函数未导出）都发生在对应检查之前或仅是检查脚本本身，已改名的 stale 日志保留在工作区现场；上表各步的通过记录均为修正后的独立标签。Triton 的中断记录在 [triton-interrupt-ok.log](evidence/triton-interrupt-ok.log)（当次脚本在中断完成后的状态打印处出错，随后以独立标签完成核对）；Triton 的重装首次 `dpkg -i` 已退出 0 但停在“登记表顺序必须相同”的旧断言，[重装日志](evidence/triton-reinstall.log) 是修正断言后的核对（其余五包的重装日志含 `dpkg -i` 本体）。
- 本轮只做 purge 中断；这些包的 unpacked/half-configured **安装**中断与换版仍未做（Position 的换版见 R252）。

## 停机与保护点

容器正常 poweroff 退出 0；Docker、OrbStack、Parallels 运行清单与建场前一致。[清单](evidence/lists-after) · [容器状态](evidence/park-state.txt) R21 仍常驻。未清理任何目录（现场约 1 GB 在容器可写层，宿主可用 11,133,376 → 10,653,740 KiB）。
