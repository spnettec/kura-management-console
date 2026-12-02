# R102 原系统变更锁实装复验

2026-12-02。父项 #3、#6、#12 补证，完整验收 **3/12**。

Agent `69765debd62e934e70b8ab5cee8a2fdf1b98e6f3` 来自干净 Git 归档。Rust 1.95 使用发布的协议 crate 构建 `native-nonroot-v1` ARM64 Agent 和同版本 NetworkManager 观察包。Debian 版本 `0.1.0~r102.1.69765de-1` 高于 R101.2。核对包内 ELF、Java bridge、维护脚本与运行 ELF。实际 Agent 使用专用 UID、cap0、NNP1，正式观察入口通过，远程 OFF。[制品 SHA-256](artifacts.tsv) · [运行 ELF 和权限](installed-elf.txt) · [正式观察](installed-observer.json)

Ubuntu 26.04.1 ARM64 Parallels `f17f314a-fa86-4cb2-80a6-9d56e17e1cbb`，系统 Root `2050:2`，boot `88d82574-8107-4a09-bb9c-15080bd81487`，虚拟机 2 GiB。以 R37 的关机测试快照为来源，新克隆的专用快照经完全关机还原复验。NetworkManager `1.54.3-2ubuntu3.2` 管理 host-only virtio `enp0s6`。主网卡保持原路由。[克隆和快照](parallels-clone-after-restore.json) · [机器身份](new-identity.txt) · [原 VM 前](parallels-source-before.json) · [原 VM 后](parallels-source-final.json)

- 本机协调器回归 **132 项通过**。ARM64 Linux 锁套件串行 **7 项通过**，包括同一打开文件描述由独立进程继续持有时排除其他写入者。首次并行锁测试在释放后立即取得共享锁时失败。实际状态确认当时尚未启用观察 socket、创建测试配置或进入事务。同一验证器串行复验通过，保留首次失败。[协调器回归](host-coordinator.txt) · [首次锁测试](linux-lock-first.log) · [失败时实际状态](first-failure-state.txt) · [ARM64 串行锁测试](linux-lock.log)
- 新正向 Root `/srv/yofc-r102/positive` 实际经 D-Bus 创建检查点、持久写入和设备应用。一次回滚恢复 `192.0.2.10/24`，一次确认保留 `192.0.2.30/24`。回执均与原意图和原日志哈希相符。[实机过程](guest-live.log) · [回滚](4a68fbc8-caaf-40a0-86ff-1ba76c3e051e.receipt.json) · [确认](041fc861-a6df-48fd-82b5-f45138c73833.receipt.json)
- 独立负向 Root `/srv/yofc-r102/replaced-lock` 更换已持有的锁文件。协调器拒绝派发，真实 NetworkManager 检查点列表、来源摘要、设备和配置保持。再次提交返回 `OUTCOME_UNKNOWN`，原号 `37a1f89a-c65d-4736-92de-5a4857625848` 留在 `CHECKPOINT_INTENT`，原锁和新锁 inode 均保留。无终态回执，未作核定或重放。[保留的原意图](preserved-intent.json) · [实机过程和两个 inode](guest-live.log)

只启动一台新测试 VM，完成后正常关机。原 R37、R21、R35 与其余原 VM 前后状态核对通过。保留两组测试 Root、制品、源码和未决原件。仅清理本轮无消费者的重建目录，目录计量与宿主可用空间变化单独记录。[停放](parked.txt) · [空间](cleanup.tsv) · [退出码](exit-codes.tsv)

实机验证器使用真实 NetworkManager 和现行协调器，Kura 委托和 NAT 使用测试夹具。正式非 root Agent 的写入 broker、实际 Kura 所有权、NAT 和真实未决事务的 R017 门禁继续待验。
