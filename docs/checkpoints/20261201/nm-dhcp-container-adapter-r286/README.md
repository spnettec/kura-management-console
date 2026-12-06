# R286 · OrbStack 来宾上 Core 的 DHCP 单元保持 `NoNewPrivileges=yes`（修复 lxc 全局 drop-in 的覆盖）

父项 #5、#6、#12。本文于 2026-12-07 按 [OPEN-TASKS 的 R286 记录](../20261116/OPEN-TASKS.md) 与本目录的 [verify.py](verify.py) 补写：当时的提交 `fb988409` 只带了证据、校验脚本和清单，没有 README，台账里的链接一直指向不存在的文件。**没有新增证据，结论以台账记录和 `verify.py` 的断言为限。**

## 结论（台账 R286）

R284 发现 OrbStack 来宾把 systemd 的 lxc 全局 drop-in（`zzz-lxc-service.conf`，`NoNewPrivileges=no`）盖在 `kura-dhcp.service` 自带的 `NoNewPrivileges=yes` 上，DHCP 准入因此拒绝。本轮（用户核定 OrbStack 来宾为可接受环境）为 `kura-dhcp.service` 与 `kura-dhcp-service@.service` 打包 vendor 最后生效的 drop-in（kura `265e788`，含 cohort 读取上限与模板实例回归），在 OrbStack VM 首装与原位升级均有效：DHCP actor 不再拒绝（0 次），守护进程 `NoNewPrivs=1`。

## 证据（`verify.py` 冷读核对）

| 项 | 文件 |
| --- | --- |
| Core 提交与包摘要 | [r286-core-lineage](evidence/r286-core-lineage) · [r286-core-sha256.txt](evidence/r286-core-sha256.txt) |
| 回归与构建退出码 | [r286-exit-codes.tsv](evidence/r286-exit-codes.tsv)（六项全 0） |
| 首装 | [r286-vm-install.log](evidence/r286-vm-install.log) |
| 原位升级到第三版 Core `…03854.265e788-1` | [r286-vm-core3-upgrade.log](evidence/r286-vm-core3-upgrade.log) |
| 终态：两单元的 drop-in、`nnp=1`、`refused=0` | [r286-vm-final-state.log](evidence/r286-vm-final-state.log) |
| 打包的 drop-in | [r286-deb-config-zzzz-kura-dhcp-no-new-privileges.conf](evidence/r286-deb-config-zzzz-kura-dhcp-no-new-privileges.conf) |

## 未通过的（台账原文）

NM writer handover review 仍 `CONFLICT`，DNS 监听模型未满足（`port=0`），当时未定位，**不作通过**。R284 VM 因第一版超限构建停在 fenced half-configured，当时停放保留。
