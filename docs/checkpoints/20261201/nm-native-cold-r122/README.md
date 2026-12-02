# R122 同 Root 自动冷启与内核规则等价

2026-12-02。补父项 #3、#5、#6、#9、#12。完整验收 **3/12**。

在独立 Ubuntu 26.04 ARM64 Parallels `c6acf2ae-42be-4975-9c9a-cdb387bb5cc7` 先装 Agent，再装 Core、Networking。Core `5be18a5433`、Networking `017fe03`、Agent 和 observer `c259be3` 使用 R121 原正式包逐个核对 SHA-256。系统 Root `2050:2`、writer Root `2050:2884735`。原接管 `76cc98fa-e360-4000-9a25-19de1432262e` 已提交，原写入 `9ff35f3a-25c8-4ec8-bc4d-6f6c37281d2b` 将同一持久连接写为 `192.0.2.13/24` 并归档。[制品](artifacts.tsv) · [机器](new-identity.txt) · [VM 与快照](clone-after-restore.log) · [原接管与回执](guest-prepare-cold.log)

首次冷启 `f79078cb-02bf-4416-8ea6-7033caa2ed4d`，发布器和恢复器恢复 157 条规则，原 Core 与 Agent 均启动。启动日志显示 dracut initramfs 中的 systemd-networkd 在 0.889 秒前给隔离口取得 DHCP，后续 NetworkManager 接用该地址并生成临时连接。原 profile 仍保存 `.13/24`，第一次探针因激活的是临时连接退出 21。[首次冷启](guest-cold-without-scope.log) · [启动日志](guest-network-readback.log)

在首次冷启用实际 Netlink 代际、包含规则顺序及句柄的规范 JSON、Core 已安装 worker 读取的双族摘要和三份回执验证重复调用。两入口返回 `NO_PUBLICATION_REQUIRED` 与 `ALREADY_REBOUND`，规范见证、两族摘要、代际 3 及三份原回执全部一致。原始 `nft` JSON 的整文件 SHA-256 变化。[重复调用和见证](guest-repeat-witness.log) · [读取实现](netfilter-witness.py)

仅在 R122 将按隔离网卡 MAC 匹配的 unmanaged 规则纳入 dracut initramfs。备份原 initrd，核对嵌入文件和通用 DHCP 模块，其他网口保留通用早期 DHCP。完全关机后同 Root 启动至 `224987c0-e64f-49e8-9779-3629c0731a72`。实际顺序仍为 Networking 4845356 μs、Agent firewall 5724298 μs、NetworkManager 6745502 μs。原持久连接 `20e2c56f-242d-47a1-bcf3-12a492124548` 自行成为活动连接，地址 `.13/24`。正式 Core Main 1773 为 Java 并持 FD9。`check-core` 返回 `REBOUND` 且 Agent 注册当前 Core，中心保持关闭。[隔离规则与原镜像摘要](guest-initrd-scope.log) · [冷启](guest-cold.log) · [同启动代继续](guest-cold-continue.log) · [已安装载荷](guest-final-after-scope.log)

第二次冷启的首个探针记录活动 profile 后退出 1，清单之外的断点未定位。同一启动代只读核对活动服务、FD、原回执和零新事务后，带断点记录的续验退出 0。实际 successor `d3154959-4942-4e70-ab96-3f4e1af58b77` 先写 `.14` 并进入 `WAIT_CONFIRM`，再经正式 broker 回滚至 `.13` 和归档。checkpoint 回到 0，原接管租约、原写入回执和主路由保持一致。另一个补充日志探针少传参数退出 1；本轮自动激活和实写以现场状态、回执和有断点的续验为准。[续验](guest-cold-continue.log) · [原回执与 successor](guest-cold-continuity.log) · [退出码](exit-codes.tsv)

旧 R017 读者的实际阻断可复核。规范 writer Root 是 `0:0:700`，其历史锁及事务目录组为实际 `kura-management` GID 984。旧 GID 0 检查给出 `UNVERIFIED`，显式 GID 984 则在 Root 校验被拒绝。后续 R123 用真实 NM 事务复验修正后的 R017。R122 正常关机，原现场及未决原件保留。公开日志遮盖夹具 DHCP 地址和 MAC。此试验限虚拟隔离接口。[旧读者现场](guest-initrd-readback.log) · [正常关机](cold-hypervisor-stop.log) · [空间](cleanup.tsv)
