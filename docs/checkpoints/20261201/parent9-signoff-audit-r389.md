# 父项 #9 R017 及文档 · 签收核对稿（2026-12-08，**待你签收**）

只把冻结条件逐条对到证据和**你已经定的范围**，不新增实机证据，不代表签收；写法同 [#3](parent3-signoff-audit-r383.md)、[#1](parent1-signoff-r375.md)。签收后累计才会变（现为 8/12）。

冻结条件原文：“单机部署中安装器已启动 agent 与要求 inactive 的 import/CSR 顺序；统一方案 A、工作空间知识库交接；完整 TLS reload/bulk/证书下载上传及平台体验的父项验收。后续用户操作从界面完成，不能以设置环境变量/运行脚本代替产品流程。”

你定的范围：证书批量登记/续期（bulk）**不重做**，按历史记录保留缺口（12-08）；H2 TCP 服务默认对所有接口开放、`SA` 空口令，第一版不收紧、只写文档（12-07）；跨平台回执按“Ubuntu 单机独立安装 + Debian 四网关”（12-06）。存储与 launcher 的逐项清单见 [R352](scope-lists-r352/README.md)。

| 冻结条件 | 证据 | 状态 |
| --- | --- | --- |
| R017 的停启、配套换版、显式激活、原业务可读 | linked-runtime 拒绝直接 R017、配对迁移、后继换版、文件型 H2 原业务连续 [R176](r017-linked-migration-r176/README.md)；SQLCipher 的正式 R017、purge 与重装、原加密业务读回 [R177](r017-sqlcipher-r177/README.md)；同一 R017 号在 Core 与 Networking 配套维护前后停妥及显式激活 [R178](core-companion-r178/README.md)；已绑定网关经原号停启与配套换版、原任务复连 [R179](enrolled-companion-r179/README.md)；停机后在原回执写入前被截断，经 Cockpit 核定原号 UNKNOWN → STOPPED [R251](r017-stop-verify-r251/README.md)、[R250](r017-activation-verify-r250/README.md)；208 个验收原件冷核 [R192](api2-and-r017-r192/README.md) | 通过 |
| 存储（发行包里的数据库 provider 与部署包） | 发行 Core 包内只有 H2 的两个工厂：内存库实例由进程内 bundle 与进程外 H2 Shell 读写同一个库、重启与冷启后服务器恢复、删除后端口关闭 [R359](h2-factories-r359/README.md)；文件型 H2 [R176](r017-linked-migration-r176/README.md)；SQLCipher 部署包 [R177](r017-sqlcipher-r177/README.md)；惰性包停在“启动中”不登记定义的缺陷 [R366](metatype-dormant-r366/README.md) 已修 [R367](lazy-metatype-fix-r367/README.md) | 通过；H2 TCP 默认暴露按你的决定只写文档（[运维说明第 2 节](../../releases/v2026.12.0-yofc/operations-notes-zh.md)） |
| Launcher | Core 主单元三种形态：普通 vendor unit 冷启动自起 [R343](boundary-gate-r343/README.md)、`enabled-runtime` 的维护与冷升级 [R170](r017-runtime-upgrade-r170/README.md)、`linked-runtime` [R176](r017-linked-migration-r176/README.md)；Agent 两种 profile：`native-nonroot-v1` [R170](r017-runtime-upgrade-r170/README.md)、[R177](r017-sqlcipher-r177/README.md)，`legacy-root-v1` [R72](legacy-csr-r72/README.md)、[R95](legacy-bundle-maintenance-r95/README.md)；未配置包的推迟按当前这次 Main 启动取证 [R357](launcher-boot-scope-r357/README.md) | 五种形态通过；“其余组合”待你定（见下） |
| 单机部署：安装器已启动 agent，import/CSR 要求 inactive 的顺序 | 安装与部署手册 [R24](current-release-e2e-r24.md)、[R37](current-release-e2e-r37.md)；四网关 4/4 [R300](release-tag-r300/README.md)；Ubuntu 26.04 单机独立安装 [R346](clock-broker-parallels-r346/README.md) | 通过 |
| 统一方案 A | 方案 A 的实际 GWT 首装和续期 CSR、外部 CA 签发、真实中心登记先于绑定（[#2 的验收](client-ca-release-acceptance.md)）；三项本机授权、外部签发及冷启后读取原 CSR [R54](gwt-center-address-current.md)；初始授权原号补全 [R70](r017-resume-r70/README.md)、[R81](switch-index-r81/README.md) | 通过（与 #2 共用证据） |
| 工作空间知识库交接 | 每轮结束写进工作空间知识库 `.obsidian-knowledge/`（`kb.py save --scope ws`）的会话摘要与交接条目，含本轮 R386–R389 | 通过（知识库不在仓库内，按本机原件） |
| TLS reload | 中心双端口 TLS 热切换 [R71](tls-reload-r71/README.md)；Cockpit 真实 NM `WAIT_CONFIRM` 时拒绝停机、同号归档后恢复允许 [R123](nm-native-r017-r123/README.md)；Debian 与 Ubuntu 的 Cockpit 路径、TLS 热切换 [R162](parent-review-r162.md)、[R163](ubuntu-cockpit-r163/README.md) | 通过 |
| bulk（证书批量登记/续期） | — | **不重做，按历史记录保留缺口**（你 12-08 的决定） |
| 证书下载上传 | 中心 CSR 外签后经实际界面消费、原私钥留在中心、冷启后产生新续期 CSR [R57](server-csr-origin-current.md)；独立端口配置、原号刷新和网关 mTLS [R82](transport-r82/README.md)、[R83](transport-live-r83/README.md)；单网关续期与公开回执 [R80](gwt-receipt-r80/README.md) | 通过 |
| 平台体验 / 跨平台回执 | Debian ARM64 四网关（[R37](current-release-e2e-r37.md)、[R300](release-tag-r300/README.md)）；Ubuntu 26.04 单机独立安装 [R346](clock-broker-parallels-r346/README.md)——按你 12-06 的决定计 | 通过；amd64 与物理硬件外部延期 |
| 后续用户操作从界面完成 | Cockpit 的 Debian 与 Ubuntu 浏览器路径 [R162](parent-review-r162.md)、[R163](ubuntu-cockpit-r163/README.md)；真实 Chrome 的中英文会话 [R342](bilingual-firewall-r342/README.md)；原 GWT 的 Raw 栈 [R185](cloud-stack-r185/README.md) | 通过（夹具的准备与读数用脚本，产品操作走界面） |
| 旧防火墙 v1 的原 Root `229:257` 连续性与正式续接依据 | — | **保留的历史缺口**（原 Root 已归档） |

## 需要你定（签收前）

**launcher 的“其余组合”**。清单里的五种形态（Core 主单元：vendor unit、`enabled-runtime`、`linked-runtime`；Agent：`native-nonroot-v1`、`legacy-root-v1`）都各有实证。没做过的是这些形态与其他事情的叉积，例如：`linked-runtime` 或 `enabled-runtime` 的 Core 下做六组件矩阵的 purge/重装，或 `legacy-root-v1` 的 Agent 装在本版发行集上升一次。两个选法：

- **A（建议）**：五种形态按已有证据签收，叉积不做，在签收说明里写明“矩阵是在普通 vendor unit 与 `native-nonroot-v1` 上做的”。
- **B**：补一轮——把六组件矩阵第三阶段（逐包 purge → 包缺席冷启 → 保留重装，83 个包步骤）在 `linked-runtime` 的 Core 下重跑一遍，约 4–5 小时。

## 保留与不做

- 旧防火墙 v1 的原 Root `229:257`：保留的历史缺口。
- 证书批量登记/续期：不重做（你的决定）。
- amd64 与物理硬件：外部延期。

## 没有做的事

没有新增实机证据，没有重跑任何一轮。
