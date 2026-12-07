# R384 · 标签将移到的那组制品：Core `1a23894` + Networking `5f8d68f` 的发行集全新首装与冷启

用户 2026-12-08 决定 R379、R380 的修复随本标签发行（移动标签）。按 R373 的先例，移动之前先把**标签将指向的那组制品**当成发行集验一遍：Core 换成 R379 的包（`…1a23894-1`，SHA-256 `fcf4e2fc…`）、Networking 换成 R380 的包（`…5f8d68f-380`，SHA-256 `b0dbb2d8…`），其余四包与标签相同。全新容器 `yofc-release-set-r384-20261208`，按四网关安装器的步骤装；读数脚本只读（登录、REST、读内核规则），写入只有 R379 的三条配置更新（改回原值）。原件与核对在 [evidence](evidence)（`python3 -B verify.py` 退出 0）。

| 场景 | 结果 | 证据 |
| --- | --- | --- |
| 安装启动 | 六个包都是预期版本，`dpkg --audit` 空；Kura、Agent、恢复端点照常，合法 Main；每个 sibling 包的 bundle 全部 ACTIVE、REST 入口 200；防火墙与 NAT 5 项发布完成、0 失败、规则 361 行；`--disposition status` 应答且三项均为空 | [read](evidence/read-install-boot.log) · [main](evidence/installed-main.log) · [fw](evidence/fw-install-boot.log) · [state](evidence/state-install-boot.log) |
| R379 的两条行为在位 | 更新谁都不跟踪的 pid → **404** `No configuration definition for pid no.such.pid; nothing was updated`；同批里 H2 的值没有被改（900 → 900）；有定义的 pid 200/1000/900 照常；防火墙规则 PUT 之后 **0.027 秒**的第一次 GET 已含新端口，内核有该规则 | [undefined](evidence/verify-undefined.log) · [regression](evidence/verify-regression.log) · [window](evidence/verify-window.log) |
| 冷启 | 根设备号仍是 44；读数 PASS、规则 361 行、5 项发布完成；`status` 三项均为空；H2 的更新照常 | [read](evidence/read-cold-1.log) · [main](evidence/main-cold-1.log) · [fw](evidence/fw-cold-1.log) · [state](evidence/state-cold-1.log) |

21 个记录步骤退出码全 0；容器用后删除，OrbStack 与 Parallels 的 VM 清单与入场相同。

## 如实登记

- 只有一台容器、根设备号没变，所以没有碰到 R374 的封闭规则；封闭规则与处置命令的实证在 [R380](../firewall-disposition-r380/README.md)。
- 这不是四网关终验：R300 的四网关是在 `a04b2f5` 上做的，这组制品上没有重跑。
