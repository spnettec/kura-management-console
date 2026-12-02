# R94 停机与原生系统写入的并发门禁

2026-12-02。补父项 #9 R017 和 #12 的配对制品证据。完整通过 **3/12**。

## 现场和制品

新 Debian 13.8 ARM64 OrbStack `01M8TA8BX9HX600MBXM3G6CH03`，Root `174:257`，初始化号 `3e2b4b3b-8b97-4f86-ba95-2008483366cf`。使用 JDK 21.0.13.1 与 R93 已配对的 Agent `d85dfa9`、Core 和五个 Java 组件。正式先装 Agent 再装 Core 及组件，核对 API2、桥、Agent ELF、Core loader 和已装 JAR。Cockpit 安装器从 `eee5c87` 的独立 Git 导出和正式清单打包；版本高于 R93，包和来宾控制器均核对摘要。[Root 和 boot](guest-root.txt) · [源码版本](lineage.tsv) · [七包 SHA-256](seven-candidate.sha256) · [Cockpit SHA-256](console-package.log) · [安装载荷](installed.txt)

## 两种竞争顺序

最终审查前，控制器在 Native Agent 原 `system-change.lock` 上取共享锁。锁已有写入者、原文件不可核实或换 inode 时，拒绝开始停机。持有共享锁时继续允许原生只读检查，原停机意图还绑定锁的设备号和 inode。锁持有至停机结果核对和回执落盘。核证使用本机正式入口和专用 UID 的实际内核锁竞争探针，现场保留既有 NetworkManager 配置。

1. 在干净审查后，来宾 Agent 专用 UID 499 的探针先独占实际 inode `174:33176`。审查返回 `canStop=false`。正式固定停机调用返回 1，操作 `8f45df04-e42a-412a-a4c5-27b36278acd7` 无意图，原进程继续运行。[锁争用前](clean.json) · [写入先持锁](writer-first.json)
2. 探针释放后，显式重新审查并以同一未受理编号提交。实际固定安装器写原意图；测试观察点包住已装控制器的真实 systemd 调用。在调用前和返回后，专用 UID 的独占锁申请均被内核阻塞，共享读取均成功。只读按原号核定 STOPPED 后，竞争锁可再次获得。[停机先持锁](stop-first.json) · [原号 STOPPED](stopped.json)
3. 通过固定入口单独显式激活，按原号得到 ACTIVATED，Agent READY，Java Main 持有写租约。执行库与远程关闭决定的摘要在探针前后相同，NetworkManager 维持原 PID。此前保存的 R92/R93 现场继续停放。[同号激活](activated.json) · [原停机和激活回执](final-journal.json) · [关机前核定](pre-park.txt)

73 项 Linux 契约通过，覆盖原锁争用、原锁被替换、停机回执丢失和原号激活。真实 NM 写入、其他未决业务及历史材料继续按原台账验收。[契约测试](contracts.log) · [命令退出码](exit-codes.tsv) · [实机探针](probe.py) · [归档复核](verify.py)

R94 VM 已正常停放。R21 VM 与 R35 的三个容器以原身份继续运行。清理无消费者的临时源码导出，目录减少 91,228 KiB，同期宿主可用空间增加 93,088 KiB。[停放](gateway-parked.txt) · [清理计量](cleanup.tsv)
