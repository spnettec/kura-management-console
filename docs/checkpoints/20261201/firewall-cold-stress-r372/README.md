# R372 · 发行集连续八次冷启读回防火墙发布：第七次读数之前的那次启动复现了 R369 的失败，发布端的原因是“Original firewall publication is pending”

R370、R371 没有复现 R369 的失败。本轮在全新发行集上连续冷启八次，每次启动后读 Kura 一侧并抓发布端所在的 journal。**第 5 次冷启复现**：启动脚本拒绝恢复站点防火墙（`Cannot restore site firewall rules: Original firewall publication is pending`），Kura 该次启动的六次防火墙发布全部被发布端拒绝（`UNPAIRED: original firewall request` / `NO_FIREWALL_RESULT`），该次启动里内核没有 Kura 的规则（nft 0 行，iptables 只剩三条默认链）。下一次冷启自己恢复。原因在 [R374](../firewall-cold-catch-r374/README.md) 定位：那一次启动的根设备号是 54，其余是 44。不改签收，完整父项仍 **6/12**。

## 做法

全新发行集容器 `yofc-firewall-cold-stress-r372-20261207`，Root inode `14909739`。安装启动后读一次，然后八次“`systemctl poweroff` → `docker start` → 等 Kura → 25 秒后读”，每次读三样：Kura 日志新增行、内核规则、单元状态；每次把整个 journal 拷出来。来宾内只读。[run.sh](control/run.sh) · [fw.sh](control/fw.sh)

| 启动 | 根设备:inode | 发布失败 | 完成 | nft 行数 | 启动脚本（journal） |
| --- | --- | --- | --- | --- | --- |
| 安装启动、冷启 1–4、冷启 6–8 | 44:14909739 | 0 | 各 5 | 361 | `0 0` |
| **冷启 5** | **54:14909739** | **12** | 5（Kura 仍记 Done） | **0** | **`Cannot restore site firewall rules: Original firewall publication is pending`** |

冷启 5 的 journal 里，启动脚本拒绝之后是六对发布端行：`Firewall publication failed: UNPAIRED: original firewall request` 与 `Kura firewall publication refused: NO_FIREWALL_RESULT`（04:56:25–04:56:28）。[冷启 5 读数](evidence/fw-cold-5.log) · [journal](evidence/journal-cold-5.log) · [根设备号逐次](evidence/units-cold-5.log) · [退出码](evidence/exit-codes.tsv) 34 条全 0

## 如实登记

- **脚本里的 journal 正向对照写错了**（`systemd-cat` 把参数当成要执行的程序，一行也没写进去），所以 `fw-*.log` 末尾都是 `probe line(s) readable: 0` 和一行 `Failed to execute process`。事后在同一个容器里用标准输入重做了对照，写进去的行能按标识读回，并且确认发布单元是 `StandardError=journal`：[journal-positive-control.log](evidence/journal-positive-control.log)。Kura 一侧的计数与规则行数不受影响。**`fw.sh` 里按单元过滤的那一段（`_SYSTEMD_UNIT=kura-firewall-publish@*.service`）每次都是 `-- No entries --`，连失败的那次也是——这个过滤没有匹配上，不能用；发布端的行是从每次拷出的完整 journal 里读出来的。**
- 本轮是在别的任务（两个发行包的解包与逐文件比对）同时占用宿主时跑到冷启 5 的；之后的 R374 在没有其它负载时连续 22 次冷启都没有复现，加载宿主负载后的第一次冷启就复现。负载与根设备号变化的关系见 R374。
- 每次启动 `dnsmasq.service` 都是 failed（基础镜像里 `named` 占着 53 端口），与本轮无关。
- 本轮没有把 `/var/log/kura.log` 拷出来。容器用后删除，其余环境不变。
