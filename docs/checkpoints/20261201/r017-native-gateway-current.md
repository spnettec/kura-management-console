# 父项 #9 R017 本机授权界面实装

2026-12-01，在新的 Debian 13.7 ARM64 OrbStack VM 上，用实装 Cockpit 完成网关本机权限审查、停服、授权、原回执查询和重新激活。补父项 #3、#7、#9；累计 **1/12**，已验收父项为 [#2 单网关方案 A](client-ca-release-scope.md)。

## 现场与制品

- VM `yofc-r017-r11-20261201`，OrbStack ID `01M8R6GPK8NSVJ8ZNH8GXQSHSB`，Root `77:257`，boot `8bc993a6-9272-44d9-8734-6ee7ca5e1849`，machine-id SHA-256 `d27d795bc74cf31273dfd9aeba2e87d99ef06cfaf8e2f48451a7fd6b985ba3f9`。独立 PAM 管理员和普通账号，Cockpit 337，经宿主回环 SSH 转发。用 VM 的公开证书验证 `localhost`，浏览器限制为该证书公钥。此场景没有配置中心或连接数据库。
- 图形工具从中心 Git `073cfe15dcef3f86f2fc5121de51ac1ce836d5c0` 的独立源码归档构建。暂存清单 SHA-256 `c8f2da2e6abe835ca8a07e99c5ba8b13e9dffd93d8e2b8b44001ebdfbaf6471b`。正式 `installer-deb` 入口带 Cockpit、GTK 和权限代理，输出 `0.1.0~20261201073400.073cfe1-1`，SHA-256 `41d9bff28b9a3dd98206e233cc1a9e1043d8d7fb2789ef7f35a86cf955948f2c`。
- Agent `96c493f`（`native-nonroot-v1`）先装，随后用 [协议配对轮](protocol-release-current.md) 的 Core `228e0f2`、Networking `3f065f7`、GWT `7143fe7`、Deployment `cc7e0d8`、Wires `78a8ddd` 实装。六件输入的宿主和来宾 SHA-256 逐个一致。七件包均 `ii`，`dpkg --audit` 与图形工具 `dpkg --verify` 无输出，实际使用 JDK 21.0.13.1。 [包摘要](r017-r11/installed-package.sha256)

## 实际界面与原回执

1. 安装结束时，当前 profile 的 Agent 与 Core 均 inactive。使用现行网关安装入口完成初始初始化 `e206b792-0905-45dd-892c-16b2a85da012`、Kura peer 授权 `880d6f33-5a51-4566-9734-51a34c047fad`、材料读取授权 `4908659a-a32e-4b7b-949d-e81c8cd29482` 并初次启动两个服务及两个材料 socket。此次本机开关授权从 `NONE/READY` 开始。
2. 实际 PAM 普通账号和未提权的管理员会话无法读取身份或授予权限。管理员经 Cockpit 密码对话框提升权限后可以读取五个单元，运行时授权按钮禁用。经 Cockpit「服务」菜单执行 `Stop`，Core 和 Agent 实际 PID 为 0、两个材料 socket inactive 且连接为 0，旧 Agent 单元保持 inactive，所有单元均无待处理 job。 [普通账号](r017-r11/viewer-permission-refused.png) · [运行中门禁](r017-r11/admin-live-grant-disabled.png) · [停妥待确认](r017-r11/admin-stopped-review.png)
3. 在 `YOFC Console Setup` 明确勾选确认并提交。浏览器保存原号 `8e2fea38-f068-4f96-9e68-1d58e0f30fe4`，刷新后经「核对原授权」查询仍为 `APPLIED/READY`。同 Root 仅一份该原号的结果目录，pending intent 消失，回执 `replayed=false`、`unitStarted=false`、`remoteEnabled=false`。此时五个单元仍停妥，授予许可只使 `AGENT_KURA_REMOTE_MANAGEMENT` 由 `0` 变 `1`，远程通道保持 OFF。
4. 在同一真实 Cockpit「服务」菜单显式启动。材料读取 socket 随前一个材料 socket 的依赖启动，由界面确认 active；分别启动 Agent 和 Core。再次通过界面查询同一原号，仍 `APPLIED/READY`。Core 合法 Java Main PID `19071`、UID `995`，实际监听 443，GWT HTTPS 返回 `302`。Agent PID `18748`、UID `500`，五组 capability 均为零，`NoNewPrivs=1`。前后开机策略一致，原初始化、角色/连续性证明、结果库、计划钥、远程 OFF 决定共九件文件的设备、inode、权限、所有权和摘要一致。 [恢复后的界面](r017-r11/admin-activated-original-grant.png) · [原回执及运行证明](r017-r11/live-r017-proof.json)

## 失败、修复与保留

- 第一次工具打包退出 `127`，Python 依赖尚未装妥。第二次退出 `1`，打包器拒绝初次 Mac 归档带来的 AppleDouble 旁文件；清单中 263 个声明文件的 SHA-256 均匹配。用禁用附带元数据的归档重新传输同一源码后打包退出 `0`。首个 Cockpit 主机名 HTTPS 检查退出 `60`，实际证书 SAN 仅包括 `localhost` 与 `127.0.0.1`；改用证书声明的身份后退出 `0`。
- 初次 Playwright 缺缓存的配套 Chromium，改用宿主 Chrome。实机界面的服务跳转、禁用单元状态文案和 socket 名显示与首版观测器假设不同；三次停服观测退出 `1`。每次先只读核对已经停止的单元、Root 和未出现授权编号，再修正定位并从实际状态继续。最后停服与授权退出 `0`。重启点击已生效，第一次同时刷新权限页的观测退出 `1`；独立核对四项 active 和原回执后，只读回到 Cockpit，核对退出 `0`。没有重发授权或重启已经 active 的单元。Python 现有控制测试 16/16 通过。 [退出码](r017-r11/exit-codes.tsv)
- `kura-key-recovery.service` 在首装时曾启动后退出 `2`，日志为 `Kura cold recovery unavailable`；同机还报告 debug mount、chrony 和 dnsmasq failed。这些单元的结果保留供对应父项续查。R017 本机开关授权、四个相关单元、GWT HTTPS 和原编号验证均已通过。
- 后续已核实 OrbStack 实际清空了 `LoadCredential`。原生 Ubuntu ARM64 的独立新 Root 已完成网页恢复与原数据核对。 [冷恢复复验](native-cold-recovery-ui-current.md)
- 本轮专用 VM 正常停放，回环隧道已关闭。保留 VM、制品、出错日志、原状态和安装清单。只清理宿主两份可从 Git 重建的中间源码目录，目录计量减少 `54,552 KiB`，同次 `df -k` 宿主可用量变化 `0 KiB`。 [原始证据与制品](../../../../.management-restart-20261201/r017-r11/)

## 待核证

本机开关首次授权和 [R70 同号补全](r017-resume-r70/README.md) 已通过。初始初始化与基础授权按已发布的网关安装入口执行。Cockpit 历史身份材料已核对 [R95 身份包](legacy-bundle-maintenance-r95/README.md)、[R96 CSR 冷续接](legacy-csr-maintenance-r96/README.md) 和 [R97 CSR 正向流程](legacy-csr-live-r97/README.md)。[R88](tls-live-r88/README.md) 实装核证中心叶证书热切换、同卷重启及原 Agent 会话重连。[R98](maintenance-live-r98/README.md) 实装核证真实首次绑定未决阻止停机。R123 已在 Ubuntu 26.04.1 ARM64 实机通过实际 NetworkManager 写事务的待确认停机拒绝、原号回滚归档后的放行。[真实事务和停机读回](nm-native-r017-r123/guest-r017.log) 当前父项的证据边界见 [R162 核对](parent-review-r162.md)。新版单网关 CSR、登记、绑定和续期沿用 [方案 A 的真实实装证据](client-ca-release-acceptance.md)，历史批量和多人现场保管交接范围以 [用户核定版本口径](client-ca-release-scope.md) 为准。

Ubuntu 平台的历史 CSR 签回已在实装 Cockpit 360 的 Ubuntu 26.04.1 ARM64 系统容器复验。记录保留普通用户拒绝、确认停机、刷新原号、错址拒绝、安装后再独立激活，以及正式服务进程和中心公开证书登记的独立核对。[R163 界面、原号和边界](ubuntu-cockpit-r163/README.md)

使用 vendor unit 且临时启用的网关在 R170 走完 Cockpit 停机、正式 Core 后继解包与配置、原号复查和独立激活。实际 `enabled-runtime` 选择、原回执、快照和 Agent 本地数据跨换版保持。[R170 原号、已装载荷和界面](r017-runtime-upgrade-r170/README.md)

R176 新增了实际 `linked-runtime` 与 H2 文件组合。正式入口拒绝活动 Main 及存在 Networking drop-in 的迁移。经 Cockpit 正常停机、Networking 正式移除重装与配对链接迁移后，实际界面按原号停妥并显式激活 Core 后继。原文件型 H2 provider 和原业务行读回通过。[R176 证据和边界](r017-linked-migration-r176/README.md)

R250 新增原生 Agent 已成功启服且最终回执未落盘时的产品核定。在 Cockpit 的本机网关维护区先观察原号；出现「核定原启动结果」时可核验同一代实际服务，仅补写原启服终态。原号缺证或当前进程已更换时保留 UNKNOWN。[R250 实机中断、截图与终态冷读](r017-activation-verify-r250/README.md)

R251 新增原生 R017 停机命令成功但最终回执缺失的产品核定。在 Cockpit 本机维护区读取原号后，出现「核定原停机结果」时可验证仍处于原停机代际的服务及 socket。核定后由管理员单独激活原号。历史缺证或单元已经再次启停时继续保留 UNKNOWN。[R251 实机中断、截图、原号激活和冷读](r017-stop-verify-r251/README.md)
