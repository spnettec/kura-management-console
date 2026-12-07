# R374 · 冷启后防火墙与 NAT 发布失败：复现并定位——根文件系统设备号变了的那次启动，被当成另一个 Root

R369 的两次冷启、R372 的第 5 次、R373 的第 1 次冷启都出现过同一现象：启动脚本拒绝恢复站点防火墙（`Cannot restore site firewall rules: Original firewall publication is pending`），Kura 该次启动的防火墙与 NAT 发布全部被发布端拒绝，**那一次启动里内核没有 Kura 的任何规则**。本轮循环冷启、在第一次出现失败时停住保留现场，读到了发布端的记录。**定位结论：防火墙发布的 Root 作用域把根文件系统的设备号算在内；这些容器大多数启动时根设备号是 44，偶尔是 49 或 54——设备号一变，此前每一次发布在这次启动看来都属于“另一个 Root”，于是全部判为未完成。** 关联 #1、#6、#12 与 [R342](../bilingual-firewall-r342/README.md) 的待定处置；不改签收，完整父项仍 **6/12**。

## 做法

全新发行集容器 `yofc-firewall-cold-catch-r374-20261207`，Root inode `14914885`，六包与 R300 相同。安装启动后读一次，然后重复“`systemctl poweroff` → `docker start` → 等 Kura → 25 秒后读”：Kura 日志新增行、内核规则、单元状态、整个 journal、`/var/log/kura.log`。**第一个出现发布失败的启动就停**，把 `/var/lib/kura-legacy-firewall` 与日志拷出来，容器保留供只读检查，检查完关机删除。[run.sh](control/run.sh) · [fw.sh](control/fw.sh) · [units.sh](control/units.sh)

前 22 次冷启没有失败（宿主上没有别的负载）；随后给宿主加了 10 个忙循环，**紧接着的第 23 次冷启就失败**。

| 启动 | 根设备:inode | 发布失败 | nft 行数 | iptables filter 行数 |
| --- | --- | --- | --- | --- |
| 冷启 1–22（每一条读数） | `44:14914885` | 0 | 361 | 24 |
| **冷启 23** | **`49:14914885`** | **12** | **0** | **3**（只剩三条默认链，策略 ACCEPT） |

逐次读数全表：[caught-summary.txt](evidence/caught-summary.txt)。四次场景对照：R372 的失败启动是 `54`（其余 44）；R373 唯一的一次冷启是 `49`；R369 的记录里当时就写着“Root 设备号跨启动会变、只比 inode”。本轮与 R370、R371 里设备号保持 44 的启动，一次都没有失败。

## 发布端说了什么

冷启 23 的 journal（[journal-cold-23.log](evidence/journal-cold-23.log)，主机名已略）：

```
05:15:47.207  firewall[81]: Cannot restore site firewall rules: Original firewall publication is pending
05:15:57.014  setpriv[826]: Firewall publication failed: UNPAIRED: original firewall request
05:15:57.017  setpriv[801]: Kura firewall publication refused: NO_FIREWALL_RESULT
              （05:15:58、05:15:59 ×3、05:16:00 同样五对）
```

Kura 一侧（[kura-cold-23.log](evidence/kura-cold-23.log)）：`Failed to apply firewall configuration` ×2、`Failed to set Firewall Flooding Protection` ×3、`Failed to apply network configuration`（`Failed to replace all NAT rules with new ones for interfaces: []`），每次的原因都是 `java.io.EOFException: Incomplete firewall publication response`——与 R369 的记录一字不差。Kura 进程、Agent、HTTPS 照常起来；`main-cold-23.log` 仍是合法 Main。

## 现场里的记录说明什么

- **发布历史是完整的**：`/var/lib/kura-legacy-firewall/publication/` 里 178 个 `.intent` 对应 178 个 `.result`，没有缺结果的意图，没有 `.staged`，发送端没有 `pending` 文件，上一次启动（冷启 22）的 6 次发布全部 `UNCHANGED`、规则在生效。[caught-state.log](evidence/caught-state.log) · [发布历史](evidence/caught/var/lib/kura-legacy-firewall/publication)
- **每一次发布记录的 `rootScope` 都是同一个值** `2c8f0e07aa2e…`。
- **这个值怎么来的**（kura-networking `distrib/src/main/resources/scripts/kura_firewall_maintenance.py` 的 `publication_scope`）：`sha256(['kura-firewall-publication-v1', machine-id, 根目录的 st_dev, 根目录的 st_ino, 发布目录的 st_dev, 发布目录的 st_ino])`。发布目录与根目录在同一个文件系统上，设备号一起变。
- **用这台容器的实际值算**（[caught-scope-analysis.txt](evidence/caught-scope-analysis.txt)）：两个设备号都取 44 → `2c8f0e07aa2e…`，与 178 条记录一致；都取 49 → `eeb70d38…`，即这次启动看到的值。
- **启动脚本怎么用它**（同一个文件的 `pending_publication` → `complete_publication`）：逐条核对历史发布，`intent.rootScope != 本次作用域` 就判这条未完成；有任何一条未完成就报 `Original firewall publication is pending`，不恢复站点防火墙。发布端对 Kura 这次的请求回的是 `UNPAIRED: original firewall request`（原文如此；发布端是随 Core 包的原生程序，它的源码本轮没有读，这一步的对应关系是由两侧行为推出来的）。脚本这一侧是设计好的“另一个 Root 的发布不拿到新的一次派发里去”，不是漏判。
- **失败的启动不留下新的发布记录**，所以只有设备号回到记录时的那个值，下一次启动才自己恢复：R372 的冷启 6（回到 44）恢复了。R369 相反——它的安装启动与第一个生命周期是 **54**，记录都写在 54 下，之后两次冷启都是 **44**，于是连续两次失败（[R369 的 Main 读数](../dp-install-r369/evidence/main-after-cold.log)）；那之后没有再冷启。设备号回不去的话，这个状态会一直保持。

## 这是谁的问题

- **环境**：OrbStack/Docker 里根文件系统是 overlay，设备号是内核挂载时分配的匿名编号（`findmnt /` → `0:49`），大多数启动得到 44，宿主有负载、挂载次序变化时会得到别的号。实体设备（eMMC、SATA、SD）与 VM 磁盘的设备号由主次设备号决定，启动间稳定；本轮没有在任何实体机或 VM 上单独读过根设备号，R342、R345、R346、R348 的真实重启里没有出现过这条拒绝。
- **产品**：作用域把设备号算进去，是“换了 Root 就不认”的保守设计；代价是——设备号真的变了的那次启动，**站点防火墙不恢复、Kura 的防火墙与 NAT 也不发布，网关在那一次启动里没有包过滤**（iptables 三条链都是 ACCEPT）。它属于 [R342](../bilingual-firewall-r342/README.md) 那一类“启动期恢复被拒、没有产品内处置”的同一个家族，触发条件不同（那次是恢复被中断留下未决记录；这次是设备号变化）。

## 需要你定的

1. **本版怎么算**：(a) 记为容器环境的限制，产品不改——验收脚本每次启动后核对根设备号，设备号变了的启动不计入发布结论，并在运维说明里写明；(b) 改产品：作用域不再把设备号算进去（只留 machine-id 与两个 inode），要动 kura-networking 的脚本、发布端和 Java 一侧的取值，重出 Core 与 Networking 并复验。
2. **配不上 Root 的那次启动应该是什么状态**：现在是“不恢复也不发布、内核保持默认 ACCEPT”；是否应该改成拒绝启动 Kura 的网络服务或落到一个封闭的默认规则。
3. 对 R342 的处置命令是否一并考虑这一种触发。

## 如实登记

- 循环是“失败即停”，所以设备号变化的概率没有量出来：本场景 23 次冷启里 1 次（加了宿主负载后的第一次）；此前 R369、R372、R373 共 3 次。没有验证“去掉负载后设备号一定不变”。
- journal 的正向对照这次写对了：`r374-probe` 写入的行能按标识读回（[journal-cold-23.log](evidence/journal-cold-23.log) 末尾一行 `r374-probe[1100]: journal probe`）。
- 每次启动 `dnsmasq.service` 都是 failed（基础镜像里 `named` 占着 53 端口），与本轮无关。
- 容器在只读检查后关机（退出 0）并删除，OrbStack 与 Parallels 的 VM 清单与入场相同；入场时 `docker ps -a` 的清单少了两个早已退出的旧场景容器（r190、r208），退场时它们在列表里、状态与更早的记录相同，本轮没有碰过它们。
- 来宾里的文件按原样拷出；每轮拷出的 23 份累计 Kura 日志与 journal 只留了失败前后的几份，其余留在工作区现场（见 [NOT-COPIED.txt](evidence/NOT-COPIED.txt)）。
