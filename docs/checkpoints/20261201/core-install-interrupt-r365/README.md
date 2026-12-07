# R365 · 发行集上 Core 的首装在 postinst 进行中被整组杀掉（到 `PREPARED` 那一行）：冷启后续配通过

父项 #3（purge 组合、安装升级卸载），关联 #12。R362 做的是升级停在解包之后；本轮做**全新安装**的 postinst 进行到一半被杀：在安装器自己的日志里刚出现 `PREPARED install` 的那一刻，把整个安装进程组（dpkg、postinst 和它的子进程）一起 SIGKILL。**杀掉之后包是 `install ok half-configured`，冷启后原样，`dpkg --configure` 从断点接着走完，随后的安装器步骤与冷启都通过。** 不改签收，完整父项仍 **6/12**。

## 做法与结果

容器 `yofc-core-install-interrupt-r365-20261207`，Root `44:14075265`，machine-id 是放进去的那一个（文件摘要 `5855a708…`）。安装器的前半段照常（依赖、下载校验、装 Agent 包），然后 Core 的 `dpkg -i` 放进一个临时单元 `r365-core-install` 里跑；来宾脚本盯着 `/var/log/kura_core_install_*.log`，一到 `PREPARED install` 就 `systemctl kill --kill-who=all --signal=KILL`。

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 杀掉 | 单元 `Result=signal`、`ExecMainCode=2`；安装器日志停在 `PREPARED install`（第 33 行）；包 `iF half-configured`，`dpkg --audit` 点名它；围栏 `MAINTENANCE`/`install` 立着；`kura.service` enabled 但 inactive，单元断言两行（围栏不得存在、加密钥必须存在）；密钥恢复服务未起；Agent 包已装但未启用、未初始化；没有残留的 dpkg 进程 | [install-a](evidence/install-a.log) · [state-killed](evidence/state-killed.log) |
| 冷启 | D-Bus 标识已变；以上逐项原样；**Kura 没有起来**：`AssertResult=no`，MainPID 0；audit 仍点名 kura-core，没有任何东西替操作者续配 | [state-cold](evidence/state-cold.log) |
| **`dpkg --configure kura-core`** | 退出 0，`Finished. KURA has been installed to /opt/eclipse/kura.`；续配写的是新的一份安装器日志（postinst 按它启动的那一分钟命名），里面是 `READY install` ×3；围栏消失，`kura.service` enabled，密钥服务 socket 与恢复服务 active | [install-b](evidence/install-b.log)（续配那一步）· [install-b-3](evidence/install-b-3.log)（续配后的核对与之后） |
| 安装器余下的步骤 | 四个依赖包、载荷比对、`initialize` 与两项授权、启用 Agent、启动 Kura——都按原安装器脚本走完 | [install-b-3](evidence/install-b-3.log) |
| 终态 | 六包 installed、audit 空、围栏不在、登记表为安装器顺序 `networking,management-ui,deployment,wires`；合法 Main；Agent `APPLIED/READY` | [final-state](evidence/final-state.log) · [Main](evidence/installed-main.log) · [Agent](evidence/agent-status.log) |
| 再冷启 | 合法 Main；Agent `APPLIED/READY` | [Main](evidence/main-after-cold.log) · [Agent](evidence/agent-after-cold.log) |

来宾里拷出的原件：[evidence/guest](evidence/guest)（杀掉那一刻的安装器日志、三次的安装器日志、dpkg 日志、两次 D-Bus 标识、Agent 状态）。[退出码](evidence/exit-codes.tsv)18 条，16 条为 0。

## 这说明什么

- **postinst 是可续的**：它自己按阶段记账（`INSTALLER` → `PREPARED` → `READY`），被杀在 `PREPARED` 之后，续配时不再重跑安装器，直接从断点把后面的阶段做完。
- **断点期间是安全的**：围栏把 Kura 拦在门外，冷启也不会把它拉起来；Agent 这时还没初始化，不会对着半装的 Core 做任何事。
- 与 R362 合起来，Core 的“进行到一半被打断”有了两种实证：升级停在解包后（R362）、首装停在配置中（本轮）。两种都是包自己的机制在兜底，不需要人工修。

## 如实登记

- 两条非 0 退出码都是我的脚本问题：续配那一步成功之后，脚本接着去 `/tmp/e2e/debs` 找 deb，而容器的 `/tmp` 是 tmpfs，冷启后下载的包已经不在了；第二次续跑把“续配的日志”认成杀掉时的那一份（postinst 每次启动按分钟新建日志）。都重做取代，原记录保留。续配只执行了一次（`install-b.log` 里那一次）。
- 因此分了五段驱动（[driver-attempts](evidence/driver-attempts)），容器只建了一次、Core 只装了一次。
- 杀在 `PREPARED` 是因为安装器阶段之间的窗口很短，这一行是能稳定盯住的最后一个阶段标记；没有试更早的阶段（`INSTALLER` 进行中）。

## 未做

Core 的 purge 中断、发布代/暂存恢复输入那条路径（标签前原件不在本机）；在更早的阶段（安装器步骤进行中）被杀。容器用后删除，其余环境不变。完整 **6/12**。
