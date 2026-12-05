# 2026-12-01 原 12 个父项当前核证

截至 2026-12-05 R292，完整通过 **4/12**：用户确认范围的父项 #2、按原冻结范围签收的 #5（[核对](parent5-signoff-r292.md)）、G021/G022 的 #10 和已核证冻结范围的上游逻辑同步 #11。其余九项已有分段实证，按下表核对尚需的证据。R37 和 R86 各以当时登记的制品通过四网关同时在线、Kura 可用的部署验收。R86 之后，最新安装链已核到单网关的合法 Main、正式绑定、三笔中心任务及原绑定下的两代证书、端口迁移以及中心与网关两端的跨主机名迁移。R179 又实证已绑定网关的 Core 与 Networking 配套换版、R017 原号激活和同证书恢复五笔中心任务。后续按 [原 12 个父项](../20261116/OPEN-TASKS.md#冻结完整台账) 验收。[R37](current-release-e2e-r37.md) · [R86](candidate-r86/README.md) · [R158](main-cold-r158/README.md) · [R159](gateway-bind-r159/README.md) · [R167](transport-renewed-r167/README.md) · [R171](transport-host-r171/README.md) · [R172](center-origin-r172/README.md) · [R179](enrolled-companion-r179/README.md)

## 后续联验顺序

统计分为父项签收、已验收条件、剩余条件三层。九个未全签父项已有实证。历史回执按安装包、Root 和原号冷核，缺失原件单列。每个验收批次只选择能改变原条件签收结果的场景。

每轮以能改变签收判断的原验收条件为单位。先列出已有原件、可同场结算的缺口和必须沿原 Root 核定的历史证据。用同一份候选清单复用已验证制品和可共用的现场。能冷核的既有原件直接计入，按父项集中验证尚能推进签收的行为。报告先列父项剩余缺口、当前限制和已签收条件。#9 的当前产品路径与缺失的旧 v1 连续性分别登记，先结算当前可执行的存储及 launcher 路径。R176 已实证配对 linked-runtime 经正式迁移到 disabled vendor 后的原号停启、后继换版和 H2 业务回读。[R176](r017-linked-migration-r176/README.md) #12 的候选门禁与四机终验保留独立记录。

1. **先结算 #4 和 #9 的已有证据。** R175 已补实装 GWT 的 OPC UA Driver、Asset、端口、通道 CSV 和实际读写，以及主进程重启后的中英文回读。[R175](asset-ui-r175/README.md) 把实际 API2 消费者、具名配置计划和当前 Cockpit 验收逐项对应回原条件。#9 的 Debian 与 Ubuntu 操作路径已有浏览器证据。另行保留旧防火墙 v1 的 Root 连续性缺口。归档 Root `229:257` 与复机 `78:257` 不同，只有核定原持久 Root 和原围栏后才可续接。[#4 原 14 组](original-groups-current.md) · [R152](recorded-plan-audit-r152/README.md) · [#9 原条件](parent-review-r162.md) · [R163](ubuntu-cockpit-r163/README.md)
2. **按同一组候选联验 #3、#7、#9、#12。** R172 已用同一候选实证中心发布地址与已绑定网关连接地址维护。复用 SHA-256 未变的正式包与镜像，为改动的载荷重新构建。同一候选先对齐六组件、broker、provider 和 launcher 剩余生命周期及 GUI 故障恢复。R192 已通过正式包固定交接满额、原号拒绝、归档释放、补位和冷读，继续核证另外两类容量边界。候选门禁核定后启动四机终验。当前一台测试 VM 上限由 R21 原 boot 占用，系统容器继续覆盖可执行的正式安装和产品界面。四台真实 VM 同时在线仍按原验收条件执行。[候选镜像](center-image-r161/README.md) · [六组件实装](main-cold-r158/README.md) · [端点维护](transport-renewed-r167/README.md)
3. **合并 #1、#5、#6 的可共用实机操作。** 继续盘点并准备各 provider 的业务数据重包及原件比对。R139 已有三代配对的 Core 制品和独立关机现场。待允许使用 VM 时，用这组制品一次贯通真实 NM 写者交还、跨 boot 恢复、合法 Main 和再次接管。保留 R21 的原号和运行中的启动代。[密钥证据](provider-store-rewrap.md) · [R139 配对](nm-release-lineage-r141/README.md)
4. **独立推进 #8。** 现有 PostgreSQL 恢复和本地 Cargo 仓通过。R173 已修复正式 Docker 设置后的任务数据钥状态，并在同一候选核证备份、在线轮换、旧备份拒绝和同卷恢复。R174 已验证原协议归档和中心先换。R237 以同协议归档补齐旧中心接入后继 Agent、随后中心正式换版的实际组合。其余旧实例与组合延续原验收。真实客户旧加密库及正式外部 crate 发行各自保留验收状态。[数据库恢复](database-recovery-current.md) · [数据钥](center-task-key-r173/README.md) · [协议制品](protocol-release-current.md) · [联合换版](protocol-lineage-r174/README.md)

## 父项状态

| 父项 | 已验收范围 | 尚需的证据 |
| --- | --- | --- |
| #1 完整密钥生命周期 | [R260](provider-mix-rewrap-r260/README.md) 混合 PKCS12 与 PKCS#11 软件令牌的口令库原子替换后中断、同 Root 冷续、两侧原密文及两种原私钥签名通过。 [R261–R263](provider-pair-snapshot-r263/README.md) 混合 provider 实装 Core 双后继，同 Root 正式重包原快照、保留原密文并恢复合法 Main 和签名。 [R217/R218](network-key-recovery-r218/README.md) 修复缺钥时 PID 1 自动重试及单钥正式恢复缺原号启动授权。实际原号恢复、独立启动、原加密快照回读及关闭通过。 [R213/R214](cohort-rewrap-r214/README.md) 两个实际 PKCS12 工厂共享口令库、双侧历史与第三代加密快照正式重包，原 Agent 常驻且原业务签名保持。 [R189](original-fences-r189/README.md) 原 R21 的原包、原 boot、锁、签名回执及已写前缀经只读核对保持。 实装双代加密备份与严格原钥恢复、正式发布和启动交接、原号到期续期、实际 PKCS12 跨代重包和部分发布续接。 [冷恢复](orbstack-cold-recovery-current.md) · [发布续接](interrupted-generation-publication-current.md) · [授权续期](fixed-handoff-authority-current.md) · [PKCS12](provider-store-rewrap.md) | 全部 provider 的业务数据逐项重包与双侧保留，其他中断和启动模式闭环。R21 原 UNKNOWN 继续按 Root、boot 和原围栏保护。 |
| #2 外部 CA | **本版通过**。单台 GWT 独立生成首装和续期 CSR，外部 CA 签发，真实中心登记先于绑定，两代 mTLS 实装通过。默认信任根换代由两名有效管理员批准。 [本版范围](client-ca-release-scope.md) · [实装](client-ca-release-acceptance.md) | 以用户核定的单网关方案 A 及信任根双人审批范围验收。 |
| #3 最小权限与完整发行 | [R281](container-retention-r281/README.md) Container 包（`f5e7571` 正式构建）实装并贡献 `ContainerInstance` 工厂、已装态直接 purge、包缺席 PID 1 冷启与原包保留重装通过，5 文件逐一相同；无容器引擎，不主张容器激活通过。R278–R281 至此补齐 R270/R271 登记的四个包级格子，业务层沿各自原件。 [R280](cloud-retention-r280/README.md) Cloud 包（`6344527` 正式构建）实装并贡献 7 个 Cloud 组件工厂、已装态直接 purge、包缺席 PID 1 冷启与原包保留重装通过，12 文件逐一相同；未创建 CloudService 三成员栈，不主张 broker 连接通过。 [R279](opcua-retention-r279/README.md) OPC UA 包（`31c6363` 正式构建）实装、指向独立回环端点的 Driver 工厂实例登记、已装态直接 purge、包缺席 PID 1 冷启与原包保留重装通过，9 文件逐一相同；未驱动 Asset 读取，不主张连接通过。 [R278](camel-retention-r278/README.md) Camel 包（`9ec44ad` 正式构建）实装、Camel XML 路由器实例实际运行、已装态直接 purge、包缺席 PID 1 冷启与原包保留重装通过，9 文件载荷逐一相同，原路由器配置在重装后按原 PID 自动恢复。 [R271](triton-retention-r271/README.md) 本轮台账首次实装 `kura-triton`（`7642e95` 正式构建）：4 文件逐一 SHA，已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装后载荷逐一相同，每步 `dpkg --audit` 为空且 Main 合法，全部记录退出码 0。 本轮台账首次实装 `kura-yofc-runtime` 库包（`b48f7ea` 正式构建）：13 条目、4 文件逐一 SHA，已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装后载荷逐一相同，每步 `dpkg --audit` 为空且 Main 合法、原快照不变。 修复当前 Networking 半安装与已 purge 时的 Agent 冷启动，保持原授权，重装前后实际 Agent 无重启。 [R238](networking-direct-purge-r238/README.md) 当前 Networking 直接 purge 的真实登记中断、同 Root 续接、原包重装和 VLAN 业务恢复通过。旧 Agent 对半安装及缺包期的合法原 peer 拒绝冷启动，原失败由 R239 修正并正式复验。 [R230](nm-handback-r230/README.md) 正式 ARM64 配对按原材料号保留换版，核对实装 21 件载荷及 Agent 非 root、有效 capabilities 为空。 [R228](nm-lan-recovery-r228/README.md) Core 正式包为专用 DHCP 服务恢复 systemd 异常重启，安装态 UID 和 NoNewPrivileges 保持，显式停机仍受系统管理器控制。 [R224](nm-core-boot-r224/README.md) 修复 [R222](nm-vlan-expiry-r223/README.md) 的原代启动门禁。正式 ARM64 原代观察、观察不可用拒绝与同 Root 恢复均已验证。新服务仅获 `CAP_NET_ADMIN`，普通 Agent 无法连接。实际跨 Linux boot 仍待核证。 [R213/R214](cohort-rewrap-r214/README.md) 当前精确 Agent 配对接受加密快照重包，实装 Main 及 Agent 权限持续符合门禁。 [R211/R212](system-update-result-r212/README.md) SystemUpdate 更新成功后，Deployment 直接 purge、包缺席冷启、原包重装和原 Verifier 续接通过。 [R210](wires-direct-purge-r210/README.md) 实装 Wires 正式直接 purge 中断、同 Root 冷续、保留重装和原脚本运行，Core 持续提供脚本引擎。 [R180](deployment-direct-purge-r180/README.md) Deployment 从已装态直接 purge，登记锁中断与同 Root 重启续接保留 15 份 FileMove 原件；原 Agent 冷启受正式 Main 断言拒绝。[R181](deployment-agent-fence-r181/README.md) 当前 ARM64 正式 Agent 在同类断言和实际 dpkg 半安装期间冷启 READY，非 root socket 可用；原授权、后继合法 Main 和配套 273 件载荷通过。 [R179](enrolled-companion-r179/README.md) 已绑定网关跨正式 Core 与 Networking 配套换版，原三份授权 READY、原证书复连、非 root Agent 与合法 Main 通过。 [R178](core-companion-r178/README.md) 当前 Core 与 Networking 按原配套号发布，同一 Agent 原三项授权 READY，实际非 root peer 可读。 当前六组件保留式 Agent purge 和冷续装、已发布 Core 原钥保护、单独 Deployment 沙箱与任务续接、Debian 与 Ubuntu Main 权限和写租约的实测。 R40 当前 Artemis XML MQTT 独立 purge、冷续配及注册锁失败恢复，原证书和 QoS 1 保留消息连续。 R44 补独立非 root Agent 远程关闭时的冷启与本机状态读取。 R46 保留签名启动器并实证 Core 原号冷续配、合法 Main 与 Agent 自启。 [R46](core-tls-endpoint-identity-current.md) [R44](core-gwt-session-current.md) [Artemis](artemis-retained-current.md) [Agent](agent-retained-current.md) · [FileMove](filemove-native-sandbox-current.md) · [原生 systemd](parallels-native-systemd.md) R47 的 Core 冷续配、Main 写租约和独立 Agent 自启已实测。 [R47](paho-ipv6-current.md) R48 实证 Main watchdog 服务恢复及写租约，Agent 原授权拒绝单位摘要变化。 [R48](core-systemd-watchdog-current.md) R49 正式配对过渡后，原最小权限、Agent 常驻及远程关闭已在冷启验证。 [R49](core-watchdog-companion-current.md) | 全部 typed broker、provider、launcher 与六组件组合的首装、换版、移除、独立 purge、保留重装及中断矩阵。 |
| #4 原 14 组及 API [R282](opcua-asset-r282/README.md) 全部经正式 REST 建立 Timer→OPC UA Asset→Logger，Asset 每 2 秒从独立回环端点读到 `sample=17511`（独立客户端一致）；直接 purge、包缺席冷启、保留重装后读值随包去留，重装后原 Asset 自动恢复读取。 [R283](cloud-stack-r283/README.md) Raw MQTT 三成员栈经产品 cloudconnection REST 建立、改写传输配置并连上独立 Mosquitto 2.1.2（`r283-raw-fixture`，keep-alive 31，`isConnected=true`）；直接 purge kura-cloud 时连接由 Core DataService 保持，包缺席冷启后端点 404，保留重装后经 REST 重连 CONNECTED。 | [R209](abplc-retention-r209/README.md) AB PLC 正式 DP 卸载后原配置保持，包缺席冷启再重装原包恢复实际读数，具名删除后冷启无复活。 [R208](abplc-hot-upgrade-r208/README.md) 结算 AB PLC 的原具名 Driver 和 Asset、实际 CIP 读写、同 Root Main 恢复及正式 DP 热升级。修复前整批失败，修复后仅无效标签失败，实际 Driver 与 PreparedRead 均来自当前载荷。 [R207](container-startup-r207/README.md) 真实 GWT 证实旧包 enabled 容器无人消费不启动；正式 Container f5e7571 换版后原号、原配置不重发，产品自行启动、Main 冷启、禁用后冷启不复活及重新启用通过。原卷和三份数据连续，AB PLC 等剩余条件继续。 [R206](container-factory-r206/README.md) 修复真实 Docker API 版本不兼容。正式换版沿原配置号恢复，ContainerInstance 首次消费从 SATISFIED 变 ACTIVE、实际 HTTP 业务、冷启、更新、删除及原卷数据连续通过。 [R205](filesystem-factory-r205/README.md) 正式六包实装的 Filesystem Keystore 完成具名创建、实际 RSA 私钥签名和 CSR、同 Root 冷读、具名删除及删除后冷启；原八份配置记录和密钥库连续。测试前已被 Core 消费，不扩大为首次激活证明。 [R187](asset-clone-r187/README.md) 核证实际 OPC UA Asset CSV 合并、替换、源端点隔离、目标读写及同 Root Main 重启读回。 [R185](cloud-stack-r185/README.md) 正式 ARM64 原 GWT 验收 Raw 三成员保存、MQTT 连接、SSL 旧版本拒绝、重启后双语读回及成功写入后回读故障。[R186](gwt-dirty-r186/README.md) 修复撤回一个字段时错误清除其他草稿。在 ARM64 原 Root 正式换版后，实测混合类型逐项撤回、单次保存、同 Root 冷读和受限 SSL 中文交互。 [R184](asset-csv-r184/README.md) 补 OPC UA 通道 CSV 的实装双语拒绝、无配置派发、修正应用及同 Root 数据读回，并核对 R62 API2 源流。 [R179](enrolled-companion-r179/README.md) 配对后的实际 Main 加载 Core 共用脚本 provider，Wires 无重复 provider，正式 API2 和 273 件已装载荷核对通过。 [R175 实装 OPC UA 专用入口](asset-ui-r175/README.md)核对 Driver、Asset、CSV、实际端口和读写，以及同 Root 中英文回读。 [R67 配置 reader 冷升级](reader-upgrade-r67/README.md)实证后继恢复原快照并单次通知。 [R66 正式回滚](rollback-owner-r66/README.md)修复 R65 锁等待，实装回滚成功并单次通知。 [R65 正式 Core 实装](config-deb-r65/README.md)证实快照和拒绝事件，捕获成功回滚受阻的双向等待。 [R64 快照与回滚事件](config-audit-r64/README.md)修复被拒操作误报和回滚重复通知。 [原 14 项逐条证据](original-groups-current.md)，[R63](direct-cm-r63/README.md) 直写冲突及程序化 CM 注册更替。 [R62 七项逐提交核对](api-wiring-r62/README.md)，四个正式包共 21 个消费者、26 条 API2 接线。 R61 用历史 1.2/1.8 接口编译的客户端在发行包相同的 1.9 API 和实际配置服务完成读取。 [实际配对](config-api-r61/README.md) 实际 Config Admin 和 LDAP、旧/新 Cloud API 双路、当前 API2 载荷配对及中心只读业务。 R44 核对 Maven 和实装的 API2 载荷和现行 JWT token family。 R45 核对通用和 Sparkplug 共用的 Paho 1.2.5、实装 API2 及原 SSL 配置。 R46 验证端点身份、Cloud provider 与原信任库连续。 [R46](core-tls-endpoint-identity-current.md) [R45](cloud-paho-websocket-current.md) [R44](core-gwt-session-current.md) [G021](g021-g022-current.md) · [Cloud provider](camel-cloud-provider-current.md) · [三个 Debian 网关](current-release-e2e-r37.md) R47 补齐 Cloud 与 Sparkplug 的 IPv6 TLS/WSS 证书匹配、拒绝及真实 QoS 1 投递。 [R47](paho-ipv6-current.md) R48 实际 Config Admin 切换 watchdog 并读取刷新状态。 [R48](core-systemd-watchdog-current.md) R49 的原配置、软件 watchdog provider 和两份实装 API2 哈希一致。 [R49](core-watchdog-companion-current.md) R50 核对消息 API 2.0 的 21 个生产消费者和 1 个配置 fixture，实装两种 Cloud provider 的四条 BIRTH 兼容。 [R50](message-api-current.md) R51 复核 Wires 成对厂商校验和驱动发现，验证缺失或不匹配的厂商 PID 在写入派发前被拒绝。 [R51](frozen-gwt-current.md) R52 实装 Core JWT，验证签发、族轮转、撤销、并发控制和同 Root 冷启。 [R52](core-jwt-family-current.md) [R192](api2-and-r017-r192/README.md) 当前 13 Debian 包与 8 个 YOFC DP 的 34 个消费者实测 43 条 API2 接线，11 个延迟工厂的发货描述符已和源码对应。 | 补原 14 组的广义恢复、网络角色、其余实际 provider 与 DP 安装运行场景。历史第 6 组逐 PID 原件缺口保留。 |
| #5 完整实际接管链 | **本版通过**（[按原冻结范围签收](parent5-signoff-r292.md)，2026-12-05）：同一 OrbStack 现场沿原授权覆盖导出、成对围栏、Java drain、native 初始化、startup/Core owner、受托与普通两种 boot 恢复、forward/confirm、inverse、source observation、stopped、expiry、交还与再接管；UNKNOWN 原件未绕过。 [R292](nm-handback-chain-r292/README.md) **OrbStack 来宾整链闭合**：Core `a04b2f5` 全新首装 → 受托接管 COMMITTED → 未准备开机被拒 → 准备后受托冷启 REBOUND 合法 → 受托改址、停机 NAT 源、退役、逆向、Core 发布评审/发布 → 交还释放 → 真实 reboot 后门禁 HANDBACK_RELEASED、普通 Main 合法恢复（发布快照地址生效）→ 原代归档、新号再接管 COMMITTED。[R291](nm-handback-dropin-r291/README.md) 定位 R290 续的 `UNMANAGED_CORE`：Core key store 与 reboot broker 仍钉旧 Networking drop-in 摘要（kura `a04b2f5` 接受两份已审阅模板）；并核定交还挂起期间 Core 升级被 Agent 以启动档案绑定拒绝（围栏），已退役且 Core ≤265e788 的网关无原位续接路径（R290 VM 停放保留）。登记：受托 writer 已下发 NAT 而提供者未发布时，同 boot 重启 Kura 被门禁拒绝（`imported current native source changed`）。**缺陷候选（#3/#6）**：受托模式冷启后 LAN 服务不恢复——`kura-dhcp` inactive、客户端无租约、`named` 以发行版默认配置运行致 SERVFAIL（`update()`/DHCP 与 DNS 监视器在受托模式一并被抑制，Agent 不管理 DHCP/DNS），把 #6 的 DHCP/DNS 接管组合与受托报文格子阻断。R292 续：再接管后又一次受托 boot REBOUND 合法恢复，沿新号授权的检查点自然到期经原号 `expired-rollback` 结算并归档。 [R236](nm-interruption-r236/README.md) 已在独立正式 ARM64 实装中核证交还和归档实进程中断并沿原号续接。 [R235](nm-original-uds-r235/README.md) 停机及复机由本机 UDS 核定旧归档与新提交，保留内核和原件。新租约实写 VLAN 并沿原号回滚归档。 [R234](nm-owner-archive-r234/README.md) 原 Root 完成旧代归档和新号正式接管，新旧租约隔离、合法 Main 和实际 broker 核定通过。 [R233](nm-recommission-r233/README.md) 正式审查绑定原交还回执和普通 Main 当前来源，精确分类 120 条规则，旧代仍可读且未经归档的新接管被拒。 [R232](nm-handback-release-r232/README.md) 正式原号交还、四道原围栏留存、普通 Main 写租约与实际 NetworkManager provider 通过。保留旧历史的新接管已由 R234 补验。 [R231](nm-handback-release-r231/README.md) 沿原发布与真实逆向核定普通启动参数原件及四道围栏，正式登记交还计划并同号读回。 [R230](nm-handback-r230/README.md) R229 原号同启动代核定已归档 NAT，实际退役和原逆向通过，正式 Core 发布单字段快照并同号读回。发布后的写者交还与合法 Main 已由 R232 补验。 [R229](nm-stopped-nat-r229/README.md) 实装委托 VLAN 地址变更确认归档。当前同代停机来源拒绝这笔已确认事务生成的额外 NAT 表，已定位原声明和有序规则保持。 [R227–R228](nm-lan-recovery-r228/README.md) 两个正式配对 Root 完成原号接管，之后独立服务故障恢复时实际 provider、原接管租约和主进程连续。 [R225–R226](nm-delegated-lan-r226/README.md) 实际类型门禁拒绝 veth 与 Ethernet 不符。新三 VLAN Root 完成原号接管，Main 停服期间 IPv4 DHCP 与双栈 DNS 连续，原 provider 与历史保持。 [R221–R223](nm-vlan-expiry-r223/README.md) 接管后实证双栈 VLAN 的真实检查点到期与同号结算，旧 Root 的正式共享基线及物理原件拒绝均保留实测。[R224](nm-core-boot-r224/README.md) 已验正式启动观察、同原租约和实际 provider 连续。 [R220](nm-broker-vlan-r220/README.md) 当前正式 Core、Networking 和非 root Agent 完成 VLAN 来源的实际双围栏转交与原号启动，沿原材料维护配对换版后，继续用同一租约写入并冷恢复。 原生普通开机与受控恢复，以及同 Root 的真实停机、恢复发布和显式启动，已有分段实证。 [原生恢复](native-cold-recovery-ui-current.md) · [浏览器固定交接](browser-generation-handoff-current.md) R49 补明本机已授权和材料读取的原 peer 配对流程，包含缺一包时拒绝和原号完成。 [R49](core-watchdog-companion-current.md) R116 在同一个隔离 ARM64 Root 完成正式加密导出、双围栏、Java 排空、原 nft、策略初始化、实际启动交接、COMMITTED 租约，以及单接口业务确认、回滚和到期恢复。 [R116](nm-native-startup-r116/README.md) R122 在 ARM64 实机证实独立共享基线、原编号同 Root 冷恢复、自动激活与后继实写。 [R122](nm-native-cold-r122/README.md) R127 对已有自动 NAT 的原 Root 完成正式保留升级、连续两次冷启、有绑定回执及后继 broker 实写。 [R127](nm-native-nat-restore-r127/README.md) R129 在同 Root 冷启实机核证本机 Root 正式停机态来源查询，原回执、内核 NAT、NM profile 及合法 Main 续接保持。 [R129](nm-native-stopped-r129/README.md) R130 实证未结算拒绝退役、同号回滚归档后正式退役及下一次冷启门禁。 [R130](nm-native-retirement-r130/README.md) R131 完成正式逆向批次审查和独立网络命名空间原始参数回读。 [R131](nm-native-inverse-r131/README.md) [R132](nm-native-inverse-r132/README.md) 已实证原网关正式逆向派发、同号回执及同 Root 冷启。 | 已按原冻结范围通过。历史 UNKNOWN 继续按原 Root、原号、原围栏保护（R21 运行中）。 |
| #6 网络矩阵及历史 | [R295](nm-refusal-matrix-r295/README.md) 受托网关经正式 writer 的拒绝矩阵：NAT 矩阵不符/未知接口 `FORBIDDEN`、未审阅确认窗口/畸形地址 `INVALID_ARGUMENT`、过期摘要/未知事务 `CONFLICT`，7 项均零副作用（检查点、nft 代次、地址、事务槽不变）。 [R277](nm-vm-boot-fresh-r277/README.md) 三个修复包**全新首装**后真实 reboot 无干预：启动器先于 Kura，链路重建前基线已在内核（25 条链、forwarding=1），三个 NM profile 以原名重新激活，12/12 发布成功、拒绝 0，策略恢复、主 WAN 两族回显通过。 [R276](nm-vm-boot-fix-core-r276/README.md) **R274 缺陷三层修复闭合**：Core `cc8b30d1` 读取器审阅启动器排序 drop-in，正式重打 Core 并在 R275b VM 升序换版；两次真实 boot 中启动器均先于 Kura 完成、归属拒绝 0 次、22 个发布实例全部成功、NAT 策略恢复、经 wan2 两族回显通过。跨 boot 后 NM 连接重选与探测路由持久化另行核定。 [R275](nm-vm-boot-fix-r275/README.md) **修复进行中**：R274 VM 上手工证实启动器路径恢复基线且其后发布全部成功；kura-networking `9ef768b` 让 Kura 每次启动拉起并等待 `firewall.service`，agent `9f54d9e` 按配对门禁更新审阅模板并用登记 ELF 重打；两包在新 VM 正式安装通过、开机序列正确，但 agent 归属读取器回答 `NM_OWNERSHIP_UNREADABLE`，NM provider 拒绝一切更新——还需让读取器把启动器的遗留 boot-restore 产物识别为遗留归属。 **缺陷候选**：解除 VM 禁令后在新 Debian VM 走正式 `vm-install.sh` 装六包，双栈双 WAN 主用/切备/恢复 6 次回显通过；真实重启（boot_id 变化）后 Kura/Agent/NM/合法 Main、快照、NM profile 与探测路由均恢复，但内核 NAT/转发策略未恢复——发布 helper 以 `CONFLICT: managed rule 1 missing or out of order (ipv4/filter/INPUT)` 拒绝所有发布，普通模式无任何单元在开机重放已记录基线，操作员重新应用亦被拒，IPv6 转发为 0、INPUT 默认 ACCEPT。修复方向待定。 Config Admin 写入路径的 metatype 校验对受管组件取不到 OCD，接口状态、地址方式与 VLAN 值此前无任何写入校验；kura-networking `9a5aa22` 按 NM 转换器接受面校验，未知 IPv4 状态名与非法 IPv6 地址方式经正式 REST 返回 400 且整批零写入，合法地址方式 200 并在 NM 生效。正式回归 2,292 项，52 份停机冷读。R266–R269 至此闭合正式网络 REST 对 `NetworkConfigurationService` 与两族防火墙全部由 NM 转换器严格解析的属性的入口准入。 正式网络 REST 对 `NetworkConfigurationService` 的接口值按键名校验：kura-networking `52e164b` 要求地址/网关为严格 IP 字面量（不做 DNS）、前缀与 MTU 为范围内整数，`999.1.2.3` 地址与越界 IPv6 前缀 129 经正式 REST 返回 400 且整批零写入，合法地址 200 并在 NetworkManager 生效。正式回归 2,284 项，52 份停机冷读。 把正式入口校验延伸到两族 `firewall.open.ports` 与 `firewall.port.forwarding`：kura-networking `9aea735` 按解析器行数守恒和伪装开关字面量校验，截断的开放端口行与 `enabled` 开关的 IPv6 端口转发行经正式 REST 返回 400 且整批零写入，含空网络简写行的正确批次 200 并在两族内核生效、读回规范化。正式回归 2,270 项，52 份停机冷读。 修复 R265 登记的入口缺口：kura-networking `aaffc4b` 在整批写入前校验 NAT 规则能否无损往返，正式 ARM64 包在同一 Root 保留升级后，截断拼接的 IPv4 规则和 `enabled` 伪装开关的 IPv6 规则均经正式 REST 返回 400，同批端口配置、快照、内核规则和 NM profile 零写入；正确批次 200 并生效。回归 18 项、正式构建 2,266 项通过，52 份停机冷读。 当前正式六包的普通 NetworkManager 双栈双 WAN，全 NAT 和按族停用 NAT 实际完成主备切换和恢复，原快照正式回滚、14 次 UDP 往返。R264 原 pending 停机封存。 [R236](nm-interruption-r236/README.md) 交还中断续接复用原派发回执，Netfilter 代次保持 84，表外 229 条记录与归档 52 个路径连续。 [R235](nm-original-uds-r235/README.md) 新租约实装改址、对端 ARP、同号回滚归档与原 profile 严格回读。 [R234](nm-owner-archive-r234/README.md) 旧代归档后新租约实装，真实两族内核规则换代并核对旧回执，VLAN、DHCP 以及双栈 UDP/TCP DNS 保持。 [R232](nm-handback-release-r232/README.md) 交还后普通 Main 保留 VLAN profile 和确认的 IPv4 地址，实收 DHCPACK、IPv4/IPv6 UDP/TCP DNS 四笔，原 Kura NAT 保留。 [R230](nm-handback-r230/README.md) 原 NAT 矩阵与原 VLAN 地址保持，经实际逆向和发布后原 IPv4 DHCP 地址及双栈 DNS 实收，原 provider 及 28 件静态原件保持。 [R229](nm-stopped-nat-r229/README.md) Kura 角色完整 NAT 配对确认，独立 VLAN 地址实写，正式停机后原 DHCP 租约及 IPv4/IPv6 UDP/TCP DNS，原服务和回执继续可核证。 [R227–R228](nm-lan-recovery-r228/README.md) 受托状态下 DHCP/BIND 单服务故障恢复已实证。旧 DHCP 缺自动恢复，Core `9351c9739e` 正式包实证自动重启、原租约及显式停启。BIND 自动重启后双栈 UDP/TCP 实收。 [R226](nm-delegated-lan-r226/README.md) 正式修复 IPv4 VLAN DHCP 下发 DNS 后的 BIND 监听遗漏。接管前、Core 停服及接管提交后的 DHCPACK、双栈 DNS UDP/TCP 上游转发、原 actor 回执均已验。 [R223](nm-vlan-expiry-r223/README.md) 已接管 VLAN 的双栈改配、检查点自然到期、正式原号结算和标签流量通过。 [R220](nm-broker-vlan-r220/README.md) 修复持久 VLAN 被 broker 限制为 Ethernet 的准入错误，正式实装核证同一 VLAN profile 的双栈持久与运行配置、原号回滚与确认、带标签数据及同 Root 冷重建。 [R219](network-packets-r219/README.md) 普通模式下一 LAN、一 WAN 的双栈 UDP 转发、NAT、分片及重组，同 Root 链路重建、正式撤回及沿原快照恢复均有实收报文。 [R217/R218](network-key-recovery-r218/README.md) 正式单钥缺失、恢复和原号启动期间，原 NetworkManager、DHCP、DNS 与 Agent 运行代保持，实际 IPv4 DHCP 和双栈 DNS 报文通过。 [R216](network-lan-services-r216/README.md) 修复正式网络 REST 快照竞态，ARM64 原 Root 升级后验证一次提交、IPv4 DHCP、以太网和 VLAN 双栈 DNS、实际同 Root 服务冷恢复以及正式禁用。 [R215](network-vlan-r215/README.md) 正式 Kura HTTPS 实测普通双栈 VLAN 配置、同 Root 重建、禁用和原快照回滚，两族 ICMP 请求及应答均在 peer 父口捕获原 802.1Q 标签。 三台 Debian 的 NetworkManager 运行，中心从三个实际 Agent 得到网络只读结果及 PostgreSQL 回执。本轮无活动网络事务。 [实装网络读取](release-r37/orb-three/gui-network-read-receipts.jsonl) · [来宾设备状态](release-r37/orb-three/networkmanager-device-state.txt) R116 用非 root Agent 的正式 broker 实证单接口持久配置及原号历史，含自动到期和实际原 NM 来源。 [R116](nm-native-startup-r116/README.md) R124 核证原 LAN/WAN 角色绑定、双口实际自动 NAT 写入、确认和同号回滚。 [R124](nm-native-nat-r124/README.md) R127 实证原双口 IPv4 自动 NAT 经两个冷启动代恢复，正式后继写入及回滚保持原 NAT。 [R127](nm-native-nat-restore-r127/README.md) R128 核证主 WAN、备用 WAN、主 WAN 恢复，首次及同 Root 冷启后共六个 IPv4 UDP 新流命中 Agent NAT。 [R128](nm-native-nat-r128/README.md) R130 验证已确认双 WAN NAT 和退出回执跨退役冷启保持。 [R130](nm-native-retirement-r130/README.md) | 受托 VLAN 的跨 boot/命名空间重建与原代门禁修复、DHCP/DNS 的其他恢复及接管组合、受托双栈、多 WAN NAT 的其他组合、Wi-Fi、modem、其余报文与分片、unsupported，以及跨 boot、网络命名空间重建、合法恢复、退役、历史与再次接管的可执行合成矩阵。 |
| #7 中心与部署 GUI | [R273](console-volume-loss-r273/README.md) 状态卷丢失（空卷第二中心接同一数据库）：以全新安装标识进入首设态，经真实浏览器重新首设被**写库前拒绝**（界面提示原记录保留），`configured` 保持 false、就绪 503、22 张业务表不变，主中心就绪体与基线相同。 当前正式中心镜像与独立 PostgreSQL：运行中停库时 `/health/ready` 立即 503、`/health/live` 保持 200、进程不变，数据库恢复后不重启自愈且就绪体与基线相同；数据库停机状态下启动中心则 fail-fast 退出码 1（`Temporary failure in name resolution`），数据库恢复后再次启动即 READY、22 张业务表不变。首设经真实浏览器完成。启动期数据库不可达的 fail-fast 是否为合同预期待核定。 修复正式 SystemUpdate 原作业 MQTT 结果查询，实际 UNKNOWN、COMPLETED 和错误作业 404；原 R211 订阅端终态原件缺席，Broker 转发有原件。 [R204](docker-stop-review-r204/README.md) 新正式安装器在停机前保存原进程和 StartedAt，真实 Cockpit 对运行中的停机核定拒绝，在原进程正常退出后显式核定 UNKNOWN→STOPPED，再同号续启至 COMPLETE。原围栏、新进程代和原数据库连续，旧 R203 原记录保持。 [R203](docker-stop-r203/README.md) 正式 Cockpit 在当前 ARM64 镜像的实际 pidfd SIGINT 已送达、停机观察超时后保留原号 UNKNOWN。恢复进程调度后原中心自行退出 0，新会话仍保留原号、禁用执行入口，冻结围栏与原卷数据保持。 [R189](original-fences-r189/README.md) 实际后继启动已返回成功、就绪探测失败进入 UNKNOWN 后，新 Cockpit 会话用原维护号核定同一存活进程，原号转为 COMPLETE。 [R188](docker-console-host-r188/README.md) 真实 Cockpit 在专用 Docker 现场完成两份归档导入、前代设置、实际停机换版和跨浏览器原号同镜像恢复。 [R183](native-console-host-r183/README.md) 真实 Cockpit 双原生实例完成错包拒绝、冻结取消、整机停机与正式后继换版。显式启动后原数据库、管理员、证书与任务数据钥连续。 [R182](gwt-concurrent-history-r182/README.md) 修复后台预约列表阻塞同 Root 历史读，三会话运行态及冷启共 42 次目标 RPC、6 个后台列表、128 条记录和 64 份原件全部通过。 当前数据库恢复切换 GUI、真实恢复页、单网关 GWT 证书流程、R24 和 R37 各通过 4/4 四网关部署。 R44 实装浏览器通过首次改密、会话轮换及冷启后本机 Agent 读取。 [R44](core-gwt-session-current.md) [数据库 GUI](database-recovery-current.md) · [原生恢复页](native-cold-recovery-ui-current.md) · [R37](current-release-e2e-r37.md) R51 实装浏览器验证 Wire Graph 与 Drivers and Assets 发现、缺席、恢复，原 Main 和 servlet 常驻。 [R51](frozen-gwt-current.md) R53 实装浏览器验证本地与 URL 部署、413 和 429、三个实际 ACTIVE 包、Wire Graph XML/JSON 与 503、Settings 指定 PID 下载。 [R53](gwt-file-boundaries-current.md) R54 实装 GWT 验证绑定前 HTTPS 地址校验、缺一份公开材料无派发、暂存防覆盖、同 Root 冷启按原 CSR 读回。 [R54](gwt-center-address-current.md) R55 用正式 ARM64 React 验证首次配置地址与证书不匹配时拒绝、正确配置原回执，以及首次 TLS 回执写失败时新浏览器和容器重启后的原号只读。 [R55](console-tls-first-current.md) R56 修复未发布的首次凭据半成品，同卷复机保留原私钥、已签证书和原安装凭据，Chrome 用原号绑定配置。 [R56](console-bootstrap-recovery-current.md) R57 正式 ARM64 中心验证 CSR 生成、签回丢响应、原上传回执、首次安装和同卷冷读，旧格式浏览器无编号时继续 UNKNOWN。 [R57](server-csr-origin-current.md) R58 实装备份归档与同 Root 冷读通过，第二原号保留 UNKNOWN，满额及释放后准入仍待验证。 [R58](gwt-history-archive-current.md) R59 验证 64 份备份满额、原预约关闭、归档后新号准入、未派发凭据归档与同 Root 冷读。 [R59](gwt-backup-capacity-current.md) R60 通过 Wires 下载 503 提示及同页恢复。 [R60](wires-download-error-current.md) [R190](handoff-capacity-r190/README.md) 实装 32 份固定交接授权、满额拒绝和原记录归档释放名额。同 Root 新浏览器读回原撤销与归档号。历史 CSR 使用 R97、R163 的原界面回执。 [R191](handoff-capacity-r191/README.md) 修复 GWT 满额 Root 无终态与浏览器本地历史满额。ARM64 容量回归 23 项、正式 GWT 558 项通过。当前正式包实测本地历史已满后的原号续发，以及同 Root Main 重启后的归档冷读。 [R192](handoff-capacity-r192/README.md) 现行正式 Core/GWT 通过 32 份实装满额、Root 签名原号拒绝、归档释放、GWT 再发及同 Root Main 重启后原号读回。 [R193](console-published-identity-r193/README.md) 当前镜像拒绝缺失或同钥异指纹的已发布引导证书，原 Root 原 inode 恢复后，新浏览器只用原 CSR 完成首次配置，同 Root 冷读原初始化与上传确认。 [R194](console-active-tls-r194/README.md) 当前正式镜像拒绝已配置中心的活跃后继 TLS 叶缺件。同 Root 原 inode 归位后恢复 HTTPS 与 gRPC 指纹、PostgreSQL 及原激活、CSR、上传回执。 [R195](no-dispatch-capacity-r195/README.md) 正式 Core/GWT 独立未派发活动容量实装 64→63→64，Root 原围栏、65 份物理回执和同 Root 冷读通过。第 65 号满额请求保持 UNKNOWN，已保留原号且未重发。 [R196](no-dispatch-terminal-r196/README.md) 后继 GWT 正式换版后，独立新 Root 在本地回执簿已满时，通过同号 Root 预约关闭取得 NOT_ADMITTED。原拒绝、归档、64 条既有回执和同 Root 冷读通过。 [R197](generation-preflight-r197/README.md) 正式 Core 在存在未关闭准备时拒绝新号于 INTAKE 前。原首份准备正式取消后新号准入，同 Root 归档与冷读通过。旧 R197 INTAKE 现场保留。 [R198](generation-history-capacity-r198/README.md) 现行 Core/GWT 实装完成 64 份生成代准备及对应正式取消。满额第 65 号在原预约显式关闭，签名归档后活动容量 64→63→64，65 组物理原件与冷读保持。 [R199](dual-history-capacity-r199/README.md) GWT 独立未派发历史 64 条与 Root 活动预约 256 条同时满额时，原请求保持 UNKNOWN。签名归档释放 1 个 Root 名额后，独立生成代请求取得明确拒绝，原号和全部原件跨 Main 重启保持。 [R200](console-tls-receipt-r200/README.md) 活跃后继 TLS 的原激活回执缺失或同号请求不符时，中心 READY，新浏览器恢复原号 UNKNOWN，正式维护拒绝。原回执按同 Root 原 inode 归位后，原激活 APPLIED，解除阻塞，两端证书、PostgreSQL 和原 CSR 连续。 [R201](console-tls-selector-r201/README.md) 修复已有激活历史时活跃 TLS 选择器缺失却回退首装证书的问题。正式 ARM64 新镜像在同 Root 拒绝启动和维护；原选择器按原 inode 归位后 READY、原激活 APPLIED，证书与数据库连续。 [R202](console-tls-material-r202/README.md) 复用 R201 正式镜像，在新 Root 实测选择器非法 JSON、断链、后继私钥缺失、客户端 CA 缺失及同钥异证书五类故障。每项进程拒绝后原件归位，READY、原激活、CSR、数据库与双端证书连续。 | R195、旧 R197 与 R199 未决原号的正面原件缺口；旧 R203 缺 stopTarget 的原 UNKNOWN；早于 R55 的首次 TLS 原现场；冻结范围中主机、实例与容器其余部署故障状态。已通过的 R193 及 R194、R200–R204 沿各自原件计入，不重跑。 |
| #8 数据库与协议 | [R237](protocol-agent-first-r237/README.md) 旧中心接入后继 Agent，随后同卷换中心。保持原加密行和绑定代，四笔实际任务及三个连接纪元通过。 [R188](docker-console-host-r188/README.md) 同卷 PostgreSQL 在正式中心跨镜像换版和同镜像维护恢复后保留数据库身份、原管理员、数据钥记录及配置代。 合成 PostgreSQL 库 GUI 备份和恢复，默认协议 0 的真实受控切换，Git 绑定 crate 在本地 Cargo 仓及真实 ARM64 中心和 Agent 经过消费验证。 [数据库](database-recovery-current.md) · [协议 0](legacy-protocol-zero-current.md) · [crate](protocol-release-current.md) R55 独立 PostgreSQL 证实地址拒绝前 0 张 public 业务表、正确配置仅一笔提交、原 TLS UNKNOWN 只有一次 REQUESTED。 [R55](console-tls-first-current.md) R173 正式 Docker 无旧变量时通过任务数据钥状态、实际浏览器加密备份、在线轮换和同卷恢复。[R173](center-task-key-r173/README.md) R174 同一中心卷、PostgreSQL 和网关 Root 实测中心先换、Agent 再换的三组合，前五笔业务回执连续。[R174](protocol-lineage-r174/README.md) | 经授权的真实客户旧加密库原件与迁移，其他旧实例形态，正式外部 crate 发行和跨组件联合代际的剩余组合。 |
| #9 R017 与文档 | [R179](enrolled-companion-r179/README.md) 结算已绑定网关经原号停启、配套换版及原证书和原任务复连。 [R178](core-companion-r178/README.md) 同一 R017 号在正式 Core 和 Networking 配套维护前后停妥及显式激活，原 H2 业务可读。 [R177](r017-sqlcipher-r177/README.md) 完成当前 SQLCipher 的正式 R017、Deployment 与原生库 purge 和重装、原加密业务读回。 [R176](r017-linked-migration-r176/README.md) 核证 linked-runtime 拒绝直接 R017、配对迁移、正式 Networking 移除重装、后继换版与文件型 H2 原业务连续。 Debian ARM64 的 Cockpit 本机停服、授权、原回执和重新激活，方案 A 的实际 GWT 首装和续期，R24 存档双格式手册。 [R017](r017-native-gateway-current.md) · [R24 部署手册](current-release-e2e-r24.md) · [R37 手册及演示](current-release-e2e-r37.md) R54 验证三项本机授权、外部签发及冷启后读取原 CSR，不派发绑定。 [R54](gwt-center-address-current.md) R57 中心 CSR 外签后通过实际界面消费，确证原私钥留在中心，冷启后产生新续期 CSR。 [R57](server-csr-origin-current.md) R123 已装的 Cockpit 后端实证真实 NM `WAIT_CONFIRM` 时拒绝停机，同号归档后恢复允许。 [R123](nm-native-r017-r123/README.md) 初始授权原号补全见 [R70](r017-resume-r70/README.md) 和 [R81](switch-index-r81/README.md)。独立端口配置、原号刷新和网关 mTLS 见 [R82](transport-r82/README.md) 与 [R83](transport-live-r83/README.md)。中心双端口 TLS 热切换见 [R71](tls-reload-r71/README.md)，历史身份包与 CSR 续接见 R72–R79，单网关续期与公开回执见 [R80](gwt-receipt-r80/README.md)。 当前 Debian 与 Ubuntu Cockpit 路径、TLS 热切换和单网关的公开证书流程见 [R162](parent-review-r162.md) 与 [R163](ubuntu-cockpit-r163/README.md)。 [R192](api2-and-r017-r192/README.md) 冷核 R163、R170、R176、R177、R179 五组 208 个验收原件，均保持可复核。 | 旧防火墙 v1 的原 Root 连续性及正式续接依据，原条件其余存储与 launcher 覆盖及最终候选的跨平台部署回执。批量写入按本版批准范围处理。 |
| #10 G021/G022 | **通过**。G021 27/27 LDAP 和 5 个 Config Admin 周期。G022 三类非 Java 模板、可选生成、11 个 .NET 包、协议回归和 Go 默认门禁均通过。Go 全模块短测 14,460 个测试通过事件。 [G021 和 G022 原件](g021-g022-current.md) · [Go 默认门禁](g022-byte-fields-current.md) | 已按父项原范围核证。 |
| #11 上游逻辑同步 | **通过**。11 fork、7 nonfork 的实际源流记录，Core、Camel、Deployment、GWT、PLC4X 等逐提交分类和实测。 R41 补齐旧 SLMP 随机写、多块写五个提交及 Java、Go、.NET 真实制品，核对三仓 11 个新提交。 [R41](slmp-upstream-current.md) · [上游核对](upstream-logical-sync-current.md)。R42 完成 PLC4Go BACnet 和 Go/Maven 依赖核证，实际下游 DP 内 37 个 JAR 逐件匹配。 [R42](plc4x-dependency-bacnet-current.md)。R43 完成 CloudCat 的 CloudEndpoint 迁移、原配置同 Root 冷续配及实际双向转发。 [R43](cloudcat-endpoint-current.md)。R44 适配 GWT 会话后继，实装 Paho 1.2.5，并登记 Core JWT、watchdog 和消息 API 的待核证范围。 [R44](core-gwt-session-current.md)。R45 适配 Paho 1.2.5 的 Sparkplug TLS 策略与 WSS，实机冷续配后验证原配置、保活和实际报文。 [R45](cloud-paho-websocket-current.md)。R46 修复并核证 Core DNS/IP 验证，实机登记四个 Paho IPv6 SNI 失败。 [R46](core-tls-endpoint-identity-current.md) R47 替换共用 Paho 运行载荷，验证 IPv6 TLS/WSS 与 IDEA 生成装配。 [R47](paho-ipv6-current.md) R48 上游 watchdog 服务监督已实证，Agent 配对门禁待复验。 [R48](core-systemd-watchdog-current.md) R49 补齐 R48 变更 Main 单元后的 Agent 与 Core/Networking 配对门禁实测。 [R49](core-watchdog-companion-current.md) R50 核证上游消息 API 删除项已由现行 YOFC 迁移覆盖，包括四条实际 BIRTH。 [R50](message-api-current.md) R51 已对冻结的 12 个 GWT 上游条目逐项给出处置，实装两项需移植的逻辑。 [R51](frozen-gwt-current.md) R52 实装 JWT 令牌族并复核 18 仓实际来源。11 个官方游标和 CloudCat 独立游标与已审查内容一致，冻结逻辑组及明确删除项逐一核对。 [原范围结论](core-jwt-family-current.md#原父项-11-当前结论) | 按原冻结范围通过。后续上游前移继续按既定流程审查。 |
| #12 正式源码与发行门禁 | [R294](four-gateway-r294/README.md) **当前候选四机终验通过**：Core `a04b2f5`、Networking `9ef768b`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff` + 中心镜像 `fd1f9063`，12 步 12 OK，**4/4 online + kuraAvailable**（OrbStack ×4；Parallels 第四台因无干净且带 Tools 的基线改用 OrbStack，登记经 ssh 转发绕过宿主路由）。 四机终验前置已核对：六组件候选均为当前 HEAD 的正式包（Core `a04b2f5`、Networking `9ef768b`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`），入口 `e2e-scripts-20261126/00-run-all.sh`；尚缺中心镜像按 `439e7aee` 重建登记与 Parallels/OrbStack×4 核定。 [R293](cold-recheck-r293/README.md) 从已提交树全盘冷读 190 个检查点目录（SHA256SUMS 全通过）与 86 个 verify.py（全通过），0 失败。 [R277](nm-vm-boot-fresh-r277/README.md) Core `cc8b30d`、Networking `9ef768b`、agent `9f54d9e` 三包在新 VM 经正式 `vm-install.sh` 首装，跨 boot 无干预恢复；agent 打包测试在 ARM64 Linux 40/40（`8e71fd3`）。 [R274](nm-vm-boot-r274/README.md) 当前六包在真实 VM 经正式 `vm-install.sh` 首装：五包载荷校验、Agent 三项授权 READY、远程关闭、开机自启，重启后合法 Main 与原快照恢复。 从登记提交 `7642e95` 以限定符 `20261204142426` 正式构建 Triton 包并实装，停机冷读 9 份原件。 从登记提交 `b48f7ea` 以限定符 `20261204141751` 正式构建 yofc-runtime 库包并实装，停机冷读 9 份原件（机器标识、deb、三快照、四载荷文件）。 从登记提交 `9a5aa22` 以限定符 `20261204141233` 正式构建，同 Root 保留升级、实装 JAR/class 摘要，2,292 项正式回归。 从登记提交 `52e164b` 正式构建，同 Root 保留升级、实装 JAR/class 摘要、Import-Package 新增 `org.eclipse.kura.net`，2,284 项正式回归。 从登记提交 `9aea735` 以限定符 `20261204132750` 正式构建，同 Root 保留升级、实装 JAR/class 摘要、Import-Package 新增 `org.eclipse.kura.core.net`，2,270 项正式回归。 从登记提交 `aaffc4b` 以限定符 `20261203231233` 正式构建 Networking 与 firewall-only 包，核对 Debian 升序、unpacked 门禁、实装 JAR 与 class 摘要、Import-Package 新增项及 2,266 项正式回归。 正式后继 5 项回归、27 件载荷，同 Root 维护后停启查询及实际新租约回滚。 [R234](nm-owner-archive-r234/README.md) 正式 ARM64 配对沿原材料两次换版，五项回归、27 件实装路径以及旧代归档和新租约激活通过。 [R233](nm-recommission-r233/README.md) 核对正式 ARM64 后继配对、4 项回归、27 个实装路径与同 Root 正式来源审查。 [R232](nm-handback-release-r232/README.md) 正式 ARM64 Agent 与精确观察包在原材料号换版，4 项回归、27 件实装路径及交还闭合回执核对。 [R231](nm-handback-release-r231/README.md) 两代 Agent ARM64 正式包+观察包按原材料保留换版，核对 21 件已装载荷、危险文件替换拒绝和交还计划原号。 [R230](nm-handback-r230/README.md) 登记 Git 构建 ARM64 Agent 与配套观察包，实际保留换版，发布快照的原审批、SHA-256 和 inode 回读一致。 [R229](nm-stopped-nat-r229/README.md) 从当前已核制品装入 API2，复核 265 件载荷。当前正式 Core 由真实归档事务暂存候选并形成计划；发布和交还待验。 [R228](nm-lan-recovery-r228/README.md) 从登记 Core 修复构建 ARM64 API2 包，核对 Debian 顺序、Core loader、265 份实装载荷及实际 DHCP unit。 [R225–R226](nm-delegated-lan-r226/README.md) 精确 Agent/companion 配对升级与 Networking JDK 21 后继正式换版，配对安装载荷及两停机现场原件。 [R224](nm-core-boot-r224/README.md) 由登记 Agent 源码与正式协议 crate 构建 ARM64 Agent 和精确同版本 companion，独立实装配对 265 件执行载荷、两项新增单元及 11 件停机原件。 [R213/R214](cohort-rewrap-r214/README.md) 从登记 Core 提交正式构建 ARM64 包，60 项定向回归与 265 份实装载荷，主动预检拒绝和三代发布通过。 [R211/R212](system-update-result-r212/README.md) Deployment 后继从登记提交构建，267 项回归、独立 ARM64 实装、273 件载荷及 16 份停机原件通过。 [R210](wires-direct-purge-r210/README.md) 实装 Wires 正式直接 purge 中断、同 Root 冷续、保留重装和原脚本运行，Core 持续提供脚本引擎。 [R206](container-factory-r206/README.md) Container 生产修复 f611b69、测试夹具 d4935dc 分别本地提交，137 项全量回归和正式 DEB/DP 打包通过，267 份实装载荷配对；原配置与记录沿同 Root 正式换版恢复。 [R205](filesystem-factory-r205/README.md) 复用当前六仓登记的原包，265 份实装载荷逐件配对，JDK 21 探针从本轮实际 JAR 编译，三代合法 Main 与关机冷读通过。 [R204](docker-stop-review-r204/README.md) 安装器336d52d按登记源清单在ARM64正式打包，33项回归和真实Cockpit原号恢复通过，已装三个Python及两份界面文件与清单摘要逐件配对。 [R201](console-tls-selector-r201/README.md) 修复提交 fd1f906 的正式 ARM64 镜像与离线归档有源标签、发行回执和实际 ELF 对照，同 Root 故障与原件恢复已实测。 [R189](original-fences-r189/README.md) 同一正式 Docker 配对件实测后继就绪回执待核、读回与原号核定，已装载荷和原数据保持。 [R188](docker-console-host-r188/README.md) 实际 ARM64 安装器接收两代 Docker 发行回执，校验归档、Git、OCI 与运行 ELF，两个维护进程代均通过。 R178 核对当前 Core 与 Networking 的 Debian 升序、实际停机中入场、缺一包拒绝、原号发布及 273 件实装载荷。[R178](core-companion-r178/README.md) R177 恢复共享数据库契约，修复 SQLCipher JNI 及 systemd 私有框架缓存。在最新 Core 与 Agent 配对下完成装机和加密业务联验。[R177](r017-sqlcipher-r177/README.md) R37 登记 18 仓、JDK 21 真实 17 reactor、正式 Agent 和七个包。R38 在干净 Git 工作树以受限权限产出正式 ARM64 Core 并绑定精确六份前代清单。R39 实装该后继并用原号冷续配，原数据和 Wires 投递连续。 R44 绑定后继 GWT DEB、Reactor 及实装 JAR 哈希。 R45 绑定两件 Cloud 插件与共享 Paho 的 Maven、DEB 和实装载荷，并核对同 Root 冷续配。 R46 绑定七份前代及原号冷续配与载荷证据。 [R46](core-tls-endpoint-identity-current.md) [R45](cloud-paho-websocket-current.md) [R44](core-gwt-session-current.md) [R39](core-cold-successor-r39.md) · [R37](current-release-e2e-r37.md) · [R38](private-jar-reproducibility-current.md) R47 绑定八份前代，核对正式包、API2、SPI 和实装 Paho 载荷，原号冷续配通过。 [R47](paho-ipv6-current.md) R48 核对 Main 单元和 19 份 typed cohort 摘要，完成同 Root 冷续配。 [R48](core-systemd-watchdog-current.md) R49 核对已审查正式两包、原维护号和冷启后的载荷及 READY 验签。 [R49](core-watchdog-companion-current.md) R50 用新一轮隔离 17 次构建核证消息 API 与两只 Cloud provider 的 Maven、DEB 和实装摘要。 [R50](message-api-current.md) R51 的 GWT 新候选核对隔离 Maven、DEB 和实装载荷逐字节一致，且 Debian 版本顺序通过。 [R51](frozen-gwt-current.md) R52 实装由当前隔离 reactor 生成的 ARM64 Core，核对三个 JAR、版本顺序、同 Root 冷启和 READY 回执。 [R52](core-jwt-family-current.md) R53 正式安装四包，核对现行 Git、两个 API JAR 及五个组件 JAR 与已装载荷，复机后读回 READY 验签。 [R53](gwt-file-boundaries-current.md) R54 核对 Agent 先装、三个正式包和五件实装载荷，已核定 Agent 单元启用后冷启常驻且远程关闭。 [R54](gwt-center-address-current.md) R55 针对当前生产源码核对正式 ARM64 中心镜像、实际 Rust/React 载荷和持久卷，实证启动与同卷重启保留原设置和 TLS 意图。 [R55](console-tls-first-current.md) R56 从新 Rust 提交构建 ARM64 镜像，核对运行 ELF，并核证签发失败后的正式重启和原卷发布。 [R56](console-bootstrap-recovery-current.md) R57 核对正式现行 ARM64 镜像、运行 ELF、首次 CSR 代及配置、DB 回执，重启后按原字节读取。 [R57](server-csr-origin-current.md) | 补其他后继和组件生命周期场景的原数据及全盘门禁复核，再依据全套证据关闭发行父项。 |

外部延期沿用真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电三类。其余验收按原台账继续。

R68 六组件同装的原 Root 冷升级、真实 Wires Logger 原值回滚及 Agent 远程关闭自启已实证。父项 #1、#3、#4、#12 增量，完整闭环仍为 3/12。详见 [R68 回执](../20261201/six-rollback-r68/README.md)。

R69 已初始化 Agent 跨六组件 Core 冷升级，原身份、远程关闭修订号和本机管理桥连续。停启 Core 期间 Agent 进程保持，kuraAvailable 按实际状态切换。父项 #3、#4、#12 增量，仍为 3/12。[原始回执](../20261201/agent-cold-r69/README.md)

R70 在新的 Debian ARM64 原 Root 上完成 R017 本机开关授权中断后的同号 Cockpit 补全，核对 UNKNOWN 到 APPLIED/READY。历史 inactive 导入、CSR 升级、TLS reload 和公开材料界面待验。仍为 3/12。[R70 原件](../20261201/r017-resume-r70/README.md)

R71 中心 CSR 公开下载和签回上传、服务端证书暂存及同进程 TLS 生效通过。HTTPS、gRPC 两端口与原卷重启均核对证书，原操作 APPLIED。父项 #9 的历史 inactive 导入和 CSR 升级待核，仍为 3/12。[证书与回执](../20261201/tls-reload-r71/README.md)

R72 正式 legacy-root-v1 前后代完成 inactive 冷升级，历史合成待签材料同钥续配通过，错误签回额外遗留私钥的问题已修复。历史操作的产品界面仍待核证，3/12。[R72 证据](../20261201/legacy-csr-r72/README.md)

R73 历史 pending CSR 的 Cockpit 公开下载已实装，真实浏览器逐字节核对。签回上传、原钥配对及历史导入界面继续待核，仍为 3/12。[R73 回执](../20261201/legacy-csr-ui-r73/README.md)

R74 在正式升级后的隔离网关完成历史 CSR 签回导入、原钥连续性和新管理员会话指纹回读；历史非 CSR 导入仍待核。3/12。[R74 回执](../20261201/legacy-return-r74/README.md)

R75 已修复并实装验证直接身份导入和身份包导入保留待签目录，包括创建目录即中断的现场。完整产品正向链仍待核。3/12。[R75 证据](../20261201/legacy-import-r75/README.md)

R76 已在新 Debian 网关通过中心登记、Cockpit 核对与确认、导入本机历史身份包、刷新回读、原钥匹配与本机 Agent 启动。导入中断恢复和批量续期等仍待核。3/12。[R76 证据](../20261201/legacy-bundle-r76/README.md)

R77 修复历史身份导入备份早于标记的启动缺口，实装验证同一 Root 重启后 PID 1 拒绝未完成的绑定，原配置与备份保持一致。正式恢复仍待核，3/12。[R77 回执](../20261201/legacy-interrupt-r77/README.md)

R78 在新网关正式导入时杀死进程，冷启后由 Cockpit 按原号、原围栏完成同一身份包续接，私钥、配置备份、远程决策和终态重试已核。3/12。[R78 回执](../20261201/legacy-resume-r78/README.md)

R79 在两代 ARM64 包各验证九处进程中断。候选版八处原号完成或读回终态，一处空配置临时文件依规保留，3/12。[R79 矩阵](../20261201/legacy-matrix-r79/README.md)

R86 当前候选四网关部署点通过，原件包括七件制品摘要、四台身份、同屏截图、中心 API、独立 PostgreSQL、HTML 和 PPTX。父项 #3、#7、#9、#12 获得部署证据，完整通过仍为 3/12。[R86](candidate-r86/README.md)

R87 补齐 R79 的零长度设置暂存文件中断。完整包、真实进程终止、同 Root 冷启、Cockpit 原号 COMPLETE 和 Agent 启动均实测。原私钥、备份、远程关闭和终态重试一致。完整通过仍为 3/12。[R87](legacy-settings-r87/README.md)

R88 本机原登记网关通过中心叶证书热切换和中心同卷重启，三阶段真实只读任务在各自通道成功。父项 #9 当前组合热切换已核，旧批次原件缺失和当前授权只读兼容补证继续跟踪。完整父项仍为 3/12。[R88](tls-live-r88/README.md)

R89 旧批次授权只读兼容已在正式旧版到正式当前版的同卷升级验证。原编号、公开归档、两份子回执和原库数据保持，当前 GWT 通过审查。剩余为当前实装 GWT 实际接受旧批次子回执后的本地提交及新证书通道。完整通过仍为 3/12。[R89](batch-read-r89/README.md)

R90 核证历史批次子回执在现行实装 GWT 按原编号续期，同 Root 与进程保持，第 2 代实际 mTLS 成功。R017 仍需 Cockpit 停机前持久意图与执行库、各未决事务审查的产品证据，完整通过仍为 3/12。[R90](batch-gwt-r90/README.md)

R91 实装 Cockpit 可在服务运行中审查网关身份、远程决定、真实执行库计数和 16 个事务域，强制本机管理员权限，核对审查未改变原服务进程及数据。同 Root 的后继正式包按原源码换版号续配，保留原授权与执行库，复验 READY 和新版浏览器。接下来验证 R017 持久原意图先于停止，并接通原号核定、维护与显式激活。完整通过仍为 3/12。[R91](maintenance-review-r91/README.md)

R92 原生网关 Cockpit 已实装审查、持久原意图、明确停机、同号核定、实际本机授权与单独激活。真实停机后丢回执实证同号 UNKNOWN 保留，拒绝换号、授权和启动。继续核证真实未决业务、历史身份材料和原现场。完整通过仍为 3/12。[R92](maintenance-stop-r92/README.md)

R93 把 NetworkManager 协调、接管与模板日志纳入 R017。实装停机门禁拒绝协调器产生的 PREPARED 测试日志，原单元、路由及执行库保持。继续核证真实委托后端事务、其他未决业务和历史材料。完整通过仍为 3/12。[R93](nm-maintenance-r93/README.md)

R94 把最终停机审查、意图和回执置于 Agent 原系统变更共享锁范围内。在新 Debian 实装核证两种持锁顺序、真实停机与同号激活。真实委托 NM 事务、其他未决业务与历史材料仍需实际验收。完整通过仍为 3/12。[R94](maintenance-lock-r94/README.md)

R95 补父项 #9 与 #12。Cockpit 对历史身份包使用安装范围、原系统变更锁和持久维护号。实装核对未确认无停机、同号原回执在刷新后可读、导入后仍停机、单独激活且远程保持 OFF。历史签回 CSR 的持久停机、其他未决业务和真实 NM 委托事务待补。完整通过仍为 3/12。[R95](legacy-bundle-maintenance-r95/README.md)

R96 核证历史签回 CSR 的持久停机、正式导入中断后冷启拒绝、同号 Cockpit 续接与单独激活。原钥连续，通道仍 OFF。现行包无注入的浏览器签回正向链、其他未决业务和真实 NM 委托事务待补。完整通过仍为 3/12。[R96](legacy-csr-maintenance-r96/README.md)

R97 补齐现行正式包无故障注入的 Cockpit 签回正向链。新 Debian 13 ARM64 上确认停机、刷新按原号核验、错误端点拒绝、直接导入和单独启动均通过。真实未决业务和 NetworkManager 委托事务待核。完整通过仍为 3/12。[R97](legacy-csr-live-r97/README.md)

R98 通过真实首次绑定未决的停机门禁。Agent PID 1 重启后接管本机只读服务，远程 OFF，原 PENDING 与其他服务保持。当前非 root Agent 对真实 NetworkManager 的本机管理入口返回 `UNSUPPORTED`，仍需正式窄委托和实际事务门禁。完整通过仍为 3/12。[R98](maintenance-live-r98/README.md)

R99 补父项 #3、#6、#12。将非 root Agent 的本机 NM 查读和预览接到固定系统总线的同版本配套 broker，独立实装、实际来源、接口授权及原配置保留重装和 purge 已核。真实持久有线配置的预览正向、受托写入、确认、回滚和相关 R017 停机门禁继续待验。完整通过仍为 3/12。[R99](nm-observer-r99/README.md)

R100 在独立 Ubuntu ARM64 Parallels 实装同版本 Agent 和 broker，验证 NetworkManager 持久有线连接的只读预览、实际已存配置变化及冷启后旧来源摘要拒绝。预览前后配置文件、设备、路由及应用版本保持。受托写入、确认、回滚和实际未决事务的 R017 门禁继续待验。完整通过仍为 3/12。[R100](nm-wired-preview-r100/README.md)

R101 在独立 Ubuntu ARM64 Parallels 核证原协调器的真实 D-Bus 持久写入、设备应用、原号回滚核定及新操作确认和回滚。已修复回滚应答早于设备恢复的读回竞态，正式两代包同 Root 续配通过。正式非 root 窄委托、Kura 所有权和真实 NAT、R017 停机门禁继续待验。父项 #3、#6、#12 补证，完整通过仍为 3/12。[R101](nm-mutation-r101/README.md)

R102 完成原系统变更锁的协调器回归、正式 ARM64 包和隔离实机复验。正向确认与回滚通过，换锁拒绝在实际 NetworkManager 中未产生检查点，保留原号未决日志。正式非 root 写入 broker、Kura 委托及 R017 继续待验，完整通过仍为 3/12。[R102](nm-lock-r102/README.md)

R103 验证 Linux 内核锁证据和 Unix socket 跨进程交接。接收方凭原描述符复核独占锁，单独打开同一 inode 被拒绝。跨 UID 试验确认检查所需信息可从收到的描述符读取。正式 broker 派发及授权仍待接通，完整通过仍为 3/12。[R103](nm-lock-handoff-r103/README.md)

R104 实装独立 writer socket 和非 root Agent 的原锁交接及原接管审查。竞争拒绝、直接访问拒绝、配套包移除重装、实机未授权保持通过。实际 Kura 接管正向、类型化后端派发、真实 NAT 及 R017 仍待验，完整通过 3/12。[R104](nm-writer-review-r104/README.md)

R105 将正式写入审查的原租约同 Agent 实际注册的 JVM 所有者绑定。新 ARM64 VM 实装通过 READY、合法 Main 及缺原租约时禁写。当前所有者正向比较有合成授权回归，真实接管租约、正式类型化派发、NAT 与 R017 仍待实证。父项 #3、#5、#6、#12 补证，完整 3/12。[R105](nm-kura-owner-r105/README.md)

R106 将五种 NetworkManager 副作用绑定原事务的已验阶段、主意图与动作记录。ARM64 正式包和真实 NM 的持久写入、设备应用、确认与回滚通过；换锁拒绝并保留新原号。补父项 #3、#6、#12，完整仍为 3/12。正式非 root 受托写入、当前接管租约、NAT 与 R017 继续待验。[R106](nm-bound-effects-r106/README.md)

R107 正式 ARM64 非 root Agent 增加独立 Root broker 的受托事务入口。实机通过缺原租约时禁写及参数拒绝。R017 直接读取专用写入 Root，在有 PREPARED 夹具事务时拒绝停机并保留原件。补 #3、#5、#6、#9、#12，完整仍为 3/12。正式接管租约的产生、真实委托五种写入及 NAT/期限恢复仍待实证。[R107](nm-delegated-writer-r107/README.md)

R108 正式初始化专用 writer Root，并接入按原号预览、准备、一次性密文分片和核定。实机实际 Kura 的角色和存储源成功，writer 模型返回 UNSUPPORTED，未进入派发且未生成事务。补 #3、#5、#6、#12，完整仍为 3/12。先补正式 Kura 防火墙源，再验原号导出和实际接管。[R108](nm-commissioning-r108/README.md)

R109 在同 Root 安装正式 ARM64 后继，修复 writer 沙箱的单一转发值读取，核对实际 Kura 的两族 writer 与 114 条规则。一次有效加密导出得到模板 READY 和接管 PREPARED，原号和原件哈希保持。留存原场，双围栏、drain、COMMITTED 租约及实际 broker 写入仍待验。补 #3、#5、#6、#12，完整 3/12。[R109](nm-firewall-source-r109/README.md)

R110 正式 ARM64 非 root Agent 与独立 Root 发布器在新 VM 核证实际注册 JVM、原计划与双围栏。一次发布后独立读取为 FENCED，第二次请求遭拒，原模板和回执保持。实际 broker 写入需提交租约，Java drain、策略初始化、启动归属和 R017 继续待验。补 #3、#5、#6、#12，完整 3/12。[R110](nm-native-fence-r110/README.md)

R111 正式 ARM64 实机核证实际 JVM 双 writer 排空及原 nft 批次 APPLIED，114 条原规则接管，导入策略修订 1 的初始化回执 COMMITTED。主接管仍 FENCED，无提交租约时业务 broker 禁写。启动确认视图、原归属、提交租约以及经 broker 的真实 NM 写入与恢复待验。补 #3、#5、#6、#12，完整 3/12。[R111](nm-native-transfer-r111/README.md)

R112 正式 ARM64 实机验证同一个注册 Kura Main 在未初始化时拒绝读取，初始化后读取并校验原密文、策略修订 1 和原内核布局，错误分片绑定拒绝。正式外部 PID 启动归属、提交租约和真实业务 broker 写入仍待核。补 #3、#5、#6、#12，完整 3/12。[R112](nm-native-core-views-r112/README.md)

R113 ARM64 正式 Agent 接入按原号的启动控制器并正式实装。Core 使用实际 JVM 参数文件启动且持有原锁，Agent 准入拒绝未审查 drop-in，未创建接管事务。正式启动配置准入、新 JVM 的原号提交和业务 broker 实写继续待验。补 #3、#5、#6、#12，完整 3/12。[R113](nm-native-startup-r113/README.md)

R114 为正式 ARM64 包加入精确配对的 Core 启动模板。包内、实装模板和 systemd 有效字段匹配，自动回归通过。隔离脚本错误导致 SSH 中断，Parallels ACPI 超时后强停，R114 原件保留。正式 Agent 启动准入、新 JVM 原号提交以及业务写入待验证。补 #3、#5、#6、#12，完整 3/12。[R114](nm-native-startup-r114/README.md)

R115 用同组 ARM64 正式包实机核证 Agent 准入及实际 JVM 注册。Core 防火墙发布助手的独立单位配对返回 UNPAIRED_EXPORT，双族规则文件未生成，停在接管前。正常停放，保留现场。补 #3、#5、#6、#12，完整 3/12。[R115](nm-native-startup-r115/README.md)

R116 正式 ARM64 配对包通过 Core 启动配对、完整当前接管主路径、实际租约及非 root NetworkManager 写入。显式回滚、确认及到期恢复已按三笔原号归档。补 #3、#5、#6、#12，完整仍为 3/12。[R116](nm-native-startup-r116/README.md)

R117 在同一 R116 Root 跨启动核定原租约及三笔真实历史，停机态读原号通过且当前 broker 拒绝。冷启 kernel 为空，实际来源 CONFLICT。native boot 固定 Root 候选已完成 ARM64 打包和定向回归，实际恢复与 rebind 待验。完整 3/12。[R117](nm-native-cold-r117/README.md)

R118 正式配对包在隔离 ARM64 实机完成同原号跨冷启复验。恢复单元早于 NM 和 Core，因 43 条原共享规则的独立基线缺失，在写入前返回 CONFLICT。原租约及原 NM 事务回执保持，Core 仍启动。补 #3、#5、#6、#12，完整 3/12。下一轮核定独立发布方及 Core 冷启准入。[R118 实机及证据](nm-native-cold-r118/README.md)

R119 实机逐条核定早期 Networking 洪泛防护为 IPv4 17 条、IPv6 26 条。正式 Core 新准入在普通启动允许 JVM，在首次受管启动因准入进程组不符拒绝。原启动意图已发出，回执缺失，保留原号。实机以指定组和空能力集单独冷读同启动代成功，源码已修正。补 #3、#5、#6、#12，完整 3/12。[R119](nm-native-cold-r119/README.md)

R120 以正式 ARM64 修正版完成独立实机正负验收。首个受管 JVM 完成原号到 COMMITTED，Agent 实际写入并归档。新启动代的共享基线仍缺，Core 条件退出 1，未派发 JVM。NM 与非 root Agent 正常，broker 拒绝，原状态保持。下一轮实现独立发布再复验冷启恢复及 rebind。补 #3、#5、#6、#12，完整 3/12。[R120](nm-native-cold-r120/README.md)

R121 在新 ARM64 隔离网关验收原 Networking 基线独立发布、43 条共享规则和 114 条 Agent 托管规则、同 Root 同原号恢复与 rebind、正式 Core Main 重新登记。隔离网口冷启另选连接，原持久 profile 保持。经正式 NetworkManager 激活原 profile 后，实际 broker 再写入、回滚、归档通过。原租约及原事务保持。自动激活、重复调用时的原始输出比较、NAT/R017 与逆向仍待核。补 #3、#5、#6、#12，完整 3/12。[R121](nm-native-cold-r121/README.md)

R128 以现行 ARM64 正式包完成多 WAN 原接管、全矩阵确认归档及逐包复验。同 Root 冷启恢复原矩阵和 profile，原历史回执保持。停机态只读、正式退役与逆向及其他网络矩阵仍待核，完整仍为 3/12。[R128](nm-native-nat-r128/README.md)

R129 随正式 ARM64 保留升级核证原接管及冷启后的 stopped source。正确原号重复一致，运行中 Core、非 Root 及错误原号或令牌均被拒绝。正式退役与原号逆向仍待核，完整仍为 3/12。[R129](nm-native-stopped-r129/README.md)

R130 在独立 ARM64 网关验证正式退役。真实 NM 写入处于 WAIT_CONFIRM 时拒绝退役，沿原号回滚归档后退役成功。同 Root 冷启后 Core 启动受阻，Agent、NetworkManager、原 NAT 和退役回执均经实测。跨启动原生逆向及重新接管待核。补 #3、#5、#6、#12，完整 3/12。[R130](nm-native-retirement-r130/README.md)

R131 正式安装的 ARM64 Agent 沿 R130 原接管号核验退役后逆向批次。两次审查和独立重算的摘要一致。在独立网络命名空间实测内核应答，120 条规则恢复原始参数，43 条共享规则和 2 条自动 NAT 保持。原网关的正式逆向派发、冷启交接与再次接管待核。补 #3、#5、#6、#12，完整 3/12。[R131](nm-native-inverse-r131/README.md)

R132 在原网关完成退役逆向正式派发、同号回执和同 Root 冷启。已确认的独立自动 NAT、43 条共享规则、原租约和退役围栏保持。补 #3、#5、#6、#12，完整 3/12。[正式实机回执](nm-native-inverse-r132/README.md)

R133 已通过两处实际进程中断和沿原号、原 Root 冷核定。真实 Kura 活动 NM profile 上完成双 WAN 修改和归档。完整 3/12。[R133 证据](nm-native-interruption-r133/README.md)

R134 增补退役逆向已记录派发、内核尚未接受时的实机中断。沿原号拒绝重发，冷启恢复已确认保护。R134 原 UNKNOWN 保留，后续交还和重新接管沿已完成逆向的独立现场继续。完整 3/12。[R134](nm-native-interruption-r134/README.md)

R135 原 Core 快照与已确认 LAN 地址存在差异。已在 R133 实机绑定原交易、原租约和当前 profile，原机隔离候选通过 Core 解码，原件保持。正式发布、写者交还、冷启及再次接管仍待核。完整 3/12。[R135](nm-native-handback-r135/README.md)

R136 已安装 Core 接收 LAN 候选并生成正式恢复计划。非 root 配置的 ARM64 Agent 补上原锁内的退役来源核验与历史编辑字段回读。普通快照发布仍要求另一来源的停机回执，交还专用发布与冷启动保留待验。完整 3/12。[R136](nm-native-handback-r136/README.md)

R137 正式 ARM64 Agent 和 Core 完成实装。Core 换版后，原 framework 目录 inode 改变且两份围栏缺席，Agent 原号核验拒绝，交还未发布。升级前关机快照和升级后现场均保留，父项仍为 3/12。[R137](nm-native-handback-r137/README.md)

R138 已修复 Core 换版丢失原 framework 围栏。Debian 13 ARM64 隔离 systemd 容器以正式 dpkg 验证三次 iF 中断及原号续配，原目录和两个围栏身份、ctime、内容连续。独立 VM 的真实 NM 交还、冷启与再次接管待验；完整 3/12。[R138](nm-framework-r138/README.md)

R140 正式 ARM64 Core 已落地交还候选的最终摘要检查。登记提交 116 项通过，安装载荷专项 8 项通过，独立现场正式暂存、准备和无来源拒绝通过。R139 的真实 NM 写者交还、换内核启动代与 Main 冷启待验，完整 3/12。[R140](nm-handback-publication-r140/README.md)

R141 核对 R139 三代正式 Core 包和两个换版步骤，逐份检查内嵌 JAR 与各代 21 份配套清单，并从关机的 R140 现场逐件读回 561 个文件。R21 保持原 boot，R139 保持关机。父项 #3、#12 增量，完整 3/12。[R141](nm-release-lineage-r141/README.md)

R142 从无已接管所有权的独立 Debian ARM64 现场验证 NM 配套包的 socket 准入、单独移除、同 Root 冷续配、显式重启用及直接 purge。两个系统服务与五份原数据已核对。已接管状态的维护仍待，完整 3/12。[R142](nm-broker-lifecycle-r142/README.md)

R143 修复首次 NM 写事务持原独占锁、尚未建日志时维护检查误报 ABSENT。ARM64 正式包安装后对照复验，旧包退出 1，新包退出 0；协调器 137 项通过、5 项跳过，系统变更锁 8 项通过。在途事务下的包移除和 R139 跨 boot 交还待验，完整 3/12。[R143](nm-maintenance-first-lock-r143/README.md)

R144 修复 NM 配套包移除直接停服务的问题。正式 ARM64 安装后核验两种在途原锁、四个围栏和新 PREPARED 事务；无事务时 purge/重装通过。实测 systemd 停 socket 时三把锁仍在，独立容器冷启后原 PENDING、原号和原数据连续。真实已接管及交还后的移除和中断矩阵仍待，完整 3/12。[R144](nm-companion-removal-r144/README.md)

R145 正式卸载在 systemctl stop 成功、disable 尚未执行时中断，dpkg 恢复 installed 并保留 deinstall 选择，冷启后 socket 按原 enabled 设置重新监听。原写锁忙时正式续接拒绝，释放后 remove、独立 purge、保留重装及第二次冷启动通过，五份文件连续。父项 #3、#12 增量，完整 3/12。[R145](nm-companion-interruption-r145/README.md)

R146 在正式 prerm 退出 0、两个 socket 已 disabled、包文件尚在时中断原 dpkg。半配置状态及禁用设置跨 PID 1 冷启保留，同 Root 直接 purge 后保留重装和第二次冷启通过。真实已接管场景及 R139 仍待核验。父项 #3、#12 增量，完整 3/12。[R146](nm-companion-disabled-r146/README.md)

R147 为父项 #4 补证。前序正式 Core 在旧 OPC UA Driver 撤销后丢失已选替代服务。Core fe99316fbd 的 ARM64 正式包经两个真实回环 OPC UA 端点读到 14701 → 14702，撤销旧服务后仍为 14702，撤销当前服务后从备用端点读回 14701。两个模块 184 项测试通过。其余 API 消费者与系统实装继续按台账验收，完整 3/12。[R147](asset-driver-replacement-r147/README.md)

R148 为父项 #4 补齐真实 WireAsset 读写和 PreparedRead 释放证据。R147 Core 配套重建当前 Wires，399 项单测通过；WireAdmin 输入实际写入两个 OPC UA 端点，切换、撤销、回退后由独立客户端分别读回 14821、14822。受控 Driver 的三份句柄均恰好关闭一次。完整 3/12。[R148](wire-asset-prepared-r148/README.md)

R151 完成 Wires 脚本源码归属修正。Core 提供 WireScriptEngine，Wires 删除原实现。399 项 Wires 测试通过，Debian ARM64 验证旧 Core 准入、配对升级、移除、独立 purge、重装，以及两个 Wires 组件实际使用 Core 执行脚本。父项 #4/#12 增量，完整 3/12。[R151](wires-script-source-r151/README.md)

R149 以 R151 正式 Core 和 R144b Agent 桥接验证了配置 API 1.2、1.8、1.9 的最低导入、热刷新、回退和同存储冷启动。两名未注册 writer 的事件来源均为 CM，写入值与计数跨换代保存。业务归属和具名计划审计待验。完整 3/12。[R149](config-api-floor-r149/README.md)

R152 修复具名配置计划成功重复通知、部分写入 UNKNOWN 提前通知，以及 GWT 轮询漏掉其他会话变更。六种调用均已核对原号审计及回执，正式 Core/GWT 同 Root 后继升级通过，五处已装载荷摘要一致。完整 3/12。[R152](recorded-plan-audit-r152/README.md)

R153 修复 Core 不变时暂存旧 Agent、重复网关状态被报告为 4/4 两个问题。正式包同 Root 单独升级 Agent、四项载荷及错误下载拒绝通过。旧四网关原记录冷读通过，新候选四机尚待终验。完整 3/12。[R153](release-pair-r153/README.md)

R154 将引擎本身的 5 项回归归入 Core，Wires 394 项组件及其他回归全部通过。新 Wires deb 和 DP 均只消费 Core 引擎，工作树旧暂存件已清除。完整 3/12。[R154 源码、制品与磁盘回执](wires-script-cleanup-r154/README.md)

R155 六组件在新 ARM64 系统容器正式安装，Wires 解包后经历同 Root 的 PID 1 冷续配，265 份载荷及五份原数据核对通过。Main 在 systemd 凭据交付环节未启动。归档修复了旧步骤误证当前发行清单的情况。完整 3/12。[R155](six-component-release-r155/README.md)

R156 将六组件接入正式网关安装与归档，ARM64 实装拒绝错位包、同 Debian 版本异载荷，原包保留重装后 265 项比对通过。完整安装仍停在 9443，正式 Main 和四机终验待验。完整 3/12。[R156](six-package-install-r156/README.md)

R157 四份当前 GWT 发行载荷生成的独立 CSR 已经外部签发、在原请求中暂存并登记到新 ARM64 中心。四份中心回执均为第一代、绑定前离线。Wires 的源码与 deb/DP 归属再次冷核通过。候选网关正式 Main、原 GWT 实机绑定及四机同时上线待验，完整 3/12。[R157](gateway-enrollment-r157/README.md)

R158 在新的 Debian 13 ARM64 系统容器完成六组件正式安装、Wires 后继解包、同 Root 冷续配及合法 Java Main。前后 443、9443、原 GWT 请求和 CSR、265 份已装载荷及实际脚本 provider 均通过。独立 VM 内核冷启动、当前网关中心绑定与四机部署仍待。完整 3/12。[R158](main-cold-r158/README.md)

R159 从 R158 原网关请求完成真实外部签发、先登记后绑定、开关与重连。中心三项 GUI 只读任务已核对 PostgreSQL，Agent、中心和 Main 单独中断的连接及本机身份均已复验。暂存清单与实际 Agent 回执摘要已接入验收。单网关系统容器范围通过；独立 VM、跨机及四机候选终验仍待，完整 3/12。[R159](gateway-bind-r159/README.md)

R160 · 父项 #3/#12，关联 #5/#7。新 Debian 13.7 ARM64 systemd 容器用新 CSR 绑定中心。已复验 GWT 的 postrm 登记锁中断、原地续接、从已安装态独立 purge 及两次原包重装。GWT 缺席时中心三个只读任务由原 Agent 完成，最终原 GWT 回读同一请求与绑定。独立 VM、剩余组件矩阵与候选四网关终验待验，完整父项 3/12。[R160 回执](gwt-purge-r160/README.md)。

R161 · 父项 #7/#12。四机入口已固定中心镜像 ID 和 Git 提交，核对设置与终验的实际容器。两次真实 ARM64 中心构建、候选独立 PostgreSQL 的 pair→operations 及管理员登录通过；错配源码、换容器和已停容器均拒绝。重编脚本改用新目录并保留原 PKI，故障后原回执及载荷核对通过。候选四台 VM 联验和剩余生命周期矩阵待验，完整父项 3/12。[R161](center-image-r161/README.md)。

R162 按冻结 #9 重新核对九份原始清单，并结算 R123 已证明的真实 NM 停机门禁。仓库操作入口已更新至方案 A、Cockpit 原号维护及 R86 四机手册。旧 v1 原现场身份与正式续接、平台界面覆盖仍保留，累计 3/12。[父项核对](parent-review-r162.md)。

R163 · 父项 #9。Ubuntu 26.04.1 ARM64 的实际 Cockpit 浏览器按原维护号完成签回、停机、导入和独立激活。首次容器的进程核对权限不足，遗留 UNKNOWN 并原地暂停。独立 Root 复验退出 0。旧防火墙 229 的原围栏续接缺口仍保留，累计 3/12。[R163](ubuntu-cockpit-r163/README.md)

R164 · 父项 #9。修复 legacy Agent 已启动但进程不可核对时 Cockpit 界面未更新。正式 ARM64 实装独立复验，返回原号 UNKNOWN，刷新仍可读，重复启动禁用。完整父项 3/12。[制品、浏览器及原回执](legacy-activation-r164/README.md)

R165 · 父项 #7，关联 #3、#9、#12。新正式 ARM64 Agent 实装网关在有三条已结算任务时，经 Cockpit 发布新端口、刷新读回原号及 READY，实际以原身份 mTLS 重连。原执行库逻辑摘要与中心三条原任务保持。跨主机名、再次迁移、已续期代际和中心发布地址维护待验。完整父项 3/12。[R165](transport-business-r165/README.md)

R166 · 父项 #7，关联 #3、#9、#12。正式 Agent 和安装器允许管理员再次换端口，替代意图绑定上一发布号和值。实装六包、中心三条原任务保留，Cockpit 两次发布分别使同一 Agent 实连 28444 与 18444。首笔原件及旧原号仍可核，过期审查被拒，刷新按第二原号读回。跨主机名、续期后改端点及中心发布地址维护继续，完整 3/12。[R166](transport-replace-r166/README.md)

R167 · 父项 #7，关联 #3、#9、#12。正式 Agent 承认已结算的原续期链。Debian 13 ARM64 实装先发布 28444，真实 GWT 与中心续期至第 2 代并实连 28444，再从 Cockpit 回到 18444 并以同一第 2 代重连。保留两代材料及原续期回执共 63 件，与中心三条原任务及端点历史一同核证。跨主机名和中心发布地址维护仍待。完整 3/12。[R167](transport-renewed-r167/README.md)

R168 · 父项 #4 原第 4、6、7 组，关联 #12。Debian 13 ARM64 实装七包，核对 273 件载荷及 8 项延迟声明。已装 GWT 具名创建 MQTT transport，同 Root 正式 Main 停启后按原号读回，独立订阅者前后收到 QoS 1。直接服务端入口仍接收错误持久化类型，已保留原提交与实际连接失败。完整 3/12。[R168](factory-lifecycle-r168/README.md) · [14 组证据表](original-groups-current.md)

R169 · 父项 #4、#12。修复 R168 类型错误被接收的问题。正式七包实装时错误配置在派发前拒绝，持久回执跨 Main 重启，CM、服务、快照和派发意图比对通过。合法配置两次实际投递，关联源码、DEB 与安装载荷配对通过。完整 3/12。[R169](factory-types-r169/README.md)

R170 · 父项 #9，关联 #3、#12。Cockpit 真实停机后正式升级临时启用的 Core vendor Main。成功配置时原维护号仍为 STOPPED。在新窗口按原号显式激活恢复合法 Java Main 与原 Agent、两个 socket。原回执、启动选择、快照及 Agent 原结果库保持。273 件后继装机载荷配对通过。完整 3/12。[R170](r017-runtime-upgrade-r170/README.md)

R171 · 父项 #7，关联 #3、#9、#12。Debian 13 ARM64 六包实装，三笔原中心任务结算后在实际 Cockpit 迁移同一中心主机名。原 CA 签发的异公钥地址拒绝；正确地址发布按原号读回 READY，原证书与代际通过新地址 mTLS，合法 Main、原 CSR 和三笔原任务均保持。中心发布地址维护及候选终验仍待，完整 3/12。[R171](transport-host-r171/README.md)

R172 · 父项 #7，关联 #3、#8、#9、#12。正式 ARM64 Rust/React 中心和网关六包用同一候选完成两端地址维护。中心拒绝证书未覆盖的地址。合法地址发布前后网关 socket、Agent PID、连接纪元和三笔 PostgreSQL 任务一致，旧地址写入拒绝，新地址可登录。网关经 Cockpit 改连接地址后实际 mTLS，同中心卷重启按原号读回。正式 Docker 设置后的任务数据钥状态暴露旧环境变量依赖，记入 #8。完整 3/12。[R172](center-origin-r172/README.md)

R173 · 父项 #8，关联 #7、#12。正式 Docker 的状态入口沿用启动所用数据钥路径。无旧变量的实际 ARM64 中心通过原钥备份、在线轮换、旧备份拒绝、匹配备份暂存和同卷恢复。三笔任务重加密后仍可读，恢复前后原任务及密文摘要保持。真实客户库和跨组件协议代际仍待，完整 3/12。[R173](center-task-key-r173/README.md)

R174 · 父项 #8，关联 #3、#7、#12。两个 ARM64 中心镜像、两个正式 Agent DEB 同用 R9 登记的协议归档。新现场按原号冻结并更换中心，再保留业务换 Agent。三个实际连接纪元、七笔业务终态，原绑定、密文、数据库密钥和前五笔可读结果保持。完整父项 3/12。[R174](protocol-lineage-r174/README.md)

R187 结算 #4 的 OPC UA Asset CSV 克隆，关联 #12。正式 GWT 旧包报告替换成功但保留目标独有通道，升序换版后实际通道删除、源配置不变、目标独占写入及同 Root 重启读回通过。558 项测试、279 件载荷配对；完整 3/12。[R187](asset-clone-r187/README.md)

R188 结算 #7 的正式 Cockpit Docker 安装、实际冻结停机换版和同镜像跨会话原号恢复，关联 #8/#12。27 项正式 ARM64 打包回归通过，原 PostgreSQL、中心卷与任务数据钥状态保持。完整 3/12。[R188](docker-console-host-r188/README.md)

R189 在原 R21 的同一 Root、boot、锁下仅读确认当前仍缺投影和完成指针，普通包记录预检拒绝。另在独立隔离 Root 的正式 Cockpit 完成带实际成功启动回执的 UNKNOWN 原号核定，原 Docker 进程、卷和数据库保持。完整 3/12。[R189](original-fences-r189/README.md)

R205 按 #4 第 6 组补齐 Filesystem Keystore 的实际业务和保留删除链，未重跑 R017 或 R193。ContainerInstance、AB PLC 和其余首次消费者条件仍逐项待验。#9 的原 v1 Root 连续性及候选跨平台终验、#7 的旧原号证据缺口继续单列。独立新现场正常关机，R190 原进程和 R21 原 boot 保持，完整 3/12。[R205 证据](filesystem-factory-r205/README.md)

R206 结算 #4 第 6 组已加载本地镜像的 ContainerInstance 具名业务及首次消费，补正式修改配置、冷启动和删除后的数据保留。原三个具名业务项已新增两项原件；ContainerInstance 无额外测试消费者时的产品启动/冷启、AB PLC、其余 provider 模式和历史逐 PID 原件继续核证。R190 原进程、R21 原 boot 保持，无新增测试 VM，新场景正常停放。完整 3/12。[R206 证据](container-factory-r206/README.md)

R207 结算 #4 ContainerInstance 无额外测试消费者时的正式产品启动与冷启。真实失败先留证，最小 DS 修复经 137 项正式回归、原 Root 升序换版及 GWT 禁用/再启用验证；原创建号不重发，267 份载荷与原卷数据连续。AB PLC 是下一具名业务缺口，#7 原未决原件继续按原范围保留。R190、R21 保持，无新 VM，本轮正常停放。完整 3/12。[R207](container-startup-r207/README.md)

R208 热升级后的实际载荷与业务已通过，原 18 份配置原件保持。其余提供者模式、配置保留卸载与历史原件继续核证，完整 3/12。[R208](abplc-hot-upgrade-r208/README.md)

R209 结算 AB PLC 的卸载、包缺席冷启、同包保留重装、引用保护及显式删除后的冷启，20 份停机原件可核。其他 provider 和历史逐 PID 原件继续，完整 3/12。[R209](abplc-retention-r209/README.md)

R210 在新独立 Debian ARM64 systemd 容器结算 Wires 直接 purge 登记锁中断、同 Root 冷续和保留重装。合法 Main 中 Class、原 PID 和实际脚本结果成对核验，十份原件停机冷读。完整 3/12。[R210](wires-direct-purge-r210/README.md)

R211/R212 补父项 #3/#7/#12。正式 SystemUpdate 跨 Deployment purge、同 Root 冷启、原包重装和 Verifier 续接通过。候选修复正式 MQTT 原作业结果查询，新 Root 实装验收通过。原 R211 复机设备号变化的候选复验保持缺口。完整 3/12。[证据](system-update-result-r212/README.md)

R213/R214 验证当前 Core/Agent 的本机发布拒绝、两次正式发布与多 provider、加密快照双侧重包。R213 原 sender INTAKE 保留，R214 关机核对 24 份现用及归档记录。完整 3/12。[原件](cohort-rewrap-r214/README.md)

R252 核定 Position 在当前 Core/Agent 配对下跨同 Root 冷配、独立 purge 和保留重装，实际 GPSD 三组定位及失锁、两份原快照和常驻 Agent 通过。发现 dpkg 仍为 unpacked 时 Main 冷启加载后继 Position，作为 #3/#12 当前发行门禁待修。完整 3/12。[R252](position-native-r252/README.md)

R253 修复 R252 的原生启动提前加载。Position 实测 unpacked 冷启与 half-configured 重启均无服务，合法 Main 和已配置组件可用，原 Agent 持续运行。正式续配和原数据 GPSD 恢复通过。暂存原 OSGi 停机超时证据；其余组件中断组合、已装 Core/Agent 跨 loader 换版与发行终验待验。完整 3/12。[R253](native-sibling-admission-r253/README.md)

R254 实证已授权网关的跨 loader SHA 候选被当前正式入口拒绝，原授权保持。修正后的实际当前候选保留旧 loader 和原 Agent，跨 Core 真实解包、同 Root 冷续配、Position 启动准入及原 GPSD 恢复通过。真正跨摘要联合维护仍待验。完整 3/12。[R254](core-agent-loader-transition-r254/README.md)

R255–R256 结算已授权且未登记凭据的真实跨 loader SHA 联合换版。两份原归档、错顺序拒绝、同 Root 冷续配、原号 APPLIED、原授权和实际 GPSD 均有证据。R255 原 UNKNOWN 保留，已有凭据或业务数据及真实跨 Linux boot 等组合仍待验。完整 3/12。[R256](core-agent-joint-loader-r256/README.md)

R266 结算 #6 的畸形 NAT 规则入口缺口，关联 #4/#12。旧版回归复现三处 HTTP 200 误报，修复在整批写入前校验规则无损往返并返回 400。正式 ARM64 包在同一 Root 保留升级，实机两类畸形批次均 400 且整批零写入，正确批次生效并与内核读回一致。两处探针竞态与一处脚本错误按原记录保留并解释。R208/R190/R21/R229 保持，无新 VM，本轮正常停放，完整 3/12。[R266](nm-nat-rest-batch-r266/README.md)

R267 结算 #6 的防火墙规则入口缺口其余两项，关联 #4/#12。先用探针核定旧解析器真实接受面，再以行数守恒和伪装开关字面量校验六项属性；正式 ARM64 包同 Root 保留升级后，实机截断开放端口行与 `enabled` 开关端口转发行均 400 且整批零写入，正确批次在两族内核生效并规范化读回。两条脚本错误记录保留并解释。R208/R190/R21/R229 保持，无新 VM，正常停放，完整 3/12。[R267](nm-firewall-rest-batch-r267/README.md)

R268 结算 #6 的接口值入口缺口，关联 #4/#12。NM provider 把地址原样交 NetworkManager 异步应用，畸形值被拒而组件已持有；kura-networking `52e164b` 在写入前按键名校验地址/网关字面量与前缀/MTU 范围。正式 ARM64 包同 Root 保留升级后，`999.1.2.3` 地址与 IPv6 前缀 129 均 400 且整批零写入，合法地址 200 并在 NM 生效。一条读回脚本误判记录保留并解释。R208/R190/R21/R229 保持，无新 VM，正常停放，完整 3/12。[R268](nm-interface-rest-batch-r268/README.md)

R269 结算 #6 的接口状态/地址方式/VLAN 入口缺口，关联 #4/#12。Config Admin 写入路径对受管组件取不到 OCD，metatype 校验形同虚设；kura-networking `9a5aa22` 按转换器接受面校验状态名、地址方式、VLAN id 与父接口。正式 ARM64 包同 Root 保留升级后，未知状态名与非法地址方式均 400 且整批零写入，合法地址方式 200 并在 NM 生效。一条读回脚本文本拼接错误记录保留并解释。R208/R190/R21/R229 保持，无新 VM，正常停放，完整 3/12。[R269](nm-status-rest-batch-r269/README.md)

R270 补 #3/#12 的 yofc-runtime 库包格子，关联 #4。从登记提交正式构建并在新 Debian 现场实装，已装态直接 purge、包缺席 PID 1 冷启、原包保留重装全部通过，载荷逐一相同、Main 始终合法、原快照不变。两条脚本错误记录保留。R208/R190/R21/R229 保持，无新 VM，正常停放，完整 3/12。[R270](yofc-runtime-retention-r270/README.md)

R271 补 #3/#12 的 Triton 包格子，关联 #4。从登记提交正式构建并在新 Debian 现场实装，已装态直接 purge、包缺席 PID 1 冷启、原包保留重装全部通过，载荷逐一相同、Main 始终合法、原快照不变，所有记录退出码 0。R208/R190/R21/R229 保持，无新 VM，正常停放，完整 3/12。[R271](triton-retention-r271/README.md)

## 剩余矩阵（按可执行条件分类，2026-12-05 R281 更新）

- **系统容器即可推进**：#3/#12 的 Camel、OPC UA、Cloud、Container 包级格子已由 R278–R281 补齐（实装、直接 purge、包缺席冷启、保留重装）；剩余是业务层——OPC UA Asset 通道读写（需 WireAsset+Timer 接线，R147/R175 夹具）、Cloud 三成员经本地 broker 的连接（R185 夹具，REST 逐个建组或浏览器 RPC）、Container 真实引擎（R206/R207 夹具）；#4 第 2 组任意 SCC 与外部所有者的并发/耗时边界、第 6 组 Container registry/签名模式、第 9 组全空/矛盾 CM 策略；#7 中心部署其余故障状态（R200–R204 夹具）；#8 其他旧实例形态与联合代际剩余组合（R237 夹具）。
- **需真实 VM（当前 R21 占用唯一配额）**：#5 跨 Linux boot 的交还/合法恢复/再接管；#6 受托 VLAN 跨 boot/命名空间重建、Wi-Fi、modem；#9 旧防火墙 v1 原 Root 连续性与候选跨平台部署回执；#12 四机终验与全盘门禁复核；#7 四机 GUI 终验。
- **需用户授权或外部条件**：#8 真实客户旧加密库原件与迁移、正式外部 crate 发行；#1 的 R21 原 UNKNOWN 按原围栏保护；external deferred（真实 NM/cloud-init/物理硬件、amd64、磁盘满/硬断电）。

R272 补 #7 的数据库故障部署状态，关联 #12。真实浏览器首设后，运行中 PostgreSQL 中断使就绪立即降为 503 并在恢复后无重启自愈；数据库停机状态下中心启动 fail-fast 退出 1，恢复后再次启动即 READY。R190/R21 保持，无新 VM，容器正常退出 0，完整 3/12。[R272](console-pg-outage-r272/README.md)

R273 补 #7 的状态卷丢失故障，关联 #8/#12。空状态卷的中心以全新身份进入首设态，对已初始化数据库的重新首设在写库前被拒，数据库与主中心不受影响。R190/R21 保持，无新 VM，完整 3/12。[R273](console-volume-loss-r273/README.md)

R274 以真实 VM 核 #6 的 boot 重建 restore：重启前双 WAN 全过，重启后链路/profile/路由/配置恢复而内核策略未恢复，发布 helper CONFLICT 拒绝且无普通模式开机重放，操作员重新应用无效，记为缺陷候选不作通过；修复方向待定。VM 已停放保留，R190/R21 保持（R21 /tmp 曾写入并删除一个 17 字节探测文件，如实披露），完整 3/12。[R274](nm-vm-boot-r274/README.md)

R275 修复 R274 缺陷：启动器路径手工证实，配对的 Networking `9ef768b` 与 agent `9f54d9e` 包构建并在新 VM 正式安装通过，但复验被 agent 归属读取器的 `NM_OWNERSHIP_UNREADABLE` 阻断，策略未写入；修复未完成，三台 VM 停放保留，完整 3/12。[R275](nm-vm-boot-fix-r275/README.md)

R276 收尾 R274 缺陷修复：Core 读取器 `NETWORKING_SHAS` 加入新 drop-in 哈希并正式重打，R275b VM 升序换版后两次真实 boot 启动器均先于 Kura、归属拒绝 0、22 个发布实例成功、策略恢复、两族回显通过。三处提交（kura-networking 9ef768b、kura-management-agent 9f54d9e、kura cc8b30d1）本地未推送；VM 停放保留，完整 3/12。[R276](nm-vm-boot-fix-core-r276/README.md)

R277 以三个修复包全新首装复验：真实 reboot 后无干预，启动器先于 Kura、基线先于链路、profile 原名激活、12/12 发布、策略与主 WAN 流量恢复；备用口探针首轮未复验，同日第四次 boot 补证通过（主用→备用→主用恢复）。agent 打包测试在 Linux 40/40。四台 VM 停放保留，完整 3/12。[R277](nm-vm-boot-fresh-r277/README.md)

2026-12-05 推送：按仓库约定把本地提交快进推送到各 fork 的 `heyoulin-kura`（kura 50、kura-networking 10、kura-management-agent 97、kura-management-console 318 个提交，均 0 behind，推送后 0 ahead）。R277 备用口跨 boot 探针的前两次补做未通，当时记为“夹具探测路由在 Kura 重建 profile 后丢失”，该判断不准确：VM 内地址段统一为 db8:275，两次补做把夹具改成了 db8:277；真正阻断是 Kura 的 NMConfigurationEnforcementHandler 回滚外部对 profile 的修改并重新激活被断开的主口。2026-12-05 第四次真实 boot 改用夹具修正（主口二层撤销、探测路由只写入内核）后，备用口两族回显通过、主口零包，主用口随后在原 profile 恢复并两族回显通过、备用口零包，策略全程 4 条 MASQUERADE、归属拒绝 0；R277 VM 四次真实 boot 均 0 次归属拒绝。同时登记产品行为供 #6 核定：普通模式下被断开的 WAN 会被按缓存配置重新激活。[R277 补证](nm-vm-boot-fresh-r277/README.md)

R278 补 #3/#12 的 Camel 包格子，关联 #4。从登记提交正式构建并在新 Debian 现场实装，经正式 REST 建立 Camel XML 路由器实例（timer→log，每秒心跳）；已装态直接 purge 后工厂 OCD 消失而路由器配置保留、0 条心跳，包缺席 PID 1 冷启保持合法 Main，原包保留重装后 9 文件逐一相同、原 PID 路由器自动恢复心跳。八条 rc≠0 均为脚本错误且不作产品判定。R190/R21 保持，无新 VM，容器正常退出 0，完整 3/12。[R278](camel-retention-r278/README.md)

R279 补 #3/#12 的 OPC UA 包格子，关联 #4。从登记提交正式构建并在新 Debian 现场实装，正式 REST 建立指向独立回环端点的 Driver 工厂实例；已装态直接 purge 后工厂 OCD 消失而 Driver 配置保留，包缺席 PID 1 冷启保持合法 Main，原包保留重装后 9 文件逐一相同、工厂回来。Driver 懒连接，本轮未驱动 Asset 读取，不主张连接或读值通过。全部记录退出码 0。R190/R21 保持，无新 VM，容器正常退出 0，完整 3/12。[R279](opcua-retention-r279/README.md)

R280 补 #3/#12 的 Cloud 包格子，关联 #4。从登记提交正式构建并在新 Debian 现场实装，正式 REST 读回该包贡献的 7 个 Cloud 组件工厂（Raw/Sparkplug/Eclipse IoT/CloudCat/CloudService）；已装态直接 purge 后工厂全部消失，包缺席 PID 1 冷启保持合法 Main，原包保留重装后 12 文件逐一相同、工厂回来。未创建三成员栈，不主张 broker 连接。全部记录退出码 0。R190/R21 保持，无新 VM，容器正常退出 0，完整 3/12。[R280](cloud-retention-r280/README.md)

R281 补 #3/#12 的 Container 包格子，关联 #4。从登记提交正式构建并在新 Debian 现场实装，正式 REST 读回 `ContainerInstance` 工厂；已装态直接 purge 后工厂消失，包缺席 PID 1 冷启保持合法 Main，原包保留重装后 5 文件逐一相同、工厂回来。无容器引擎，不主张容器激活。全部记录退出码 0。R190/R21 保持，无新 VM，容器正常退出 0，完整 3/12。[R281](container-retention-r281/README.md)

2026-12-05 全仓推送：按仓库约定把此前会话遗留的本地提交快进推送到各 fork `heyoulin-kura`（先 fetch 确认 0 behind）：kura-camel 3（至 9ec44ad）、kura-cloud 5（至 6344527）、kura-container 4（至 f5e7571）、kura-deployment 7（至 a893fa5）、kura-management-ui 21（至 e03c807）、kura-opcua 1（至 31c6363）、kura-position 1（至 9a6c0ea）、kura-wires 4（至 36b6aff）、plc4x-yofc 13（至 657e1de4af）；连同本日早先的 kura、kura-networking、kura-management-agent、kura-management-console，18 仓本地分支与 fork 全部 0 ahead/0 behind。

2026-12-05 冷读复核：从已提交树对 R277–R281 五个检查点重新执行 `shasum -a 256 -c SHA256SUMS` 与 `python3 -B verify.py`，全部通过；R278–R281 的正式 deb 与登记摘要一致。

R282 尝试 #4 的 OPC UA Asset 实际读取：核实并走通正式 REST `PUT /services/wire/v1/graph/snapshot` 的接线图格式（`WireGraph` 字符串 + 各组件 `service.factoryPid`，不可预建实例），Timer→Asset→Logger 与两条连线被产品创建；但观察窗口内无 WireEnvelope、无 OPC UA 连接、无样本值，原因未定位，**不作通过**。容器停放，R190/R21 保持，完整 3/12。[R282](opcua-asset-r282/README.md)
R282 续查：DEBUG 证实 Timer 正常触发、Driver 在启动后附着；通道属性键应为 `<通道>#<属性>`（无 `+` 前缀），修正后 200 并读回正确键，但重启后仍无 OPC UA 连接/报文/样本值。假设收窄到 `hasReadChannels` 计算或 Driver `read()` 未被调用，仍未归因。[R282](opcua-asset-r282/README.md)
R282 完成 #4 的 OPC UA Asset 实际读取：经正式 REST 建立接线图并修正通道键格式（Asset `<通道>#+<属性>`、Driver `<通道>#<属性>`、`node.id` 只填标识符）后，Asset 每 2 秒读到 17511；purge/冷启时配置保留而读值失败，保留重装后原 Asset 自动恢复。容器停放，完整 3/12。[R282](opcua-asset-r282/README.md)
R283 完成 #4 的 Raw MQTT 三成员实际连接：全部经产品 `/services/cloudconnection/v1` REST（建栈、`configs` 改写、connect/isConnected/instances），独立 Mosquitto 实见 `r283-raw-fixture (k31)`；purge kura-cloud 时连接保持，包缺席冷启端点 404，保留重装后重连成功、载荷与 R280 逐一相同。容器停放，完整 3/12。[R283](cloud-stack-r283/README.md)
R284（#5 跨 boot 链）在 OrbStack VM 上推进到 commission 后阻断：handover review CONFLICT，根因为 OrbStack 来宾的 systemd 全局 drop-in `zzz-lxc-service.conf` 把 `kura-dhcp.service` 的 `NoNewPrivileges=yes` 覆盖为 no，产品 DHCP 准入拒绝（`DHCP configuration refused`）。产品门禁正确；#5 改在 Parallels VM 继续，#12 四机终验的 OrbStack 环境适用性待用户核定。VM 停放，完整 3/12。
R286（用户核定 OrbStack 来宾为可接受环境）：修复 Core `kura-dhcp.service`/`kura-dhcp-service@.service` 的 `NoNewPrivileges=yes` 被 systemd 的 lxc 全局 drop-in 覆盖——为两单元打包 vendor 最后生效 drop-in（kura `265e788`，含 cohort 读取上限与模板实例回归），在 OrbStack VM 首装与原位升级均有效，DHCP actor 不再拒绝（0 次）、守护进程 `NoNewPrivs=1`。NM writer handover review 仍 CONFLICT、DNS 监听模型未满足（`port=0`），未定位，不作通过。R284 VM 因第一版超限构建停在 fenced half-configured，停放保留。完整 3/12。[R286](nm-dhcp-container-adapter-r286/README.md)
R290 在 R289 的接管现场核 #5 的跨真实 boot：未准备时受托网关冷启被门禁正确拒绝（`Core cold boot requires original firewall restore and rebind`）；按 R122 启用 companion 开机单元后第二次 boot，`kura-management-nm-firewall-boot.service` 恢复已确认防火墙、REBOUND，Kura 以受托所有权合法启动（Main 1098，拒绝 0，同 Root）。登记：产品未在接管时启用开机 companion 单元（历次均由夹具启用）；交还→跨 boot→普通恢复→再接管仍待做。完整 3/12。[R290](nm-cross-boot-r290/README.md)
R290 续：第三次受托 boot 再次合法恢复后推进交还链——受托 writer 改址 COMMITTED、stopped NAT 源 REVIEWED/OBSERVED、接管 RETIRED → RETIRED_INVERSE_APPLIED（120 条原规则）→ RETIRED_HANDBACK_SOURCE_VERIFIED；Core 发布评审 `UNMANAGED_CORE` 阻断（根因待定位，不作通过）。新登记：受托模式冷启后受管 DHCP 未恢复（`kura-dhcp` inactive，`DhcpServerMonitor` 在受托模式走 runLegacy 不执行）。完整 3/12。

R291 定位 R290 续的 `UNMANAGED_CORE`：Core `kura_key_store`/`kura_reboot_broker` 仍钉 kura-networking `9ef768b` 之前的 drop-in 摘要（R275 只审阅了 journal export），停机 Core 检查与重启代理配对在已发行组合上一律拒绝。kura `a04b2f5` 让两处接受两份已审阅模板并补回归，容器内三份定向测试 OK、全量 discover 与基线相同，正式 ARM64 包 `563cf2f1…`。R290 退役网关原位升级被 Agent 启动档案绑定拒绝（`retained startup input changed during publication`，围栏语义），该现场无合法续接，停放保留；更正 R290 续末尾的 `RECOVERY_INPUT_REFUSED` 为调试补丁副产物。完整 3/12。[R291](nm-handback-dropin-r291/README.md)
R292 以 Core `a04b2f5` 在新 OrbStack 来宾闭合 #5 的 OrbStack 链：首装/commission/接管 COMMITTED `d589fb77…` → 未准备 boot 被拒 → 准备后受托冷启 REBOUND（Main 1098，拒绝 0）→ 改址 `9273b71d…`、停机 NAT 源、退役、逆向、**Core 发布评审/发布 `NM_HANDBACK_PUBLISHED`**（单字段快照 `d151750c…`）→ 交还计划与释放 `NM_HANDBACK_RELEASED`（代次 6，228 条表外声明保持）→ 真实 reboot `899e53e6…` 门禁 HANDBACK_RELEASED、普通 Main 1233 合法（HTTPS 302，`203.0.113.3/24` 生效，无 `inet yofc_nm`）→ 原代归档 `NM_OWNER_ARCHIVED`（57 路径）、新号 `e4817249…` 再接管 COMMITTED（Main 9864，新旧租约不同）。登记：受托 writer 已下发 NAT 而提供者未发布时同 boot 重启 Kura 被门禁拒绝（围栏）。rc≠0 仅脚本尾（install 的 `${Version}`、prepare-cold 的历史 glob），失败重跑均保留并解释。VM 停放，完整 3/12。[R292](nm-handback-chain-r292/README.md)
R292 续：再接管后的网关再经一次真实 boot 受托合法恢复（`abb47b11…`，REBOUND，拒绝 0）；沿新号授权完成检查点自然到期（39.63 s 自动回滚到 `203.0.113.3/24`，原号 `expired-rollback` 结算并归档）。据此 #5 按原冻结范围签收（[逐阶段核对](parent5-signoff-r292.md)），完整 **4/12**。登记：提案须附带权威 NAT 矩阵，否则 `FORBIDDEN`；本地套接字只回错误类别。[R292](nm-handback-chain-r292/README.md)
R292 续二（boot `d1ae92e4…`）：受托冷启 REBOUND、拒绝 0，但 LAN 服务缺口实证：`kura-dhcp` inactive、udhcpc 无租约、IPv4 DNS 不可达、`named` 发行版默认配置致 IPv6 DNS SERVFAIL（普通模式 boot `899e53e6…` 对照 DHCP active）。升级为 #3/#6 缺陷候选，修复需先核定受托范围内 DHCP/DNS 的归属。VM 停放，完整 4/12。[R292](nm-handback-chain-r292/README.md)
R293 全盘冷读复核：190 个检查点目录 SHA256SUMS 全通过、86 个 verify.py 全通过、0 失败（#12 既有证据面）。完整 4/12。[R293](cold-recheck-r293/README.md)
R294 四机终验开跑：01–04 通过（中心镜像 `fd1f9063` 配对、`yofc-gw-1` 六组件摘要校验安装），05 登记 `GWT TLS connection timed out`——宿主到 OrbStack 来宾 IPv4/IPv6 均不通，归因为宿主路由 `192.168.0.0/16 → 172.20.1.1`，来宾内 443 正常；现场保留待路由解除后续接。E2E 脚本新增 `COMPOSE_PROJECT`/`PG_CONTAINER`（console `5544018e`），清理 42 个悬空 Docker 网络。完整 4/12。[R294](four-gateway-r294/README.md)
R294 续：以 ssh 转发绕过宿主路由、第四台改 OrbStack 来宾后，四网关终验 12 步 12 OK、4/4 online + kuraAvailable，中心镜像与源码配对、四个独立 CSR/证书/绑定回执核对一致；`check-run.py` 归档 RESULT/scan，截图 3 张。E2E 脚本新增 `GWT_LOCAL_PORT`、`GATEWAY_4_KIND` 与登录表单等待。登记夹具观察：首次浏览器导航未连到来宾（服务端 0 条请求，Console 已激活），重试通过，非 GWT 就绪问题。四台 VM 与中心容器停放，完整 4/12。[R294](four-gateway-r294/README.md)
R295 #6 拒绝矩阵：受托 OrbStack 网关 7 类必须拒绝的提案全部被正式入口拒绝（FORBIDDEN/INVALID_ARGUMENT/CONFLICT），NM 检查点、nft 代次、地址与事务槽前后一致；第四次受托 boot 仍 REBOUND、拒绝 0。VM 停放，完整 4/12。[R295](nm-refusal-matrix-r295/README.md)
