# R162 · 原 12 项计数与 R017 证据核对

按 [冻结清单第 1–12 项](../20261116/OPEN-TASKS.md#冻结完整台账) 及 12 月 1 日批准的 [#2 范围](client-ca-release-scope.md)，通过的父项为 #2 外部 CA、#10 G021/G022、#11 上游逻辑同步。其余九项的未结条件见 [逐项表](current-parent-audit.md)。11 月 22 日的 #9 报告按降低粒度判定，11 月 24 日的完整口径取代了它。

## #9 按原条件核对

| 条件 | 实际结果与证据 |
|---|---|
| 已运行 Agent 的明确停机、回执与重新激活 | R92 在真实停机后截断回执写入，新浏览器按同一维护号显示 UNKNOWN，停止、授权和激活均禁用。[浏览器记录](maintenance-stop-r92/browser-unknown.json) |
| 历史身份包、签回 CSR | R95 完成身份包导入。R96 冷启动后按原维护号续接。R97 Debian Cockpit 读回同一导入号的 COMPLETE 与 ACTIVATED，启停服务前后均为 enabled。[R95](legacy-bundle-maintenance-r95/README.md) · [R96](legacy-csr-maintenance-r96/README.md) · [R97 原号](legacy-csr-live-r97/activated.json) |
| TLS reload、公开证书下载上传、独立端口 | R88 真实中心双端口换证及同卷重启后任务仍可执行。R83 通过真实网关的新端口 mTLS，R90 通过既有 v2 子回执经 GWT 续期。批量写入依用户批准的本版范围退出。[R88](tls-live-r88/README.md) · [R83](transport-live-r83/README.md) · [R90](batch-gwt-r90/README.md) |
| 未决 NM 业务的维护审查 | R123 Ubuntu Parallels 实机读回 WAIT_CONFIRM、canStop=false；同号回滚并归档后 canStop=true。此前文档的这项待办已结算。[原日志](nm-native-r017-r123/guest-r017.log) |
| 两类网关的部署体验及手册 | R86 四个独立 ID 全部 online 和 kuraAvailable；手册与 PPTX 均在。R86 中心版本是 80897d5，后来的 R161 中心为 6170835。[四机原件](candidate-r86/final-four-gateways.json) · [两种手册](candidate-r86/README.md) |
| 统一方案 A、知识库交接 | Kura 后端生成网关私钥和 CSR，中心只登记公开叶证书，外签后在原 GWT 绑定和续期。工作空间官方 Obsidian CLI 已读回接续记录。仓库 README 已指向对应实装流程。 |

**仍未签收 #9 的依据。** 原父项复核第 9 行明确保留了旧 v1 现场身份与正式续接缺口。已找回 229 的原始预检摘要：同一机器的归档 Root 为 229:257，复机为 78:257，业务派发和原号查询均为 0，正式持久 Root 依据记录为 internal pending。它属于防火墙发布历史，与 R78/R79 的身份包导入 v2 是不同的操作。R92 的维护停机 UNKNOWN 也有独立原号。本次旧工作目录 .management-close-20261116 已不存在，未启动任何 VM，未跨 Root 查询。另需逐项对齐跨平台产品界面证据：R97 是 Debian 的真实 Cockpit 签回；R123 在 Ubuntu 验证了已装 Cockpit **后端**，R86 证明了 Ubuntu 网关上线。这些记录各自保留原覆盖范围。[原父项表第 9 行](../20261116/parent-status-review-20261124.md) · [229 原始预检字段 root229Guard](../20261116/actual-api2-firewall-live-model-20261126-checkpoint.json)

冷核 R83、R86、R88、R90、R92、R95、R96、R97、R123 九份原 SHA256SUMS，共 383 个条目，全部通过；另外直接读取了上述 JSON 原号、四个布尔状态对及 R123 三个业务阶段。工作空间 .management-restart-20261201/parent-review-r162 保留每项校验的路径与结果。当前累计 3/12。后续优先按 #9 的跨平台界面缺项推进；229 单列为原现场证据缺口，不能据此重做历史操作。R21 占唯一测试 VM 名额期间，保留其原 boot。

2026-12-03 补证。R163 在两个独立 Ubuntu 26.04.1 ARM64 systemd 容器验证实际 Cockpit PAM 登录、原 CSR 下载、管理员显式停机、原号导入和独立激活。首个 Root 启动后因进程核对权限留下 UNKNOWN，已原地暂停保留。独立 Root 完整复验退出 0，补上 Ubuntu 实际浏览器证据。旧防火墙 229 的原围栏续接缺口仍保留，完整闭环仍为 3/12。[R163 复验与原件](ubuntu-cockpit-r163/README.md)

R170 补一个 launcher 组合。Debian 13.7 ARM64 实装 Cockpit 对 `enabled-runtime` 的 vendor Main 按原号明确停机。正式 Core 后继解包和配置保持原停机回执、临时启动选择和原数据。新浏览器按原号显式激活，合法 Java Main、恢复 HTTPS 与四个原单元均通过。本轮覆盖同一 boot 的这组 launcher 与发行件。其余存储和 launcher、历史 v1 连续性及候选跨平台部署继续验收。完整父项 3/12。[R170 正式回执](r017-runtime-upgrade-r170/README.md)

R176 已补配对 linked-runtime 与文件型 H2 路径。实装 Cockpit 和正式包先拒绝直接维护，按管理员停 Main、移除 Networking、配对迁移并重装的顺序转为 disabled vendor。之后通过同一 R017 原号停妥、正式解包续配并显式激活。原启停回执、停机 H2 文件和业务记录连续。旧 v1 原件、其他存储组合及最终候选四机仍按原要求核证。[R176 证据](r017-linked-migration-r176/README.md)

R177 已核证 SQLCipher 加密 SQLite 组合。正式 GWT 安装 DP，实际 R017 同号跨 Deployment 与原生库 purge、重装和显式激活，原加密 QoS 1 记录与 DP 注册保持。新 Main 的实际 JNI 摘要与部署件一致，继续保留 noexec 的 /tmp。直接更换已配对 Core 后的旧授权拒绝另有原件，配套升级待走正式原 scope 维护。历史 v1 和四机终验仍待核证。[R177](r017-sqlcipher-r177/README.md)

R178 在原本机三项授权保持、远程 OFF 的独立 Root 完成正式 Core 与 Networking 配套换版。实际 Cockpit R017 号停妥后保持，原授权随配套号发布后仍 READY，新会话沿原 R017 显式激活，原 H2 文件型业务读回。已绑定组合和独立内核启动代仍按原范围核对。[R178 证据](core-companion-r178/README.md)

R179 结算已绑定网关的 Core 与 Networking 正式配套组合。实际 Cockpit 同号停机与显式激活，原三项授权 READY；Core 签名数据交接、原 SQLite/WAL、原绑定代和证书、三笔历史任务及两笔新任务通过。旧防火墙 v1 的原 Root 连续性与当前候选四机仍按原条件核证。[R179](enrolled-companion-r179/README.md)
