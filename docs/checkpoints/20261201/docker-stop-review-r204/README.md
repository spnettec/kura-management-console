# R204 原停机核定与同号正式续启

父项 #7，关联 #3、#8、#12。R203 已核证停止观察超时的 UNKNOWN 保护。本轮实现有完整原始进程证明时的显式停机核定入口，并在独立新 Root 通过正式 Cockpit 走完同号恢复。R203 原未知结果保持。[R203 原件](../docker-stop-r203/README.md)

## 实现和准入证明

本地修复提交 `336d52dd6be0ac8c1e07df99ceeb1b535cbed9b6`。停止前将原容器 ID、Docker StartedAt 与已批准进程的 PID、内核 startTime、UID、ELF SHA-256 持久保存在原 stop intent 的同一次写入中。新增固定阶段 `verify-stop`，接通现行安装器 CLI、worker 活性检查和 Cockpit 中英文按钮。

主机重新核对原信号已送达且全部既有动作有回执、所选代与原容器一致、正常退出 0、PID 0、无 OOM、重启策略 no、StartedAt 未变。通过 Docker cp 从该已停止容器读取原冻结文件，校验原 UID、私有权限、单份普通文件和原维护号。审核通过后记录带 `reviewedOriginalStop` 的 stopReceipt，保留 `priorStopReview.previousPhase=UNKNOWN` 和原信号原件，再允许正式同号续启。缺少 stopTarget 的历史记录继续按原号保留未决。

原生按钮使用 `type="button"`，结果沿用页面已有 status 通知。真实浏览器用 Enter 激活新核定入口，并在只读观察按钮恢复可用后检查执行按钮状态。[修复提交](fix-revision.txt) · [新核定界面](verify-stopped.png)

## 正式制品

从登记修复提交的源清单经现行 `packaging/build.py installer-deb` 在 Debian ARM64 打正式包，33 项 Docker 控制、维护与安装器回归通过。Debian 实际确认 r204 版本高于 r203。源清单、包回执与实装三个 Python 和两个 Cockpit 文件摘要逐件配对。[源清单](source-manifest.json) · [发行回执](formal-installer.json) · [ARM64 回归](arm64-packaging-tests.log) · [已装文件](installed-installer-files.txt)

| 制品 | SHA-256 |
| --- | --- |
| 正式安装器 `0.1.0~r204-1_all.deb` | `dc4223b0e0376823879495edf8e896ea0d76fd18b923b3d127b140e33e42b48a` |
| 沿用的 R201 ARM64 镜像 ID | `1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` |
| 正式镜像归档 | `69162715e180ad788f78b44fe9bc58a08df58dce121ee1d6c28f4e8dd5177b7e` |
| 当前实际 Rust ELF | `2f0d37f79cafb00e0000c509c7ccaf4f598c73536518b082afba516291675ed2` |

现行 Rust、React 及镜像构建输入与 R201 保持同一份，镜像源为 `fd1f9063b59f96f3baedf08ea8475eaa8f3db881`。本轮改动在主机安装器与 Cockpit。[批准镜像回执](formal-image.json)

## 独占现场

新 Debian 13.7 ARM64 systemd 容器 `6d0fc97a1859494089d357f3b8f6ee7c10b45406f42643441115bb18c34103a5`，Root `1048610:12803562`。专用 Docker 引擎、状态卷和 PostgreSQL 均在本轮外层系统容器内，无宿主挂载或外部网络。外层容器使用特权模式支持嵌套引擎。PAM 角色 `r204admin` 经真实 Cockpit 管理员授权，回环转发至宿主 19204。新安装号按正式 pair→operations 完成，配置前后核对安装凭据指纹、受信 HTTPS、实际管理员登录和数据库。[现场](scene.log) · [专用引擎](dedicated-engine.txt) · [新部署](ui-deploy.json) · [初始数据](capture-before.txt)

## 本轮通过的条件

原维护号为 `75df579e-64c0-410d-bb74-812b0efc881e`，原部署号为 `8db72bac-869b-403b-80cf-987503b0d59d`。所有恢复阶段都使用此维护号和同一数据卷。

| 条件 | 实际结果 |
| --- | --- |
| 停机超时保留原进程证明 | 测试 pidfd SIGSTOP 暂停原 Rust PID 3428 的调度。Cockpit 正式 stop 阶段只发送原 pidfd SIGINT，超时为 UNKNOWN。stopTarget 与原 intent、信号回执的进程身份相同。 [原始未决](unknown-before-running-review.json) · [实际界面](stop-timeout.png) |
| 运行中的原进程拒绝核定 | 新会话点击“核定原进程已正常停止”，主机因为原容器仍运行而拒绝。未发布 verify-stop 阶段，前后原记录逐字节相同。稳定界面保留只读观察入口，续启仍禁用。 [拒绝回读](ui-reject-running-review.json) · [原记录](unknown-after-running-review.json) · [截图](reject-running-review.png) |
| 原退出与显式审核 | 测试 SIGCONT 恢复原进程，原挂起 SIGINT 导致正常退出 0。新会话通过键盘 Enter 执行新核定，原号 UNKNOWN→STOPPED。核定保存之前的 UNKNOWN、原 SIGINT 及进程证明，未产生新代，原冻结文件保持。 [真实退出](old-container-state.json) · [审核回执](reviewed-stopped-original.json) · [界面回读](ui-verify-stopped.json) · [截图](verify-stopped.png) |
| 同号续启与完成 | 第四个新会话显式续启，以 `serve-maintenance 原号` 创建新进程代，先验证原围栏和数据库 READY，再解除原围栏、恢复重启策略。原号 COMPLETE，原 stop intent 和原信号回执保持。原数据卷、配置和 TLS 指针、证书、CA、任务数据钥、初始化回执、原管理员及 PostgreSQL 身份连续。 [完整原号](completed-original.json) · [新进程代](generations-after.tsv) · [恢复后数据](capture-after.txt) · [完成界面](resume-reviewed.png) |

三个有效阶段为 stop 的原始信号、verify-stop 的显式核定、resume 的首次正式续启，各自有原阶段 claim。当前原号还包括最初 freeze claim。核定阶段只读取原容器和冻结文件并保存审核回执。[阶段与回执](completed-original.json)

## 回归与失败记录

前代单项回归因没有 stopTarget 失败，当前实现通过。回归包含旧格式缺件、原信号缺失、进程不匹配、后继阶段、所选代改变、StartedAt 改变、未退出、异常退出、OOM、重启策略和原围栏不匹配，以及重复阶段拒绝。

最初新增测试的多行 context manager 拼接错误导致测试脚手架失败，随后已修正并完成正式 33 项回归。最终信息读取的一次 shell 格式查询退出 2，改为直接 argv 调用后核对成功。所有相关失败及正式命令退出码保留。[前代失败](original-source-regression.log) · [初次测试失败](maintenance-tests.log) · [修正后回归](arm64-packaging-tests.log) · [退出码](exit-codes.tsv)

## 父项与保留现场

#7 新增可复核的停机超时核定与同号续启正向链。R203 缺少 stopTarget 的原记录未更改，前后冷读逐字节一致。R190 原 Root 与进程、R21 原 Root 和 boot 亦保持，仍未新增测试 VM。[旧 R203 冷读](r203-original-after.json) · [既有现场](protected-after.txt)

#7 其余部署故障分支及历史原件缺口继续按冻结条件核对，父项完整闭环仍 **3/12**。本轮候选是 ARM64，其他平台与最终四机验收继续沿原范围执行。[父项台账](../current-parent-audit.md)

## 停放与空间

原中心、新中心、PostgreSQL 均正常退出 0。停止专用引擎后 systemd 正常 poweroff，外层 Docker 退出 130、PID 0、无 OOM。停放后冷读同一完成记录与关机前一致。状态卷、数据库、发行包、源清单及原始现场全部保留于 `.management-restart-20261201/docker-stop-review-r204/`。[内层停放](nested-parked.tsv) · [外层停放](outer-parked.tsv) · [完成记录冷读](completed-after-park.json)

只清理已核对源摘要和打开者的来宾引擎压缩包副本 183,496 KiB，宿主源归档保留。工作区目录清理减少 0 KiB，现场计量 5,568 KiB。清理窗口宿主可用空间变化 0 KiB，全轮净减少 1,130,548 KiB。[清理目标](cleanup.json) · [全轮计量](space.tsv)

执行 `python3 verify.py` 核验原进程、显式审核、同号恢复、数据及旧现场保护。执行 `shasum -a 256 -c SHA256SUMS` 校验去敏原件。
