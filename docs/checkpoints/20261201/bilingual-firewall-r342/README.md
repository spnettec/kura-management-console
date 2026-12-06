# R342 · 防火墙面板的中英文回读（真实浏览器）；全空快照下降级启动时 9443 可达但无可恢复项；启动期防火墙恢复被中断后站点防火墙跨 boot 失败（新发现）

父项 #4（原第 3 组“双语 provider 交互”、第 9 组“空/部分/不一致 CM 恢复”），关联 #6/#1 的未决操作恢复。全新发行集 VM `yofc-gw-15`（Core `a04b2f5` / Networking `729c661` / GWT `e03c807` / Agent `b3dc4b7`，双 WAN + DHCP/DNS LAN 基线）。完整父项仍 **6/12**。

## A. 中英文回读（Chrome + Playwright，经 `orbctl run` 回环中继，[脚本](evidence/r342-fw.mjs)）

中文会话 = `GWT_LOCALE=zh_CN` cookie + 中文登录页。防火墙面板左侧子页“Open Ports IPv4 / 开放端口 IPv4”，表格列：端口或端口范围、协议、允许的网络、允许的接口名称……

| 步骤 | 界面 | 产品侧核对 | 证据 |
| --- | --- | --- | --- |
| **英文会话**新建 5353/udp、`192.0.2.0/24`、`y289lan4` → Submit → Apply | 表格新增一行 | 网络 REST 读回含 `5353,udp,…`；内核 `-A input-kura … --dport 5353 -j ACCEPT` | [日志](evidence/r342-gwt-create.json) · [界面](evidence/r342-gwt-create-after-apply.png) · [REST/内核](evidence/r342-after-en-create.txt) |
| **中文会话**读 | 同一行 5353/udp 在表中，表头与菜单为中文（防火墙 / 开放端口 IPv4 / 端口或端口范围 …） | — | [日志](evidence/r342-gwt-read-zh.json) · [界面](evidence/r342-gwt-read-zh-read.png) · [中文面板发现](evidence/r342-gwt-discover-zh.json) |
| **中文会话**提交非法端口 99999 | 表单不关闭，字段旁红字 `无效的参数。指定要为入站连接打开的端口或端口范围（即3040：3050）`；表格不新增 | — | [日志](evidence/r342-gwt-invalid-zh-retry1.json) · [界面](evidence/r342-gwt-invalid-zh-after-submit.png) |
| **英文会话**提交同样的 99999 | `Invalid parameter. Specify port or range of ports (i.e. 3040:3050) to be opened for inbound connections` | — | [日志](evidence/r342-gwt-invalid.json) |
| 失败后**英文会话**读 | 表格不变（无 99999） | — | [日志](evidence/r342-gwt-read-after.json) |
| **中文会话**新建 8080/tcp → 提交 → 应用 | 表格新增 8080 | REST 与内核含 8080 | [日志](evidence/r342-gwt-create-zh.json) · [REST/内核](evidence/r342-after-zh-create.txt) |
| **英文会话**读 | 8080 行在 | — | [日志](evidence/r342-gwt-read-retry1.json) |

结论：防火墙开放端口这一 provider 的双语成功、失败与确认后回读成立；非法值在 GWT 表单层即被拒绝，同一条记录两种语言都能读到。

## B. 全空活动快照启动时的恢复端点（承接 [R341](../cm-recovery-r341/README.md)）

全空最新快照 → 真实 reboot：与 R341 相同的降级态（HTTPS 000、DHCP/DNS 未起、NAT/开放端口 0）。此时 `kura-key-recovery.service` active、9443 监听，用恢复 CA 访问 `https://localhost:9443/` 返回 200，`/api/inspect` 返回 `{"error":"UNAVAILABLE","schema":1}`——**端点可达，但没有可恢复项**（它只管钥，不管配置）；配置恢复仍只能文件级。[日志](evidence/r342-empty-after-reboot.log)

## C. 新发现：启动期防火墙恢复被中断后，站点防火墙跨 boot 失败，且没有产品内的处置命令

把真实快照放回最新位置并 reboot 后，HTTPS 与网络配置恢复，但 **`firewall.service` 失败、防火墙策略与 DHCP 没有恢复**：

- `firewall[185]: Cannot restore site firewall rules: Pending firewall restore belongs to different inputs, Root, boot or namespace`，`systemctl restart firewall.service` 同样失败 [日志](evidence/r342-restore-firewall-restart.txt)。
- Kura 侧每次发布被 Root 拒绝：`Firewall publication failed: UNKNOWN: unresolved original boot firewall restore` → `Kura firewall publication refused: NO_FIREWALL_RESULT`；Core：`Failed to apply firewall configuration … EOFException: Incomplete firewall publication response`；DHCP：`DHCP configuration refused`。[调查](evidence/r342-restore-firewall-investigation.txt) · [状态](evidence/r342-restore-pending-state.txt)
- 未决记录：`/var/lib/kura-legacy-firewall/boot-restore/pending.json`（绑定 boot `d6d044a2…`）+ 临时文件 `.restore-ck3ihq1x` [文件](evidence/r342-restore-pending-files.txt)。
- 成因（journal）：boot `d6d044a2…` 只存在 1 秒——来宾在 `firewall.service` 恢复进行中被关机（`code=killed, status=15/TERM`），恢复留下未决记录；之后每次启动都因为记录绑定的是别的 boot 而拒绝恢复，并被同一记录挡住所有后续发布 [启动链](evidence/r342-restore-chain-journal.txt)。这次中断是夹具误操作造成的（重复执行了一次 reboot 步骤），但它等价于“上电后 1 秒断电/重启”，是真实会发生的场景。
- 脚本里没有任何处置入口（`kura_firewall_boot.py` / `kura_firewall_maintenance.py` 只做检查，`check(hook, action)`）。
- **手工处置**（运维以 Root 把 `pending.json` 与 `.restore-*` 移走）后 reboot：完全恢复——`firewall.service` success、DHCP/named active、NAT 4/1、开放端口 5 条（含 5353/8080）、网络摘要不变、拒绝 0 [处置](evidence/r342-set-aside-pending.log) · [恢复后](evidence/r342-resolved-after-reboot.log)。

### 登记（待核定）

- 未决的启动期防火墙恢复按设计不可绕过（“UNKNOWN 不重放”），但结果是**站点防火墙与 DHCP 在之后每次启动都失败，且没有产品内的处置路径**。建议补一个 Root 授权的处置命令：核对该未决记录绑定的输入后，明确“完成”或“放弃”并留回执；在此之前至少把它写进运维说明（症状、日志关键字、手工处置步骤）。
- 与 #1/#6 的“已发生的 UNKNOWN 不可绕过”原则一致，这里缺的是“可处置”而不是“可绕过”。

## 现场与说明

- `yofc-gw-15` 用后删除，只留 R21（[清单](evidence/r342-vm-inventory.log)）。截图只保留三张关键画面（英文新建后、中文读回、中文非法值提示）。
- 退出码非 0：`install`（既有收尾）、`empty-relink`（降级启动后 relink 脚本的一段读回失败）、`set-aside-pending`（移走未决记录并重启 `firewall.service` 已成功，脚本随后因当时的规则计数为 0 而中止；reboot 另行执行）。
- 夹具返工：浏览器中继最初误用来宾侧脚本（连接被关）、GWT 按钮不是 `button` 角色、同一表单有多份隐藏副本（选择器改用 `:visible`）、模式名去掉 `-zh` 后才判断动作；全空步骤被重复执行了一次——这正是 C 节那条未决记录的来源，第二次执行的结果保留为 stale，不另作判定。
