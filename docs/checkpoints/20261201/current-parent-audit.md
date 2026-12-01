# 2026-12-01 原 12 个父项当前核证

截至 2026-12-02，完整通过 **2/12**，为用户确认范围的父项 #2 和经本轮复验的父项 #10。R24 曾以此前制品通过四网关部署。R37 用登记的当前七包通过四网关部署终验，三台 Debian 还完成中心只读业务。R39 独立 Debian 已验证 R37 到 R38 的同 Root 后继冷续配和原 Wires 数据。后续继续以 [冻结完整台账](../20261116/OPEN-TASKS.md#冻结完整台账) 中的原合同逐项核证。

| 父项 | 已验收范围 | 尚需的证据 |
| --- | --- | --- |
| #1 完整密钥生命周期 | 实装双代加密备份与严格原钥恢复、正式发布和启动交接、原号到期续期、实际 PKCS12 跨代重包和部分发布续接。 [冷恢复](orbstack-cold-recovery-current.md) · [发布续接](interrupted-generation-publication-current.md) · [授权续期](fixed-handoff-authority-current.md) · [PKCS12](provider-store-rewrap.md) | 全部 provider 的业务数据逐项重包与双侧保留，其他中断和启动模式闭环。R21 原 UNKNOWN 继续按 Root、boot 和原围栏保护。 |
| #2 外部 CA | **本版通过**。单台 GWT 独立生成首装和续期 CSR，外部 CA 签发，真实中心登记先于绑定，两代 mTLS 实装通过。默认信任根换代由两名有效管理员批准。 [本版范围](client-ca-release-scope.md) · [实装](client-ca-release-acceptance.md) | 以用户核定的单网关方案 A 及信任根双人审批范围验收。 |
| #3 最小权限与完整发行 | 当前六组件保留式 Agent purge 和冷续装、已发布 Core 原钥保护、单独 Deployment 沙箱与任务续接、Debian 与 Ubuntu Main 权限和写租约的实测。 R40 当前 Artemis XML MQTT 独立 purge、冷续配及注册锁失败恢复，原证书和 QoS 1 保留消息连续。 [Artemis](artemis-retained-current.md) [Agent](agent-retained-current.md) · [FileMove](filemove-native-sandbox-current.md) · [原生 systemd](parallels-native-systemd.md) | 全部 typed broker、provider、launcher 与六组件组合的首装、换版、移除、独立 purge、保留重装及中断矩阵。 |
| #4 原 14 组及 API | 实际 Config Admin 和 LDAP、旧/新 Cloud API 双路、当前 API2 载荷配对及中心只读业务。 [G021](g021-g022-current.md) · [Cloud provider](camel-cloud-provider-current.md) · [三个 Debian 网关](current-release-e2e-r37.md) | 为原 14 组逐组联结可复核原件，补广义恢复、网络角色、七个 API2 与全部受影响的实际消费者。 |
| #5 完整实际接管链 | 原生普通开机与受控恢复，以及同 Root 的真实停机、恢复发布和显式启动，已有分段实证。 [原生恢复](native-cold-recovery-ui-current.md) · [浏览器固定交接](browser-generation-handoff-current.md) | 在合格的隔离 Root 覆盖一次完整 registered CM/runtime/source、加密导出、fences、Java drain、native/realStore、startup/Core owner 和 forward/confirm/inverse/observation/stopped/expiry。历史原号只沿正式同 Root 围栏核证。 |
| #6 网络矩阵及历史 | 三台 Debian 的 NetworkManager 运行，中心从三个实际 Agent 得到网络只读结果及 PostgreSQL 回执。本轮无活动网络事务。 [实装网络读取](release-r37/orb-three/gui-network-read-receipts.jsonl) · [来宾设备状态](release-r37/orb-three/networkmanager-device-state.txt) | ordinary 与 recovery 下的双族、NAT 布尔、multi-WAN、DHCP、DNS、VLAN、Wi-Fi、modem、packet、fragment、unsupported，及合法恢复、退役、历史、再次接管的可执行合成矩阵。 |
| #7 中心与部署 GUI | 当前数据库恢复切换 GUI、真实恢复页、单网关 GWT 证书流程、R24 和 R37 各通过 4/4 四网关部署。 [数据库 GUI](database-recovery-current.md) · [原生恢复页](native-cold-recovery-ui-current.md) · [R37](current-release-e2e-r37.md) | 中心地址、历史 CSR、半凭据及原 TLS UNKNOWN，主机、实例、容器的完整界面维护和错误恢复，容量及历史归档。 |
| #8 数据库与协议 | 合成 PostgreSQL 库 GUI 备份和恢复，默认协议 0 的真实受控切换，Git 绑定 crate 在本地 Cargo 仓及真实 ARM64 中心和 Agent 经过消费验证。 [数据库](database-recovery-current.md) · [协议 0](legacy-protocol-zero-current.md) · [crate](protocol-release-current.md) | 经授权的真实客户旧加密库原件与迁移，其他旧实例形态，正式外部 crate 发行和完整跨组件联合代际。 |
| #9 R017 与文档 | Debian ARM64 的 Cockpit 本机停服、授权、原回执和重新激活，方案 A 的实际 GWT 首装和续期，R24 存档双格式手册。 [R017](r017-native-gateway-current.md) · [R24 部署手册](current-release-e2e-r24.md) · [R37 手册及演示](current-release-e2e-r37.md) | 初始授权中断的同号补全，历史 inactive 导入及 CSR 升级，TLS reload 及公开证书材料界面。 |
| #10 G021/G022 | **通过**。G021 27/27 LDAP 和 5 个 Config Admin 周期。G022 三类非 Java 模板、可选生成、11 个 .NET 包、协议回归和 Go 默认门禁均通过。Go 全模块短测 14,460 个测试通过事件。 [G021 和 G022 原件](g021-g022-current.md) · [Go 默认门禁](g022-byte-fields-current.md) | 已按父项原范围核证。 |
| #11 上游逻辑同步 | 11 fork、7 nonfork 的实际源流记录，Core、Camel、Deployment、GWT、PLC4X 等逐提交分类和实测。 R41 补齐旧 SLMP 随机写、多块写五个提交及 Java、Go、.NET 真实制品，核对三仓 11 个新提交。 [R41](slmp-upstream-current.md) · [上游核对](upstream-logical-sync-current.md)。R42 完成 PLC4Go BACnet 和 Go/Maven 依赖核证，实际下游 DP 内 37 个 JAR 逐件匹配。 [R42](plc4x-dependency-bacnet-current.md) | 核对 CloudCat 新上游的 CloudEndpoint 迁移及已有配置和控制订阅，完成剩余跨仓兼容与发行组合核证。 |
| #12 正式源码与发行门禁 | R37 登记 18 仓、JDK 21 真实 17 reactor、正式 Agent 和七个包。R38 在干净 Git 工作树以受限权限产出正式 ARM64 Core 并绑定精确六份前代清单。R39 实装该后继并用原号冷续配，原数据和 Wires 投递连续。 [R39](core-cold-successor-r39.md) · [R37](current-release-e2e-r37.md) · [R38](private-jar-reproducibility-current.md) | 补其他后继和组件生命周期场景的原数据及全盘门禁复核，再依据全套证据关闭发行父项。 |

外部延期沿用真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电三类。其余验收按原台账继续。
