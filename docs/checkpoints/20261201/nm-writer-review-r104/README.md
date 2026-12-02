# R104 非 root Agent 的写入审查 broker

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

Agent 源码 `644d860` 使用 Rust 1.95 和已发布协议 crate 构建正式 `native-nonroot-v1` ARM64 Agent 与同版本观察配套包 `0.1.0~r104.1.644d860-1`。核对 Debian 版本次序、包内 ELF、Java bridge、运行 ELF 和两份新 systemd 单元。初次编译的局部请求结构缺少派生宏限定，改为 `serde::Deserialize` 后重新从 Git 归档构建。[源码和制品](artifacts.tsv) · [实装载荷](final-installed.log) · [初次失败](first-build-error.txt) · [命令退出码](exit-codes.tsv)

独立 Ubuntu 26.04.1 ARM64 Parallels `636389c4-d8c5-49a4-84f3-30b422dc3496`，2 GiB。系统 Root `2050:2`，boot `57621801-2dc2-4289-b571-12cc41f22bd4`，测试目录 `/srv/yofc-r104`。源 VM R37 前后保持原关机快照，新克隆的专用关机快照在启动前还原核对。NetworkManager `1.54.3-2ubuntu3.2`，远程通道 OFF。[新身份](new-identity.txt) · [克隆核验](parallels-clone-after-restore.json) · [原 VM 前](parallels-source-before.json) · [原 VM 后](parallels-source-final.json)

- 在正式 Agent 本机 socket 调用 Root 管理员入口 `network.nm.writer.review`。cap0、NNP1 的非 root Agent 传递原系统变更锁描述符，独立的 PID 1 socket 激活 Root worker。worker 核对服务 UID 与 cgroup、描述符名、权限和内核独占锁，只接受指定的接管原号。本现场没有已提交的 Kura 接管记录，实机返回 `lockVerified=true`、`ownership=ABSENT`、`writeEnabled=false`。[实机返回](guest-review.log) · [实装 UID 和权限](final-installed.log)
- 同一锁被另一进程持有时返回 `CONFLICT`，释放后恢复。直接访问 broker 的 Root 进程、同 UID 但位于 Agent 服务外的进程均被拒绝。拒绝空字段、无效原号、替代状态路径和多余描述符。观察 socket 与写入审查 socket 独立启动，两者随配套包移除而停止，重装后仍待显式启用。Agent 与 NetworkManager 的进程、主路由和副网卡状态保持。[竞争、负向、移除和重装](guest-review.log) · [ARM64 定向回归](linux-tests.log)

R104 只启动一台新测试 VM，验收后正常关机。保留 R104 与此前原 VM、原 R102 未决证据、制品、源码归档和测试验证器。仅清理已确认无消费者的重建目录，记录目录计量与宿主可用空间的实际变化。[VM 停放](parked.txt) · [空间](cleanup.tsv)

已实装的是正式 broker 接收、锁核对与原接管审查。下一阶段在实际 Kura 接管现场核对原凭据与当前所有者，再将五种类型化 NetworkManager 动作接到该边界，复验 NAT 和 R017。正式 `network.nm.prepare` 当前仍返回 `UNSUPPORTED`。
