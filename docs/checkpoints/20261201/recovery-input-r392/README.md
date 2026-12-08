# R392–R397 · 暂存恢复输入：发行集上补证那条 purge 路径，顺带找出四处缺陷，修到能走通为止；候选 Core 的四网关终验通过

#3 的签收核对稿里一直挂着一条“发布代/暂存恢复输入那条 purge 路径（标签前原件已不在本机）”。本轮在**发行集**上把它补上（R392），结果发现这条路径在全新安装的网关上**根本走不通**——不是 purge 的问题，是恢复输入的服务起不来。随后改 Core 四次、每次出包、每次在发行集上验，最后一次（R396）33 步全部通过。原件与核对在各子目录（`python3 -B verify.py` 退出 0）。Core 的四个提交在分支 `heyoulin-kura` 上（`3da3c864d4` → `13e0897d76` → `4cbff53e81` → `995be9ce0b`）；用户决定后标签已移到 `995be9ce0b`（[R399](../release-tag-move-r399/README.md)）。

## 一、现状（R392，发行 Core `1a23894`，[finding-r392](finding-r392)）

容器 `yofc-recovery-input-r392-20261208`，发行集六包，Root `44:15782277`。

| 步骤 | 结果 |
| --- | --- |
| 全新安装上，让 Agent 暂存一份恢复输入（出厂快照 `snapshot_0.xml`，14 607 字节） | 校验通过；暂存被拒 **`UNKNOWN`**。原因：`/var/lib/kura-recovery-input` 不存在，`kura-recovery-input.service` 以它存在为启动条件，服务从不启动；systemd 对 socket 上排队的连接反复触发，**一次请求后 socket 单元就 `failed (trigger-limit-hit)`**。之后 Agent 再读，一律 `CONFLICT`（[stage-recovery](finding-r392/evidence/stage-recovery.log) · [三次读](finding-r392/evidence/diag-recovery-input-socket.log)） |
| 管理员（root）暂存一份 | `kura_key_service.py --recovery-input stage …` 退出 0，`RECOVERY_INPUT_STAGED`，`original` 回同一张回执；目录由它创建（root:root 0700）（[diag-stage-root](finding-r392/evidence/diag-stage-root.log)）。验证绑定摘要要用 key-service 的模块以 root 现算（[diag-binding](finding-r392/evidence/diag-binding.log)） |
| 目录有了之后，Agent 读 root 暂存的那一份 | `FORBIDDEN`（没有给 Agent 的授权——设计如此），socket 保持 active（[diag](finding-r392/evidence/diag-agent-status-with-spool.log)） |
| 管理员先 `delegate` 授权、再让 Agent 暂存 | `RECOVERY_INPUT_GRANTED` → Agent 暂存 **`RECOVERY_INPUT_STAGED`** → Agent 读回 `STAGED`（[diag](finding-r392/evidence/diag-agent-path-with-grant.log)） |
| **两份输入跨 Core remove → 冷启 → purge → 冷启 → 重装** | 两份都**逐字节保留**（快照 `8b22d2e6…`，两张回执 `18c90b7e…`、`23efedb8…`），授权记录也在；purge 清掉封存的用户数据（`kura-retained`）、留下围栏与加密钥（`68117953…` 不变）；重装后 Agent 读到自己那份的回执（可见字段与暂存时相同；这一轮的日志按 330 字符截断，`state` 字段没截进来——完整读数以 R396 为准）、另一份 `FORBIDDEN`，root 的 `original` 两份都回原回执前缀（[重装后](finding-r392/evidence/after-core-reinstall-readings.log) · [终态](finding-r392/evidence/final-state.log)） |

29 个记录步骤里 27 个退出码 0；`stage-recovery` 的 5 是上面的产品缺陷，`recovery-after-core-reinstall` 的 1 是我的核对脚本拿第一次被拒的空 JSON 去比（读数改用手取）。

**结论一**：旧记录说的“暂存恢复输入跨 purge 保全”在发行集上成立。**结论二**：但全新安装的网关上，Agent 路径第一次用就会把 socket 单元打死，管理员路径要先知道怎么算绑定摘要——**本版没有操作员可用的入口**。

## 二、缺陷与修复（kura，读源码 + 每次出包验证）

| # | 现象 | 根因 | 修法 |
| --- | --- | --- | --- |
| 1 | 全新安装上 Agent 读/暂存 → `UNKNOWN`/`CONFLICT`，socket 单元 `trigger-limit-hit` | `7d51226c2a` 起，`kura-recovery-input.service` 以 `/var/lib/kura-recovery-input` 存在为启动条件，而目录只由这个服务自己的程序创建（`ensure_spool`） | `3da3c864d4`：去掉条件、`ReadWritePaths=-`。R393 验证：服务起来了、socket 不再死，**但回答仍是 UNKNOWN** |
| 2 | 服务能起之后，没授权的请求仍 `UNKNOWN` | 目录不存在时请求在走到授权检查之前就在目录上失败，答 `UNAVAILABLE`，Agent 报 `UNKNOWN`（产品里 UNKNOWN 是“写操作结果不明、去读原件”的意思） | `13e0897d76`：目录不存在时直接答 `FORBIDDEN`。R394 验证：读是 `FORBIDDEN` 了，**但授权后的暂存还是 UNKNOWN** |
| 3 | 授权后 Agent 暂存仍 `UNKNOWN` | 先处理“读”的那个服务实例是在目录存在之前启动的，`ProtectSystem=strict` 下它看到的目录是只读的（`nsenter` 进它的挂载空间 `touch` 得到 `Read-only file system`） | `4cbff53e81`：两个服务都改成 `StateDirectory=`（systemd 在启动前建目录、可写）。R395 验证：暂存通了，**但依赖包移除后 Kura 起不来了** |
| 4 | `kura-recovery-main` 同样的形状：全新安装上一次读 → `CONFLICT`，socket 单元 `trigger-limit-hit` | 同 #1。**但**它的目录 `/var/lib/kura-recovery-launch` 存在本身就是“有一次受控恢复选择”的标志——`kura.service` 的预启动读它，目录在而选择无效就拒绝启动（`Controlled recovery selection is already used, stale, or invalid`）。R395 里我给它也加了 `StateDirectory=`，第一次读就把目录建出来，Kura 从此起不来 | `995be9ce0b`：这个单元**按发行原样恢复**，在测试里写明目录是标志、不能预先建；它那条“读一次就死”的毛边如实登记，不在本次修 |

最终形态（`995be9ce0b`）：`kura-recovery-input.service` 不再以目录为条件，`StateDirectory=kura-recovery-input`（0700），不再显式写 `ReadWritePaths`；处理程序在目录不存在时对未授权的读写都答 `FORBIDDEN`；`kura-recovery-main.service` 与发行包逐字节相同。

**测试**：`test_recovery_input.py` 10 项（7 项只能在 Linux 上跑的原子发布/委托测试 + 3 项单元文件断言），Linux 容器里全过；distrib 的 Python 全套（1 311 项）在同一容器里跑，失败集合与基线**逐项相同**（6 失败 / 364 错误都是裸容器里缺夹具的环境问题），每一步都做了对比（[build-4](build-4-995be9ce/evidence/distrib-tests-linux-after.log) 与 `…-before.log`）。

**出包**：每个提交各出一次（与发行 Core 相同的三个 Maven 步骤与缓存链），共四次；最后一次 `kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb`，SHA-256 `7e45cb73…`（原件留在工作区 `recovery-input-unit-r396/artifacts/`）。与发行 Core 逐文件对照：659 个文件清单相同、610 个逐字节相同；45 个 jar 只差 `MANIFEST.MF` 的构建时间戳；非 jar 的不同只有处理程序、那个单元文件和两份随包摘要（[对照](build-4-995be9ce/evidence/core-deb-compare.txt)）。

## 三、验证（发行集六包，Core 换成各次出的包）

| 轮次 | Core | 结果 |
| --- | --- | --- |
| [R393](verify-1-first-fix) | `3da3c864d4` | 全新安装上读：服务启动、socket active，回答仍 `UNKNOWN` → 缺陷 2。（我的 stage 阶段复用了读阶段写的 restore-id 文件而停住，无关产品） |
| [R394](verify-2-second-fix) | `13e0897d76` | 读：`FORBIDDEN`；授权后 Agent 暂存仍 `UNKNOWN`——实例的挂载空间里目录只读（[证据](verify-2-second-fix/evidence/diag-second-defects.log)）；`recovery-main` 一次读后 socket `trigger-limit-hit`（同一条证据） |
| [R395](verify-3-statedirectory-both) | `4cbff53e81` | 读、授权、Agent 暂存、root 暂存全通；依赖包移除后 `systemctl start kura` 得到 `exec-condition`，journal：`Controlled recovery selection is already used, stale, or invalid`（[证据](verify-3-statedirectory-both/evidence/diag-kura-start-refused-by-launch-dir.log)）→ 缺陷 4 是我自己引入的，撤回 |
| **[R396](verify-4-final)** | **`995be9ce0b`** | **33 步全部退出 0**：全新安装上 Agent 读 → `FORBIDDEN`，socket 与服务健康；管理员授权 → Agent 暂存 `STAGED`、读回 `STAGED`；root 暂存 `STAGED`、`original` 同回执；移除依赖包后 Kura 正常重启；Core remove → 冷启 → purge → 冷启 → 重装 → 联合重装，两份输入逐字节不变，重装后 Agent 读回 `STAGED`、root 两份 `original` 都回原回执；终态六包 installed、audit 空、Root 与 machine-id 不变。最后观察 `recovery-main`：按发行原样——一次读 `CONFLICT`、socket `trigger-limit-hit` |

每轮一个全新容器，用后删除，OrbStack 与 Parallels 的 VM 清单与入场时相同（R395 收尾时宿主上正跑着一个一次性的测试容器，它的容器清单比对因此多出一行，VM 清单以 R396 收尾时的比对为准）。

## 四、如实登记

- 这条路径在产品里的两个入口都要内部知识：Agent 的暂存要先由管理员用 root 命令 `delegate` 授权，并带上验证绑定摘要；管理员的 `stage` 也要这个摘要。本轮是用 root 加载 key-service 的模块把摘要算出来的——**没有任何界面或命令面把它提供给操作员**，GWT、管理中心、Agent 的本地命令都没有。这是范围问题（见“需要你定”），不是缺陷修复能覆盖的。
- purge 保留恢复输入与加密钥、清掉封存的用户数据：这是既有设计（R360 说明过 purge 的语义），本轮只是如实读到。
- `recovery-main` 的毛边（全新安装上读一次就把 socket 单元打死）按发行原样保留；要修得另想办法（例如让 Agent 在目录不存在时不去读），没有擅自动。
- R392 里管理员的两步是我在驱动停下之后手工在同一容器上做的（`diag-*.log`），之后的维护路径由续跑的驱动完成；R393–R396 都是驱动一次跑完（R393、R394、R395 各停在自己的那一处缺陷上）。

## 五、候选 Core 的四网关终验（R397，[four-gateway-r397](four-gateway-r397)）

标签移动之前，先把“标签将指向的那组制品”当成发行集走一遍四网关终验（R384、R385 的做法）：六个包里只有 Core 换成 `995be9ce0b` 的包（`…995be9c-1`，SHA-256 `7e45cb73…`），其余五个与中心镜像和 R391 相同。**12 步 12 OK、一次 `00-run-all.sh` 跑完、`ALL STEPS PASSED`、没有人工干预（17:52:21 → 18:08:09，15 分 48 秒，宿主有负载比 R391 慢）；4/4 台 `online=True` 且 `kuraAvailable=True`；日志扫描 0 行错误类命中（20 行警告同 R391，全是第三方包维护脚本）；四份安装回执与六组件摘要一致；中心镜像配对；四个独立 CSR、证书、绑定回执和在线身份均已核对。** [RESULT](four-gateway-r397/evidence/run/RESULT.md) · [总览截图](four-gateway-r397/evidence/screenshots/gateways-overview.png)。四台来宾与中心资源跑完后删除，R21 不变，宿主容器清单与入场时相同。入档前按口令值扫描，没有命中（日志里的安装号不是口令）。

## 你已定（2026-12-08）

1. **Core 标签**：移到 `995be9ce0b`——已移（[R399](../release-tag-move-r399/README.md)）。
2. **入口**：本版只写运维说明（[运维说明第 10 节](../../../releases/v2026.12.0-yofc/operations-notes-zh.md)），不给操作员入口；入口归后续版本。
3. `recovery-main` 的那条毛边：**要修**（R400）。
