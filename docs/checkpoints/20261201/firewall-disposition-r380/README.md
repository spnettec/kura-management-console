# R380 · 配不上 Root 的那次启动不再敞着：拒绝恢复即落封闭规则；R342 的处置命令通过实证（kura-networking `5f8d68f`）

用户 2026-12-07 的三项决定：R374（根设备号变了的那次启动）**产品不改**，记为环境限制；配不上 Root 的那次启动**应落到封闭的默认规则**（是）；**与 R342 的处置命令一并考虑**（是）。关联 #6、#1、#12；不改签收，完整父项仍 **8/12**。

## 改了什么（kura-networking `5f8d68f`，分支 `heyoulin-kura`，在标签之后）

1. **启动恢复被拒时不再敞着。** 以前启动脚本拒绝恢复后只退出 1，内核停在启动自带的状态——不过滤（R374：矩阵里 19 次启动没有一条 Kura 规则）。现在同一个入口在拒绝之后落一组封闭规则：IPv4、IPv6 两个族的 INPUT、FORWARD 为 DROP，OUTPUT 为 ACCEPT，清空各表，只放行 loopback、网关自己发起的连接的回包（管理通道是 Agent 向外发起的连接）、ICMP 与 IPv6 邻居发现、DHCP 客户端和 SSH 22；写 `boot-restore/closed-fallback.json`，下一次恢复完成时删除。Agent 拥有防火墙、或启动器只被要求给出共享模型时不适用；**取不到 dpkg 锁的调用什么也不做**（包维护可能正在自行恢复）。
2. **Root 的处置入口** `/opt/eclipse/kura/bin/firewall --disposition status | abandon-restore | complete-restore`：`status` 报出有没有待处置的恢复记录、封闭规则和未结算的发布历史；`abandon-restore` / `complete-restore`（R342）把别的启动留下、之后每次启动都拒绝的 `pending.json` 核验后连回执归档到 `boot-restore/dispositions/`，前者把站点规则留给下一次启动，后者当场恢复。

没有为“写在别的 Root 作用域下的发布历史”（R374）做处置：见下面“被实证否决的三稿”。这类启动保持封闭，直到某次启动重新配上自己的 Root。

出包：按 R297 的配方与缓存链从分支头的独立工作树构建，正式测试 **2,299 项 0 失败**（R297 的包 2,293 项；其后 `41e6397` 等提交加了 5 项，本轮再加 1 项；启动脚本的 Python 测试 52 项另计，含本轮新增），`networking-r380.deb`（`3.0.0~git20261207142943.5f8d68f-380`，SHA-256 `b0dbb2d8…`）。原件在工作区 `.management-restart-20261201/firewall-disposition-r380/artifacts/`。

## 发行集上的实证（[evidence](evidence)）

发行集六包、Networking 换成新包（Core 仍是标签 `9b62139d88` 的包），全新容器 `yofc-firewall-disposition-r380-20261207`，整个场景根设备号都是 44（没有碰到 R374 自然发生）。67 个记录步骤退出码全 0；读数脚本只读（登录、REST、读内核规则），写入只有下面写明的三样：一条别的启动的恢复记录、发布目录的重新创建、一条防火墙配置更新。

“另一个命名空间里的对端”= 一对 veth，网关端 192.0.2.1、对端 192.0.2.2；对端主动连网关的端口，6 秒没有应答记为丢弃（124）。

| 场景 | 结果 | 证据 |
| --- | --- | --- |
| 安装启动（对照） | 规则生效（nft 361 行）；对端主动连 22、443 能到，9443 被丢弃；一条防火墙配置更新（开放 5352/udp）200 且 5 秒内落到内核 | [state](evidence/state-install-boot.log) · [channel](evidence/channel-install-boot.log) · [putfw](evidence/putfw-baseline.log) |
| **(a) 别的启动留下的恢复记录**：把最近一条完成的恢复记录换个操作号和启动号写成 `pending.json`，冷启 | 启动恢复被拒（`Pending firewall restore belongs to different inputs, Root, boot or namespace`），**封闭规则落地**：两个族各 5、6 条带 `ACCEPT` 的规则；`closed-fallback.json` 记着原因。**Kura、Agent、恢复端点照常**（`main.sh` 全过，loopback 上恢复 HTTPS 200）；对端：22 能到，**443、9443 被丢弃**，ICMP 回显有应答；Kura 的防火墙更新（5353/udp）200 入库但**不生效**（发布被拒） | [state](evidence/state-closed-a.log) · [main](evidence/main-closed-a.log) · [channel](evidence/channel-closed-a.log) · [putfw](evidence/putfw-closed-a.log) |
| `complete-restore` | 退出 0，回执带恢复结果；站点规则当场回来（nft 373 行），`closed-fallback.json` 删除，对端又能到 443；下一条更新（5354/udp）200 且生效 | [disposition](evidence/disp-complete-restore.log) · [state](evidence/state-after-complete.log) · [putfw](evidence/putfw-after-complete.log) |
| 处置入口的拒绝 | 非 Root：`Permission denied`（126）；未知的处置：`Invalid firewall disposition`（1）；没有待处置记录时 `abandon-restore`：`No pending boot restore to dispose of`（1） | [disp-negative](evidence/disp-negative.log) |
| **(a2) 另一种处置**：再种一条记录，冷启 → `abandon-restore` | 退出 0；记录与回执归档，**网关保持封闭**（对端 443 仍被丢弃）；下一次启动自己恢复（nft 361，无封闭记录） | [state](evidence/state-after-abandon.log) · [next boot](evidence/state-restored-by-boot.log) |
| **(b) 发布历史在别的作用域下**（R374，做成可控）：把 40 条完整的发布记录逐字节复制进一个新建的发布目录（产品据目录身份算作用域，等价于设备号变了），冷启 | 每次启动都被拒（`Original firewall publication is pending`）并落封闭规则，**连续两次**；`status` 报 `pendingPublication: true`；`dpkg -i` 换版包被拒（`Cannot maintain Networking packages: Original firewall publication is pending`，旧包仍在、audit 空） | [foreign-scope](evidence/foreign-scope.log) · [state](evidence/state-closed-b.log) · [refused](evidence/netup-refused.log) · [second boot](evidence/state-closed-b2.log) |
| 作用域重新配对（把原目录改回原名）后冷启 | **产品自己恢复**：规则回来、无封闭记录、`pendingPublication: false`；更新（5355/udp）生效；换版包被接受（`…5f8d68f-381`），Kura 重启后合法 Main | [state](evidence/state-paired-again.log) · [apply](evidence/netup-apply.log) · [main](evidence/main-after-netup.log) |
| (c) 再冷启三次 | 每次 5 项发布完成、0 失败、规则生效；`status` 干净 | [final-1](evidence/state-final-1.log) · [2](evidence/state-final-2.log) · [3](evidence/state-final-3.log) |

另外两点读数：veth 出现、以及那条防火墙更新，都没有让 Kura 重启（三次读数的 InvocationID 相同）；Java 防火墙服务在每次更新时误报两次的 `firewall.open.ports absent from configuration; applying IPv4 safety default` 没有了（R344 的逐属性解析探针带着空的端口清单，不再被当成“缺失”）。

## 被实证否决的三稿（如实登记）

- **第一稿（`7f7eb9c`）**：封闭规则的五条放行规则**没有带 `-j ACCEPT`**——只有计数，随后落到 DROP。内核 trace：`iifname "lo" … (verdict continue)` → `policy drop`。实际效果是连 loopback 都封死，恢复端点、本机 REST、Agent 的回包全断。场景在第一个封闭启动就停在这里。[scene-attempt-1](evidence/scene-attempt-1/README.txt)
- **第二稿（`657f344`→`17e377e`，补了 ACCEPT）**：给 R374 加了 `adopt-publication`，在发布目录里写一张 `.adopt` 回执、教 Python 门禁认它。原生 worker 读同一个目录，只认 intent、staged、result，看到回执后**每一次启动恢复**都报 `UNPAIRED: unexpected firewall journal entry`——网关会一直封闭。同一稿上 (a)(a2) 的结果与上表一致。[scene-attempt-2](evidence/scene-attempt-2-adopt-receipt-refused-by-the-worker/README.txt)
- **第三稿（`1790188`，改成归档历史、从空历史开始）**：worker 不认识它面对的内核（`CONFLICT: managed rule 1 missing or out of order`），之后一次启动恢复“完成”了，却只留下空的受管链和 DROP 策略——网关对自己的监听也不通。[scene-attempt-3](evidence/scene-attempt-3-archive-breaks-the-worker/README.txt)

结论：没有 worker 自己的改动，这类历史既不能靠回执带过去，也不能靠清空重来。产品里现成的 `kernel-fh-v2` Root 域（`kura-firewall-publish --initialize-persistent-root`）以内核文件句柄为身份、不含设备号，但 `ROOT-IDENTITY.md` 写明 **OverlayFS 上不支持**，对 OrbStack 环境帮不上忙；实体机上 v1 的设备号本来就是稳的。

## 如实登记

- 第四次运行（最终包）中途我的驱动有一个未绑定变量，场景停了一次；续跑脚本又改了两次才接上（相对路径、重复标签）。产品步骤没有重做：中断前的读数在 [exit-codes.tsv](evidence/exit-codes.tsv) 前半，驱动是 [run.sh](control/run.sh) 与 [run2.sh](control/run2.sh)。
- 第二次运行里 Kura 在 13:47:28 自己重新启动过一次（`kura.log` 里新的 Equinox 容器、没有关停日志），在基线防火墙更新之后 12 秒、veth 出现的那一刻；第三、四次运行把顺序对调并加了 InvocationID 读数，没有再出现，journal 里也没有 oom 或 kill。**没有解释**，原样记录。 **2026-12-08 更正（[R390](../kura-restart-r390/README.md)）**：那次是驱动自己的冷启——`putfw baseline` 之后驱动种下别的启动的恢复记录（`foreign-pending-1`，13:47）并冷启，新容器 13:47:28 就是冷启后的启动；这个产品的冷启本来就不在 `kura.log` 里留关停日志。按原顺序在发行集上复现 24 轮（含冷启之后），Kura 一次都没有重启。
- 封闭状态下 LAN 侧的服务（DHCP 服务端、DNS、Kura 的 443）不可达——这是“封闭”的含义，不在放行清单里；如果现场要保留，需要你定。
- 封闭时被拒的那条防火墙更新留在配置里（200 入库），读回显示的是生效中的规则；它用的 `takeSnapshot=false`，冷启后回到快照值。
- R374 在本轮是做成可控的（发布目录换 inode），不是等设备号变；自然发生的那次在第一次运行的第一个冷启里见过（Root 44 → 147），当时落的就是缺 ACCEPT 的那稿。
- OrbStack 容器共享 VM 内核的 `boot_id`，容器冷启不变；所以“别的启动”在这里只能靠显式写进记录的启动号来造，实体机上每次启动它都会变。
