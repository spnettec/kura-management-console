# R236 · 同 Root 交还及归档进程中断续接

父项 #5 和 #6 补证，关联 #3 和 #12。正式安装的 ARM64 Agent 在两处实际进程中断后均按原号续接。完整父项仍为 **3/12**（#2、#10、#11）。[命令退出码](exit-codes.tsv)

## 场景与制品

独立 Debian 13.7 ARM64 systemd 容器 `641998bd7279f2ea3242f6ac39311428c24c1a9f4819c4463417ba305fa3e835` 使用专属网络命名空间 `5:4026533397`，网络模式 `none`，无挂载卷。系统 Root `1048735:13103031`，writer Root `1048735:13105675`，Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。新接管号 `d21df3fb-50bf-49f1-a4a9-9ea855c068dd`，新 NM 事务 `d8e4fc8f-64f5-4c6f-9058-7b271996c3cf`，新恢复号 `rec-42eaaa80-97e9-481f-bfbb-591b65c41197`。[身份与原号](runtime-identity.log) · [最终现场](final-current-identity.log)

沿用 R235 正式 Agent `d95834571e91b2a98f34dced05eb7c35073f4604` 与配套 observer，版本 `0.1.0~r235.d958345-1`，runtime profile `native-nonroot-v1`。先装 Agent，再装已登记的 JDK 21 Core `9351c9739e`、Networking `d8c651b`、GWT、Deployment、Wires，逐包复算 SHA-256 和实装版本。核对六组件共 265 件载荷，并将已装 Agent ELF 逐字节与正式 deb 对比。Agent deb SHA-256 `f0b3206c53662685bed61685472571454eb67057a455eb656d4458d09d7cada4`，observer deb SHA-256 `de46ab0a67ce6ee7c3952238735b92501daf8609ced356a323f2f3a37d0ff47f`。[制品与提交](input-pins.tsv) · [实装配对](installed-pair.log)

独立源配置给出 `y236lan4 → y236wan` NAT 矩阵。正式 writer 修改 `y236edit` 地址，原 profile 的活动值和持久值均为 `203.0.113.3/24`，对端收到 ARP 响应，原号确认并归档。随后正式停机、退役、逆向和候选快照发布到达交还入口。首个 BIND 监听探针退出 1，实际检查发现运行进程仍用初始配置。等待 Kura 写入新配置后通过服务入口重载，原基线监听探针退出 0。[实际 NM 事务](confirmed-edit.log) · [正式交还审批](release-plan.log)

## 两处中断验收

- **交还。** 测试探针只跟踪 R236 正式 `native-nm-startup handback-release-apply` 的子进程。真实 Netfilter 83→84，已耐久记录原 `nat-issued`，完成五份启动原件中的第一份移动后，在第二次 `renameat2` 前向该进程发 SIGKILL，实际退出 -9。只读原号返回 `NM_HANDBACK_RELEASE_IN_PROGRESS`。随后的正式续接使用原号、原令牌和同一审查摘要，退出 0 并读回 `NM_HANDBACK_RELEASED`。内核代次保持 84，表外 229 条记录逐项相同，原派发回执、执行意图和五件启动原件的 inode 与摘要保持。[实际中断与续接](process-interruption-release.log) · [中断原号](release-read-partial.json) · [交还终态](release-continued.json)
- **普通 Main。** 原 systemd 入口启动了普通 Java Main。首个启动探针退出 1，探针未记录失败断言。保持同一进程与 InvocationID 只读复核，Main 35967、重启次数 0，实际应用 NetworkManager D-Bus provider，持有 fd 9 写租约，UID 为 `kurad`，`NoNewPrivs=1`，有效 capability 仅绑定低端口，HTTPS 已响应。原 profile、地址及 Kura 的 NAT 链保持。[首次探针后的状态](ordinary-main-first-state.log) · [同一 Main 只读复核](ordinary-main-readonly.log)
- **归档。** 正式 `native-nm-startup handback-archive` 写入原 head 和 intent 并迁移第一组路径后，在第二次 `renameat2` 前终止，实际退出 -9。四组中仅 firewall 已移动，覆盖 10/52 个路径。未完成时原交还读取被正式入口拒绝，退出 1。用同一接管号和交还回执摘要续接，返回 `NM_OWNER_ARCHIVED`，完整 52 个路径的设备号、inode、权限、组和文件摘要逐项相同。内核代次、规则与 Java Main 保持，原交还回执可再读。[实际中断与续接](process-interruption-archive.log) · [中断保留件](archive-partial-images.json) · [最终原件](archive-final-images.json) · [归档终态](archive-continued.json)

探针以独立的临时文件预检了 syscall 入口拦截时机。两个生产入口均由正式包提供，进程退出后由脚本通过正常入口续接。脚本及完整本机原件保存在工作空间的 `.management-restart-20261201/nm-interruption-r236/`。[时机预检](ptrace-fixture-probe.log)

## 停放、清理与剩余缺口

R236 经 systemd poweroff 到达 shutdown、unmount 和 poweroff 目标，Docker 显示 `exited 130`。停机后冷读七份原回执，SHA-256 全部匹配。R229 原容器、R190 原容器和 R21 原 VM 的现场身份核对一致。Docker、OrbStack 和 Parallels 运行清单回到本轮执行前状态，本轮没有增开 VM。[停放状态](parked-identity.log) · [关机日志](shutdown.log) · [冷读核证](cold-read-originals.log) · [R229](r229-after.log) · [R190 与 R21](protected-after.log)

已核对九份原制品和暂存副本摘要，停用临时制品服务并检查无文件消费者后清理 R236 包暂存，容器目录减少 251,800 KiB。清理窗口宿主可用空间减少 4 KiB。保留原制品、原已装载荷和现场。[空间计量](cleanup-space.tsv)

#5 仍需真实跨 Linux boot 的交还、合法恢复和再接管。#6 仍需跨 boot 或网络命名空间重建，以及原台账的其余网络矩阵。R21 占用唯一运行测试 VM 的名额，R139 原 VM 继续待验。本轮关闭的是同 Linux boot 内两个进程中断点。原外部延期类别沿用台账。

在证据目录执行 `shasum -a 256 -c SHA256SUMS` 核对去敏材料。
