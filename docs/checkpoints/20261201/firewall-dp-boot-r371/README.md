# R371 · 部署包装上、建实例、卸载、实例留存、全部删除——每种状态下冷启，防火墙发布都没有失败：部署包不是原因

R369 的两次失败都发生在部署包（AB PLC DP）装过、卸过之后。本轮把同样的部署包生命周期原样走一遍，在四种状态下各冷启一次，并在每次启动后读防火墙与 NAT 发布。**四种状态都没有失败**：部署包与它的实例配置不是原因。真正的原因见 [R374](../firewall-cold-catch-r374/README.md)（R369 那两次冷启的根设备号与同场景其它启动不同）。不改签收，完整父项仍 **6/12**。

## 做法

全新发行集容器 `yofc-firewall-dp-boot-r371-20261207`，Root `44:14905389`。DP、上传与实例创建、卸载、删除的步骤与 [R369](../dp-install-r369/README.md) 相同（同一份 DP，SHA-256 `e67d47fb…`）。每次冷启后读 Kura 日志新增行、内核规则、单元状态，并把整个 journal 拷出来。[run.sh](control/run.sh)

| 冷启时的状态 | 发布失败 | 完成 | 实际规则 | 部署包读数 | 根设备:inode |
| --- | --- | --- | --- | --- | --- |
| 安装启动（没有部署包） | 0 | 5 | nft 361；filter 24；nat 25 | 无包、工厂未登记 | 44:14905389 |
| DP 已装、Driver 与 Asset 实例已建 | 0 | 5 | 同上 | 包在、bundle ACTIVE、工厂已登记、两个实例被跟踪 | 44:14905389 |
| DP 已卸载、两份实例配置留在快照里 | 0 | 5 | 同上 | 包不在、工厂未登记、两个 pid 仍在跟踪表、配置仍在快照 | 44:14905389 |
| 两个实例已删除 | 0 | 5 | 同上 | 跟踪表与快照里都没有了 | 44:14905389 |

[部署包各步](evidence/dp-install.log) · [读数](evidence/fw-instances-without-dp.log) · [退出码](evidence/exit-codes.tsv) 19 条全 0

## 如实登记

- 与 R370 相同的两条限制：journal 里没有 systemd 单元行（按单元过滤的两段为空），`fw.sh` 开头那行 `cd` 指向 R370 的目录（报错后继续，行号区间首尾相接）。四份 journal（[例](evidence/journal-instances-without-dp.log)）里没有 `firewall publication refused/failed` 行。
- 本轮没有把 `/var/log/kura.log` 拷出来，Kura 一侧的读数只在 `fw-*.log` 里。
- 容器用后删除，其余环境不变。
