# R123 真实 NetworkManager 待确认事务触发 R017 停机门禁

2026-12-02。补父项 #3、#5、#6、#9、#12。完整验收 **3/12**。

R122 实机发现正式 writer Root 为 `0:0:700`，协调器的原锁和事务目录却使用已装 Agent 的 `kura-management` 组。旧读者在默认组报告 `UNVERIFIED`，换成 writer 组又不能通过规范 Root 组校验。Agent `94aeae8` 分开校验根目录和原事务对象的组，使用原锁选择已经验证的组，以零能力执行只读检查并复核原锁未被换掉。ARM64 Python 维护回归 7 项通过。Rust 1.95 离线 release、`native-nonroot-v1` 正式 Debian 打包及同版 observer 通过。复用 R121 Core API2、Networking，以及 R94 正式 Cockpit 安装器，配对 bridge、加载脚本、安装器版本、包顺序和在跑 ELF 均核对。[R122 旧读者](../nm-native-cold-r122/guest-initrd-readback.log) · [制品](artifacts.tsv) · [Python 回归](maintenance-tests.log) · [Rust 构建](rust-build.log) · [打包](agent-package.log)

独立 Ubuntu 26.04.1 ARM64 Parallels `dea78bc5-d88c-4f73-8133-169023b383a2`，冷快照 `f9590558-fe8c-4daa-b6ca-3ce5f71a7c27`，启动 `b8df8a1e-b47b-41ea-96c9-467faa00535a`。先装 Agent，再装 Core 和 Networking。系统 Root `2050:2`，writer Root `2050:2884963`。Kura 受管启动后 Main 从 25164 换至 36558，持已装 FD9，实际 Agent UID 995、CapEff 0、NoNewPrivs 1。原接管 `5883c4d0-6d84-4135-8019-af1f82f35dc2` 已提交；真实 broker 原操作 `58b0220c-f37f-48fa-914b-a425bbe4cc86` 写入 `.13/24`、确认并归档。中心通道关闭。[快照](clone-after-restore.log) · [机器](new-identity.txt) · [实装](guest-final-observation.log) · [首次真实写入](guest-persist.log)

真实 broker 创建 `97d2f88a-1bc0-4b63-a86b-73be48aa5777`，实际将隔离口写到 `.14/24`，留下原 `WAIT_CONFIRM` 和一个 NetworkManager checkpoint。已装 Cockpit 后端 `agent-maintenance-state` 返回 `PENDING / canStop=false`，接管租约仍为 `SETTLED`。以旧审查摘要及当前审查摘要调用正式 `agent-maintenance-stop`，两次退出 1、均无停机意图。进程、执行库、远程开关、原事务日志、原意图和 checkpoint 均一致。同原号显式回滚至 `.13/24` 并归档后，checkpoint 归零，审查恢复 `ABSENT / canStop=true` 且回到原审查摘要，主路由保持。复验覆盖安装器后端入口。[安装器](guest-maintenance-package.log) · [实测和两次退出](guest-r017.log) · [原件摘要](guest-r017-receipts.log) · [探针](r017-live.py) · [命令退出码](exit-codes.tsv)

R123 在来宾内正常关机，核对原 R37 快照、既有 VM 状态、OrbStack 及 R35 容器身份。完整源、正式包及私有原件留存，本轮无删除。下一轮继续实际 NAT 与原接管退役后逆向，随后按原台账核对候选和四网关终验。[停放](hypervisor-stop.log) · [空间](cleanup.tsv)
