# R390 · R380 第二次运行里那次“Kura 自己重启”：是驱动自己的冷启；按原顺序复现 24 轮，Kura 一次都没有重启

你 12-08 第二批决定第 6 项：“R380 第二次运行里 Kura 自己重启过一次——要追。”R380 的记录是：第二次运行里 Kura 在 13:47:28 开始了一个新的 Equinox 容器、`kura.log` 里没有关停日志，在基线防火墙更新之后 12 秒、veth 出现的那一刻；第三、四次运行对调顺序并加了 InvocationID 读数，没有再出现，**没有解释**。本轮两件事：(1) 回头核对那次运行的原始记录；(2) 在发行集上按同一顺序复现。原件与核对在 [evidence-container-starts.txt](evidence-container-starts.txt)、[first-scene](first-scene)、[second-scene](second-scene)（`python3 -B verify.py` 退出 0）。没有改产品。

## 结论一：13:47:28 的新容器是驱动自己的冷启，不是 Kura 自己重启

- R380 第二次运行的步骤顺序（[exit-codes.tsv](../firewall-disposition-r380/evidence/scene-attempt-2-adopt-receipt-refused-by-the-worker/exit-codes.tsv) 与[驱动](../firewall-disposition-r380/control/run.sh) 第 64–70 行）是：`channel-install-boot`（veth 出现）→ `putfw baseline`（13:47:16）→ **`foreign-pending-1`（写下 pending.json，文件时间 13:47）→ `cold_paired`（整机冷启）** → `main-closed-a`……新容器 13:47:28 正是这一次冷启之后的启动。当时没有 InvocationID 读数，所以只看到“新容器”。
- **“没有关停日志”在这个产品里是冷启的常态**，不是异常退出的证据：[R387](../agent-head-r387/README.md) 全程通过的 `kura.log` 里 5 次启动有 4 次前面没有 `Framework stop` 行——两次冷启、一次包维护的停起都是；本轮第二次场景自己的冷启（[second-scene/evidence/kura.log](second-scene/evidence/kura.log)）同样没有。只有 purge 前那次 `systemctl stop` 留下了 5 行关停日志。
- 把 R380 第二次运行的 9 次启动逐个对上驱动的动作（[evidence-container-starts.txt](evidence-container-starts.txt)）：13:47:28、13:49:22、13:50:20、13:52:38、13:53:53 五次“没有关停日志”的启动，前面分别是 `foreign-pending-1`、`foreign-pending-2`、`abandon-restore` 之后、`foreign-scope` 之后、`final-2` 之后的冷启；13:50:45、13:53:02、13:53:28 三次前面有完整的关停日志，是包维护（`netup`）与后几次冷启的停。**没有哪一次新容器找不到驱动这一侧的原因**。
- 所以 R380 记录里的“在基线防火墙更新之后 12 秒、veth 出现的那一刻”是把驱动自己的冷启记到了产品头上：更新之后驱动先种下别的启动的恢复记录，再冷启。R380 的 README 已加更正。

## 结论二：按原顺序复现 24 轮，Kura 一次都没有重启

发行集六包（Core `1a23894`、Networking `3b40be2`、Agent `23508ca`、GWT、Deployment、Wires），全新容器，各做一轮：

| 场景 | 做法 | 结果 |
| --- | --- | --- |
| 第一次（[first-scene](first-scene)） | 安装启动后 8 轮：通用配置 REST 加一条 `udp/<端口> from 192.0.2.0/24` 的防火墙行（PUT 200、0.2–0.4 秒，内核规则 3 秒内生效）→ 等 12、6、3、20 秒（各两轮）→ veth 对出现、对端（另一命名空间里的 192.0.2.2）探测 22/443/9443 与 ICMP → 撤掉 → 删掉那一行 | 16 次 PUT 全部 APPLIED；8 次 veth 出现 **Kura 都没有重启**；10 次读数的 InvocationID 相同、`NRestarts=0`；Kura 的 cgroup 峰值 1.17 GB、容器 OOM 计数 0；首尾两次读数 PASS |
| 第二次（[second-scene](second-scene)） | **先冷启一次**（R380 第二次运行在更新之前有过冷启），再 16 轮、两种顺序交替：更新 → 12 秒 → veth；veth 常驻 → 12 秒 → 更新。每一步多读容器一级的内存计数，并记下 JVM 的命令行 | 16 次 PUT 全部 APPLIED；8 次 veth（带探测）+ 8 次常驻 veth **Kura 都没有重启**；冷启后的 30 次读数 InvocationID 全部相同、`NRestarts=0`；容器的 `oom_kill` 始终 0；没有 JVM 的错误文件或堆转储；首尾与探测后的读数 PASS |

JVM 的设置（[jvm-args](second-scene/evidence/jvm-args.log)）：`-Xms256m -Xmx1024m -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=log/kura-heapdump.hprof -XX:ErrorFile=log/kura-error.log`——堆内存不够会留堆转储，JVM 崩溃会留 `kura-error.log`；本版运行期这两个文件都不存在。

**另做了一次诊断性的压力探测**（不是对 R380 那次的推断，如实标明是合成压力）：在容器里放一个 900 MB、被排除在 OOM 选择之外（`OOMScoreAdjust=-1000`）的占位进程，把容器（上限 1900 MiB）顶到极限，再做“更新 → 12 秒 → veth”。容器碰到上限 338 次（内核回收），**没有发生 OOM kill**，Kura 照常（`oom_kill 0`、InvocationID 不变）。也就是说在这套内存设置下，即便容器满负荷，这个顺序也不会把 Kura 杀掉。

## 如实登记

- 两轮里各有一次驱动自己的错，都不在网关里：第一次的身份锚点一行多了一个引号（`identity-anchor` 退出 2，`identity-anchor-2` 重做通过）；第二次的 `putfw hog-remove` 误写成了 `record putfw …`（`putfw` 退出 127），之后的收尾用 `run2.sh` 续完。两次的记录步骤分别是 45 个（44 个 0）与 103 个（102 个 0）。
- 第二次场景的容器名多了一个字母（`yofc-kura-restart-r390bb-20261208`，脚本替换时的叠加），主机名与标签一致、安装与退场核对都通过，不影响任何读数。
- 容器里的 journal 不带 systemd 自己的单元行，所以“是否被 systemd 重启”以 `NRestarts` 与 InvocationID 为准。
- 复现只覆盖 OrbStack 容器（上限 1900 MiB、1.5 CPU）；R380 那次也是同一环境。
