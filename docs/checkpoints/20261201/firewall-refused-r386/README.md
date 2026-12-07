# R386 · 恢复失败的启动不再封闭：网关保持放行，只记录失败原因（kura-networking `3b40be2`）

用户 2026-12-08 决定（取代 12-07 的“落到封闭规则”）：“只报告恢复失败……失败放行，只记录失败原因。”R380 的封闭规则（INPUT/FORWARD DROP）撤掉；恢复被拒的那次启动，内核保持启动自带的状态——没有任何规则、策略全是 ACCEPT——所以 LAN 侧服务（DHCP 服务端、DNS、Kura 的 443、恢复端点 9443）和管理通道都照常应答；失败原因写进 `boot-restore/refused.json`（原因、profile、启动号、根身份、时间），`--disposition status` 以 `refusedRestore` 报出，下一次恢复完成时删除。R342 的处置命令（`abandon-restore` / `complete-restore`）不变。出包 `networking-r386.deb`（`…3b40be2-386`，SHA-256 `6a984efe…`），正式测试 2,299 项 0 失败（[build](build)）。

用户同日还说到“R374、R342 可以让 Agent 重启一次 Kura——手动，或默认重启一次”：本版**只做手动**。原因写在这里：这两种拒绝都不在 Kura 进程里——R374 是原生 worker 按当前根设备号算出的作用域与历史不符，R342 是启动脚本读到别的启动留下的记录；重启 Kura 之后两边照旧拒绝。能解的是处置命令（R342）和整机重启（R374，设备号回去）。要让 Agent 默认重启一次也可以加，但对这两种已知原因没有帮助，所以没有擅自加。

## 发行集上的实证（[evidence](evidence)，`python3 -B verify.py` 退出 0）

Core 用移动后的标签包（`1a23894`），Networking 换成新包；全新容器，根设备号全程 44；66 个记录步骤退出码全 0。

“对端”= 另一个命名空间里的 192.0.2.2，主动连网关的端口（6 秒无应答记为丢弃）。

| 场景 | 结果 | 证据 |
| --- | --- | --- |
| 安装启动（对照） | 规则生效（nft 361 行）；对端连 22、443 能到，9443 被站点规则丢弃 | [state](evidence/state-install-boot.log) · [channel](evidence/channel-install-boot.log) |
| **(a) 别的启动留下的恢复记录**（R342 做成可控），冷启 | 恢复被拒；**内核保持默认**（两族各 3 行，策略全 ACCEPT，nft 0 行）；`refused.json` 记着原因；`status`：`pendingRestore` 有记录、`refusedRestore` 有原因。**对端连 22、443、9443 全能到**——LAN 侧与管理端点都没被封。Kura、Agent、合法 Main 照常。Kura 自己的防火墙更新仍被拒（发布端拒绝未决恢复，与内核无关） | [state](evidence/state-refused-a.log) · [channel](evidence/channel-refused-a.log) · [status](evidence/disp-status-refused-a.log) · [putfw](evidence/putfw-refused-a.log) |
| `complete-restore` | 退出 0；站点规则当场回来（nft 362 行），`refused.json` 删除，对端连 9443 又被丢弃；下一条更新生效 | [disposition](evidence/disp-complete-restore.log) · [state](evidence/state-after-complete.log) · [putfw](evidence/putfw-after-complete.log) |
| **(a2) `abandon-restore`** | 记录归档；这次启动保持放行（对端 443/9443 能到），`refused.json` 仍在；下一次启动自己恢复，记录删除 | [state](evidence/state-after-abandon.log) · [next boot](evidence/state-restored-by-boot.log) |
| **(b) 发布历史在别的作用域下**（R374 做成可控），两次冷启 | 每次都被拒并**放行**（内核默认、原因 `Original firewall publication is pending`）；`dpkg -i` 换版包被拒（`Cannot maintain Networking packages: Original firewall publication is pending`） | [state](evidence/state-refused-b.log) · [refused](evidence/netup-refused.log) · [second boot](evidence/state-refused-b2.log) |
| 作用域重新配对后冷启 | 产品自己恢复：规则回来、记录删除；换版包（`…-387`）被接受 | [state](evidence/state-paired-again.log) · [apply](evidence/netup-apply.log) |
| (c) 再冷启三次 | 每次 5 项发布完成、0 失败、规则 361 行；`status` 干净 | [final-1](evidence/state-final-1.log) · [2](evidence/state-final-2.log) · [3](evidence/state-final-3.log) |

处置入口的拒绝照旧：非 Root 126、未知处置 1、没有待处置记录时 `abandon-restore` 1（[disp-negative](evidence/disp-negative.log)）。veth 出现和防火墙更新都没有让 Kura 重启（三次 InvocationID 相同）；journal 里 4 次拒绝各有一行“left open … recorded”，没有 oom/kill。

## 如实登记

- 12-07 的 R380 封闭规则及其三次返工保留在 [R380](../firewall-disposition-r380/README.md)，本检查点取代其中“封闭”的结论；“写在别的 Root 作用域下的历史没有处置”的结论不变。
- 与 R380 的同一场景对比：封闭时对端连 443/9443 被丢弃；现在全能到。这就是“放行”的实际含义——异常启动里网关没有防火墙，直到下一次正常启动或处置命令。
- Kura 在恢复被拒的启动里自己的防火墙/NAT 发布仍被拒（发布端的原因），所以那种启动里**既没有站点规则也没有 Kura 的开放端口与 NAT**；LAN 侧设备经网关上网需要 NAT 时，在那次启动里不成立——这是放行的代价，按你的决定接受。
