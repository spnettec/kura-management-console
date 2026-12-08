# R400 · `recovery-main` 的毛边修掉了：修在 Kura 的服务上；Agent 那条路在发行集上证伪后撤回

用户 2026-12-08 决定（“要修”）的这条毛边：`kura-recovery-main.service`（受控恢复 Main）以 `/var/lib/kura-recovery-launch` 存在为启动条件，而这个目录是“有一次受控恢复选择”的标志，只有管理员的 delegate-main 命令才会建（预先建出来 Kura 就起不来，R395）。于是全新安装的网关上服务永远起不来，socket 上的第一次请求被 systemd 反复触发，直到 socket 单元 `failed (trigger-limit-hit)`；之后一律 `CONFLICT`，直到 reset-failed 或重启。

**修在 kura `1011f51307`（分支 `heyoulin-kura`，在标签 `995be9ce0b` 之后一个提交）**：服务不再以目录为条件。目录不存在时不可能有授权，处理器对读、写、发布一律答 `FORBIDDEN`（与恢复输入那条同形，[R392–R396](../recovery-input-r392/README.md)）；这样的实例答完已排队的请求就退出（它在目录出现之前启动，看到后来建的目录是只读的），下一个请求拉起的实例才看到可写的目录；每个这样的请求都拉起一个实例，所以单元没有启动限额。目录仍然绝不由这个单元创建。**Agent 没有改**——发行版 Agent 把 Kura 的 `FORBIDDEN` 原样透传。

发行集实证（全新容器，六包里只把 Core 换成 `…1011f51-1`，Agent 是发行版 `23508ca`）：全新安装上 9 种请求（3 读、3 写、3 健康/发布）全部得到 Kura 的 `FORBIDDEN`，连发 17 个请求后 socket 单元仍是 `active/success`；冷启后同样；非 Agent 的 root 直连也不再打死单元；目录存在之后实例常驻、目录在它的挂载空间里可写、未授权的号仍是 `FORBIDDEN`。原件在 [evidence](evidence)（`python3 -B verify.py` 退出 0）。

## 一、先走错的一步：把检查放在 Agent 里（[agent-attempt](evidence/agent-attempt)）

上轮留下的设计是让 Agent 在目录不存在时自己答、不去碰 socket。我先核对了 Kura 的处理器：它对**每个**动作都先查管理员授权文件（`authorization()`），没有就直接 `FORBIDDEN`，然后才轮到 `MAIN_COMMAND_ABSENT` 之类的观察值——所以上轮合成的 `MAIN_COMMAND_ABSENT` 并不是 Kura 的回答，我把它改成了 `FORBIDDEN`，Linux 全量 861 通过 / 54 忽略，出包 `0.1.0~r400.fc703d5-1`（`fc703d5`，SHA-256 `e4f560d2…`），在发行集上验。

| 阶段（容器 `yofc-recovery-main-verify-r400-20261208`，Root `44:16282222`） | 读数 |
| --- | --- |
| 全新安装，发行 Core + 新 Agent，9 种请求再连发 8 次 | 9/9 `FORBIDDEN`，socket `active/success`，服务 `inactive`、`InvocationID` 为空 |
| 对照：root 直连发一帧（发行 Agent 在 R396 的做法） | 连接被复位，socket **`failed trigger-limit-hit`**；`reset-failed` + `start` 后恢复 |
| **目录存在之后**（用产品自己的 lifecycle 辅助函数建，管理员 delegate-main 命令建的就是它）再让 Agent 读 | Agent 仍答 `FORBIDDEN`，但**服务没有被触发**（`inactive`、`InvocationID` 为空）→ 断言失败，场景停在这一步 |

诊断（[agent-namespace-diagnosis.log](evidence/agent-attempt/scene/agent-namespace-diagnosis.log)）：Agent 单元是 `TemporaryFileSystem=/etc/kura:ro /etc/kura-management-agent:ro /etc/kura-management-agent-runtime:ro /var/lib:ro` 加 `BindPaths=/var/lib/kura-management-agent-runtime`——**Agent 进程的挂载命名空间里 `/var/lib` 只有它自己的运行目录，永远看不到 `/var/lib/kura-recovery-launch`**。也就是说那个检查对所有请求都答 `FORBIDDEN`，包括管理员授权之后的；真实的 `recovery.main.*` 流程会到不了 Kura。设计不成立，撤回：kura-management-agent `b8c75da`（撤回提交，分支头的树与标签 `23508ca` 的树相同）。

如实登记：前两格的“通过”是假象——答案全是 Agent 自己给的，socket 根本没被碰。场景收尾时宿主容器清单比对多出一行，是当时在跑的一个 `--rm` 测试容器；VM 清单与入场时相同。

## 二、Kura 侧的修复（[core-fix](evidence/core-fix)）

- **单元** `kura-recovery-main.service`：去掉 `ConditionPathIsDirectory=/var/lib/kura-recovery-launch`；`ReadWritePaths=-/var/lib/kura-recovery-launch`（前缀 `-` 容忍路径缺失）；`StartLimitIntervalSec=0`。维护围栏条件、其余沙箱设置不变，没有 `StateDirectory=`。
- **处理器** `kura_native_recovery_main.py`：`serve()` 在启动时看目录在不在；不在就把监听套接字设成非阻塞，答完已经排队的连接（`serve_queued`）后退出；在就照发行版一样常驻服务。
- **为什么不能简单去掉条件让实例常驻**：实例启动时目录不存在，`ReadWritePaths=` 被跳过，`ProtectSystem=strict` 下它看到后来建的目录是只读的（R394 在恢复输入上见过同一件事），管理员授权后的写会失败。所以目录不存在时的实例只答已排队的请求。
- **第一版包少写了 `-`**（`0feb0dc936`，[first-package](evidence/core-fix/first-package)）：实例启动即 `status=226/NAMESPACE`，socket 单元同样 `trigger-limit-hit`。我曾在容器里就地改单元文件复核，结论作废——产品按包内清单校验已安装的单元文件，改过的单元让处理器以退出码 2 拒绝启动（这本身是它该有的行为）。

## 三、测试与出包（[build](evidence/core-fix/build)）

- `test_recovery_input.py` 14 项（原 12 项：替换“recovery-main 仍以目录为条件”那条，新增“目录不存在时 9 种请求都是 `FORBIDDEN` 且不建任何东西”“目录不存在时的实例答完排队的请求就返回”）、`test_recovery_launch.py` 10 项，Linux 容器里 24 项全过（[定向](evidence/core-fix/build/targeted-tests-linux-working-tree.log) 是第一版树的；最终树的读数在全套里）。
- distrib Python 全套（Linux 容器，同一镜像）：发行 Core `995be9ce0b` 1311 项 → `1011f51307` 1313 项，**失败集合逐项相同**（都是容器环境原因的那 370 项）——[before](evidence/core-fix/build/distrib-tests-linux-before.log) / [after](evidence/core-fix/build/distrib-tests-linux-after.log)。
- 出包与发行 Core 相同的三个 Maven 步骤和缓存链：`kura_6.0.0+api2~git20261208144228.1011f51-1_arm64.deb`，SHA-256 `1b0b91b5cc025938cdd388897a015565fea20fd84f016d88642c604643773124`（原件留在工作区 `recovery-main-core-r400/artifacts/`）。与发行 Core 逐文件对照：659 个文件清单相同、610 个逐字节相同；45 个 jar 只差 `MANIFEST.MF` 的构建时间戳（45 个里条目不同的 0 个）；非 jar 的不同只有处理器、那个单元文件和两份随包摘要（[对照](evidence/core-fix/build/core-deb-compare.txt)）。

## 四、发行集上的验证（[verify](evidence/core-fix/verify)）

容器 `yofc-recovery-main-core-verify-r400-20261208`，Root `44:16368161`，六包 = 发行集（Core `…1011f51-1`、Agent `0.1.0~r335.23508ca-1`、Networking `3b40be2`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`）。Agent 是发行版，没有自己的合成回答——下面每个 `FORBIDDEN` 都是 Kura 答的。

| 阶段 | 结果 |
| --- | --- |
| `installed-main`、`baseline` | Kura 以 `kurad` 运行，`CapEff` 只有 `net_bind_service`、`NoNewPrivs=1`；单元里是 `StartLimitIntervalSec=0`、`ReadWritePaths=-/var/lib/kura-recovery-launch`，没有目录条件；socket `active`，服务从没启动过，目录不存在 |
| `fresh-status`（恢复输入，R396 的那条） | 读 → `FORBIDDEN`，socket 与服务健康（回归） |
| **`recovery-main-fresh`** | 9 种请求 9/9 `FORBIDDEN`，每个请求拉起一个实例（`ExecMainStart` 逐次更新）；再连发 8 次，**17 个请求后 socket `active/success`，服务 `inactive`、退出码 0、`NRestarts=0`**；目录仍不存在 |
| `recovery-main-control` → `-2` | root 直连一帧：收到 `{"error":"FORBIDDEN","schema":1}`（36 字节），socket 保持 `active`。连接随后被复位——处理器对不是 Agent 的对端在读请求帧之前就拒绝并关闭，内核因此回 RST，这是发行版既有行为。第一次记录（`recovery-main-control`，退出 1）是我要求连接有序结束的断言，如实保留 |
| `cold-booted` | 冷启之后 socket `active`、服务从没启动、目录不存在；第一个请求又是 `FORBIDDEN`、实例起后退出、退出码 0 |
| **`recovery-main-present`** | 用 lifecycle 辅助函数建目录（`root:root 700`，因为脚本的 umask）后：读 → `FORBIDDEN`；**实例常驻**（`active`，同一个 PID 答下一个请求）；`nsenter` 进实例的挂载空间 `touch` 成功——**目录存在时启动的实例看到它可写**；目录内容仍为空 |
| `final-state` | 六包 installed、`dpkg --audit` 为空；Kura、Agent、两个恢复 socket、服务都 active |

17 个记录步骤里 16 个退出 0；容器用后删除，OrbStack 与 Parallels 的 VM 清单与入场时相同。

**如实登记**

1. **管理员授权之后的真实写路径**（delegate-main → Agent 的 `recovery-main-start/stop/guarded-start`）本轮**没有重跑**：那需要暂存恢复输入、准备选择等一整套场景，早先在更早的 Core 上验过（台账 2026-11-22 的“正式原生 agent 委托固定 Main 启停”“正式 Main 原号固定启停”两节）。这次改动的依据是：目录存在时启动的实例，代码路径与发行版逐行相同（只多了“目录不存在则答完即退”这一支和单元里的三处）；上面第四阶段用探针证实了这样的实例看得到可写目录。
2. socket 单元的触发限额是它自己的：实例**启动失败**（第一版包的 226，或维护期的退出码 2）而连接还排着队时，socket 单元照样会 `trigger-limit-hit`——与发行版相同，没有改。正常路径上实例会答完并退出，连接已被消费，不会触发它。
3. 这个容器里 PID 1 的日志走控制台（`--log-target=console`），journal 里没有 systemd 的行；“服务从没启动过”是从 `ExecMainStart`、`InvocationID` 读的。
4. 第四阶段的目录是我建的，不是一个真实的选择；目录属主/模式不是产品给真实选择用的 `root:kurad 0750`。

## 六、候选 Core 的四网关终验（R401，还没跑成）

标签移动之前照例要把“标签将指向的那组制品”走一遍四网关终验（R397 的做法）。第一次尝试在 2026-12-08 22:46 起跑，停在第 4 步：OrbStack 建第一台来宾时取镜像索引（`orbstack.in`）的 TLS 握手被本机代理重置，`orbctl create` 挂了 10 分钟；我终止它之后脚本按“创建状态不明确”停下。来宾、compose 工程、数据卷、httpd 都已清掉，R21 不变。**这不是制品的问题，是网络**；网络恢复后重跑，结果另记。

## 需要你定

Core 的标签是否移到 `1011f51307`（第四次移动）。不移的话，本版发行集仍带着这条毛边——运维说明第 10 节照旧写“要修、未入标签”；移的话，等 R401 通过后我按 R399 的做法移标签、换发行包、同步 manifest 与发行记录，并把运维说明改成“已修”。
