# R220 · 非 root Agent 受托 VLAN 在原 Root 换版、回滚与冷恢复

2026-12-03 至 12-04。父项 #5、#6，并补 #3 的实际同版 companion 换版。独立 Debian 13.7 ARM64 systemd 容器 `3c24bbec8c80c3de38891acec27f49ce1bfb1001aee1533c5be52764ed0f650f`，系统 Root `1048610:13034766`，writer Root `1048610:13037847`，boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。无宿主挂载或 Docker 网络。正式六包以 Agent 先于 Core 安装，Agent 常驻且中心通道关闭。测试 VLAN 220 的网关和对端各有独立网络命名空间，均无默认路由。[现场](evidence/create.log) · [原制品](evidence/stage.log) · [基础 VLAN](evidence/baseline-tagged-udp.log)

## 接管后发现的缺陷

普通 Core 创建 VLAN 220 后，原 UUID 为 `8310617d-99c7-4148-bbc0-86776d0ca892`，父口 `y220trunk`，地址 `192.0.2.10/24`、`2001:db8:220::10/64`。实际 Agent UID 996、CapEff 0、NoNewPrivileges 1。原号 `1e842d60-693f-4bc7-a097-5c067dd406b6` 完成加密来源、双围栏、原 JVM 排空、nft 批次、策略初始化和正式启动交接。规则总数 159，114 条取得原号接管标记。Core Main 从 4464 切换至 9069，写入者审查为 `CURRENT_CORE_VERIFIED`。[转交](evidence/commissioning.log) · [受管启动](evidence/startup-handover.log) · [接管后的报文](evidence/adopted-baseline-udp.log)

旧包 `30d02f51051d7d80847c8971402c0b44984c9b91` 在正式 broker 的 `prepare` 返回 `UNSUPPORTED`。接管号与 VLAN 配置保持，未生成 VLAN 事务号、意图或检查点。实际 NetworkManager 设备类型为 VLAN，持久和运行态的 VLAN 属性逐项一致。候选编译器只准入持久 Ethernet profile。Agent `df4e8f38504e6a0bb2f156e5a030b90ff9448b70` 将准入扩展到已激活的持久 VLAN 的 IP 配置，要求两侧 VLAN 组一致，沿用原来源摘要、持久版本 CAS、检查点与受托身份。保持原 VLAN 父口和标签，Ethernet 专属修改或未知配置组继续拒绝。旧实现定向用例失败，修复后测试核对两族候选以及拒绝条件。[旧包拒绝](evidence/vlan-rollback.log) · [原状态只读核对](evidence/refused-state-confirmed.log) · [旧实现回归](evidence/red-vlan-candidate.log) · [修复后回归](evidence/focused-vlan-regression.log)

## 正式同 Root 换版与业务

从登记的 Git 源码和已发布的协议源包离线编译，Rust 1.95 ARM64，使用 `native-nonroot-v1`。配对版本 `0.1.0~r220.df4e8f3-1` 通过实际 Debian 版本顺序检查。沿原初始化 `939d3721-050d-4fcd-9a7b-01185a403988` 和维护号 `708bf2cb-427d-400b-929a-9b71ebd7ec37`，正式材料维护返回 `UNKNOWN` 意图并在 dpkg 安装两件同版包后结算为 `APPLIED`，`unitStarted=false`。普通维护入口曾因原材料授权拒绝，核对同 Root 无待续包意图后使用正式材料入口。换版的 VLAN profile、双围栏、租约及 NetworkManager PID 保持，合法 Main 与常驻 Agent 随正式显式启动换代。执行路径的 265 件载荷、实际 Agent ELF、Java Bridge 和 Core loader 均核对匹配。[维护拒绝](evidence/official-successor-admitted.log) · [原材料核对](evidence/original-material-maintenance-readonly.log) · [正式换版](evidence/official-material-successor.log) · [运行载荷](evidence/successor-main-observed.log) · [实装清单](evidence/successor-payload.log)

| 正式 broker 条件 | 实测结果 |
| --- | --- |
| 原号回滚 | `55ffc75a-e9ac-4995-91f6-fb4334a9fa7c` 进入 `WAIT_CONFIRM`，NetworkManager 创建一个检查点。两族实际变为 `.12` 与 `::12`，按原号回滚到 `.10` 与 `::10`，检查点归零，归档为 `ROLLED_BACK`。两阶段都有双栈实际 UDP 收发及同 VID 220 的四类帧。[事务与报文](evidence/vlan-rollback-live.log) |
| 原号确认 | `43d2dcb7-4075-4dd8-9286-3e6e9ca65539` 进入一个检查点，运行和持久地址均变为 `.13` 与 `::13`。原号确认后检查点归零，归档为 `COMMITTED`。确认前后两族端点数据和实际 802.1Q 标签均匹配。两笔事务均保持原父口和 VLAN profile UUID。[事务与报文](evidence/vlan-confirm-live.log) |
| 原 Root 冷恢复和历史 | 实际停止 Core、NetworkManager，只重建测试 VLAN 设备。VLAN ifindex 3→4，父口 ifindex 2 和对端命名空间保持。NetworkManager 以新 PID 恢复原 profile 和确认地址；Main 13856→17405，Agent PID 13479 保持。新的合法 Main 持原写者租约，Recovery HTTPS 200。两族新 UDP 往返带原 VLAN 标签，历史意图、日志和终态回执仍绑定原租约，19 份记录冷恢复前后字节一致。原三份 Core 快照均保持。[冷恢复](evidence/cold-rebuild.log) · [合法 Main](evidence/cold-convergence.log) · [原标签报文](evidence/cold-tagged-udp.log) · [历史](evidence/cold-owner-and-history.log) |

首个报文观察误把普通 Core 启用后的物理父口当作仍有活动 profile，核对实际 VLAN 的父口 ifindex 和持久绑定后修正。IPv6 Echo Reply 被对端抓到，网关 ping 进程未收到。VLAN 报文验收改用两族 UDP 回显与物理标签，Echo Reply 的结果独立保留。来宾首次复制候选包保留宿主用户归属，校验拒绝后仅修正两份候选文件及摘要清单的归属。冷重建后的首次探针在合法 Main 持有 FD 9 前结束，随后沿同一次实际启动等待并验证。全部退出码保留。[IPv6 探测](evidence/baseline-ipv6-state.log) · [候选文件归属](evidence/correct-successor-staging.log) · [步骤退出码](evidence/exit-codes.tsv)

## 制品、停放和缺口

| 正式产物 | SHA-256 |
| --- | --- |
| Agent ARM64 Debian | `82dcd325dafc655b15d8f9123b72d9d7be71a66926e44b152e2d913bc6855a38` |
| 同版 NetworkManager observer Debian | `e195ece0440384ddaa8dbb00ac4d81b2e08f185d3a75172e19f01fb1ba1c2dff` |
| Agent ARM64 ELF | `6a945402e379e7a14a2d90e6487e9633f7364ed032d24c0af6e32c526d7be7ff` |

Core `fb984b71cc4e7aa95da4f9612cf1b2699f8a9e31` 和 Networking `8d846353930ca0334e97cc72d3c01f65b9d3c986` 沿用登记包。18 仓当前分支均为 `heyoulin-kura`，六个发行构件的源码头和所用正式归档配对。Docker 镜像的 dpkg 配置排除 `/usr/share/doc/*`，observer 示例文档只核对归档，六个后继执行文件均和停机现场的实装摘要一致。[Agent 出品](evidence/agent-package.json) · [observer 出品](evidence/observer-package.json) · [实装校验](evidence/stopped-observer-payload.log) · [基础包](evidence/stage.log) · [源码谱系](evidence/source-lineage.log)

macOS 的 `cargo test --locked --offline nm::` 445 项通过、13 项忽略。Linux ARM64 从同一发行源运行相同范围，460 项通过、27 项忽略。Linux 正式 `cargo build --locked --offline --release`、Agent 和 observer 打包，以及回归全部退出 0。[macOS](evidence/host-nm-regression-summary.log) · [Linux ARM64](evidence/arm64-nm-regression-summary.log)

R220 达到 `poweroff.target`，Docker 退出 130、PID 0、无 OOM。停机冷读 25 件原证据，包括事务、租约、VLAN profile、Core 快照和原材料维护回执。R190 与 R21 原现场核对保持，R21 仍为唯一运行的测试 VM。两份可重建测试输出无进程或容器消费者，清理目录计量减少 3993076 KiB，两次清理窗口宿主可用空间合计增加 3972736 KiB，整轮宿主净减少 1700268 KiB。发行包、ELF、共享依赖缓存和原现场保留。原始场景、控制脚本和完整单步日志在工作空间 `.management-restart-20261201/nm-broker-vlan-r220/`。[停机](evidence/parked-state.log) · [原件冷读](evidence/stopped-original-read.log) · [保护现场](evidence/protected-after) · [空间计量](evidence/space.tsv)

完整父项仍为 **3/12（#2、#10、#11）**。#6 的 VLAN 已有普通创建与恢复，以及已接管持久 VLAN 的双栈写入、确认、显式回滚和同 Root 冷恢复。剩余的 VLAN 条件包括检查点到期和跨 boot/网络命名空间重建。其他待证范围包括受托 DHCP/DNS、Wi-Fi、modem、剩余双栈与 multi-WAN 组合、其他报文及 unsupported、退役和再次接管。[父项台账](../current-parent-audit.md)
