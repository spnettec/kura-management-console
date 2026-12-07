# R370 · 发行集上防火墙与 NAT 发布在安装启动、四次冷启和一次 Kura 重启后逐次读回：六次都完成、规则生效

起因：[R369](../dp-install-r369/README.md) 的两次冷启后，Kura 的防火墙与 NAT 发布失败（`Incomplete firewall publication response`、`Failed to replace all NAT rules`）。本轮在不做任何部署包操作的发行集上逐次启动读回。结论在本轮是“没有复现”；**故障后来在 [R372](../firewall-cold-stress-r372/README.md) 复现、在 [R374](../firewall-cold-catch-r374/README.md) 定位：根文件系统设备号变化的那次启动被当成另一个 Root。** 不改签收，完整父项仍 **6/12**。

## 做法

全新发行集容器 `yofc-firewall-boot-r370-20261207`，Root `44:14901634`，六包与 R300 相同。每次启动后读三样东西（来宾内只读）：Kura 日志新增行里的发布失败数、完成数、被拒原因；内核里的实际规则（`nft list ruleset`、`iptables -S`、`iptables -t nat -S`）；相关单元状态。读完一次冷启一次，共四次，最后一次启动后再 `systemctl restart kura` 读一次。[run.sh](control/run.sh) · [fw.sh](control/fw.sh)

| 读数 | 发布失败 | 完成 | 实际规则 | 根设备:inode |
| --- | --- | --- | --- | --- |
| 安装启动后 | 0 | 5 | nft 361 行；filter 24 行；nat 25 行 | 44:14901634 |
| 冷启 1–4 后 | 0 | 各 5 | 同上 | 44:14901634 |
| Kura 重启后 | 0 | 5 | 同上 | 44:14901634 |

来宾拷出的 Kura 日志全文：`Incomplete firewall publication response` 0 次、`Failed to replace all NAT` 0 次，`Update NetworkConfigurationService... Done` 6 次、`Activating FirewallConfigurationService... Done` 12 次。[读数](evidence/fw-cold-1.log) · [退出码](evidence/exit-codes.tsv) 19 条全 0

## 如实登记

- **本轮读不到发布端自己的原因**：这个容器的 journal 里没有任何 systemd 单元行，`fw.sh` 里按单元过滤的两段是空的；它能说明的只是“Kura 这一侧没有失败”，不能说明“发布端没有拒绝”。R372 起加了正向对照（往 journal 写一行再读回）。
- `fw.sh` 里有一行无害的 `cd`（指向不存在的目录，报错后继续）；行数计数文件因此写在来宾的默认工作目录，六次读数的行号区间首尾相接。
- 每次启动 `dnsmasq.service` 都是 failed（`port 53: Address already in use`，基础镜像里跑着 `named`），与本轮无关，R372 的说明里有记录。
- 容器用后删除，其余环境不变。
