# R356 · Artemis 在发行集上的换版、安装中断、unpacked 跨冷启、续配与原位降级

父项 #3（安装升级卸载、unpacked 与 half-configured 门禁），关联 #12。R353–R355 把 GWT、Deployment、Wires、Position 的各格补到了发行集上；本轮对 Artemis 补上它在发行集上还缺的三样：**换版**、**安装中断**、**unpacked**，并以**原位降级**收尾。**全部通过。** 完整父项仍 **6/12**。

本检查点以第二次完整运行（`…r356e`，40 条退出码全 0）的记录为准；第一次运行（`…r356`，41 条退出码全 0）结果相同，记录保留在 [first-run](first-run)。重跑的原因见“需要说明”第 2 条。

## 现场与制品

容器 `yofc-component-artemis-r356e-20261207`，Root `44:13997560`。发行集与 R353 相同（Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`），另装 Artemis。

| 包 | 提交 | 原包（发行） | 后继包 | SHA-256 前 8 位 |
| --- | --- | --- | --- | --- |
| Artemis | `29af8b9`（仓库 HEAD，无标签） | `1.0.0~git20261128175722.29af8b9-1`，R296 用的同一份 | `1.0.0~git20261206175730.29af8b9-356` | `24c2b9c5` |

后继包在分离工作树里离线构建（三个 bundle 实际编译，[构建日志](first-run/build-kura-artemis-offline.log)），`dpkg --compare-versions` 确认高于已装版本，工作树随后删除。Artemis 的 postinst 与另外四个组件包一样不直接提登记锁，而是调用包内的 addon 安装脚本，经 `sibling_registry.sh` 以 `flock -x -w 30` 等锁（[记录](evidence/addon-install-scripts.log)）。

## 每一轮

| 轮次 | 结果 |
| --- | --- |
| 安装中断 | 持登记锁 `dpkg -i`：postinst 等锁超时返回 1，`install ok half-configured`；文件已在盘上且与配置完成后的包逐项相同；登记表无本包；audit 4 行；原件不变。Kura 启动，启动器推迟其 bundle |
| 冷启 | 仍为 half-configured，载荷不变，启动器推迟，合法 Main；D-Bus 标识已变 |
| 续配 | `dpkg --configure` 退出 0，登记表恢复，合法 Main |
| 只解包 | `install ok unpacked`；文件逐项相同；登记表无本包；Kura 启动并推迟 |
| 冷启 | 仍为 unpacked，盘上文件不变，合法 Main；D-Bus 标识已变 |
| 续配 | 退出 0，登记表与轮前相同，合法 Main |
| 原位降级 | 先装后继包，再 `dpkg -i` 原包：`warning: downgrading kura-artemis (…-356) to (…-1)`，退出 0；回到发行版本，载荷与原包相同，合法 Main |
| **换版** | 停 Kura 后 `dpkg -i` 后继包：`Unpacking … over (…-1)`，退出 0；版本升高、audit 空、登记表不变；载荷路径与链接完全相同（10 个文件、1 个链接），字节相同的 7 个，不同的 3 个都是 jar；原件不变；启动器没有推迟；升级后合法 Main |
| 换版后冷启 | 新版本 `installed`、audit 空、登记表不变、原件不变、载荷与升级后那一刻逐项相同、合法 Main |

最终状态：Artemis 停在后继版本 `…-356`（换版是最后一轮），其余六个包在发行版本，Root 与 machine-id 不变，快照自安装以来未变（[终态](evidence/final-state.log)）。

[退出码](evidence/exit-codes.tsv) · [来宾内的清单](evidence/guest) · 控制脚本在 [control](control)

## 需要说明

- **两轮里的“启动器推迟”日志不是按启动归属的。** 本轮与 R355 一样用 `journalctl -b` 取启动器日志；在这些容器里它返回的是容器整个生命期的记录（宿主 boot ID 不变），所以“冷启后仍在推迟”这句话的日志依据不成立。成立的是状态依据：包状态跨冷启未变、Kura 在新启动里重新起来、按启动器代码未配置的包必然被跳过。按启动实例归属的日志证据另做了一轮（[R357](../launcher-boot-scope-r357/README.md)），Artemis 在内。
- **为什么要重跑。** 第一次运行在“换版后冷启”的检查里用宽口径数到 4 行"is not configured"，而我当时没有把原始日志行拷出来就删了容器。为此先在三个诊断现场里排除了“升级导致 Artemis 的 bundle 被推迟”（升级加冷启后一行都没有），再按原顺序完整重跑并抓出原始行：那 4 行的时间都在换版**之前**“只解包”那一段，正是上一条说的生命期日志造成的错觉。诊断现场（`r356b`、`r356c`、`r356d`）用后即删，记录不进本检查点。
- 后继包与原包源码相同，只验证包管理路径；没有业务回读（未起 MQTT 接收器），没有做换版中断和单独的降级后冷启。
- 容器冷启指 PID 1 换代，宿主 boot ID 不变。

## 环境

两次运行和三个诊断现场各建一个容器，全部在结束时删除。运行中的容器、OrbStack 虚拟机、Parallels 虚拟机与建场前逐一相同（[差异](evidence/diff-docker-sorted.txt)为 0 行）。
