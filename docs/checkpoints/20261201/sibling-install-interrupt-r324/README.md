# R324 · 六个 sibling 包的安装中断（half-configured）、同 Root 冷启时的 Core 准入推迟与续配（Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）

父项 #3（purge/安装组合、unpacked/half-configured 门禁），关联 #12。承接 R323（同一容器，purge 中断已通过）。对同六个包依次各做一轮：先干净 purge，再让 `dpkg -i` 在 postinst 阶段被中断 → 同 Root 冷启 → `dpkg --configure` 续配。**六轮全部通过**；并取得 Core 启动器对“未配置 sibling”推迟加载 bundle 的直接日志。完整父项仍 **5/12**。

## 每个包的一轮（日志以包名开头）

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 干净 purge | 停 Kura 后 `dpkg --purge` 退出 0，audit 空；重启 Kura，Agent READY | [日志](evidence/camel-install-purge-clean.log) |
| **安装中断** | 停 Kura；临时单元独占 `sibling-install-order.lock`；`dpkg -i` 解包并进入 postinst，postinst 等锁超时返回 1 → **`install ok half-configured`**（dpkg 退出 1）。文件已在盘上且与配置完成后的包逐一相同；**登记表无本包**；`dpkg --audit` 列出本包 | [中断](evidence/camel-install-interrupt.log) · [核对](evidence/camel-install-verify.log) |
| **同 Root 冷启** | poweroff 退出 0 后启动同一容器（Root `1048759:13636433`、machine-id 不变，D-Bus ID 换代）：仍为 half-configured、登记表无本包、载荷不变、Agent READY；Kura 正常启动为合法 Main；启动器日志 **`Debian sibling '<name>' is not configured; deferring its bundles`** | [核对](evidence/camel-install-cold-check.log) · [Main](evidence/camel-install-cold-main.log) |
| 续配 | 停 Kura，`dpkg --configure` 退出 0；`install ok installed`、audit 空、登记表重新含本包；载荷与基线逐一相同；重启 Kura，Agent READY、合法 Main | [续配](evidence/camel-install-resume.log) · [Main](evidence/camel-install-resumed-main.log) |

六个包各 7 个标签、42 条退出码全 0。[退出码](evidence/exit-codes.tsv) · [终态](evidence/install-final-state.log)

## 边界与说明

- **门禁证据的层级**：本轮直接证据是启动器日志的“deferring its bundles”与登记表缺席；没有在 OSGi 运行时逐 bundle 核对“未配置包的类确实不可见”（R278–R281 的组件工厂核对沿各自原件）。
- **中断点**：postinst 的登记锁等待超时，状态为 half-configured；没有做“解包后、postinst 前被杀”的 `unpacked` 状态。
- 未做：这些包的换版（Position 的换版见 R252）。
- 脚本迭代：首轮在 `dpkg --configure` 之后紧跟的检查对 Camel/OPC UA/Cloud 失败一次（configure 已退出 0，随后以干净重跑的完整一轮为准，首轮日志留在现场 `r324-first-*`）；`docker exec -i` 在非交互 stdin 下偶发返回 1（输出完整），`main.sh` 核对改用不带 `-i` 的 exec。重跑后的六轮均以同一份脚本一次完成。

## 停机与保护点

容器正常 poweroff 退出 0；Docker 与 OrbStack 运行清单与建场前一致。[清单](evidence/install-lists-after) · [状态](evidence/install-park-state.txt) R21 仍常驻。
