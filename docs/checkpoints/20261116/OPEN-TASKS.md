## 2026-12-11 R409 管理中心新增内置 SQLite 默认数据库，PostgreSQL 改为可选；双模式单测、回归与实装 E2E 全部通过

- **实现（`kura-management-console` `heyoulin-kura` 分支 `ccd358fe` + `f43e4929`，既有发行标签 `v2026.12.0-yofc` 与 `v2026.12.1-yofc` 未动）**：
  - 依赖与迁移：`sqlx 0.8` 启用 `sqlite` 特性（静态内嵌 `libsqlite3-sys`）；保留全部 PostgreSQL 迁移 `migrations/0001..0035` 原样不动，新增等价 SQLite 迁移 `migrations_sqlite/0001_management_sqlite.sql`（定宽 UTC RFC3339 毫秒时间戳、规范 UUID 文本、JSON 文本映射 JSONB/`uuid[]`、完整 CHECK/FK/部分唯一索引）；默认库路径 `sqlite://{CONSOLE_STATE_DIR}/console.db`（WAL、`foreign_keys = ON`、`synchronous = FULL`、`busy_timeout = 10s`、`0600` 权限）。
  - 双后端抽象层（`crates/console/src/db.rs`）与全部 18 个业务模块迁移：`DbPool`/`DbTransaction`（SQLite `BEGIN IMMEDIATE` + 嵌套 savepoint）/`DbRow`/`DbQuery` + 词法感知 `translate_sql_for_sqlite`（`$N`→`?N`、`now()`、`= ANY($N)`→`json_each`、去 `FOR UPDATE/SHARE`、`IS [NOT] DISTINCT FROM`、去 `RETURNING` 表别名限定）；`initial_setup.rs` 默认接受空/`sqlite`/`sqlite://default`/`sqlite:///abs/path` 并在 `GET /api/setup/status` 暴露 `defaultSqliteUrl`，同时继续支持 `postgres://` / `postgresql://`；`database_recovery.rs` 支持 SQLite `VACUUM INTO` 离线备份与原子恢复（与 PG `pg_dump`/`pg_restore` 并存）。
  - 前端与容器：React `InitialSetup.tsx` 新增双语数据库引擎选择器，默认选中**内置 SQLite（默认）**，切换为**外部 PostgreSQL（可选）**时展开 PG 地址输入；`docker/Dockerfile` 与 `docker/Dockerfile.dockerignore` 打包 `migrations_sqlite/`。
- **单测与回归**：
  - `npm run build`（`tsc --noEmit && vite build`）0 错误；
  - `cargo test --workspace` **158/158 通过**（含 `sqlite_file_backed_full_console_subsystem_workflow` 覆盖 WAL/0600、管理员、密文轮换、网关登记、移交、证书轮换、任务生命周期、CA 策略 `uuid[]` 与 `VACUUM INTO` 离线快照）；
  - 实时 PostgreSQL 16 回归测试 **4/4 通过**。
- **双模式实装 E2E（同镜像 `yofc-console-arm64:sqlite-r409`，`sha256:89992e3a…`，修订 `f43e4929`）**：
  - **默认内置 SQLite 模式（无任何 PostgreSQL 容器）**：`GET /api/setup/status` 返回 `defaultSqliteUrl: "sqlite:///var/lib/kura-management-console/console.db"`；初始化向导传空 `databaseUrl` 一次完成（`SETUP-ROUTES-RETIRED`）；容器内生成 `console.db`（`600` + `-wal`/`-shm`）；OrbStack 网关 `yofc-gw-1` 安装并方案 A 登记后 `online=true`、`kuraAvailable=true`，派发 op 49 `kura.catalog.read`（`kura.inventory.summary`）返回 `SUCCEEDED`（585 项）；重启控制台容器后管理员登录、任务历史（`persistedTaskCount=1`）持久保留且 `yofc-gw-1` 自动重连恢复在线。
  - **可选 PostgreSQL 模式（`postgres:16-alpine` + `postgres://...`）**：`03-console.sh` 初始化与登录通过，核实未生成 `console.db`；`yofc-gw-1` 安装登记后 `online=true`、`kuraAvailable=true`，op 49 `kura.catalog.read` 返回 `SUCCEEDED`（585 项）。
- **清理**：双轮测试 `yofc-gw-1`、`yofc-r409-sq`/`yofc-r409-pg` compose 资源、`yofc-r409-pg-db`、httpd 及 `share/` 临时目录全部清净；`yofc-publication-r21-20261201` 未动；宿主可用空间 367 GiB。

不改签收，完整 **8/12**。

## 2026-12-11 R408 `v2026.12.1-yofc` 候选发行集四网关终验一次通过；候选发行清单已落库（待确认打标）

- **候选发行集（7 仓均干净已推送，`v2026.12.0-yofc` 标签未动）**：
  - `kura` `1011f51307`（同 `v2026.12.0-yofc`，`kura_6.0.0+api2~git20261208144228.1011f51-1_arm64.deb`，SHA-256 `1b0b91b5…`）
  - `kura-management-agent` `817cafc`（`kura-management-agent_0.1.0~r407.817cafc-1_arm64.deb`，SHA-256 `a4282939…`，内含 `2f1454e` 桥 JAR 与 `kura-management-package-updater`）
  - `kura-networking` `2f1454e`（`networking-r408.deb`，SHA-256 `d9103d11…`）
  - `kura-management-console` `e8f7b6c3`（镜像 `yofc-console-arm64:r407`，`sha256:29ed5730…`，构建输入至当前头无变化）
  - `kura-management-ui` `e03c807`、`kura-deployment` `a893fa5`、`kura-wires` `36b6aff`（同 `v2026.12.0-yofc`）
- **四网关终验结果（`.management-restart-20261201/four-gateway-r408/root-run1`，官方入口 `00-run-all.sh`）**：
  - **12/12 步一次通过**（`ALL STEPS PASSED`），**4/4 台 `online=True` 且 `kuraAvailable=True`**；
  - `07-screenshots.sh` 退出 0（已截取 `gateways-overview.png`）；
  - `check-run.py` 退出 0（0 行错误类日志命中，四份安装回执、六组件摘要、中心镜像配对、四个独立 CSR/证书/绑定均核对）；
  - 现场四台来宾、`yofc-r408` compose 容器/卷/网络、httpd 及 `root-run1/share` 已清理；R21 Root 前后 diff 为空；宿主可用空间 371 GiB。
- **发行清单与正式打标（2026-12-11 用户确认）**：已于 7 仓各自的 `heyoulin` 远端创建并推送 `v2026.12.1-yofc` 附注标签（5 个有上游仓库的 `origin` 回读为空），并补录 7 个 `tagObject` 至 [docs/releases/v2026.12.1-yofc/manifest.json](../../releases/v2026.12.1-yofc/manifest.json) 与 [README.md](../../releases/v2026.12.1-yofc/README.md)；`v2026.12.0-yofc` 保持不动。

不改签收，完整 **8/12**。

## 2026-12-11 R407 经管理中心下发网关软件 `.deb` 升级全链路实现与实机联验一次通过

- **设计原则**：不放宽 `yofc-management-agent` 非 root systemd 沙箱（`NoNewPrivileges=yes`、`CapabilityBoundingSet=`、`TemporaryFileSystem=/var/lib:ro`），复用 mTLS gRPC `DownloadArtifact` 流；特权包安装由固定 root socket-activated helper（`kura-management-package-updater.socket` + `@.service` + `package_updater.py`）执行。
- **实现（`heyoulin-kura` 分支头，发行标签 `v2026.12.0-yofc` 未动）**：
  - Agent（`kura-management-agent` `817cafc`）：新增 `packaging/package_updater.py`（核对 `SO_PEERCRED` UID 仅限 `root`/`kura-management-agent`、路径严格限定 `/var/lib/kura-management-agent-runtime/staged-<uuid>.deb` 且 `O_NOFOLLOW`、校验 `!<arch>\n` 魔数 / <= 256 MiB / SHA-256 / `dpkg-deb -f` YOFC 包白名单、执行 `dpkg --install --force-confold`、执行后删除暂存文件）、`kura-management-package-updater.socket`（`SocketMode=0660`、`SocketGroup=kura-management-agent`、`MaxConnections=1`）与 `@.service`（`PrivateNetwork=yes`、`RuntimeMaxSec=300`）；`kura-management-agent-v2.service` 增 `Wants=kura-management-package-updater.socket`；存在 `/run/kura-management-package-updater.sock` 时宣告能力 `system.package.upgrade.v1`；实现 op 54 下载暂存并调 helper。
  - 协议与中心（`kura-management-console` `e8f7b6c3`）：新增 `KURA_PACKAGE_UPGRADE = 54`（`MAX_SOFTWARE_PACKAGE_BYTES = 256 MiB`）、迁移 [0035_package_upgrade_task.sql](../../migrations/0035_package_upgrade_task.sql)（`mgmt_tasks_operation_check` 扩至 54）、`store_deb`/`open_deb`、`POST /api/v1/gateways/{id}/packages/upload`（256 MiB 路由上限、仅 admin、CSRF）、`DownloadArtifact` 放行 op 54（租约 300s、超时 10min），以及 React `CatalogPanel` 系统包页签中的 `.deb` 上传与升级界面。
- **实机联验（全新 OrbStack Debian 13 ARM64 网关 `yofc-gw-1` + `yofc-console-arm64:r407` `sha256:29ed5730…` + `kura-management-agent_0.1.0~r407.817cafc-1_arm64.deb` `a4282939…`，`ALL R407 PACKAGE UPGRADE LIVE CHECKS PASSED`，`rc=0`）**：
  - 网关初始装 `networking-r386.deb`（`3.0.0~git20261207212819.3b40be2-386`），在线并宣告 `system.package.upgrade.v1`；
  - 经 `POST /api/v1/gateways/yofc-gw-1/packages/upload` 上传 `networking-r405.deb`（9,428,440 字节，SHA-256 `e25b53ee…`）→ 派发 op 54 → `SUCCEEDED`（返回包名 `kura-networking`、版本 `3.0.0~git20261211002353.cd75134-405`、`installed: true`）；
  - 经 `kura.inventory.systemPackages` 实测确认版本已升级为 `3.0.0~git20261211002353.cd75134-405`。
- **清理**：`yofc-gw-1`、`yofc-r407` compose 容器/卷/网络/httpd 及构建中间目录（`release-source`、独立二进制副本、`root-run1/share`）已清；R21 未动。

不改签收，完整 **8/12**。

## 2026-12-11 R406 R389 第二批核心写操作（#14 工厂实例、#16 Bundle 启停、#17 密钥库写入、#18 防篡改复位）全链路实现与实机联验全部通过

- **实现（`heyoulin-kura` 分支头，发行标签 `v2026.12.0-yofc` 未动）**：
  - 桥（`kura-networking` `2f1454e`）：新增 `AdminCommands.java`（9 个写方法：`kura.factory.create / delete`、`kura.bundle.start / stop` 含 `org.eclipse.osgi` 与 `org.eclipse.kura.management.bridge` 停止保护、`kura.tamper.reset`、`kura.keystore.certificate.put / keypair.create / csr / entry.delete`），bundle 单测 **179/179 通过**。
  - 协议与中心（`kura-management-console` `f29c37c8`）：新增 `KURA_ADMIN_ACTION = 53`（仅 admin、写操作）、`KURA_ADMIN_WRITE_CAPABILITY = "kura.admin.write.v1"`、迁移 [0034_admin_action_task.sql](../../migrations/0034_admin_action_task.sql)（`mgmt_tasks_operation_check` 扩至 53）与 React `CatalogPanel` 双语管理按钮（工厂新建/删除、Bundle 启停、防篡改复位、密钥库删除条目）。
  - Agent（`kura-management-agent` `bbcaa69`）：支持 op 53 与 `AGENT_KURA_ADMIN`（默认 1，可设 0 关闭）；首轮联验抓出 `call_deployment`/`call_admin` 传 `write=false` 导致 `FORBIDDEN`/`CONFLICT` 被折叠且超时只有 2 秒，已改为 `write=true`（25s 预算 + 精确错误透传）。
- **实机联验（全新 OrbStack Debian 13 ARM64 网关 `yofc-gw-1` + `yofc-console-arm64:r406` `sha256:95ee9987…` + `kura-management-agent_0.1.0~r406.bbcaa69-2_arm64.deb` `99ae7483…`，`ALL R406 BATCH 2 LIVE CHECKS PASSED`，`rc=0`）**：
  - 宣告 `kura.admin.write.v1`；
  - **#14**：新建 `org.eclipse.kura.wire.Timer -> r406-test-instance` 并查实存在 → 删除并查实移除；
  - **#16**：停止 `org.eclipse.kura.management.bridge` 被 `FORBIDDEN` 拦截；`org.eclipse.kura.rest.packages.provider` 停止与重启均 `SUCCEEDED`；
  - **#17**：在 `HttpsKeystore` 生成 RSA-2048 密钥对 `r406-test-key` → 生成 CSR（891 字符有效 PEM）→ 删除条目全部 `SUCCEEDED`。
- **清理**：`yofc-gw-1`、`yofc-r406` compose 容器/卷/网络/httpd 及构建中间目录（`release-source`、独立二进制副本、`root-run1/share`）已清；R21 未动。

不改签收，完整 **8/12**。

## 2026-12-11 R405 R389 第一批（1–11 项）+ 提前的部署包上传/安装/卸载（#15）三制品重出与实机联验全部通过

- **本轮制品（基于各自 `heyoulin-kura` 分支头，发行标签 `v2026.12.0-yofc` 未动）**：
  - 协议包：`yofc-management-protocol-0.1.0.crate`（SHA-256 `46d914e7…`，`.management-restart-20261201/catalog-deploy-r405/protocol/`）
  - 桥与 Networking：`networking-r405.deb`（`e25b53ee…`）与 `bridge-r405.jar`（`61d118e`，打入 Agent 包 `/usr/share/kura-management-agent/java/`）
  - Agent ARM64：`kura-management-agent_0.1.0~r405.ee82a5d-3_arm64.deb`（SHA-256 `9d712893…`）
  - 中心镜像：`yofc-console-arm64:r405-m0033`（`sha256:cea29e54…`，`08591d0f`）
- **实机联验抓出并当场修复的 3 个真实问题**：
  1. `mgmt_tasks_operation_check` 旧约束上限停在 48 → 新增迁移 [0033_catalog_and_deployment_tasks.sql](../../migrations/0033_catalog_and_deployment_tasks.sql) 扩至 52（`08591d0f`）。
  2. `org.eclipse.kura.management.bridge.jar` 随 Agent 包分发，首次打包复用了旧 `bridge-input.jar` → 改用 `kura-networking` 新编的 `bridge-r405.jar` 重打 Agent 包。
  3. 网关无 `extendedProperties` 时桥返回了 `result: null`，被 Agent `Option<Value>` 判为缺少结果（`KURA_UNAVAILABLE`）→ 改为返回 `{}`（`kura-networking` `61d118e`，bundle 176 项测试全过）。
- **实机终验结果（全新 OrbStack Debian 13 ARM64 网关 `yofc-gw-1` + compose 中心，`ALL R405 LIVE CHECKS PASSED`，`rc=0`）**：
  - 网关在线、`kuraAvailable=True`，宣告 `kura.catalog.read.v1` 与 `kura.deployment.write.v1`。
  - **1–11 项全部实机通过**：`factoryPids`（22 组件）、`factory.list`（26 工厂）、`factory.definition`（`org.eclipse.kura.asset` 中文）、`configuration.default`（`HttpsKeystore` 中文）、`snapshot.get`（id=0，12 组件）、`inventory.summary`、`bundles`（244）、`deploymentPackages`（初始 0）、`systemPackages`（341）、`kuraProperties`（61 键）、`frameworkProperties`（`YOFC SMART IOT EDGE GATEWAY V6.0.0-SNAPSHOT`）、`extendedProperties`、`tamper.list`（0）、`keystore.list`（2）、`keystore.entries`（3，仅元数据无私钥）。
  - **#15 部署包上传/安装/卸载实机全链路通过**：构造合规 OSGi `.dp`（`com.yofc.r405.test` `1.0.0`）→ HTTP `POST /api/v1/gateways/yofc-gw-1/deployment-packages/upload`（201）→ op 50 经 mTLS gRPC `DownloadArtifact` + Agent SHA-256 校验 + UDS 分片上传 → 桥调 `DeploymentAgentService` → `kura.inventory.deploymentPackages` 实测查到 `com.yofc.r405.test` 已安装 → op 52 卸载 → 实测查到已移除。
- **清理**：`yofc-gw-1`、`yofc-r405` compose 容器/卷/网络/httpd 及构建中间目录（`release-source`、独立二进制副本、`root-run1/share`、旧中间镜像）已删；R21 未动。

不改签收，完整 **8/12**。

## 2026-12-10 R404 R401 候选 Core 四网关终验一次通过；Core 标签第四次移至 `1011f51307` 并同步发行记录；R389 第 10–11 项补齐

- **R401 四网关终验通过**：切换代理节点后 `cdn-images.orbstack.dev` 畅通，停掉旧守护后直接运行 `four-gateway-r401/control/run1.sh`——**12 步一次通过**（`ALL STEPS PASSED`，4/4 台 `online=True` 且 `kuraAvailable=True`，`check-run.py` 0 条错误类日志命中，`rc=0`，四台来宾/compose/卷/httpd 全清，R21 未动）。
- **Core 标签第四次移动（R404）**：按用户决定，kura 附注标签 `v2026.12.0-yofc` 从 `995be9ce0b`（标签对象 `2cfce507…`）移至 `1011f513076affca99e76d5e56311acc6e722d89`（新标签对象 `41a766ff861f23f02655d57fa5182badc9f49765`），**仅强制推送至 fork `heyoulin`**（上游 `origin` 回读为空）；发行包换为 `kura_6.0.0+api2~git20261208144228.1011f51-1_arm64.deb`（SHA-256 `1b0b91b5cc025938cdd388897a015565fea20fd84f016d88642c604643773124`）；`manifest.json`（core 块、amendments 第七条、`verification.currentReleaseSet` → R401）与 `operations-notes-zh.md` 第 10 节同步更新。证据存 `.management-restart-20261201/release-tag-move-r404/evidence/`。
- **R389 第 10（防篡改状态）、11（密钥库只读）补齐**：
  - `kura-networking` `cd75134`：`CatalogReads` 新增 `kura.tamper.list`、`kura.tamper.status`、`kura.keystore.list`、`kura.keystore.entries`（仅投影元数据、绝不带出私钥/密钥材料，直接绑定 `org.eclipse.kura.api` 公开的 `TamperDetectionService` 与 `KeystoreService`），bundle 176 项测试全过。
  - `kura-management-agent` `ee82a5d`：`KURA_METHODS` 放行这 4 个方法。
  - `kura-management-console` `de133283`：协议 `CATALOG_READ_METHODS` 增补校验（25/25 过），React `CatalogPanel` 新增“防篡改状态”“密钥库”双语页签，前端构建通过。
  - 至此 R389 第一批 **1–11 项全部 + 提前并入的 #15（部署包上传/安装/卸载）** 全链路代码已全部推到各自 `heyoulin-kura` 分支头（标签均未动）。

不改签收，完整 **8/12**。

## 2026-12-10 R403 用户两项决定落地推进：Core 标签移动待 R401 放行；R389 第一批（1–9 项）与提前的部署包上传/安装/卸载（#15）协议、桥、Agent、中心与前端全链路代码落地并通过单测

- **用户 2026-12-10 两项决定**：
  1. **Core 标签移到 `1011f51307`（第四次移动）**：按 R400 约定须等候选 Core 四网关终验（R401）通过后再移标签、换包、同步 manifest 与发行记录。本轮复测 `orbstack.in` 仍被本机代理在 TLS 握手重置（`198.18.4.76`），`orbctl create` 120s 超时（已清理探针来宾，R21 未动）；原 6 小时守护已于 12-09 05:10 退出，已重启 48 小时守护（pid 79644，`control/wait-and-run-2.sh`），网络恢复后将自动执行 R401。
  2. **部署包上传/安装/卸载（#15）提前并入第一批**：全链路（桥 → 协议 → Agent → 中心后端 → React 前端）本轮已落地到各自 `heyoulin-kura` 分支（发行标签均未动）。
- **四侧实现与验证**：
  - **协议（`kura-management-console/crates/management-protocol`）**：`service Control` 新增服务端流式 `DownloadArtifact(ArtifactDownloadRequest) returns (stream ArtifactChunk)`（mTLS 网关身份校验 + 仅允许 `RUNNING` 状态的 op 50 任务下载，256 KiB 分片，后续也可直接复用于“经管理中心下发网关软件升级”）；`Operation` 新增 `KURA_CATALOG_READ = 49`（只读、不阻断写）、`KURA_DEPLOYMENT_INSTALL_UPLOAD = 50`、`KURA_DEPLOYMENT_INSTALL_URL = 51`、`KURA_DEPLOYMENT_UNINSTALL = 52`（写操作、仅 admin）；能力常量 `kura.catalog.read.v1`、`kura.deployment.write.v1`；25 项协议单测全过。
  - **桥（`kura-networking` `e923532`，标签仍在 `3b40be2`）**：新增 `DeploymentCommands`（`kura.deployment.upload.begin / chunk / commit / abort`、`kura.deployment.installUrl`、`kura.deployment.uninstall`），可选动态绑定 `DeploymentAgentService`（`MANIFEST.MF` 增补 `org.eclipse.kura.deployment.agent;version="[1.1,2)"`）；经现有 UDS 分片写 `java.io.tmpdir` 临时 `.dp`（校验 ZIP 魔数 `PK\x03\x04`、大小上限 64 MiB、全链路 SHA-256），不放宽 Agent 的 systemd 挂载沙箱；与目录方法共用旧 Agent 注册回退；bundle 175 项单测全过（新增 3 项）。
  - **Agent（`kura-management-agent` `2c75e71`，标签仍在 `23508ca`）**：`KURA_METHODS` 增补 12 个目录方法 + 6 个部署包方法；宣告 `kura.catalog.read.v1` 与 `kura.deployment.write.v1`（`AGENT_KURA_DEPLOYMENT` 默认 1，可设 0 关闭）；实现 op 49 转发（结果上限放宽到 `MAX_FRAME - 4096` 以容纳完整快照/系统包）、op 50 经同一条 mTLS 通道流式 `DownloadArtifact` + SHA-256 校验 + UDS 分片上传（失败自动 `abort`）、op 51/52 转发；能力测试 4 项与新增 `catalog_read_and_deployment_commands_forward_to_bridge` 通过。
  - **中心后端与前端（`kura-management-console`）**：新增 `deployment_artifacts.rs`（`{state_dir}/artifacts/{uuid}.dp`，0600 原子写入、ZIP 魔数与 64 MiB 限制、maintenance 自动清理 1 小时过期文件）；新增 `POST /api/v1/gateways/{id}/deployment-packages/upload`（仅 admin、CSRF 校验、单路由 64 MiB body 上限）；`grpc.rs` 实现 `DownloadArtifact` 流式下发与 op 49–52 派发/租约（op 50 租约 120s、超时 5min）；React 新增双语 `CatalogPanel`（部署包上传/URL 安装/卸载、Bundles、系统包、清单摘要、框架/Kura/扩展属性、工厂与默认配置、快照内容查看），`tsc --noEmit && vite build` 与后端单测通过。
- **尚未完成**：① R401 候选 Core 四网关终验与随后移 Core 标签（等 OrbStack 网络恢复）；② 协议包发布（r10）、三个制品（networking / Agent / 中心镜像）重出与带中心的实机联验（同样依赖 OrbStack）；③ R389 第 10（防篡改）、11（密钥库）。

不改签收，完整 **8/12**。

## 2026-12-08 R402 R389 第一批开工：桥这一侧（1–9 项）做完并推到分支；Agent 与中心一侧、联验待续

- **做了什么（kura-networking `822efe0`、`99bc20c`，分支头；标签仍在 `3b40be2`）**：桥 `org.eclipse.kura.management.bridge` 新增 12 个只读方法，背后就是上游 REST 资源调的那几个服务，回的是桥自己的有界投影（REST 没动）：

| 清单项 | 桥方法（UDS） | 上游 REST | 调的是 |
| --- | --- | --- | --- |
| 1 | `kura.configuration.factoryPids` | `GET configuration/v2/configurableComponents/pidsWithFactory` | `ConfigurationService.getComponentConfigurations()`，取 `service.factoryPid` |
| 2 | `kura.factory.list`、`kura.factory.definition` | `GET factoryComponents`、`POST factoryComponents/ocd/byFactoryPid` | `ConfigurationService.getFactoryComponentPids()`、`OCDService.getFactoryComponentOCDs()` → `ConfigurationView` |
| 3 | `kura.configuration.default` | `POST configurableComponents/configurations/byPid/_default` | `ConfigurationService.getDefaultComponentConfiguration(pid)` → `ConfigurationView` |
| 4 | `kura.snapshot.get` | `POST snapshots/byId` | `ConfigurationService.getSnapshots()/getSnapshot(id)` → 逐组件 `ConfigurationView` |
| 5–8 | `kura.inventory.bundles / deploymentPackages / systemPackages / summary` | `GET inventory/v1/...` | `InventoryHandlerV1.doGet(null, 同一份请求)`——回的就是 Core 处理器自己的 JSON，只做大小检查（512 KiB） |
| 9 | `kura.system.kuraProperties / frameworkProperties / extendedProperties` | `SystemRestService` 的三组 GET | `SystemService`，字段与 REST 的数据形状一致 |

- **边界**：缺可选服务答 `UNSUPPORTED`；多余/非法参数答 `INVALID_ARGUMENT`；不写任何东西；组件视图沿用 `ConfigurationView`（不带出密码值、不能投影就按名目拒绝）；快照整体 768 KiB 上限。**注册回退**：新桥遇到白名单里没有这些方法的旧 Agent，注册会被整份拒绝——现在被拒后去掉目录方法重注册一次，所以 Agent 与桥谁先装都行。
- **测试**：`CatalogReadsTest` 6 项（服务用 mock；Core 的 inventory 处理器不能被插桩，用子类替身）、注册回退 1 项；bundle 172 项全过（`python` 场景 `.management-restart-20261201/catalog-r402/`，与 R386 相同的 Maven 缓存链）。
- **还没做**：① 协议——`control.proto` 的 `Operation` 加一个只读操作（建议一个 `KuraCatalogRead{method, params}`，method 限定在这 12 个名字里，避免 12 个操作各自一套校验）与 `Command.valid()`；② Agent——`KURA_METHODS` 加这 12 个、转发、能力宣告；③ 中心——任务、严格结果校验、中英文表格；④ 协议包发布（r10）、Agent deb、中心镜像、带中心的联验（OrbStack 网络恢复后才能建来宾）。清单第 10（防篡改）、11（密钥库）没动：前者要按 pid 跟踪多个服务，后者的 DTO 在 Core 内部包里，放第二批之前单独做。

不改签收，完整 **8/12**。

## 2026-12-08 R400 `recovery-main` 的毛边修掉了：修在 Kura 的服务上（`1011f51307`，标签之后）；Agent 那条路在发行集上证伪后撤回；Core 标签是否跟着移、候选包的四网关终验（R401）待续

- **毛边与修法**：全新安装的网关上 `kura-recovery-main.service` 以 `/var/lib/kura-recovery-launch` 存在为启动条件，而这个目录是“有一次受控恢复选择”的标志，只有管理员的 delegate-main 命令才会建——服务永远起不来，socket 上第一次请求就把 socket 单元打到 `failed (trigger-limit-hit)`，之后一律 `CONFLICT`。**修在 kura `1011f51307`**（已推分支，标签仍在 `995be9ce0b`）：服务不再以目录为条件；`ReadWritePaths=-…` 容忍路径缺失；`StartLimitIntervalSec=0`；处理器在目录不存在时答完已排队的请求就退出（这样的实例看到后来建的目录是只读的，下一个请求拉起的实例才看到可写目录）。目录不存在时不可能有授权，处理器对读、写、发布一律答 `FORBIDDEN`——与恢复输入那条同形（R392–R396）。目录仍绝不预先建（R395）。**Agent 没有改**：发行版 Agent 把 Kura 的 `FORBIDDEN` 原样透传。[R400](../20261201/recovery-main-r400/README.md)
- **先走错的一步（如实记）**：上轮留下的设计是让 Agent 在目录不存在时自己答、不碰 socket。我先对照 Kura 的处理器把它合成的观察值改成了 `FORBIDDEN`，Linux 全量 861 通过、出包、上发行集验——全新安装上 9/9 `FORBIDDEN`、socket 健康，看着像通了；但“目录存在之后”那一格的断言拦住了它：**Agent 单元是 `TemporaryFileSystem=… /var/lib:ro` 加 `BindPaths=/var/lib/kura-management-agent-runtime`，Agent 进程的挂载命名空间里永远看不到那个目录**，它的检查对所有请求都答 `FORBIDDEN`，管理员授权之后的真实流程会到不了 Kura。撤回：kura-management-agent `b8c75da`（分支头的树与标签 `23508ca` 相同）。
- **测试与出包**：`test_recovery_input.py` 14 项（替换“仍以目录为条件”那条，新增两条：目录不存在时 9 种请求都是 `FORBIDDEN` 且不建任何东西；实例答完排队的请求就返回）；distrib Python 全套在 Linux 容器里发行 Core 1311 项 → 1313 项，失败集合逐项相同。出包 `kura_6.0.0+api2~git20261208144228.1011f51-1_arm64.deb`（SHA-256 `1b0b91b5…`），与发行 Core 659 个文件清单相同、610 个逐字节相同，45 个 jar 只差构建时间戳，非 jar 的不同只有处理器、那个单元文件和两份随包摘要。**第一版包少写了 `-`**：实例启动即 `226/NAMESPACE`、socket 同样 `trigger-limit-hit`——如实留档；我在容器里就地改单元的复核作废（产品按包内清单校验单元文件）。
- **发行集实证**（全新容器，六包里只换 Core，Agent 是发行版 `23508ca`——它没有自己的合成回答，每个 `FORBIDDEN` 都是 Kura 答的）：9 种请求（3 读、3 写、3 健康/发布）9/9 `FORBIDDEN`，每个请求拉起一个实例；连发 17 个后 socket `active/success`；非 Agent 的 root 直连也拿到 `FORBIDDEN`、socket 不再被打死；冷启后同样；目录存在之后实例常驻、同一个实例答下一个请求、`nsenter` 进它的挂载空间 `touch` 成功（看得到可写目录）；终态六包 installed、audit 空。17 个记录步骤 16 个退出 0，另一个是我要求“非 Agent 对端的连接有序结束”的断言（处理器对不是 Agent 的对端在读请求帧之前就拒绝并关闭，内核回 RST，发行版既有行为），改断言后重记为 `-2`。
- **如实登记**：管理员授权之后的真实写路径（delegate-main → Agent 的 start/stop/guarded-start）本轮**没有重跑**，需要整套暂存与选择的场景；依据是目录存在时启动的实例代码路径与发行版逐行相同，探针证实它看得到可写目录。socket 单元的触发限额是它自己的——实例**启动失败**而连接还排着队时仍会 `trigger-limit-hit`，与发行版相同。
- **候选 Core 的四网关终验（R401）还没跑成**：第一次尝试停在第 4 步——OrbStack 建第一台来宾时取镜像索引，`orbstack.in` 的 TLS 握手被本机代理重置（`198.18.x` fake-ip），`orbctl create` 挂了 10 分钟；我终止后脚本按“创建状态不明确”停下。来宾、compose 工程、数据卷、httpd 都已清掉，R21 不变。是网络不是制品；网络恢复后重跑。

- **本轮收尾清理**（`.management-restart-20261201/recovery-main-r400/cleanup.log`）：删掉 Core 出包的临时工作树（1.1 GB）与它专用的 Maven 仓（532 MB）、Agent 那次出包的源码目录与二进制（可重建的中间产物）；宿主可用 398,305,896 → 399,383,200 KB。保留：候选 Core 的 deb（`recovery-main-core-r400/artifacts/`）、被证伪的 Agent 包（已随检查点归档）、全部回执与 Agent 的缓存链。验证用的三个容器、OrbStack 来宾与 R401 的 compose 资源都已随各轮删除。

**需要你定**：Core 的标签是否移到 `1011f51307`（第四次移动）。不移，本版发行集仍带着这条毛边（运维说明第 10 节照旧）；移，等 R401 通过后按 R399 的做法移标签、换发行包、同步 manifest 与发行记录、运维说明改成“已修”。

不改签收，完整 **8/12**。

## 2026-12-08 R399 Core 的标签移到 `995be9ce0b`；你的四项决定登记

| 项 | 决定 | 落实 |
| --- | --- | --- |
| Core 标签 | **需要移** | [R399](../20261201/release-tag-move-r399/README.md)：kura `v2026.12.0-yofc` 从 `1a23894fa9` 移到 `995be9ce0b`，附注标签、只推 fork（上游无此标签）；发行包换成 `kura_…995be9c-1`（SHA-256 `7e45cb73…`）；manifest（core 块、amendments 第六条、`verification.currentReleaseSet` → R397）、发行记录、运维说明同步更正；R397 的四网关终验就是现在标签所指制品的终验 |
| 暂存恢复输入的入口 | **本版只写运维说明**，不给操作员入口 | [运维说明第 10 节](../../releases/v2026.12.0-yofc/operations-notes-zh.md)；入口归后续版本（列在 R389 清单里） |
| `recovery-main` 的毛边（全新安装上读一次就把 socket 单元打死） | **要修** | R400（进行中） |
| #3 Main 的最小权限 | **按现在的目标签收**：“不能把特权依赖 Java 主进程”——冻结原文的 11 ambient / 13 bounding、NNP=0 是当时现状；本版 1 个有效能力（`net_bind_service`）、NNP=1，特权操作都在受管的 broker / Agent 里 | [#3 签收稿](../20261201/parent3-signoff-audit-r383.md) 该行改为通过；#3 还差跨平台回执那一半的确认 |

- R399 的来龙去脉见“R392–R397”一节。标签移动之后，R385、R388、R391 三个旧检查点的 `verify.py` 改为沿 manifest 的 amendments 链核对（不再要求标签停在当时的提交），全部 178 个检查点冷读通过。

不改签收，完整 **8/12**。

## 2026-12-08 R398 #4 第 11 组：发行集网关不向中心开放防火墙事务，也没有打包的开启方式（待你确认按此签收）

- 按你 12-06 的方向（第一版按现状发），#4 第 11 组“中心加密防火墙与双语远程编辑”还差“在四机环境做”那一格。本轮把与标签完全相同的发行集再装成四网关（12 步 12 OK、4/4 在线且 Kura 可用），从中心这一侧对 `yofc-gw-1` 逐项试：
- **中心能做的**：`agent.status`、`kura.configuration.list`（22 项）、`kura.snapshot.list`（2 项）、`network.inspect` 都 SUCCEEDED；网关面板中英文各一张，只有 **Kura 配置浏览 / 有线网络管理 / 已接管防火墙 / 跨中心转移审批** 四块。
- **中心不能做的**：`firewall.view`、`nm.view`、`service.status`、`ordinary.boot.status` 一律 **HTTP 422 `UNSUPPORTED`**——网关只宣告了 11 项能力，没有 `firewall.remote.v1`、`nm.remote.v1`、配置更新、快照写入、服务重启、整机重启、启动/移交这些授权。
- **为什么**：Agent 从环境文件读这些授权（`AGENT_FIREWALL_REMOTE`、`AGENT_NM_REMOTE` 缺省 0；安装器生成的文件里 `AGENT_REMOTE_ENABLED=0`、`AGENT_FIREWALL_WRITE=0`、`AGENT_SYSTEM_CONTROL_REMOTE=0`），仓库里**没有任何打包文件或 `runtime_setup.py` 动作设置它们**。
- **手工开启被挡**：往环境文件加 `AGENT_FIREWALL_REMOTE=1` 再重启，Agent 的预启动检查拒绝——`Current remote-switch authority differs from its original Root proof`（授权绑定在 Root 的证明上），重启到第 4 次；恢复文件后立即起来。也就是说产品代码在（早先几轮在各自夹具里手工授权后验过），但本版既不开放、也没有操作员的开启入口。
- 四网关环境、来宾与中心资源用后删除，R21 不变。[R398](../20261201/four-gateway-r398/README.md)

**需要你定**：#4 第 11 组按“本版不开放中心侧防火墙/NM 事务（产品代码在、无打包入口）”签收，还是要求本版补一个开启入口后再做远程编辑的联验。

- **本轮收尾清理**（记录在 `.management-restart-20261201/cleanup-20261208b/`）：删掉本轮四次 Core 出包的临时工作树（4 × 1.1 GB）与各自的临时 Maven 仓（4 × 0.52 GB）、三次四网关现场的 `share/` 发行包副本（7 × 0.24 GB）——都是可从记录的配方与清单重建的中间产物；目录计量减少约 8.5 GB，宿主可用 394,491,220 → 400,467,888 KB（+5.98 GB，APFS 回收有延迟）。保留：四次出包的 deb（`recovery-input-unit-r39*/artifacts/`，逐文件对照的原件）、三次四网关的回执/证书/日志、Agent 的缓存链（`nm-native-handback-r137/maven` 等是出包配方的只读 tail，不是本轮产物，未动）。来宾、容器、卷、httpd 都已随各轮删除。

不改签收，完整 **8/12**。

## 2026-12-08 R392–R397 暂存恢复输入：发行集上补证那条 purge 路径；这条路径在全新安装上本来走不通，改 Core 四次、验到 33 步全过；候选 Core 的四网关终验通过；标签移动与入口待你定

- **补证（R392，发行 Core `1a23894`）**：#3 签收稿里“发布代/暂存恢复输入那条 purge 路径（标签前原件不在本机）”在发行集上补上了。管理员用 root 命令暂存一份、管理员授权后 Agent 暂存一份，跨 Core remove → 冷启 → purge → 冷启 → 重装 → 联合重装，两份**逐字节保留**（快照与两张回执的摘要每一步相同，授权记录也在）；purge 清掉封存的用户数据、留下围栏与加密钥（与 R360 的 purge 语义一致）。[R392](../20261201/recovery-input-r392/README.md)
- **但全新安装的网关上这条路走不通**：`kura-recovery-input.service` 从 `7d51226c2a` 起以 `/var/lib/kura-recovery-input` 存在为启动条件，而目录只由这个服务自己的程序创建——服务从不启动；Agent 第一次读或暂存得到 `UNKNOWN`，**一次请求后 socket 单元就 `failed (trigger-limit-hit)`**，之后一律 `CONFLICT`，直到 reset-failed 或重启。R382 的教训（拒绝要报出有名目的原因）在这里又出现了一次。
- **修复（kura 分支 `heyoulin-kura`，标签之后四个提交，已推 fork）**：`3da3c864d4` 去掉条件；`13e0897d76` 目录不存在时未授权的读写都答 `FORBIDDEN`（原来答 `UNAVAILABLE`，Agent 报 `UNKNOWN`）；`4cbff53e81` 给恢复服务 `StateDirectory=`（systemd 启动前建目录——先处理“读”的那个实例是在目录存在前启动的，`ProtectSystem=strict` 下它看到的目录只读，授权后的暂存还是 `UNKNOWN`）；`995be9ce0b` 把 `kura-recovery-main.service` **按发行原样恢复**——它的目录 `/var/lib/kura-recovery-launch` 存在本身就是“有一次受控恢复选择”的标志，`kura.service` 的预启动读它，目录在而选择无效就拒绝启动（R395 里我给它也加了 `StateDirectory=`，第一次读就把目录建出来，Kura 从此起不来——这是我引入又撤回的）。
- **测试与出包**：`test_recovery_input.py` 10 项（7 项 Linux 原子发布/委托 + 3 项单元文件断言）在 Linux 容器里全过；distrib 的 Python 全套 1 311 项在同一容器里失败集合与基线逐项相同。每个提交各按发行 Core 的三个 Maven 步骤与缓存链出一次包；最终 `kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb`（SHA-256 `7e45cb73…`），与发行 Core 659 个文件清单相同、610 个逐字节相同，45 个 jar 只差构建时间戳，非 jar 的不同只有处理程序、那个单元文件和两份随包摘要。
- **验证（发行集六包 + 各次出的 Core，每轮一个全新容器）**：R393（第一处修复）读仍是 `UNKNOWN` → 第二处；R394 授权后的暂存仍 `UNKNOWN`（实例的挂载空间里目录只读，`nsenter` 进去 `touch` 得到 `Read-only file system`）→ 第三处；R395 暂存通了但 Kura 起不来 → 撤回 recovery-main 的改动；**R396（最终）33 步全部退出 0**：全新安装上 Agent 读 → `FORBIDDEN`、socket 与服务健康；授权 → Agent 暂存 `STAGED`、读回 `STAGED`；root 暂存 `STAGED`；移除依赖包后 Kura 正常重启；remove → 冷启 → purge → 冷启 → 重装 → 联合重装，两份输入逐字节不变，重装后 Agent 与 root 都读回原回执。
- **如实登记**：`recovery-main` 的同形毛边（全新安装上读一次就把 socket 单元打死）按发行原样保留，没有擅自动。这条路径在产品里的两个入口都要内部知识：Agent 暂存要先由管理员 root 命令 `delegate` 授权并带验证绑定摘要，管理员的 `stage` 也要这个摘要，而**没有任何界面或命令面把它给操作员**——本轮是我用 root 加载 key-service 模块算出来的。

- **候选 Core 的四网关终验（R397）**：标签移动之前先把“标签将指向的那组制品”当发行集走一遍——六个包里只有 Core 换成 `995be9ce0b` 的包，其余与 R391 相同：**12 步 12 OK、一次跑完、`ALL STEPS PASSED`、4/4 在线且 Kura 可用、0 行错误类命中**，四份安装回执、六组件摘要、中心镜像配对、四个独立 CSR/证书/绑定均核对；来宾与中心资源跑完后删除，R21 不变。[R397](../20261201/recovery-input-r392/README.md)

**需要你定**：1. Core 标签是否移到 `995be9ce0b`；2. 暂存恢复输入在本版只写文档，还是要一个操作员入口（GWT/管理中心/Agent 命令），归后续版本的话按 R389 清单的方式列进去；3. `recovery-main` 的毛边本版按现状记录还是要求修。

不改签收，完整 **8/12**。

## 2026-12-08 R391 四网关终验在现在的发行集上重跑通过：12 步一次过，4/4 在线且 Kura 可用

- 发行记录里一直写着“四网关终验（R300）没有在这组制品上重跑”——R300 是在 Core `a04b2f5`、Networking `729c661`、Agent `017f799` 上做的，此后标签移了三次。本轮用**与标签完全相同的一组制品**（Core `1a23894`、Networking `3b40be2`、Agent `23508ca`、GWT、Deployment、Wires，中心镜像 `1263304717f8…`）从空环境走安装器自己的入口 `00-run-all.sh`：**12 步 12 OK、一次跑完、`ALL STEPS PASSED`、没有人工干预；4/4 台 `online=True` 且 `kuraAvailable=True`；日志扫描 0 行错误类命中（20 行警告全是第三方包维护脚本）；四份安装回执与六组件摘要一致；中心镜像与源码配对；四个独立 CSR、证书、绑定回执和在线身份均已核对。** 这一轮新验证到的是**绑定到中心**这条路径在 Agent `23508ca` + Networking `3b40be2` 上的实况——这两个包此前只在没绑中心的场景里验过（R387 的远程开关是关的，矩阵里没有中心）。[R391](../20261201/four-gateway-r391/README.md)
- **过程如实登记**：前面四次尝试都停在驱动脚本上。run1：gw-1 登记等 180 秒没等到登录框；run2：run1 的 httpd 没退、占着 18999 端口（与 R300 第一次相同）；run3：我加的“等登录页”加错了（登录框是 GWT 模块画的，页面源码里没有），已撤回；run4：原脚本加一个旁观的浏览器，读到了根因——**Main 的 HTTPS 端口先开，web 控制台晚几秒才登记**，`/admin/auth` 在转发刚起来时是 404（+5 秒）、+11 秒起才是 200，而 05 步只导航一次，拿到 404 就在错误页上等到底。修法（console `1a810984`，`05-gateway-enroll.sh`）：启动浏览器之前沿同一条路径等到 `/admin/auth` 返回 200；run5 里 gw-1 的登记 16 秒完成。这个竞态 R300 那一轮就存在（gw-1 的登记当时花了 3 分 24 秒），只是没撞上。驱动脚本不在发行包里。
- 四台来宾与中心容器、数据卷、网络跑完后已删除；R21 的 Root 与 boot 没变；宿主上的容器清单与入场时相同。发行记录、manifest（`verification.currentReleaseSet`）同步更正。

不改签收，完整 **8/12**。

## 2026-12-08 R390 R380 第二次运行里那次“Kura 自己重启”追清了：是驱动自己的冷启；复现 24 轮零重启。另：#8 签收核对稿、两处没推上去的提交

- **R390**（你第二批第 6 项“要追”）：回看 R380 第二次运行的原始记录——步骤顺序是 `putfw baseline`（13:47:16）→ `foreign-pending-1`（写下别的启动的恢复记录，文件时间 13:47）→ **冷启** → …，新容器 13:47:28 就是这次冷启之后的启动；“没有关停日志”是这个产品里冷启的常态（R387 全程通过的日志里两次冷启、一次包维护的停起都没有 `Framework stop` 行；本轮自己的冷启也没有）。那次运行 9 次启动逐个对上驱动的动作，没有哪一次找不到原因。再在发行集上按原顺序复现：第一次 8 轮（更新 → 12/6/3/20 秒 → veth → 撤）；第二次先冷启再 16 轮、两种顺序交替，并每步读容器与 Kura 的内存计数。**24 轮里 Kura 一次都没有重启**（InvocationID 不变、`NRestarts=0`、`oom_kill 0`）；JVM 设了堆转储与错误文件，运行期两者都不存在；另做一次合成内存压力探测（容器顶到 1900 MiB 上限 338 次），也没有 OOM kill、Kura 照常——这一条如实标明是诊断，不是对 R380 那次的推断。R380 的 README 已加更正。[R390](../20261201/kura-restart-r390/README.md)
- **#8 签收核对稿**（只对证据，待你签收）：[parent8-signoff-audit-r389](../20261201/parent8-signoff-audit-r389.md)：GUI 备份恢复、协议 0、crate、四格代际组合都对到证据；“不兼容直接报错”按 R378；**需要你定**：对外正式发布 crate 本版记为不做？签收说明里写“发行标签之后每出一版按 R174 补一轮三阶段”？
- **推送核对时发现两处没推上去**：kura-networking 的分支还停在 `5f8d68f`（R386 的提交 `3b40be2` 只以标签推上去了，分支没推）——已快进推送；yofc-iot 有两个 12-03 的提交（`9752a77` AB PLC 批量服务错误后保留通道结果、`1d0a3d2` 部署包按快照包定版，R208 的修复）没推——已快进推送。18 个仓库的 `heyoulin-kura` 现在都与各自的 fork 一致。

不改签收，完整 **8/12**。

## 2026-12-08 R387 Agent 不依赖 Kura 的 Networking（分支头实证）；R388 标签再移动到 Networking `3b40be2`、Agent `23508ca`；R389 管理中心功能清单（待你确认第一批）；#4、#9 签收核对稿

- **R387**（你第二批第 4 项：“Agent 不应强依赖 Kura 的 Networking，它自己能管理简单网络”）：把分支头的 Agent 包（R335 的 `0.1.0~r335.23508ca-1`，含修复 `757e120`）和 R386 的 Networking 包放到发行集上实证。用普通 `dpkg --purge kura-networking` 清掉 Networking 后的两次冷启里 **Agent 都照常启动、`NRestarts=0`、移除证明在**，Kura 照常运行（Networking 的入口 404、其余三个包照常）；装回后最后冷启防火墙照常发布。R238/R382 登记的常驻缺口（Agent 以一句没有说明的 ENOENT 退出、每 3 秒重启）在分支头上关闭。32 个记录步骤里 31 个退出码 0，唯一的 1 是驱动里一处写错的场景路径，dpkg 没有被调用，改正后重跑通过。[R387](../20261201/agent-head-r387/README.md)
- **R388**（标签再移动）：kura-networking 的 `v2026.12.0-yofc` 从 `5f8d68f861` 移到 `3b40be2921`（R386：放行并记录），kura-management-agent 的从 `017f79922f` 移到 `23508cac83`（R335 的包，R387 实证）；附注标签、只推 fork（Networking 的上游没有这个标签，回读为空）；其余五个组件不变。新包与原发行包逐文件对照在证据里；另核对了 Agent 包内 source-manifest 的 321 个源文件与提交 `23508ca` 逐文件相同。manifest、发行记录、运维说明（第 6、8 节改为“放行并记录”）同步更正；四网关终验没有在这组制品上重跑。[R388](../20261201/release-tag-move-r388/README.md)
- **R389 管理中心功能清单**（你的指令：“列出清单，先只做简单的，挑 REST 已经实现的 Kura 的管理功能”；你今天补充的原因：**Kura 自带的单机管理后台是 GWT，非常难用，也难开发**——这是要复刻一份的另一个原因，已登记）：按发行集里实际登记的 145 个 REST 端点对照中心现有的任务，分三批——第一批 11 项（可选项 2 项）全是只读、一个同名方法加一张表：组件清单（含工厂 pid）、工厂与定义（OCD）、默认配置、读一份快照、bundle 清单、部署包清单、系统包清单、清单摘要、Kura/框架/扩展属性、防篡改状态、密钥库列表与条目；第二批是写操作（工厂实例新建/删除、**部署包上传/安装/卸载**、bundle 启停、密钥库写入、防篡改复位等）；以后再做 Wires、云连接、身份权限、安全策略和 Agent 自带的 CPU/内存/JVM 监控；不做会话/JWT、Marketplace 描述符、服务清单。另列一类上游没有但你的决定要求的：**网关软件升级经管理中心下发**。[清单](../20261201/center-function-inventory-r389.md) **——需要你定：第一批按 1–11 做？部署包上传要不要提前和第一批一起做？**
- **只有 Agent 的网关升级**（你第二批第 2 项“升级应当需要管理中心 + Agent”的落实）：核实了产品现状——中心 ↔ Agent 的协议只有 48 个操作（网络、防火墙、NM、配置读写、快照、启动策略、服务重启、整机重启），**没有软件包安装或升级**，Agent 也没有对应的本地命令；本版的升级只有本地一条路（按产品顺序 `dpkg`），只装了 Agent 的网关两条路都被拒绝、升不了。按你的决定，中心下发升级记为后续版本的功能（R389 清单），本版的事实写进[运维说明第 9 节](../../releases/v2026.12.0-yofc/operations-notes-zh.md)，#3 签收核对稿的同一项据此更正。
- **#4、#9 签收核对稿**（只对证据、不新增实机证据，待你签收）：[#4](../20261201/parent4-signoff-audit-r389.md) 按你 12-06、12-07、12-08 定的范围逐组写——第 2、6、8 组按决定结案，第 4、7 组按“坏值入存储但不生效”通过，第 12、13 组由 #3/#12、#8 覆盖；**需要你定**：第 1、3 组按“已有证据通过、其余不做”签收？第 11 组（经管理中心的完整双语远程编辑）按现状签收还是本版补四机联验？[#9](../20261201/parent9-signoff-audit-r389.md)：R017、存储、launcher 五种形态、安装器顺序、方案 A、TLS reload、证书下载上传、跨平台回执都对到证据，批量按你的决定不重做；**需要你定**：launcher 的“其余组合”——A（建议）五种形态按已有证据签收、叉积不做，还是 B 在 `linked-runtime` 的 Core 下重跑一遍矩阵第三阶段（约 4–5 小时）。

不改签收，完整 **8/12**。

## 2026-12-08 R386 恢复失败的启动改为放行并记录原因（kura-networking `3b40be2`）；用户第三批决定：#9 批量不重做、#4 六组的处置原则、socket 的做法

- **R386**（用户：“只报告恢复失败……失败放行，只记录失败原因”）：撤掉 12-07 的封闭规则。恢复被拒的那次启动，内核保持启动自带的状态（没有任何规则、策略全 ACCEPT），LAN 侧服务与管理通道照常；原因写进 `boot-restore/refused.json`，`--disposition status` 以 `refusedRestore` 报出，恢复完成时删除；R342 的处置命令不变。出包 `networking-r386.deb`（`…3b40be2-386`，SHA-256 `6a984efe…`，正式测试 2,299 项 0 失败）。[R386](../20261201/firewall-refused-r386/README.md)
- **实证**（Core `1a23894` + 新 Networking，全新容器，根设备号全程 44，66 步退出码全 0）：种一条别的启动的恢复记录后冷启——恢复被拒，内核两族各 3 行、策略全 ACCEPT、nft 0 行，对端连 22/443/9443 **全能到**，`refused.json` 记着原因；`complete-restore` 后规则回来（nft 362）、记录删除；`abandon-restore` 后保持放行、下一次启动自愈。R374 做成可控后同样放行并记录（原因 `Original firewall publication is pending`），换版包仍被拒，作用域重新配对后自愈。三次最后冷启都发布。
- **“让 Agent 重启一次 Kura”本版只做手动**：R374 的拒绝在原生 worker 按当前根设备号算出的作用域里，R342 的拒绝在启动脚本读到的记录里，都不在 Kura 进程里——重启 Kura 之后照旧拒绝；能解的是处置命令（R342）和整机重启（R374）。默认自动重启一次没有加（对这两种已知原因没有帮助）；要加的话说一声。
- **放行的代价（如实登记）**：恢复被拒的启动里 Kura 自己的防火墙/NAT 发布也被拒，所以那种启动里既没有站点规则也没有 Kura 的开放端口与 NAT——LAN 侧设备要经网关上网时不成立，直到下一次正常启动或处置命令。

用户第三批决定（2026-12-08）：

| 项 | 决定 | 落实 |
| --- | --- | --- |
| #9 的“批量”（证书批量登记/续期） | **A. 不重做**，按历史记录保留缺口 | #9 签收核对稿按此写；launcher 其余组合一问仍待答复 |
| #4 第 2 组（截止时间、回滚预检与并发） | **不作为单独范围**：Kura 的 REST 本来就允许多个用户同时调用，由它自己保证；出现“写到一半”的问题是 Kura 的产品缺陷（按缺陷修，如 R337、R379），Agent 只返回操作错误 | 原则：**REST 调用方 ↔ REST 按上游的方式验证处理；Agent ↔ socket 是我们产品的路径** |
| #4 第 5 组（专用编辑入口和依赖） | **管理中心需要复刻一部分 Kura 控制台的功能**（远程管理配置上传、DP 包上传、网络设置等，确实要做）；**依赖不管**——缺依赖、延迟加载是 Kura 本身的产品问题，和调 REST 一样只拿成功/失败 | 待办：盘点管理中心已有/还缺的条目，列清单给你确认 |
| #4 第 6、8 组（延迟及动态工厂、UNKNOWN/回执/业务恢复）等 | **不需要我们管理**，像 REST 一样拿到成功/失败即可 | #4 签收核对稿按此范围 |
| socket 的做法 | **在现有桥上加一组与网络 REST 同名同参的 socket 调用，背后调同一个服务实现**；REST 不动。UDS 与 REST 走同一条路径，出问题就是 Kura 的缺陷 | 设计说明：现有桥已会说 `kura.configuration.list/get/update`、`kura.snapshot.*` 的 JSON 帧，加的是方法分支和把 REST 资源里的逻辑抽成两边共用的服务；归后续版本（第一版按现状发） |

不改签收，完整 **8/12**。

## 2026-12-08 用户决定登记（第二批）与 R385 标签移动

用户对上一轮报告里六个问题的回答，逐条登记：

| 项 | 决定 | 落实 |
| --- | --- | --- |
| 1 标签 | **要移** | [R385](../20261201/release-tag-move-r385/README.md)：kura 移到 `1a23894fa9`（R379）、kura-networking 移到 `5f8d68f861`（R380），只推 fork；manifest、发行记录、运维说明同步更正；移动前先按 R373 的先例把这组制品做了全新首装与冷启（[R384](../20261201/release-set-r384/README.md)） |
| 2 只有 Agent 的网关升级 | **升级应当需要管理中心 + Agent**（走中心下发，不靠本地 dpkg） | 待办：核实“中心下发升级”在没装 Kura 的网关上的实证，再把本地 dpkg 被拒写成预期行为 |
| 3 恢复失败的启动 | **放行**：不再封闭，只报告恢复失败；R374、R342 可以让 Agent 重启一次 Kura——手动触发，或默认自动重启一次——仍失败就放行、只记录失败原因 | 待办：改 kura-networking（去掉 R380 的封闭规则，改为记录原因），标签随之再移；Agent 重启一次的做法另行核实 |
| 4 Agent 与 Kura Networking | **Agent 不应强依赖 Kura 的 Networking**，它自己能管理简单网络 | 待办：改 Agent——Networking 缺席时照常启动，只有未授权的缺失才报有名目的拒绝 |
| 5 #9 批量与 #4 六组的范围 | 要我先讲清楚是什么（已解释），**选择待你答复** | 见上一轮说明：5.1 批量登记/续期 A/B/C、launcher 其余组合 A/B；5.2 第 2/5/6/8/12/13 组各有 A/B |
| 6 R380 第二次运行里 Kura 自己重启过一次 | **要追** | 待办：按当时顺序复现，抓 journal 与退出码 |

本节不改签收，完整 **8/12**。

## 2026-12-08 R383 #3 的签收核对稿（待你签收）；审计表里 #3、#4 两行的过期状态已更正

- 按既往签收稿的写法把 #3 的冻结条件逐条对到证据：[parent3-signoff-audit-r383](../20261201/parent3-signoff-audit-r383.md)。八个条件里六个通过；Main 的最小权限**比冻结时更窄**（冻结原文记 11 ambient / 13 bounding、NNP=0；本版 1 个有效能力、NNP=1），请确认按现状签收；全平台门禁按“Ubuntu 单机独立安装 + Debian 四网关”，amd64 与物理硬件外部延期。
- **签收前需要你定四件事**：只有 Agent 的组合无法升级（写运维说明还是改产品）；R238 常驻缺口是保留还是本版把拒绝改成有名目的原因；标签要不要移到 Core `1a23894` / Networking `5f8d68f`；最小权限与跨平台回执按上面两条更窄/更小的现状签收。签收后才是 9/12；现在仍是 **8/12**。
- 审计表 #3 行原先还写着“第三阶段进行中、第四阶段未做、没有定义的更新仍待定”，#4 行还写着“R337、R342 待定”，都已按 R379–R381 更正。没有新增实机证据。

## 2026-12-08 R381 六组件矩阵·第四阶段完成：33 个组合 112 个包步骤的换版中断 → 冷启 → 续配全部通过；四个阶段齐了

- **做法按包分**：Core 与 Agent 用 `dpkg --unpack` 停在 postinst 之前（48 步）；Networking、GWT、Deployment、Wires 由临时单元占住 sibling 登记锁、postinst 等锁 30 秒后放弃（64 步，半配置态）。每个包停下后**在那个状态冷启一次**、读一次，再 `dpkg --configure` 续配、读一次；最后一次冷启时全部包都在分支头的后继版。[R381](../20261201/six-matrix-r381-phase4b/README.md)
- **结果**：停下 112 次都在预期状态；中断态跨冷启原样（`dpkg --audit` 点名该包、已装集合不变、其余包照常），中断态读数 112/112 PASS；续配 112 次退出 0，续配后读数 112/112 PASS；没有任何一步被根设备号挡住（单并行、主机空闲，设备号全程 44）。最后一次冷启 33 个组合全 PASS，**含 Networking 的 16 个组合全部发布**（规则 361 行、0 失败）——补上了第二阶段重跑时三台并行下没等到的 6 个“配对后发布”。
- **至此 #3 的六组件矩阵四个阶段都有原件**：首装 33/33；换版 32/33（分支头后继包；只有 Agent 的组合被产品拒绝，待你定）；purge/重装 83 个包步骤全过（8 次读数是 R238 的已知缺口）；中断/续配 112 个包步骤全过。#3 的签收待你定。
- **如实登记**：驱动改了四轮才走对（`dpkg --unpack` 退出 0 是正常的；Core 解包后 addon 目录被收起；续配前要先停 Kura，Agent 还要先显式停它的单元与 socket；Wires 半配置时它的 bundle 以未激活状态在框架清单里），原记录在证据的 `attempts-*`；只能单并行，约 4.5 小时；中途 Orca 重启杀掉过驱动一次，之后改为脱离会话运行。不改签收，完整 **8/12**。

## 2026-12-07 R382 矩阵第三阶段那 8 格的定性：清掉 Networking 后的那次启动，Agent 以一句没有说明的 ENOENT 退出（已知的 R238 缺口）

- **现象**（做成可控）：Agent、Core、Networking、GWT 的发行集上 `dpkg --purge kura-networking` 之后，正在运行的 Agent 保持 active；**冷启之后** Agent 以 `Error: No such file or directory (os error 2)` 退出，systemd 每 3 秒重启，Kura 照常。[R382](../20261201/agent-without-networking-r382/README.md)
- **原因（读源码）**：`runtime_identity.rs` 在启动时核验对端授权里记下的 Core Networking drop-in（`/usr/lib/systemd/system/kura.service.d/kura-networking.conf`）。purge 把它删了；代码里有“Networking 已移除”的豁免分支（要 Root 在预启动阶段发布的证明），这次 purge 没走到，于是对缺失文件求摘要，抛出原始的 I/O 错误。
- **登记**：这就是 R238 的“常驻缺口”（已初始化的 Agent 在 Networking 完全缺席的启动上拒绝原 peer，装回后自行恢复——矩阵里 8/8 恢复）。不改产品。两点留给后续：拒绝应当报出有名目的原因；设计上 Agent 应能在 Kura 的 Networking 损坏时继续可用（后续版本的方向）。

## 2026-12-07 R381/R376 矩阵第二阶段重跑（后继包六个都取分支头）与第三阶段完成

- **第二阶段重跑**（[R381](../20261201/six-matrix-r381-phase2b/README.md)）：Core 用 R379 的包、Networking 用 R380 的包、Agent 用分支头 `23508ca` 的 R335 包、GWT/Deployment/Wires 用 R354 的包（分支头即标签提交）。33 个组合首装全过；含 Core 的 32 个换版退出 0，换版后与冷启后的读数全过，六个包的版本都是分支头。**只有 Agent 的组合 `A` 仍被拒绝**（与 R377 相同，待你定）。含 Networking 的 16 个组合：换版后规则都在（361 行、0 失败）；冷启里根设备号相同的 9 次全部发布，变了的 7 次全部落到 **R380 的封闭规则**（不再是内核默认 ACCEPT）——其中 1 次再冷启后配对并发布，6 次在三台并行的负载下 6 次内没回去，这 6 个“配对后发布”的证据由第四阶段补。
- **第三阶段**（[原件](../20261201/six-matrix-r376-phase3/README.md)）：33 个组合 83 个包步骤，逐包 purge → 包缺席冷启 → 保留重装：purge 与重装各 83 次退出 0；包缺席时剩下的集合照常工作；装回后回到首装状态；最后一次冷启 97 次读数全 PASS。166 次读数里 158 次 PASS，其余 8 次是上面 R382 的已知缺口。
- **如实登记**：第三阶段的驱动试跑了四轮才对（Agent 的保留移除要先停用单元和 socket、只有 Agent 的组合重装不能停 Kura、无 Core 的读数接受 Agent 处于 `activating`、宿主有负载时设备号回不去），原记录在证据的 `attempts-*`。不改签收，完整 **8/12**。
- **第四阶段**：见上面的 R381 第四阶段一节。

## 2026-12-07 R380 配不上 Root 的那次启动落到封闭规则；R342 的处置命令通过实证；R374 在本版没有可用的处置

- **用户决定（同日）**：R374 产品不改（环境限制）；配不上 Root 的那次启动应落到封闭的默认规则——是；与 R342 的处置命令一并考虑——是。
- **改动**（kura-networking `5f8d68f`，分支头，未入标签）：(1) 启动恢复被拒时不再把内核留在“不过滤”：落一组封闭规则——两个族的 INPUT、FORWARD 为 DROP、OUTPUT 为 ACCEPT，清空各表，只放行 loopback、网关自己发起的连接的回包、ICMP 与 IPv6 邻居发现、DHCP 客户端和 SSH 22；写 `closed-fallback.json`，恢复完成后删除；Agent 拥有防火墙时或取不到 dpkg 锁时不适用。(2) `/opt/eclipse/kura/bin/firewall --disposition status | abandon-restore | complete-restore`（Root）。出包 `networking-r380.deb`（`…5f8d68f-380`，SHA-256 `b0dbb2d8…`），正式测试 2,299 项 0 失败。[R380](../20261201/firewall-disposition-r380/README.md)
- **实证**（发行集六包、Core 仍是标签包、Networking 换新包；全新容器，根设备号全程 44；67 步退出码全 0）：种一条别的启动的恢复记录后冷启——恢复被拒并落封闭规则；**Kura、Agent、loopback 上的恢复端点照常**，另一个命名空间的对端连 22 能到、连 443 和 9443 被丢弃；Kura 的防火墙更新 200 入库但不生效；`complete-restore` 退出 0，站点规则当场回来、下一条更新生效；`abandon-restore` 后保持封闭、下一次启动自己恢复。非 Root、未知处置、没有待处置记录三种情况都被拒。
- **R374 做成可控后**（把 40 条完整的发布记录逐字节放进一个新建的发布目录，等价于设备号变了）：每次启动都被拒并封闭，`status` 报 `pendingPublication: true`，`dpkg -i` 换版包被拒（`Cannot maintain Networking packages: Original firewall publication is pending`）；把原目录改回之后的那次启动**自己恢复**，换版包被接受。
- **被实证否决的三稿（如实登记）**：第一稿的放行规则没带 `-j ACCEPT`，内核 trace 是“计数后落到 DROP”——连 loopback 都封死，场景在第一个封闭启动就停了；第二稿给 R374 加 `adopt-publication`、往发布目录里写回执，原生 worker 只认 intent/staged/result，此后每次启动恢复都报 `UNPAIRED: unexpected firewall journal entry`；第三稿改成归档历史、从空历史开始，worker 不认识它面对的内核（`CONFLICT: managed rule 1 missing or out of order`），之后一次恢复“完成”却只留下空的受管链——网关对自己的监听也不通。结论：不动 worker，这类历史既带不过去也清不掉，本版**没有**它的处置。
- **如实登记**：最终包那次运行中我的驱动有一个未绑定变量，场景停过一次，续跑脚本又改了两次才接上，产品步骤没有重做；第二次运行里 Kura 自己重启过一次（基线防火墙更新后 12 秒、veth 出现时），后两次运行对调顺序并加了 InvocationID 读数，没有再出现，**没有解释**；封闭状态下 LAN 侧服务（DHCP 服务端、DNS、443）不可达，这是“封闭”的含义，要保留需你定；产品现成的 `kernel-fh-v2` Root 域不含设备号，但 OverlayFS 上不支持。不改签收，完整 **8/12**。

## 2026-12-07 R379 配置写路径的两处修复：没有定义的更新报 404；自配置组件的更新等到生效（kura `1a23894fa9`）

- **用户决定（同日，#4）**：“没有定义的更新仍回 200”——要报错；R337 读回窗口——修复。
- **改动**：两个更新入口在派发前先看 pid 有没有定义，没有就 REST 404、点名 pid、整批不落；写入方在服务锁之外等自配置组件报出提交的键，最多两秒。单元测试新增两类，模块 319 项与 REST 模块 16 项全过。出包 `kura_6.0.0+api2~git20261207121054.1a23894-1_arm64.deb`（SHA-256 `fcf4e2fc…`）。[R379](../20261201/write-path-r379/README.md)
- **实证**（发行集六包、Core 换新包）：谁都不跟踪的 pid、包卸载后留下的实例 → 404 `No configuration definition for pid …; nothing was updated`，同批里有定义的 pid 也没有被改；有定义的 pid 照常 200；**R337 窗口从 +1.086 秒到 +0.03 秒**（小批量与 61 行大批量两种），原样写回不再回退；冷启后相同。
- 如实登记：读数脚本改了四次才对（原记录在 `attempts-*`）；`park` 的 Docker 清单比对因矩阵同时在跑而失败，容器核对状态后手工删除，VM 清单与入场相同；没有在 GWT 或 Agent 的远程配置入口上实测，它们与 REST 共用同一个服务入口。不改签收。

## 2026-12-07 用户决定登记（晚间）

- **R374**（冷启后根设备号变了，防火墙与 NAT 不发布）：产品不改，记为容器环境限制。
- **配不上 Root 的那次启动**：应落到封闭的默认规则；与 R342 的处置命令一并考虑 → R380。
- **#4**：没有定义的更新要报错（不再是 200）；R337 读回窗口修复 → R379。“接受坏值入存储但不生效”维持 R375 的登记。
- **#9**：H2 的 TCP 默认参数只写进运维说明（已在第 2 节），产品不改；模拟器与开发运行集里另两份同名快照的三个幽灵 pid 一并清掉（kura `705b01613e`，已推送；不进发行包）。
- **#3 六组件矩阵第二至四阶段**：后继包**六个都用各仓分支最新提交构建**（用户问“是不是都要用新的？而不是这2个”——是）→ R381。

## 2026-12-07 R378 #8“不兼容直接报错”的实证通过：主版本不符的 Hello 被 `PROTOCOL_MISMATCH` 拒绝

- **用户决定（同日，#8）**：不需要兼容旧中心，不兼容直接报错。本轮用四网关终验的同一套脚本在隔离的 compose 项目里起**发行标签的中心镜像**（`1263304…`，与 manifest 相同）和独立的 PostgreSQL，完成首次配置；用 E2E 的 client CA 签一张网关叶子证书并经中心 REST 登记（`bindingGeneration=1`）。[R378](../20261201/protocol-mismatch-r378/README.md)
- **结果**：中心仓库新增一条 `#[ignore]` 契约测试（`crates/console/tests/mtls.rs`），以这张证书建 mTLS gRPC 连接——Hello `protocol_major=2`：中心回 `FailedPrecondition` / `PROTOCOL_MISMATCH`，不发 Welcome；对照：同一张证书 `=1`：中心接受这条流。1 passed。产品代码没有改。
- **两条观察**：(1) 中心容器默认日志级别下这次拒绝不留任何日志行，现场只能从 Agent 一侧看到错误；(2) Agent 一侧（固定发 `protocol_major: 1`，被拒后记 `control disconnected; reconnect scheduled` 并退避重连）只有代码核对，没有用改过主版本的 Agent 实测。
- 容器、卷、网络用后删除；测试 CA 私钥与管理员会话留在工作区现场，不入库。不改签收，完整 **8/12**。

## 2026-12-07 R377/R376 六组件矩阵·第二阶段（换版）：32 个组合通过，只有 Agent 的组合被产品拒绝（待你定）

- **后继包（R377）**：Core、Networking 从发行提交重建（同源、只差构建时间戳与修订号；与发行包逐文件对照，清单相同、只有 jar 的 `MANIFEST.MF` 时间戳与随包摘要不同）；GWT、Deployment、Wires 用 R354 的后继包；Agent 用分支最新提交 `23508ca` 的 R335 包——同源重建被保留升级拒绝（`The same native source cohort is not a new update`），它的绑定输入与发行包相同（loader `547a54ef…`、bridge `55d185…`、`native-nonroot-v1`）。
- **换版要按产品自己的顺序**：一次 `dpkg -i` 六个包会被拒（addon 的 Pre-Depends 要求 Core 已配置；Agent 要求显式停）。顺序是停 Kura、停 Agent → Core 单独 → addon 一起 → Agent 走保留升级（维护请求 `prepare-material-kura-source-update` → `dpkg -i` → 维护状态 `APPLIED`）。[R376 第 5 节](../20261201/six-component-matrix-r376.md) · [原件与核对](../20261201/six-matrix-r376-phase2/)
- **结果**：32 个含 Core 的组合换版退出 0，换版后与冷启后的读数都 PASS，六个包都是后继版。**只有 Agent 的组合 `A` 被产品拒绝**：普通 `dpkg -i` 回 `Retained native profile requires original upgrade/removal maintenance; preserve all data`，保留升级的维护请求回 `An original local Kura grant is required for this joint source action`——**没装 Kura 的网关，已初始化的 Agent 两条升级路径都走不通**。这与“Agent 不依赖 Kura 是否先装后装”的边界不一致，待你定（写进运维说明，还是改产品）。
- 含 N 的组合换版后的 29 次冷启：根设备号相同的 11 次全部发布、变了的 18 次全部被拒（R374 机制再次一致）。
- **如实登记**：换版步骤试跑了四次才走对（管道里的 `dpkg-query` 让脚本静默退出、一次 dpkg 六个包、Agent 未走维护请求、Agent 同源重建不是新代），原记录都在证据的 `attempts*` 里；`C`、`A` 两格因一次误重启覆盖了证据，按最终脚本重跑取代。第三阶段（逐个 purge → 包缺席冷启 → 保留重装）进行中：试跑已经看到 **Networking 的 purge 在根设备号变化后的启动里被拒**（`Cannot maintain Networking packages: Original firewall publication is pending`），驱动改为“包操作前等到设备号回到安装启动那一次的值”；Agent 的 purge 要先走保留移除（`prepare-retained-*-removal`，要求停用 Agent 与两个 socket，有 Kura 时还要停 Kura）。不改签收，完整 **8/12**。

## 2026-12-07 R376 六组件任意组合矩阵·第一阶段：33 个依赖闭合的组合全部首装通过；含 Networking 的 30 次冷启把 R374 的机制验到底

- **范围**（用户同日决定“要求”）：六组件 = 发行集六包 Agent、Core、Networking、GWT、Deployment、Wires；按 `Depends` 取依赖闭合的子集——N/G/D/W 都依赖 Core，Agent 独立——**合法组合 33 个**（含 Core 的 32 个 + 只有 Agent 的 1 个）。每个组合五类操作：首装、换版、移除、独立 purge、保留重装、中断。定义与进度见 [R376](../20261201/six-component-matrix-r376.md)。
- **第一阶段（首装 + 冷启）**：33 个组合各一台全新发行集环境的容器，按四网关安装器的步骤装该子集；安装启动后与冷启后读——已装集合、`dpkg --audit`、Kura 与合法 Main、每个在装 sibling 包的 bundle 状态与 REST 入口、不在装组件的目录/bundle/入口、Agent 服务。**33/33 安装退出码 0，每一次读数 PASS**；只有 Agent 的组合本地初始化退出 0。[原件与核对](../20261201/six-matrix-r376/)
- **附带两条事实**：(1) 防火墙与 NAT 只随 Networking 包发布——17 个不含 N 的组合在任何启动里都是 nft 0 行（Core、GWT、Deployment、Wires 都不发布）；(2) 含 N 的 16 个组合共 30 次冷启，**根设备号与安装启动相同的 11 次全部发布，变了的 19 次全部被拒**（nft 0 行）。三台并行时设备号频繁变化（44 以外还见到 45–162 共十余种），这 19 次启动里网关没有 Kura 防火墙规则——R374 待定事项的规模数据。
- **如实登记**：读数脚本前三次试跑是我的错误（变量未定义、遮蔽同名辅助函数、只有 Agent 的组合去等 443、两个 REST 入口的路径与返回码），原记录在证据的 `attempts/`，`ACNGDW` 与 `A` 按修正后的脚本重跑取代；被拒的冷启动是 R374 的已知机制，不计为组合的失败，逐次记在读数里。容器全部删除，入场退场环境清单相同。**第二至四阶段未做**（换版需要 Networking 与 Agent 的同源后继包）。不改签收，完整 **8/12**。

## 2026-12-07 R375 标签移动：kura `v2026.12.0-yofc` 从 `a04b2f533a` 移到 `9b62139d88`；发行记录与运维说明更正；#1、#7 签收（8/12）

- **用户决定（同日）**：R367 的修复随标签发行——**移动标签**。kura 分支先快进推送（`heyoulin/heyoulin-kura` → `9b62139d88`，推送前 0 behind），再用附注标签重建并强推到 fork `heyoulin`：新标签对象 `ce94e3dd706786d9863578f158d0d62d76e771a1` → `9b62139d88609a667d60f661d5be66bef8db03c2`；标签说明保留原首段并注明原标签对象与原发行包。上游 `origin`（eclipse/kura）没有这个标签（推送前后 `ls-remote` 均为 0 条）。其余六个组件的标签与制品不变。
- **发行记录**：[README](../../releases/v2026.12.0-yofc/README.md) 加“2026-12-07 更正”一节并改 Core 一行；[manifest.json](../../releases/v2026.12.0-yofc/manifest.json) 的 `components.core` 换成新标签对象、新提交、新包 `kura_6.0.0+api2~git20261207045339.9b62139-1_arm64.deb`（SHA-256 `afbe0446…`），原值整段留在 `amendments`。新提交上的实证是 R367（发行集原位升级）与 R373（全新首装与冷启）；**四网关终验没有在新提交上重跑**。
- **运维说明**：新建 [operations-notes-zh.md](../../releases/v2026.12.0-yofc/operations-notes-zh.md)，集中本版“按现状发布、写明即可”的八条（中心数据库不可达时 fail-fast、H2 默认暴露、幽灵配置已删、快照即持久化、网络与防火墙的修改入口、启动期防火墙恢复被中断、云连接不自动重连、冷启后防火墙不恢复）。
- **#1 签收**（[核对](../20261201/parent1-signoff-r375.md)）：范围按 R349（文件型与 PKCS#11 两类 provider、三类已实测的中断点），标签前的重包证据按用户“接受，记录即可”计入；R21 原 UNKNOWN 继续保护。**#7 签收**（[核对](../20261201/parent7-signoff-r375.md)）：32 项里 23 项已实证、R272 的 fail-fast 为预期并已写文档、三个候选不做、外部延期两项与历史缺口三项保留。累计 **8/12**（#1、#2、#5、#6、#7、#10、#11、#12）。
- **不改判的**：#3（六组件矩阵进行中）、#4（R337、R342 与各组范围待定）、#8（“不兼容报错”待补实测）、#9（保留项见审计行）。

## 2026-12-07 R374 冷启后防火墙与 NAT 发布失败：定位到根文件系统设备号——设备号变了的那次启动被当成另一个 Root（待你定）

- **现象**（R369 首见、R372 复现、R373 再见）：某一次启动的 journal 有 `Cannot restore site firewall rules: Original firewall publication is pending`，之后 Kura 该次启动的六次发布都被发布端拒绝（`UNPAIRED: original firewall request` / `NO_FIREWALL_RESULT`），Kura 日志 `Incomplete firewall publication response`、`Failed to replace all NAT rules`；**那一次启动里内核没有 Kura 的规则**（nft 0 行，iptables 只剩三条默认链、策略 ACCEPT），站点防火墙与 Kura 的开放端口、NAT 都不生效；Kura 进程、HTTPS、Agent 照常。[R374](../20261201/firewall-cold-catch-r374/README.md)
- **做法**：全新发行集容器循环冷启，第一次出现失败就停住保留现场，读 `/var/lib/kura-legacy-firewall` 与日志。前 22 次冷启（宿主无负载）都正常；给宿主加 10 个忙循环后的第 23 次冷启失败。
- **定位**：22 次的根设备:inode 是 `44:14914885`，失败那次是 `49:14914885`（R372 的失败那次是 54，R373 是 49；R369 的记录写在 54 下、两次冷启都是 44）。发布历史完整（178 个 `.intent` 对 178 个 `.result`，无未决、无 `.staged`、发送端无 `pending`），每条记录的 `rootScope` 都是 `2c8f0e07…`。作用域 = `sha256(标签, machine-id, 根 st_dev, 根 st_ino, 发布目录 st_dev, 目录 st_ino)`（kura-networking `kura_firewall_maintenance.py` 的 `publication_scope`；发布端与 Java 一侧取同一个值）：两个设备号取 44 算出来正是 `2c8f0e07…`，取 49 是 `eeb70d38…`。启动脚本的 `complete_publication` 逐条核对历史发布，作用域不等即判未完成 → 不恢复站点防火墙；Kura 的请求在发布端配不上“原请求”。**失败的启动不留下新的发布记录**，所以只有设备号回到原值才自愈（R372 冷启 6 恢复；R369 两次连续失败后未再冷启）。
- **归类**：环境是容器——overlay 根的设备号是挂载时分配的匿名编号，宿主有负载时会变；产品是把设备号算进 Root 作用域的保守设计，代价是那一次启动没有任何包过滤。属于 R342 那一类“启动期恢复被拒、无产品内处置”的同一家族，触发条件不同。
- **需要你定**：(1) 本版记为容器环境限制、产品不改（验收脚本每次启动后核对根设备号），还是改产品（作用域去掉设备号，要动 kura-networking 脚本、发布端与 Java 取值并重出 Core/Networking）；(2) 配不上 Root 的那次启动是否应拒绝启动网络服务或落到封闭默认规则（现在是内核默认 ACCEPT）；(3) 是否与 R342 的处置命令一并考虑。已写入运维说明第 8 节。
- **如实登记**：失败即停，所以设备号变化的概率没有量出（本场景 23 次里 1 次）；没有在实体机或 VM 上单独读过根设备号；发布端是原生程序，源码本轮没有读，发布端那一步的对应关系由两侧行为推出。脚本里按单元过滤 journal 的写法没有匹配上，发布端的行是从完整 journal 读的。容器在只读检查后关机删除；入场时 `docker ps -a` 少列了两个早已退出的旧场景容器（r190、r208），退场时在列表里、状态与更早记录相同，本轮没有碰过。不改签收，完整 **8/12**（#1、#7 的签收见 R375）。

## 2026-12-07 R373 按用户决定删除三个幽灵配置：从 `9b62139d88` 出 Core 包，发行集全新首装与冷启复验通过

- **改动**：kura `9b62139d88` 从两份出厂快照各去掉 `DataService`、`CloudService`、`MqttDataTransport` 三段（15 → 12 段，其余不变）；没有动 Java 源码。模拟器与开发运行集里另两份同名快照也带这三个 pid，不进发行包，未动。
- **出包**：按发行 Core 同一套三个 Maven 步骤与缓存链，三步退出码 0，`kura_6.0.0+api2~git20261207045339.9b62139-1_arm64.deb`（SHA-256 `afbe0446…`）。与发行包 `a04b2f5` 逐文件对照：659 个文件清单相同、610 个逐字节相同；45 个 jar 里 43 个只差 `MANIFEST.MF` 的构建时间戳，只有配置 bundle 里 tracker 的三个 class 不同（R367 的修复），另有随包摘要两份。[R373](../20261201/phantom-snapshot-r373/README.md)
- **复验**：发行集六包（Core 换成新包）全新首装，安装启动后与冷启后各读一次——被跟踪实例 25 → 22、三个幽灵 pid 既不在跟踪表也不在产品 REST 列表里、被跟踪却没有定义的实例 0 个、工厂 26、`ignored as OCD` 0 行、Kura 写出的最新快照不含三个 pid、合法 Main。
- **如实登记**：安装后的出厂快照字节摘要与包内文件不同（按解析出的配置段核对，没有逐字节比对安装器的处理）；这次冷启碰上了 R374 的故障（防火墙未发布），与本轮改动无关。“没有定义的更新仍回 200”仍待定。不改签收。

## 2026-12-07 R370–R372 R369 的防火墙发布失败：R370、R371 没有复现，R372 在第 5 次冷启复现并抓到发布端的原因

- **R370**（[原件](../20261201/firewall-boot-r370/README.md)）：发行集上安装启动、四次冷启、一次 Kura 重启共六次读回，每次 5 项发布完成、0 失败、规则在生效（nft 361 行）；根设备号都是 44。
- **R371**（[原件](../20261201/firewall-dp-boot-r371/README.md)）：把 R369 的部署包生命周期（装包、建实例、卸载、实例留存、全部删除）原样走一遍，每种状态冷启一次，四次都 5 项完成、规则生效；部署包不是原因。根设备号都是 44。
- **R372**（[原件](../20261201/firewall-cold-stress-r372/README.md)）：连续八次冷启，第 5 次（根设备号 54，其余 44）复现：启动脚本拒绝恢复、六次发布被拒、内核无 Kura 规则，下一次冷启自己恢复。
- **如实登记**：R370、R371 的 journal 里没有 systemd 单元行，读不到发布端的原因；R372 起加正向对照（R372 的脚本里第一次写错，事后在同一容器里重做）；按单元过滤 journal 的写法在三轮里都没有匹配上。三次容器都即时删除，R374 起改为失败即停、保留现场。

## 2026-12-07 R369 发行集上经部署 REST 安装正式 DP（AB PLC）：加载、建实例、卸载、冷启、再装、清理通过

- 父项 #4 的“DP 安装运行场景”此前只有标签前证据（R208、R209）。本轮在发行集上用产品自己的部署 REST 装 R208 留下的那份正式 DP（SHA-256 `e67d47fb…`）：上传 200 → 包列入清单 → bundle `ACTIVE` → 驱动工厂登记 → 配置 REST 建 Driver 与 Asset（两者被跟踪、`Activating AB-PLC Driver... Done`）→ 卸载后两份配置仍在快照里 → 冷启后配置在、组件不在 → 再装后两个实例自动回来 → 清理；每一步合法 Main。[R369](../20261201/dp-install-r369/README.md)
- 没有模拟器，只核到加载并激活，没有读设备。两条非 0 退出码是脚本在 REST 尚未登记时读取（404）与续跑脚本的一行拼接错误，已重做取代。该场景两次冷启后防火墙发布失败——定位见 R374（根设备号变化），与本轮的 DP 无关。

## 2026-12-07 用户决定登记（2026-12-07）：#1、#3、#4、#7、#8、#9

| 项 | 决定 | 落实 |
| --- | --- | --- |
| #1 标签前的密钥重包证据 | 接受，记录即可 | 审计行与 [签收核对](../20261201/parent1-signoff-r375.md)；#1 签收 |
| #3 六组件任意组合的矩阵 | **要求** | 范围定义见 R376；进行中 |
| #4 R338/R344“坏值入存储但不生效” | 接受为本版状态 | 审计行 #4、运维说明第 5 节；R337、R342 仍待定 |
| #7 R272 的 fail-fast | 预期行为，只写进合同/运维说明 | 运维说明第 1 节；#7 签收 |
| #7 三个候选故障状态 | 都不做 | 审计行 #7、签收核对 |
| #8 其他旧实例形态 | 不需要兼容旧中心，不兼容直接报错 | 审计行 #8；“报错”的实测待补 |
| #9 H2 TCP 默认暴露 | 只写文档 | 运维说明第 2 节；审计行 #9 |
| 三个幽灵配置 | 删除 | kura `9b62139d88`，R373 |
| 发行处理 | 移动标签 | R375 |

## 2026-12-07 R368 发行集上 Core 的 purge 在删除封存数据时被整组杀掉：冷启后原样、重装被拒、续 purge 与重装通过

- **做法**：先在运行数据目录放 40 万个小文件，把“删除封存数据”这一步拉长到秒级；按 R360 的顺序移除四个依赖包和 Core（封存副本里 400,021 个文件）；`dpkg --purge kura-core` 在临时单元里跑，待删目录 `.kura-retained.purging-*` 一出现就整组 SIGKILL。随后同 Root 冷启、尝试重装、续 purge、重装 Core 与依赖包、再冷启。[R368](../20261201/core-purge-interrupt-r368/README.md)
- **结果**：27 步退出码全 0。杀在 purge 开始后 3.4 秒：待删目录里还剩 399,884 个文件（快照仍在其中），封存目录已改名，包仍 `config-files`，audit 空，围栏与加密钥不变，Agent `APPLIED/REFUSED`。冷启后待删目录里的文件数一个不差，没有东西替操作者续 purge。此时 `dpkg -i` 发行 Core 被拒（`Core purge is incomplete. Resume the original removal before installing.`），状态不变。续 purge 退出 0：待删目录清除、无快照残留、围栏仍在、加密钥不变。重装 Core 退出 0，围栏结算、合法 Main、`admin/admin` 重新可登（用户数据与控制台身份确已清除）；依赖包按“先停 Main”一次装回；Agent 自动回 `APPLIED/READY`；再冷启相同。
- **#3 包级矩阵**：Core 的三条移除/清除路径在发行集上都有实证——remove → purge → 重装（R360）、remove → 不 purge → 重装（R361）、purge 被打断 → 冷启 → 续 purge → 重装（本轮）。包级矩阵里不依赖你决定的格子已经做完；剩下的是发布代/暂存恢复输入那条路径（标签前原件不在本机）和六组件任意组合的矩阵（待你定）。
- **如实登记**：Agent 状态在 Core 重装后的第一次读数不可用（Agent 服务正在 `activating`，状态命令回 BUSY），之后的读数都是 READY——读取时机，不是缺陷。没有试在更早的时刻（删 holder 目录途中）被杀。容器用后删除，其余环境不变。不改签收，完整 **6/12**。
- **记录对齐**：审计表 #9 行的“尚需”一栏仍列着“最终候选的跨平台部署回执”，而你 12-06 已决定按 R346（Ubuntu 单机独立安装）加 Debian 四网关计（R348 登记）；已把这条决定写进该行，并把 H2 TCP 默认暴露的待定项列在那里。

## 2026-12-07 R367 缺陷修复：惰性包停在“启动中”时也登记它的组件定义（kura `9896e3e8`，未入标签），出包、发行集原位升级复验通过

- **修法**：只动本分支自己的 `ComponentMetaTypeBundleTracker`。惰性包一进入“启动中”就登记它的 XML 定义（打开 tracker 时扫一遍已在等待的包；之后靠框架的 `LAZY_ACTIVATION` 事件——它只发给同步监听器，所以用一个只做转交的同步监听器把包交给 tracker 自己的线程）；等待期间被更新就重新登记，被卸载就撤回；包真正激活后走原路径、不重复登记。组件声明不动（没有把 `H2DbService` 改成 immediate，那是上游的延迟组件设计），上游的写路径也不动。[R367](../20261201/lazy-metatype-fix-r367/README.md)
- **回归测试**：`LazyBundleMetadataTest` 起真实 OSGi 框架，覆盖已在等待、之后才开始等待、激活后不重复、eager 包不受影响、等待中更新、卸载只撤一次。去掉修复时两个新测试都过不去（1 失败 + 1 错误）；带修复模块 313 项全过。
- **出包**：从提交 `9896e3e8` 的独立工作树、按发行 Core 的同一套三步和缓存链构建 `kura_6.0.0+api2~git20261207011201.9896e3e-1_arm64.deb`（SHA-256 `a2d7e11b…`）。
- **复验**：发行集容器上原位升级（停 Kura、`dpkg -i`，`UPGRADED in place`，audit 空，加密钥与快照不变，装进去的配置 bundle 里 tracker 类的摘要与构建产物相同）。升级后与再冷启后：H2 的 provider **仍是 `STARTING`**（没有任何包被激活：244 个 bundle 状态逐一相同），两个 H2 定义已登记（38/38），工厂清单 24 → 26；改出厂 H2 实例的属性 200 且生效、读回带默认值，检查点间隔 900 → 1000 生效再改回 900；Kura 日志里不再有 `ignored as OCD`。被跟踪实例集合、定义与所在包的对应关系升级前后相同。
- **一条与 R338 一致的观察**：定义登记上之后，把 `db.checkpoint.interval.seconds` 改成声明下限以下的 1，通用 REST 仍回 200 并写入（已改回）。通用路径不做范围校验，归入 R338 那一条。
- **仍需你定**：(1) 发行怎么处理——修复在标签之后的一个提交上，标签 `v2026.12.0-yofc` 指向的 Core 没有它；出新标签、移动标签还是作为补丁包，由你定，固定的包已构建好；(2) R366 列出的三个幽灵配置（CloudService、DataService、MqttDataTransport）删不删；(3) “找不到定义”的更新要不要从回 200 改成回错误（上游的返回路径）；(4) 通用路径的范围校验（并入 R338）。
- **如实登记**：单元测试写了十遍、复验分了四段驱动，原因逐条留在各自的 attempts 目录（其中两条是事实：Equinox 里不带选项的 `Bundle.start()` 是立即激活；`LAZY_ACTIVATION` 只发给同步监听器）。升级前那一次读数里另有两条定义显示未登记，是脚本在 Kura 刚起来时读的，登记本来就晚一步。构建用的工作树与 Maven 缓存在入库后清理。不改签收，完整 **6/12**。

## 2026-12-07 R366 对照：发行集里每个组件定义所在的包是否惰性、是否已激活、定义有没有登记——只有 H2 停在“启动中”

- **做法**：全新发行集容器上把全部组件定义逐个对齐三处数据（解包 jar 的清单与元数据、产品 REST 的 bundle 状态与配置、Kura 日志的登记行），对每个“被跟踪却没有定义的实例”经通用 REST 改一次看是否生效，再让一个消费者把 H2 的 provider 激活后重取。[R366](../20261201/metatype-dormant-r366/README.md)
- **结果**：Kura 的 38 个定义文档里 36 个在已激活的包里、已登记；带定义的 23 个包里 22 个是惰性激活的，这 22 个里 21 个启动后已激活——唯一没醒的是 H2 的 provider（`H2DbService` 是延迟组件，本版启动时没有任何组件取用它）。惰性包里的延迟组件共 22 个，其余 21 个都在已激活的包里（启动时被别的组件取用）。**别的组件都不是这样。**
- **四个“被跟踪却没有定义”的实例**，改属性都回 200、都不生效：出厂 H2 实例（定义在包里、包没醒），以及 `CloudService`、`DataService`、`MqttDataTransport`——任何 jar 里都没有它们的定义，bundle 清单里也没有对应的包，是出厂快照带进来、本版并不发行的组件留下的配置。
- **消费者取走服务后**：H2 provider `ACTIVE`，两个 H2 定义登记（38/38），出厂 H2 实例的修改生效并带出默认值；三个幽灵配置不变。
- **结论**：缺陷在框架这一层（定义的登记取决于包有没有碰巧被用过），所以修登记而不是改 H2 的组件声明；“配置了实例就应该激活”对 `H2DbService` 不成立且是上游的设计（`H2DbServer` 才是 immediate）。修复见 R367。
- **仍需你定**：三个幽灵配置删不删；“没有定义的更新仍回 200”要不要改成回错误。
- **幽灵配置的来源（2026-12-07 只读定位，未改）**：三个 pid 各有一段 `<esf:configuration>`，在 kura 仓库出厂快照的两个文件里——`kura/distrib/src/main/resources/unfiltered/pkg/user/snapshots/snapshot_0.xml` 与 `kura/distrib/src/main/resources/variants/linux-shared/unfiltered/pkg/install/snapshot_0.xml`；本分支已把 cloud/data 的实现移出单仓（仓库里只剩 API 接口），`kura/distrib/pom.xml` 虽然在 `plugins/4s` 的清单里列了 `org.eclipse.kura.cloud.base.provider`，发行 Core 包里并没有这个 bundle；上游 develop 的同名快照里没有这三个 pid。要删就是从这两个文件里去掉这三段，再出 Core 包。
- **如实登记**：两条非 0 退出码是我的脚本问题（把自签证书当 CA、给探针的实例名带点号），已重做取代。容器用后删除，其余环境不变。不改签收，完整 **6/12**。

## 2026-12-07 R365 发行集上 Core 的首装在 postinst 进行中被整组杀掉（到 `PREPARED`）：冷启后续配通过

- **做法**：全新容器，安装器前半段照常（依赖、下载校验、装 Agent 包），Core 的 `dpkg -i` 放进临时单元里跑；安装器日志刚出现 `PREPARED install` 就把整个单元进程组 SIGKILL。然后同 Root 冷启、`dpkg --configure kura-core`、安装器余下的步骤、再冷启。[R365](../20261201/core-install-interrupt-r365/README.md)
- **结果**：杀掉后包 `install ok half-configured`、audit 点名、围栏 `MAINTENANCE`/`install` 立着、Kura 没起、密钥恢复服务未起、Agent 未启用未初始化、没有残留 dpkg 进程。冷启后逐项原样，Kura 被单元断言拦住（`AssertResult=no`），没有东西替操作者续配。`dpkg --configure` 退出 0，续配不再重跑安装器，直接到 `READY install`；围栏消失、密钥服务起来。安装器余下步骤走完，六包 installed、audit 空、合法 Main、Agent `APPLIED/READY`；再冷启相同。
- **#3 包级矩阵**：Core 的“进行到一半被打断”有了两种实证——升级停在解包后（R362）、首装停在配置中（本轮）。还缺 Core 的 purge 中断、发布代路径（标签前原件不在本机），以及待你定的六组件组合矩阵。
- **如实登记**：两条非 0 退出码是我的脚本问题（冷启后去 tmpfs 的 `/tmp` 找 deb；把续配新建的日志认成杀掉时那份），续配只执行了一次；分五段驱动。没有试在更早的安装器阶段被杀。容器用后删除，其余环境不变。不改签收，完整 **6/12**。

## 2026-12-07 R364 发行集上另外六个 sibling 包的换版中断通过：十一个 sibling 类包的这一格补齐

- **做法**：与 R363 同一套做法，对象是 Triton、yofc-runtime、Camel、OPC UA、Cloud、Container（后继包为 R325 留存的 `…-325`）。停 Kura → 临时单元独占登记锁 → `dpkg -i` 后继包 → addon 安装脚本等锁超时、dpkg 以 1 退出，包停在 `install ok half-configured`（后继版载荷在盘）→ 放锁 → 同 Root 冷启 → `dpkg --configure` → `dpkg -i` 发行包降回；六包做完再冷启一次。[R364](../20261201/sibling-upgrade-interrupt-r364/README.md)
- **结果**：六圈每一步退出 0。中断后登记表仍恰好一行、audit 4 行、快照/加密钥/Agent 登记文件不变；冷启后状态、载荷、audit 原样，当前这次 Main 启动里恰有一行推迟该包的日志，合法 Main，Agent `APPLIED/READY`；续配后登记表不变、载荷不再变、推迟行归零；降回发行版后载荷与本轮开始时逐字节相同；最后冷启后六包都在发行版、audit 空、登记表如初。yofc-runtime 的后继包与发行包载荷逐字节相同（第三方库没有重建），其余五个不同。
- **#3 包级矩阵**：十一个 sibling 类包的“换版中断”至此补齐（R363 五个 + R364 六个）。包级矩阵还缺 Core 的安装中断（postinst 进行中被杀）与 purge 中断，以及发布代/暂存恢复输入那条路径（标签前原件不在本机）；六组件任意组合的矩阵是否要求，仍待你定。
- **如实登记**：两条非 0 退出码是我换场景时漏改 `stage.py` 与 `main.sh` 里的来宾目录名；之后一次续跑因重复标签被拒。四次驱动留档，安装只做了一次。容器用后删除，其余环境不变。完整 **6/12**。

## 2026-12-07 R363 发行集上五个组件包的换版中断通过：半配置态冷启、续配、降回发行版

- **做法**：发行集六包加 Position、Artemis 的容器上，对 GWT、Wires、Position、Artemis、Deployment 各做一圈——停 Kura，让临时单元独占登记锁，`dpkg -i` 同提交后继包（R354/R356 留存的那两批），postinst 的 addon 安装脚本等锁超时、dpkg 以 1 退出，包停在 `install ok half-configured` 且版本已是后继版；放开锁 → 同 Root 冷启 → `dpkg --configure` → `dpkg -i` 发行包降回原版。[R363](../20261201/component-upgrade-interrupt-r363/README.md)
- **结果**：五圈每一步退出 0。中断后盘上是后继版的载荷，登记表仍恰好一行，audit 4 行，快照、加密钥与 Agent 登记文件不变。冷启后状态、载荷、audit 原样；GWT/Wires/Position/Artemis 的当前这次 Main 启动里恰有一行推迟该包的日志，Deployment 则被生成器断言拦住（`enabled、inactive`，三个计数为 0）；Agent 全程 `APPLIED/READY`。续配退出 0，登记表不变、载荷不再变、推迟行归零；降回发行版后载荷与本轮开始时逐字节相同。最后再冷启一次：五包都在发行版、audit 空、登记表如初。
- **更正一处台账表述**：R356 小结里“换版中断与安装中断为 R324/R333 同批六个包”不成立——R324 是安装中断、R333 是 unpacked，换版中断此前对任何包都没做过（R354、R356 的说明里写的是“没有做”）。审计表也只把它列在 Artemis 名下，实际 GWT、Wires、Position 同样缺。本轮补齐这五个，另外六个 sibling 包另开 R364。
- **如实登记**：唯一的非 0 退出码是我没先把 `main.sh` 拷进容器，之后两次续跑因重复标签被取证脚本拒绝，各留一条；安装只做了一次。后继包与原包源码相同，只验证包管理路径。容器用后删除，其余环境不变。完整 **6/12**。

## 2026-12-07 R362 发行集上 Core 的 `dpkg --unpack`（原位升级停在解包之后）跨冷启通过：门禁拦住 Kura，续配后数据回填

- **做法**：对已安装的发行 Core 执行 `dpkg --unpack`（同一个 deb，dpkg 走 upgrade 分支），在 `unpacked` 状态下冷启一次，再 `dpkg --configure kura-core`。埋点同 R361（首登改掉的 `admin` 口令、REST 建的实例 `r362-mem`、运行数据标记文件、全部快照摘要）；四个依赖包全程 installed。[R362](../20261201/core-unpacked-r362/README.md)
- **结果**：解包、冷启、续配每步退出 0。解包后包是 `iU unpacked`、`dpkg --audit` 点名它；围栏 `MAINTENANCE`/`upgrade` 立起，旧安装树被整体摘到 `/opt/eclipse/.kura-preserve/.old-home`，升级恢复副本已发布；**安装树只剩出厂文件**；Kura 停着。冷启后原样——包仍 `unpacked`、没有东西替操作者续配、Kura 被单元断言拦住（`AssertResult=no`）；埋点文件在恢复副本与旧安装树里各一份逐字节相同；Agent 全程 `APPLIED/REFUSED`、服务 0 次重启。续配后 `CONFIGURED upgrade`，安装器记 `Upgrade complete: previous snapshots, deployment packages and keys restored.`，**Kura 首次启动之前**数据已回位且逐字节相同；读回夹具口令 200、`admin/admin` 401、HTTPS 证书不变、Agent 自动回 `READY`；再冷启后不变。
- **#3 包级矩阵**：Core 的升级中断在解包后这一格闭合（同版本包；两个真实版本之间的完整升级已由 R302 覆盖）。仍缺：Core 的安装中断（postinst 进行中被杀）、purge 中断，Artemis 换版中断，发布代路径，以及待你定的六组件组合矩阵。
- **场景身份更正（也适用于 R361）**：R361、R362 两个容器开机后的 `/etc/machine-id` 相同——systemd 首次启动时把我放进 `identity.tar` 的带连字符 UUID 换成了它对本 VM 的确定性默认值（R360 的 32 位十六进制形式被保留）。已用一次性容器对照并删除。产品身份每台各自生成（两轮加密钥不同），证据不依赖它；之后改用 32 位十六进制。
- **如实登记**：4 条非 0 退出码都是我的脚本问题（解包后去安装树找埋点文件、摘要文件名写错、取证文件名检查过宽两次），已重做取代，原记录保留；分四段驱动。容器用后删除，其余环境不变。完整 **6/12**。

## 2026-12-07 R361 发行集上 Core 的 remove → 冷启 → 不 purge 直接重装通过：封存的用户数据逐字节回填；附带发现一条待你定

- **做法**：与 R360 同一批发行 deb、同一套顺序，只是中间不 purge。移除前先埋下辨认物——首登改掉的 `admin` 口令、经产品 REST 建的 `H2DbService` 实例 `r361-mem`、运行数据目录里的一个标记文件、全部快照的 SHA-256。[R361](../20261201/core-restore-r361/README.md)
- **结果**：每一步退出 0。`remove` 后 6 份快照与标记文件封存在 `/var/lib/kura-retained` 且逐字节相同；冷启后原样；重装同一份发行 Core 时安装器走 reinstall 模式（`Restoring preserved user/…`），**在 Kura 首次启动之前**数据已回到原位且逐字节相同；围栏结算、封存目录收走、加密钥不变。读回：**夹具口令登录 200、`admin/admin` 401**，实例与标记文件相同，**HTTPS 证书仍是首装签发的那张**；Agent 自动回到 `APPLIED/READY`。依赖包按“先停 Main”的顺序一次装回；再冷启后以上各项不变。
- **#3 包级矩阵**：`remove` 后不 purge 直接重装这一格闭合（与 R360 的 purge 路径合成两种移除路径）。仍缺：Core 的安装中断、unpacked、purge 中断，Artemis 换版中断，发布代路径，以及待你定的六组件组合矩阵。
- **附带发现（不是签收项，需要你定）**：发行集装好后，`org.eclipse.kura.db.h2db.provider` 是惰性激活、一直停在 `STARTING`，它的两个元数据定义（`H2DbService`、`H2DbServer`）因此没有登记；此时经通用配置 REST 改它的实例回 **200、值不变、却写了快照**（Kura 日志 `UpdatingConfiguration ignored as OCD … cannot be found`）。等有消费者取走它的服务（bundle 变 `ACTIVE`）后，两条定义才登记，同一份修改生效。代码路径（tracker 只追 `ACTIVE`、无定义时忽略并回 200）与上游相同；上游包里是否另有组件启动即激活它，本轮没对上游实测；GWT 是否同样无效未在浏览器实证。
  - 第一版怎么处置请定：(a) 让本分支的元数据 tracker 也覆盖停在 `STARTING` 的惰性 bundle（只动本分支自己的代码）；(b) 让被忽略的 `_update` 回错误而不是 200（动上游的返回路径）；(c) 只写进已知问题。
  - **后续（同日）**：用户定为 Kura 的缺陷、要修。R366 做了对照（只有 H2 是这样），R367 按方向 (a) 修复并复验通过（kura `9896e3e8`，未入标签）。
- **如实登记**：`seeded` 的 1 次非 0 是我预期错了（以为 `_update` 生效），附带发现即由此查出；另有 4 次不记退出码的探查；第一个驱动停机后才拷证据，容器为此多启动一次。容器用后删除，其余环境不变。完整 **6/12**。

## 2026-12-07 R360 发行集上 Core 的 remove → 冷启 → purge → 冷启 → 重装通过

- **做法**：按 Core 自带脚本规定的顺序——先移除四个依赖包，`dpkg --remove kura-core` 到 config-files，冷启，`dpkg --purge kura-core`，再冷启，重装同一份发行 Core，再联合重装依赖包。这是 #3 里最后一格只有标签前文字记录的证据（原件已不在本机，见 R358）。[R360](../20261201/core-purge-r360/README.md)
- **结果**：每一步退出 0，状态与脚本设计逐项相符——`remove` 时用户数据（含快照）封存到 `/var/lib/kura-retained`、维护围栏立起、Core 的服务单元撤掉；`purge` 清除封存数据、围栏不动、**加密钥逐字节不变**；重装的 `postinst` 结算围栏，Kura 以原加密钥启动为合法 Main。
- **Agent**：全程 `APPLIED`；Core 不在时就绪状态 `REFUSED`，重装后**自动**回到 `READY`，不需要重新授权。
- **purge 的语义**：用户数据与控制台身份全部清除（`admin/admin` 重新可登并要求改密），AES 凭据保留。
- **两条产品规则各生效一次**：移除 sibling 包会停掉 Kura 且不自动重启；改 Deployment 代码要求 Main 停止（预装脚本拒绝了我第一次的联合重装）。都不是缺陷；2 条非 0 退出码由此而来，已按产品规定的做法重做取代。
- **未做**：`remove` 后不 purge 直接重装（封存回填）；Core 的安装中断、unpacked、purge 中断；发布代/暂存恢复输入那条 purge 路径（标签前原件不在本机）。
- 容器用后删除，其余环境不变。**#3 的包级矩阵里，“只有标签前证据”的格子已经清零**；剩下的是上面“未做”的几项与外部延期。完整 **6/12**。

## 2026-12-07 R359 发行 Core 自带的两个 H2 工厂在发行集上实证通过；三条观察待你判断

- **做法**：发行集容器，经产品 REST 各建一个实例——`H2DbService` 的 `r359-mem`（`jdbc:h2:mem:r359`）和 `H2DbServer` 的 `r359-server`（默认 TCP，`-tcpPort 9123 -tcpAllowOthers -ifExists`）。两条独立路径验证：进程内由一个测试 bundle 取 `r359-mem` 的 `H2DbService` 建表写入；进程外用发行 Core 自带的 `h2-2.3.232.jar` 跑 H2 Shell 经 TCP 连同一个库。[R359](../20261201/h2-factories-r359/README.md)
- **结果**：两边读写的是同一个库（进程内写的行进程外读到，进程外插入的行进程内读到）；未打开过的库被拒（`-ifExists` 生效）；Kura 重启与容器冷启后实例随快照恢复、服务器回到 9123，内存库在实例再次激活前不存在、激活后为空；删除后端口关闭、合法 Main。两个工厂都通过。
- **三条观察（不是签收项）**：(1) `H2DbService` 的工厂实例是惰性的，创建只登记配置，首个消费者取服务时才激活，每次重启后回到未激活；(2) `H2DbServer` 依赖本机主机名可解析，解析不了时启动失败、实例保持登记但无监听——我的 Docker 现场如此（`/etc/hosts` 无本机名且每次容器启动被重写），正常安装的 Debian/Ubuntu 有映射，未记为产品缺陷；(3) **默认参数把库暴露到所有网络接口，凭据是 `SA` 与空口令**（`-tcpAllowOthers`，监听 `*:9123`）——本轮的进程外客户端就是不带口令连上并写入的。第一版是否收紧（默认只监听回环或在文档写明）需要你定。
- **取证口径**：Kura 自己的日志在 `/var/log/kura.log`，不进 journald。
- 9 条非 0 退出码都是我的操作或脚本问题，已重做取代，原记录保留。容器用后删除，其余环境不变。**#9 存储清单里“待核定”的两项由此闭合**；完整 **6/12**。

## 2026-12-07 R358 记录完整性核对：146 处指向 `.management-close-20261116/` 的链接目标已不在本机；修复两处断链

- **核对结果**：OPEN-TASKS 里有 146 个链接指向 `.management-close-20261116/…`（11-16 到 11-30 各轮的 HANDOFF 与原始证据），该目录现在不存在于本机工作空间（应是此前清理中间产物时一并删除）。这些轮次目前只能按台账正文阅读，原件无法在本机冷读复核。审计表里指向 `docs/checkpoints/20261201/` 各检查点的 511 个链接，除下面两处外全部可达。
- **修复**：审计表 R350、R351 的三处设计说明链接少了一层目录；R286 检查点当时提交时没有 README，台账链接指向不存在的文件，现按台账 R286 记录与该目录的 `verify.py` 补写（没有新增证据）。
- **对签收的含义**：#3 的 Core purge 与重装、#1 的两类密钥库重包等“标签前证据”，凡原件在 `.management-close-20261116/` 下的，接受标签前结果就意味着只能引用台账文字；要有可冷读的原件，就得在发行集上重做。Core 的 purge 按 `removal-home.py` 的协议是多 boot 的链条（移除依赖 → Core remove 到 config-files 并封存原代 → 冷启 → purge → 冷启 → 解包、续配与联合重装），不是一步。等你定。不改签收，完整 **6/12**。

## 2026-12-07 R356 Artemis 在发行集上的换版、安装中断、unpacked、续配与降级通过；R357 按启动实例归属的“推迟”日志证据补齐

- **R356**：发行集加 Artemis `29af8b9`（仓库 HEAD、无标签，R296 用的同一份正式包）。从同一提交构建后继包 `…175730.29af8b9-356`。安装中断（持登记锁，postinst 等锁超时，`install ok half-configured`）→ 冷启 → 续配；`dpkg --unpack` → 冷启 → 续配 → 原位降级（`warning: downgrading`）；停 Kura 后原位 `dpkg -i` 后继包（`over (…-1)`，退出 0，载荷路径相同、字节相同的 7/10、不同的都是 jar、原件不变）→ 冷启后逐项相同。两次完整运行各 41、40 条退出码全 0。[R356](../20261201/component-artemis-r356/README.md)
- **R357（更正一类证据的读法）**：R324、R333、R355、R356 里“冷启后启动器仍在推迟”的日志是用 `journalctl -b` 取的，在这些容器里它是容器整个生命期的记录，不能证明那一行是在新启动里打的。改用 `_SYSTEMD_INVOCATION_ID` 只取当前这次 Main 启动的日志，对十一个 sibling 包各做一次“解包 → 真实冷启 → 取证 → 续配”：十个包的当前启动里恰有一行 `Debian sibling '<包>' is not configured; deferring its bundles`；Deployment 仍是门禁拒绝启动。两个现场 34、39 条退出码全 0。[R357](../20261201/launcher-boot-scope-r357/README.md)
- **不受影响的**：那几轮里包状态跨冷启未变、新 MainPID 与 InvocationID、续配通过都有独立记录；Deployment 门禁一直按状态取证。R355 说明已补更正。没有发现产品缺陷：Artemis 升级并冷启之后没有任何推迟行。
- **#3 包级矩阵现状**：十一个 sibling 类包（GWT、Deployment、Wires、Position、Artemis、Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）的首装、换版、purge 中断、包缺席冷启、保留重装、安装中断、unpacked 与降级，现在都有发行集上的证据（Artemis 的 purge 中断与包缺席冷启为 R296，安装中断与 unpacked 为 R324/R333 同批六个包；原句把“换版中断”也写在这里，不成立，见 R363 的更正）。仍只有标签前证据的是 **Core 的 purge 与重装**。
- 容器各建各删，其余环境不变。完整 **6/12**。

## 2026-12-07 R355 发行集上四个组件包的安装中断、unpacked 跨冷启、续配与原位降级通过

- **做法**：与 R353 同类的容器，本版发行集加 Position，暂存 R354 的四个后继包。每包两轮：持登记锁 `dpkg -i` 在 postinst 阶段被打断（`install ok half-configured`）→ 冷启 → `dpkg --configure`；`dpkg --unpack`（`install ok unpacked`）→ 冷启 → 续配 → 原位降级（`warning: downgrading …-354 to …-1`）。[R355](../20261201/component-install-interrupt-r355/README.md)
- **结果**：四个包全部通过。中断与解包时文件已在盘上、登记表无本包、audit 4 行、原件不变；两次冷启前后的 D-Bus 标识都不同（显式断言并从来宾副本复核）；续配后登记表恢复、合法 Main；降级回到发行版本、载荷与原包相同。
- **两种门禁**：GWT、Wires、Position 未配置时 Kura 照常启动，启动器日志 `Debian sibling '<name>' is not configured; deferring its bundles`；Deployment 未配置时 Kura 不启动（生成器写入 `AssertPathExists=!/`，Main 保持 `enabled、inactive`，MainPID、ControlPID、NRestarts 都是 0），续配后断言消失。与台账既有口径一致。
- **一处真实差别**：GWT 只解包时 `console/skin/` 下四个图标还不在（由 Core 的 addon 代码策略在 postinst 阶段转存），其余文件相同，续配后逐项一致；另外三个包解包后即逐项相同。
- **如实登记**：7 条非 0 退出码都是我的操作或脚本问题（把 Deployment 按“启动器推迟”去判、`systemctl show` 的属性顺序、旧标记挡住重跑、现场不干净、恢复后查得太早）。另有两组退出码为 0 但不能当证据的记录（Deployment 第一次“冷启检查”其实没有冷启；Wires 一组被我运行中改脚本打断），都已整轮重做取代；现场按产品文档的方式恢复后才继续。
- **沿用的脚本缺陷**：`! cmp …` 在 bash 的 `set -e` 下不生效，R323、R353 的“D-Bus 换代”一句因此不是有效断言（冷启本身由脚本里有效的 `poweroff → exited 0 → start` 证明）。R353 说明已补更正，R355 起用显式比较。
- **#3 包级矩阵现状**：GWT、Deployment、Wires、Position 的首装、换版、purge 中断、包缺席冷启、保留重装、安装中断、unpacked 与降级现在都有发行集上的证据。仍只有标签前证据的是 Core 的 purge 与重装、Artemis 的换版与安装中断。
- 容器用后删除，其余环境不变。完整 **6/12**。

## 2026-12-07 R354 发行集上四个组件包的原位换版与换版后冷启通过

- **后继包**：从发行提交以新限定符、修订号 354 构建——GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`、Position `9a6c0ea` 各一个；`dpkg --compare-versions` 确认高于已装版本，暂存后与宿主构建摘要逐一一致。
- **原位换版**（承接 R353 同一容器）：停 Kura，`dpkg -i` 后继包退出 0；状态为新版本、audit 空、登记表条目不变；载荷路径与链接完全相同，只有 jar 字节不同（字节相同的文件 8/9、7/11、4/16、4/7）；原件不变；启动器没有推迟；升级后合法 Main。
- **换版后冷启**：四个新版本均 installed、audit 空、登记不变、原件不变、载荷与升级后逐项相同、合法 Main。[R354](../20261201/component-upgrade-r354/README.md)
- **如实登记**：Wires 第一次离线构建失败——两条保留缓存里的 `script.provider` 没有 `org.eclipse.kura.script.wire`，`~/.m2` 里 12-03 那版才有；调换缓存顺序后通过。发行 Core 包内的 `script.provider` 含该包。另有三条记录是我的命令错误（摘要复核的文件名写错、zsh 未分词、删除命令引号写错），正确的分别是第 3 次复核和第 2 次删除。后继包与原包源码相同，只验证包管理路径；没有业务回读、降级或换版中断。
- **#3 包级矩阵现状**：GWT、Deployment、Wires、Position 的首装、换版、直接 purge 中断、包缺席冷启、保留重装现在都有发行集上的证据（R294、R353、R354）。安装中断与 unpacked 两类场景这四个包没有在发行集上做过（R324、R333 只覆盖另外六个 sibling）；Artemis 的换版与安装中断仍是标签前的。
- 构建工作树已删除（宿主可用空间增加 321 MiB），四个后继 deb 保留供冷读，容器 `yofc-component-purge-interrupt-r353-20261207` 已删除，其余环境不变。完整 **6/12**。

## 2026-12-07 R353 发行集上四个组件包的 purge 中断、冷续接、包缺席冷启与保留重装通过

- **做法**：同一台 Debian 13.7 ARM64 systemd 容器，本版发行集（Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`，另装 Position `9a6c0ea`；前六个提交即标签，Position 无标签、为其当前 HEAD）。对四个包各做一轮：持登记锁时 `dpkg --purge` 被打断（postrm 超时，`purge ok half-installed`）→ 同 Root 冷启 → 续接退出 0 → **包缺席冷启** → 原 deb 重装 → **重装后冷启**。[R353](../20261201/component-purge-interrupt-r353/README.md)
- **结果**：四轮每轮 13 步全 0。中断后登记表不变、audit 列出本包、7 份原件不变、Agent READY；续接后登记表去掉本包、audit 空；包缺席与重装后冷启都是合法 Main；重装后与再冷启后载荷逐项相同（10、12、17、8 项）；快照自安装以来未变。
- **与 R347 补记的关系**：GWT、Deployment、Wires、Position 的 purge 一组从此有了发行集上的证据。换版一组仍在标签前的包上，下一轮做。
- **如实登记**：三条非 0 退出码是我自己的操作与脚本缺陷（两条 zsh 分词 127、一条缺锚点文件 1），另有两条版本记录输出空行；原记录保留，重做后通过。容器冷启指 PID 1 换代，宿主 boot ID 不变。重装后没有逐项做 GWT、Wires、Deployment 的业务回读。
- 只新建一个容器，其余容器与两台虚拟机环境未变；容器留给换版一轮。完整 **6/12**。

## 2026-12-07 R352 范围清单：#7 故障状态、#8 代际组合、#9 存储与 launcher

- **#7**：32 项故障状态里已实证 23 项；1 项（R272 数据库停机时启动中心 fail-fast）已实证但处置待核定；3 项候选无实证；外部延期 2 项；历史缺口 3 项。[R352](../20261201/scope-lists-r352/README.md)
- **#8**：中心新旧 × Agent 新旧的四种组合都已有实证（R174 中心先换三阶段、R237 Agent 先换再换中心）；真实客户库外部延期；“其他旧实例形态”台账里一直没有清单，本轮列了四个候选。
- **#9**：发行 Core 包的 215 个插件 jar 里数据库 provider 只有 H2 一个（两个工厂），没有 SQLite/SQLCipher；SQLCipher 是 Kura 部署包，不在任何 deb 里（本机 116 个 deb 的扫描只作旁证）。Core 主单元三种形态和 Agent 两种 profile 都有实证。
- 仍等你定：R272 的 fail-fast 是否为预期、三个候选故障状态做不做；“其他旧实例形态”怎么划；H2DbServer 与 H2 内存库补证还是写明未验证。不新增实机证据、不改签收。完整 **6/12**。

## 2026-12-07 R351 设计方向确认：生效不经 Core 的写入口，生效后由 Networking 调用 Core 的配置组件记录

- **用户确认**（同日）：“确认这个方向，不跟上游偏离太多——我说的是设计偏离，不是功能。”
- **核对结论：Core 的配置存储不是后加的。** kura-networking `origin/develop`（`8949a32`）的防火墙服务同样声明为 `SelfConfiguringComponent`，由 Config Admin 调 `activate`/`updated`；Core 的写路径与那句 FIXME 和上游一字不差；上游也是先 `iptables-restore`、再由快照把端口推下来。本分支后加的只有桥上的 `kura.configuration.update`（2026-11-01，`c362c2e`/`639b265`）和 iptables 包里 8 个管归属与发布的类（11-16～11-21），都不是存储。
- **定稿方向**：Agent → 本机 socket → Networking 自己带校验的入口 → 先生效（NM、内核）→ 生效后由 **Networking 调用 Core 的配置组件**记入 Config Admin 并进快照，记录失败则回滚并报错。Agent 不调用 Core 的写入口，也不要 Core 的“所有者”证明。
- **与上游的关系**：存储、快照、启动时按快照应用、REST/GWT 入口、组件由 Config Admin 推动，设计上全部保持上游原样；偏离只在功能（多一个 Agent 入口，记录改由 Networking 在生效后发起）。
- 设计说明已按此改回：第 2、3.2、3.3、3.4、4、5、6 节。未实现，不改签收。完整 **6/12**。

## 2026-12-07 设计更正（上午，已被上一条取代）：网络配置不走 Core，只有必须走 Core 的才走

- **已被上方同日“R351 设计方向确认”取代**：本条里“重启靠 NM profile 和 iptables 文件”“Kura 启动不得用旧快照覆盖”撤回；“必须走 Core 的”收成只有记录这一步。
- **用户更正**：刚定的新设计不是“生效后仍记账进 Core”。网络配置不需要走 Core；只有本身就必须由 Core 做的操作才走 Core。
- **不走 Core**：Agent → 本机 socket → Networking。Networking 自己校验、改内核、写 NM profile 和 iptables 文件。重启靠这几份，不靠 Core 快照。Kura 启动不得用旧网络快照把它们盖掉。
- **必须走 Core 的只有**：非网络配置（时钟、云、身份、Wires、包）；上游自带的网络 REST/GWT（按原决定不动，新路径不接）；用户显式执行的整份快照回滚（回滚内容含网络时，由 Networking 应用那一份，不是每次改网络都记账）。
- 设计说明已改：[network-agent-two-layer-design-20261206.md](../../network-agent-two-layer-design-20261206.md) 第 3.2、3.4、4、5、6 节。未实现，不改签收。完整 **6/12**。

## 2026-12-07 R349 范围清单：发行包里的密钥库工厂与 GWT 面板；R224 跨 boot 由 #5/#6 覆盖

- **#1**：发行 Core `a04b2f5` 的 keystore 包里只有两个工厂——文件型 `FilesystemKeystoreServiceImpl`、PKCS#11 `PKCS11KeystoreServiceImpl`。没有第三个。“全部 provider”可以收成这两类。[R349](../20261201/scope-lists-r349/README.md)
- **#4 第 6 组**：沿用 R192 已抽出的 8+3 共 11 个延迟工厂；丢失的第 12 项按原记录保留，不补造。
- **#4 第 5 组**：发行 GWT `e03c807` 里 66 个编辑面板已列出，并标了哪些已有界面实证、哪些子页没有本版双语回读。
- **#3 / R224**：那一轮自己写明是同一 Linux boot。跨 boot 的 `REBOUND` 已在 #5（R292）和 #6（R309 起的发行集）签收范围里，不再为这句话单开 VM。原 R224 现场不重跑。
- 仍等核定：#4 三个产品决定；GWT/Deployment/Wires/Position 是否在发行标签包上重做包级矩阵。完整 **6/12**。

## 2026-12-06 R348 #3 reboot broker 正向核证通过；用户两项决定登记

- **决定**（用户，同日）：reboot service 正向核证**要做**——本轮已做；跨平台部署回执按建议计——**“Ubuntu 单机独立安装（R346）+ Debian 四网关（R24/R294/R37）”**，不要求在 Ubuntu 上重做完整部署。
- **正向**：读源码发现 Main 内的第二个调用方 `WatchdogService`（设备不可用且 `failOnUnavailableDevice=true`，5 分钟宽限后经同一个 `RebootBrokerClient` 请求重启），不需要云命令夹具。OrbStack 上只装发行标签 Core `a04b2f5` + Networking `729c661`、不装 Agent：经正式 REST 武装看门狗 → 宽限期满 `Requesting reboot` → broker 服务启动、对端校验通过 → logind `The system will reboot now!` → **来宾以新 boot id 起来** → 耐久回执 `state: ACCEPTED`、`reason: MANAGER_ACCEPTED`，重启原因文件已写；防循环守护让新 boot 里的看门狗保持关闭，全程只有 1 次请求；之后经 REST 关回。[R348](../20261201/reboot-broker-positive-r348/README.md)
- 更正 R331：正向调用方不止云命令一处。回执 `ACCEPTED` 的含义是“系统管理器已接受重启作业”，重启完成由 boot id 变化证明。
- 环境事项：来宾自己重启后 OrbStack 的管理代理没有回来，手动 `orbctl stop/start` 才重新连上（宿主侧时间线在证据里）；不是产品行为。`yofc-gw-20` 用后删除。
- #3 剩余：modem（厂商限制）、新服务跨 Linux boot 核证（R224 登记项）、组合矩阵范围（见 R347）。完整 **6/12**。

## 2026-12-06 R347 剩余六项的本版范围提案（只读分诊，待核定）

- 目的：#1、#3、#4、#7、#8、#9 的审计行末尾都是开放式条件，不先定范围无法判断还差什么。按现有证据把每个父项的缺口分成可补证、需定范围、外部延期、保留的历史缺口四类，并逐条给出**建议的本版范围**。[R347](../20261201/remaining-parents-scope-r347.md)
- **待用户决定**：(1) #4 的三个产品决定——R337 读回窗口、R342 未决恢复的处置命令、R338/R344“坏值入存储不生效”是否接受为本版状态；(2) 六个“需定范围”条目（#1 provider 清单与中断点、#3 包级矩阵以 13 个包 × 五项为限、#4 第 2/5/6/8/12/13 组、#7 部署故障状态清单、#8 旧实例形态与代际组合、#9 存储与 launcher 清单）；(3) reboot service 正向（需云命令夹具与一次真实重启）做不做；Ubuntu 是否要求完整四网关部署回执。
- 不新增实机证据、不改判定。完整 **6/12**。

## 2026-12-06 R346 #3 时钟 broker 正向核证通过（Parallels Ubuntu 26.04，本版 Core）

- **正向**：全新安装的 Ubuntu 26.04.1（Parallels，aarch64）上只装发行标签内的 Core `a04b2f5` 与 Networking `729c661`，不装 Agent/管理台。经正式 REST 让 `ClockService` 用 `java-ntp` 取来宾内夹具的样本（+3 s）→ Kura `Clock update. Offset: 3000` → typed clock broker（进程恰为 `CAP_SYS_TIME` 一个能力、NNP=1；Main 自己没有 `CAP_SYS_TIME`）→ **系统时钟相对单调时钟跳了 2.990 s** → `result.json`：`state: APPLIED`、`errno: 0`、`reason: CLOCK_SET_RETURNED`，intent/prepared/commit-intent 耐久记录齐全。全程没有 `Clock sample was not applied`。[R346](../20261201/clock-broker-parallels-r346/README.md)
- 与 R328 的失败路径（OrbStack 来宾 EPERM、`FAILED/OS_ERROR`、不谎报）合起来，时钟 broker 正反两面在同一对包上都有实证。测试前有 root 直接 `clock_settime` 成功的对照。
- 附带：发行标签包在 Ubuntu 26.04 + Parallels 上不装 Agent 独立安装成立（JDK 来自 Ubuntu 源，`dpkg --audit` 空）。
- 诚实边界：来宾主机密钥是首次连接时按 MAC 匹配固定的，安装器控制台的指纹行没读到；本轮没核 RTC 写入（`clock.set.hwclock=false`）。
- 第一次建机作废（沿用的 R37 配方里 sudoers 用户名没改，新用户无 sudo），修正后重装；详见表内说明。VM 与重刻的 ISO 用后删除，用户自己的两台 Parallels VM 未动。#3 剩 reboot service 正向、modem、新服务跨 Linux boot 及组合矩阵。完整 **6/12**。

## 2026-12-06 R345 #4 第 9 组在独立 Kura 上按正确快照结构复测；更正 R341 两条

- **复测原因**：R341 新增配置时属性没放在 `<properties>` 下，解析器读不到。本轮按正确结构在不装 Agent 的独立 Kura（`yofc-gw-19`，Core `a04b2f5` / Networking `729c661`，发行标签内的包）上重做，每个场景真实重启。[R345](../20261201/cm-partial-r345/README.md)
- **缺属性 → 默认值**：`ClockService` 8 个 `clock.*` 全缺，回到 `0.pool.ntp.org` / `123` / `java-ntp`，启动与网络正常；工厂实例只给 `client-id`，照常创建、其余取默认。
- **防火墙规则属性全缺 → 默认**：开放端口只剩 22、443，显式 NAT 为空，DHCP/DNS 与 HTTPS 照常——站点自己加的端口与 NAT 静默失效，管理口不会被关。写进运维说明。
- **声明了系统上不存在的接口 → 创建**：快照里完整的 VLAN 配置，Kura 启动时自己建出 NM profile、VLAN 与地址并激活。快照即期望状态。
- **整份读不出 → 回退上一份**（夹具事故的副产品，两次）：改名 `.bad`，依次向前一份；`.bad` 之后每次启动都会重试。需人工处置，写进运维说明。
- **更正 R341**：带矛盾值的工厂实例**不是**“静默丢弃”——实例被创建，`abc` 原样存入配置、无错误（与非工厂组件一致）。外部 PID 结论不变、已重新取证。[R341 更正](../20261201/cm-recovery-r341/README.md)
- 第 9 组策略归为四条：缺 → 默认；多出来 → 生效或保留；值矛盾 → 原样装入不校验；读不出 → 回退。未覆盖：连续多份读不出、IPv6/DHCP/DNS 属性缺失。`yofc-gw-19` 用后删除，只留 R21。完整 **6/12**。

## 2026-12-06 用户核定：网络管理的设计方向（第一版按现状发，以下为后续版本的目标）

- **边界（已在 R343 实测）**：Kura 必须能独立安装运行，不依赖 Agent 和管理控制台；管理控制台与 Agent 不能依赖 Kura 是先装还是后装。Core 与 Networking 都属于 Kura。
- **初衷**：Agent 能**不经过 Kura** 独立修复网络问题。网络这一层的掌控者是 Agent，不是 Kura；Kura 坏了、没装、起不来，Agent 仍能把网络管好。
- **两层**：
  1. Kura 正常时，Agent 调用 Kura 的 Networking 执行网络管理——**不经过 REST**（避免多开一层 HTTP 接口），直接走本机 socket。做完后 **Core 不在网络配置的路径上**。
  2. Kura 出问题时，Agent 自己能管理和修复网络。
     - **降级模式的范围（2026-12-06 用户补充）**：运维在控制中心切到“手动管理网络”后（不设自动检测阈值），Agent 切到自身的网络管理；自身这套**可以做得很简单**——只恢复 Ubuntu 原生自带的网络（IP 设置、清理防火墙等），**恢复到初始状态**即可。目的是让 Agent 能再安装、恢复 Kura；Kura 恢复后，再由 Agent 调用 Kura 的 Networking 做细粒度的网络管理与防火墙配置。因此第 2 层不需要实现一套完整的网络模型。
     - **基线（同日用户核定）**：Ubuntu 初始安装时的网络状态；**但恢复不能切断控制中心 ↔ Agent 的通道**——通道依赖的地址、接口、路由、DNS 保持当前能连通的值（例如原本固定 IP 连着中心，就不能恢复成 DHCP 把通道断开）。
- **管理通道受保护（2026-12-06 用户补充，硬约束）**：管理中心 ↔ Agent 的连接通道一旦授权并建立，需要一个**配置标识**把它标为受保护；此后经 Kura Networking 做的**所有**修改（接口地址、路由、DNS、防火墙开放端口/转发/NAT）都**不能违背**——不得关闭或切断这条通道。Kura 的网络配置再怎么改，Agent 到管理中心的连接必须保持可达；会切断该通道的修改应被拒绝或先保证通道存活（具体机制在设计说明里定）。
- **授权两层、互相独立**：管理控制台 ↔ Agent 一层，Agent ↔ Kura 一层；Agent 的权限不派生自 Kura。
  - **管理中心 ↔ Agent 是管理网关的第一步**：先建立与 Agent 的授权，这是主要的一层，该严的在这里严。
  - **Agent ↔ Kura 是另一个层面、另一份配置**：同一台机器内，不搞复杂——简单可靠即可。
  - 对现状的含义：Agent 与 Kura 之间现有的重授权（桥接纪元、Kura 对等方授权、主进程见证、租约，Agent 每次动网络先取 Kura 的“当前所有者”证明）既让第 2 层做不了，也与“同一台机器不必复杂”相反；应简化为本机 socket 加对端进程身份校验，再加一份独立配置声明 Agent 对本机网络的管理权。Kura 在不在只决定 Agent 走哪条路执行（调 Networking 或自己来），不决定它有没有权限。
- **Kura 里的网络 REST 是上游默认**，Kura 自己可配置开关，不动。
- **现状与差距（代码核对）**：
  - 通道已存在：Networking 的 `org.eclipse.kura.management.bridge` 通过 Unix domain socket 与 Agent 通信（角色投影、防火墙来源、围栏、模板导出、启动 profile 等）；Agent 的本地控制 socket 也在。
  - 第 1 层缺口：桥上的写方法只有 `kura.configuration.update`，转给 Core 再由 Config Admin 送回 Networking（Agent → 桥 → Core → Networking）。
  - 第 2 层缺口：Agent 的原生 NM 写入器已具备（受托模式），但评审与执行要求“当前 Kura 主进程见证”（`CURRENT_CORE_VERIFIED`），接管需要 Kura 的角色投影，`kuraAvailable` 即“桥是否连着”——Kura 一停 Agent 就动不了网络。
- **R338 的处置由此定型**：R344 的 Networking 侧守卫作为第一版的缓解；根因（写入路径经过 Core）按上面第 1 层解决。
- **降级模式改为手动（同日用户核定）**：不设自动触发阈值；在管理控制中心的网关页加“手动管理网络”开关，由运维切换进入/退出。控制中心经自己与 Agent 的通道下发，不经过 Kura。Kura 的健康状况只做展示。手动模式下 Agent 的网络写入不受通道保护约束。
- **持久化（同日定；2026-12-07 用户确认方向后表述如下）**：生效不经 Core 的写入口；生效后由 Networking 调用 Core 的配置组件记录（记录失败回滚）。存储与启动恢复是上游机制，保持原样。通道保护一律拒绝，且只约束 Kura Networking，其他途径（Agent 自己的管理、中心、运维）不受限制。
- **设计说明已写（未实现）**：[network-agent-two-layer-design-20261206.md](../../network-agent-two-layer-design-20261206.md)——现状与差距、授权 B 的简化、第 1/2 层、通道保护标识、改动落点、三个样板与未决问题。
- 待办（未开始）：三个样板——第 1 层：IPv4 防火墙经桥直接进 Networking、不经过 Core；第 2 层：Kura 停机时 Agent 恢复原生网络、操作入日志、Kura 恢复后对账；通道保护：会切断中心通道的修改被拒。完整 **6/12**。

## 2026-12-06 R344 #4 R338 修复（Networking 侧）：读不出的防火墙规则属性保留生效规则、不关管理端口

- **修复**：kura-networking `41e6397`（分支，**未入本版发行标签**）。防火墙服务应用前检查开放端口/端口转发/NAT 三类规则属性；含读不出的行的属性沿用上次生效的值（从未生效则默认），其它属性照常应用。不做整批拒绝——否则启动时一条坏行会让开放端口规则也不生效。单元测试去掉修复即失败；构建 2,298 项 0 失败。[R344](../20261201/firewall-selfguard-r344/README.md)
- **实机**（不装 Agent 的独立 Kura）：通用 Core REST 写入畸形 NAT 行后内核显式 NAT 一条不少（R338 时被清空），日志指名属性；合法变更照常生效；带校验入口仍 400；配置里存着坏行时冷启动，Kura 自起、HTTPS 可达、开放端口/DHCP/DNS 按配置生效；修正后 NAT 恢复。
- **仍未解决**：坏值经通用 REST 仍会被 Core 写进配置存储（返回 200），Networking 只是不应用；接口类值（前缀/状态名）仍靠 NM 自身拒绝；IPv6 防火墙共用逻辑但本轮无单独实机用例。Core 保持发行标签原样。
- `yofc-gw-18` 用后删除，只留 R21。完整 **6/12**。

## 2026-12-06 R343 边界门禁通过：Kura 独立安装/运行/冷启动、网络配置生效、Agent 可后装；R338 的 Core 下沉方向撤回

- **用户核定的边界**：Kura 必须能独立安装运行，不依赖 Agent 和管理控制台；管理控制台与 Agent 不能依赖 Kura 是先装还是后装。判断依据（用户）：如果都走 Core，Core 损坏时网络这一层就无法控制了。
- **实测（发行标签包）**：五个 Kura 包不依赖 Agent；不装 Agent/管理台时 Kura 启动、HTTPS 可用、网络配置经产品 REST 完整生效、独立冷启动自起并恢复配置（DNS 约 1–2 分钟后回来）；在独立 Kura 上后装 Agent，初始化与授权全部成功、`kuraAvailable: true`、网络配置不受影响。Agent 先装与管理台先后沿用 R300/R237/R159 既有证据。[R343](../20261201/boundary-gate-r343/README.md)
- **R338 处置更正**：不再把值校验下沉到 Core 写路径；Core 恢复为 `v2026.12.0-yofc` 原样。改为在 Networking 自己的生效路径上守（R344）。
- 两台 VM 用后删除，只留 R21。完整 **6/12**。

## 2026-12-06 R342 #4 双语回读通过；#6/#1 新发现：启动期防火墙恢复被中断后站点防火墙跨 boot 失败，无产品内处置

- **通过（#4 第 3 组）**：防火墙开放端口面板，真实 Chrome 中英文两份会话——英文新建 5353/udp 并应用，中文读到同一行；中文提交 99999 被表单拒绝并给出中文提示（英文同一提示），失败后英文读回不变；中文新建 8080，英文读到。REST 与内核规则同步一致。[R342](../20261201/bilingual-firewall-r342/README.md)
- **#4 第 9 组补证**：全空活动快照的降级启动里，9443 恢复端点可达（200），但 `/api/inspect` 返回 `UNAVAILABLE`——它只管钥，不管配置；配置恢复只能文件级。
- **新发现（#6/#1，待核定）**：一次启动在 `firewall.service` 恢复进行中被关机（该 boot 仅 1 秒）后留下 `boot-restore/pending.json` 与临时文件；之后每次启动 `Cannot restore site firewall rules: Pending firewall restore belongs to different inputs, Root, boot or namespace`，重启服务同样失败，Kura 的防火墙发布全部被拒（`UNKNOWN: unresolved original boot firewall restore`），防火墙策略与 DHCP 在**正确快照恢复后仍不生效**；`kura_firewall_boot.py`/`kura_firewall_maintenance.py` 没有处置入口。以 Root 移走未决记录再 reboot 后完全恢复。
  - 触发这次中断的是夹具重复执行了一次 reboot 步骤；场景本身等价于“上电后约 1 秒断电/重启”，真实可发生。
  - 建议：补一个 Root 授权的处置命令（核对该未决记录绑定的输入后明确完成或放弃并留回执），并写运维说明（症状、日志关键字、手工处置步骤）。这与“已发生的 UNKNOWN 不可绕过”原则一致，缺的是“可处置”。
- `yofc-gw-15` 用后删除，只留 R21。完整 **6/12**。

## 2026-12-06 R341 #4 第 9 组：全空活动快照降级启动、外部 PID 保留、矛盾值经快照启动不校验

- **全空活动快照**：最新快照为 0 条配置时真实 reboot，Kura 进程在但 HTTPS 不通（keystore 工厂实例随快照消失）、DHCP/DNS 未起、防火墙规则为 0；Core 在该次 boot 又写了两份快照。把真实快照复制成最新文件再 reboot 完全恢复。运行期经 REST 回滚到空快照：请求断连、进入同样降级态。快照即持久化——登记为运维说明，并待核对 R218 密钥恢复路径在此情形下是否可达。[R341](../20261201/cm-recovery-r341/README.md)
- **外部 PID**：快照里未安装组件的配置启动正常、不报错、不出现在组件列表，重新取快照仍保留。
- **矛盾值**：经通用 REST 的类型矛盾被元数据拒绝（HTTP 500“部分成功”，可诊断性一般）；经快照启动则原样装入配置、不做校验；带矛盾值的工厂实例被静默丢弃且无日志。与 R338 同源（值约束只在部分入口），建议启动装载时对元数据不接受的值记 WARN。
- 未覆盖：部分 CM（缺必填属性）的策略、全空快照下的密钥恢复路径。`yofc-gw-14` 用后删除，完整 **6/12**。

## 2026-12-06 R340 #4 Raw MQTT 栈的失败与恢复：凭据错误、地址不可达可拒绝可恢复；broker 中断后不自动重连

- **通过**（发行集系统容器、产品 cloudconnection REST、口令认证的独立 Mosquitto）：口令错误 → `connect` 500 + `DISCONNECTED`（对端 `not authorised`、Kura 报重连失败），改回即 `CONNECTED`；地址不可达同样被拒，修正后恢复。[R340](../20261201/cloud-recovery-r340/README.md)
- **登记为产品说明**：broker 中断后栈保持 `DISCONNECTED`，对端恢复后约 75 秒内不自动重连，需一次 `connect`（GWT/REST）。属上游 DataService/传输的既有行为，不是本轮回归；中心或运维脚本需在 broker 恢复后触发重连（关联 #7“受影响的管理通道”）。
- 未覆盖：需要真实云账号的栈（外部延期）、Camel 栈的失败恢复。两个容器与对端用后删除，完整 **6/12**。

## 2026-12-06 R339 #4 就绪分诊（只读盘点）

- 按 [14 组逐项分诊](../20261201/parent4-readiness-r339.md) 把 #4 的剩余条件分类：可立即补证（第 1 组 Raw 栈失败恢复、第 3 组未覆盖 provider 的双语回读、第 9 组全空快照恢复）；需先定范围的开放式条件（第 2、5、6、8、12、13 组）；外部延期或已由其他父项覆盖（云账号栈、混版门禁、真实客户旧库、#5/#6 的交还与安装矩阵、第 14 组历史缺口）；需四机环境的第 11 组。
- 直接影响 #4 的新增事项：R338（入口值校验，修复方向待核定）、R337（读回窗口，处置待核定）、R336（读回体回写修复未入标签）。完整 **6/12**。

## 2026-12-06 R338 #4 其余入口的值约束：通用 Core 配置 REST 不做值校验（200 + 配置与运行态分叉）

- **发现**：R266–R269 的写前校验只在 `networkConfiguration/v1` 这一层。Core 自带的通用配置 REST（`services/configuration/v2/configurableComponents/configurations/_update`）对同一个网络 pid 接受前缀 33、未知状态名 `netIPv4StatusBogus`，对防火墙 pid 接受畸形 NAT 行，全部 200。[R338](../20261201/config-entry-r338/README.md)
- **后果**：NM 拒绝应用（`Invalid IPv4 address prefix '33'`、`status should not be UNKNOWN`），Kura 配置与 NM profile 分叉；畸形 NAT 行把两条显式 NAT 整体替换为空（MASQUERADE 4→2）；带快照的写入把坏值固化，真实 reboot 后不一致保持。校验入口的读改写随后被 400 挡住，只能显式提交正确值恢复。
- **范围**：凡是绕过专用 REST 的入口都一样——Agent 远程配置（`kura.configuration.update`，取决于 allowlist 是否放入这两个 pid）与 GWT 直连服务。根因是 Core 写路径对 SelfConfiguringComponent 没有值校验。
- **建议（待核定）**：把校验下沉到 Core 写路径的统一校验点 `ProviderDefinition.withValidatedProperties`（网络服务以带 `AttributeDefinition.validate` 的 provider 形式发布元数据），所有入口共用；需重出 Core/Networking 包并复验。
- **现场规则**：网络与防火墙配置只经 `networkConfiguration/v1` 或 GWT 事务路径修改。`yofc-gw-13` 用后删除，只留 R21。完整 **6/12**。

## 2026-12-06 R337 #4 v4 防火墙读回窗口：PUT 后约 0.5–1 秒内读到旧规则，窗口内写回会回退刚提交的规则（已量测；组件侧试验修复无效已撤回）

- **现象**：v4 防火墙是 SelfConfiguringComponent，读回来自组件自身；Core 的 PUT 只把新配置写进 Config Admin，由 DS 异步投递。发行集上 PUT 新增端口后，同会话紧接着的 GET 返回应用前的旧规则，原样写回得到 200，刚提交的端口被回退。[R337](../20261201/firewall-readback-r337/README.md)
- **不受影响**：PUT 带走的快照含已提交的规则；规则应用后真实 reboot 保持。R336 更正里“被同批快照固化”的说法撤回。
- **量测**：同一脚本在发行集与试验包上，第一个显示新端口的 GET 分别在 +1.086 s（第 2 次）与 +0.804 s（第 2 次）。
- **已撤回**：试验提交 `b915faf`（防火墙服务回报最近一次 `updated()` 的配置）单测与构建通过，但实机 A/B 无可辨差别；kura-networking 仍在 `3b05b49`，试验包不用于发行。
- **待核定处置**：(a) 现场规则——读改写之前等配置事件或至少 1–2 秒，不把写入后立刻读到的值写回；(b) Core 侧——`getSelfConfiguringComponentConfiguration` 对 Config Admin 里已提交而组件尚未回报的键先回报 Config Admin 的值（需重出 Core 包并复验摘要配对）。管理台不使用这条路由，GWT 走防火墙事务服务。
- **现场**：`yofc-gw-12` 用后删除，只留 R21；构建 `target` 已删除。完整 **6/12**。

## 2026-12-06 R336 #6/#4 REST 读回缺陷修复 + #6 按原冻结范围签收（完整 6/12）

- **触发条件**：PUT 之后立刻 GET 返回本次提交的属性（可回写）；稍后的 GET 返回 Kura 物化后的完整属性（含 8 个 `-1` 前缀），原样 PUT 在发行集 Networking 上 400（`yofc-gw-11`，两次）。
- **修复**：kura-networking `3b05b49`（分支，**未入本版发行标签**）——`ip4/ip6.prefix` 的 `-1` 在该地址族没有地址时放行，带静态地址时仍拒绝；新增回归测试（去掉修复时按预期失败），正式构建 165 类 2,297 项 0 失败。[R336](../20261201/rest-roundtrip-r336/README.md)
- **实机**：同 Root 原位升级后同一份读回体 PUT 200、属性零差异；带静态地址的 `-1` 同批仍 400 零写入；重启 Kura 后 profile 重新激活。
- **#6 签收**：[逐格核对](../20261201/parent6-signoff-r336.md)——R320 所列三项缺口与 R316 的 `CONFLICT` 均已处置，R335 补普通以太网型接口的受托接管，R336 补配置回写。累计 **6/12**（#2、#5、#6、#10、#11、#12）。Wi-Fi/modem 外部延期；初始 INTERNAL 根因与 maintenance-lock flake 按冻结原文保留。
- **边界**：Agent 三项修复与 kura-networking `f8ee022`/`3b05b49` 均未进 `v2026.12.0-yofc`，随下一版包/标签发布待核定（#3/#12）；物理以太网口与 bridge 日志无正面实机；R336 更正：v4 防火墙的 GET 取自实时规则、规则在 PUT 返回后才异步下发，应用窗口内的读回体写回（200）会把刚提交的 67/53 与显式 NAT 回退（快照不受影响，见 R337），转 #4 第 10 组。
- **现场**：`yofc-gw-11` 用后删除，只留 R21；宿主可用约 400 GB。

## 2026-12-06 R335 #6 R306/R316 的 `CONFLICT: native writer broker review` 定位并修复（以太网型 veth 接口被 Agent 拒绝采用）

- **归因**：R316 留下的三个剩余变量逐一排除——普通 profile 参数（E1）、原位升级历史与事后供给 writer root（E2）都不改变评审结果；在两台通过态 VM 上各新增一个 Kura 持有的以太网型 veth 接口（全新机静态 LAN、升级机带 DHCP 的 LAN）即得 `CONFLICT`，R334 的可诊断拒绝给出原因 `managed CM role differs from the actual adopted backend device`。NetworkManager 对 veth 报 DeviceType 20，Kura Networking 把 VETH 与 ETHERNET 同样当作普通以太网配置，Agent 的 `adopted_nat` 与 `wired_shape` 只认 DeviceType 1。R306 与 R316 是同一个缺陷。
- **修复**：Agent `23508ca`（分支，**未入本版发行标签**）让 `ETHERNET` 角色与 wired 形态同时认 1/20，其他角色不变；新增两项单元测试；Linux 全量 860 通过、0 失败。ARM64 包 `0.1.0~r335.23508ca-1`（Agent + 配对 observer）。[R335](../20261201/eth-adoption-r335/README.md)
- **实机**（`yofc-gw-9`，发行集 + 修复后的 Agent）：评审通过 → commission COMMITTED（175/132）→ handover COMMITTED → 未准备 boot 拒绝 1 → 受托冷启 REBOUND、拒绝 0、六个 profile（含以太网 LAN）原 UUID 激活 → 受托 writer 对以太网 LAN 改址 + MTU 的类型化编辑 COMMITTED → DHCP/DNS 回归；再次无 relink 启动仍 REBOUND。
- **新登记（#6/#4，待核定处置）**：网络配置 REST 的 GET 读回体不能原样回写——任一次 PUT 之后读回体带 Kura 物化的哨兵值（`ip6.prefix=-1`、`ip4.prefix=-1`、`dhcpServer4.*=-1`），再 PUT 得 400 `Malformed network value …`。R266 加入的值校验拒掉了同一路由自己发出的值；管理台不使用这条路由（源码无引用）。两种处置待选：校验放行“未设置”哨兵，或 GET 不回哨兵。
- **#6 签收前剩余**：上述 REST 读回缺陷的处置；Agent 三项修复（`3e34e7a`、`13627be`/`b3dc4b7`、`23508ca`）与 bridge 日志 `f8ee022` 随下一版包/标签发布待核定；Wi-Fi/modem 外部延期。物理以太网口（DeviceType 1）无硬件，正面核证留待原矩阵。
- **现场**：`yofc-gw-9`、`yofc-gw-10` 用后删除，来宾回执已随检查点打包；只留 R21。宿主可用约 400 GB。完整 **5/12**。

## 2026-12-06 R334 #6 收敛窗口可诊断化（用户核定 (a)+(d)）：拒绝说明失败步骤与重试规则；规则“relink 后重试评审 ≤ 2 分钟”入账

- **登记**：Kura 先于其 NM 设备启动时，设备回来后的约 2 分钟内受托接管评审被拒（R315 根因、R322 修正为自愈）。原拒绝只有一个码，无法与真实冲突区分。
- **修复**：Agent `13627be`（native 侧把完整原因写进自己的 Root 日志并回传作者化消息；`INTERNAL` 底层原因不回传；评审拒绝说明失败在哪一步）、`b3dc4b7`（`KURA_UNAVAILABLE` 时写明“晚到设备后的收敛窗口，重试不超过两分钟，原因在 Kura 日志”；桥未连接与答复未映射分开）。kura-networking `f8ee022` 让 bridge 的 5 处 catch-all 把异常写进 Kura 日志——**未实机**：bridge jar 随 Agent 包内嵌且摘要配对锁定，更换需走正式 loader 过渡，随下一次 Agent/bridge 配对发行。[R334](../20261201/settle-diag-r334/README.md)
- **现场**（全新 `yofc-gw-8`，发行集 Core/Networking + Agent `b3dc4b7`，普通模式）：reboot 后 relink，评审 `UNSUPPORTED` ×9 约 95 秒，Agent 日志 18 条拒绝逐条写明步骤与规则；Kura 逐个重新处理四个接口，最后一个处理完 6 秒后评审通过，无重启。
- **(d) 现场规则**：reboot/relink 之后重试评审直到通过，实测 ≤ 2 分钟，不需要重启 Kura。
- 未覆盖：R322 在“已围栏、已 initialize”现场的 `INTERNAL` 路径未重现（该状态冷启被 Core 门禁拒绝），其 native 侧原因现在会进 native writer 日志但无实机记录。VM 用后删除，完整 **5/12**。

## 2026-12-06 R333 六个 sibling 包的 `unpacked` 跨同 Root 冷启（Core 推迟 bundle）、续配与原位降级通过

- 发行集容器上对 Triton、yofc-runtime、Camel、OPC UA、Cloud、Container 依次各做一轮：`dpkg --unpack` 进入 `unpacked`（载荷在盘且与配置完成后相同、登记表无本包）→ 启动器 `Debian sibling '<name>' is not configured; deferring its bundles`、Main 合法 → 同 Root 冷启仍 `unpacked`、仍推迟、Agent READY → `dpkg --configure` 退出 0、登记恢复、载荷相同 → 先装 R325 后继包再 `dpkg -i` 原包，dpkg 记 `downgrading` 警告、回到原版本、登记与载荷不变。六轮全部退出码 0。[R333](../20261201/sibling-unpacked-r333/README.md)
- 至此 #3 的 sibling 包级矩阵（首装、purge 中断、安装中断 half-configured 与 unpacked、同提交换版、降级、包缺席冷启、保留重装）在六个包上全部闭合。容器停机，完整 **5/12**。

## 2026-12-06 用户核定（2026-12-06）

- **R318 修复方向 (a) 认可**：Agent 分支 `3e34e7a` 的 `persist-boot-prerequisites`（R321）保留，不再视为待回退项。
- **#6 收敛窗口做 (a)+(d)**：登记为产品缺口并做可诊断化（Agent 侧），同时记录现场规则“relink 后重试评审，实测 ≤ 2 分钟”。
- ~~**允许用 Parallels 做时钟 broker 正向核证**（需用保留的源 ISO 重建 Ubuntu VM）。~~ **已做（R346，2026-12-06）**：正向通过。
- **保留的 Maven tail 缓存保留**（含 `nm-native-handback-r137/maven` 16.5 GB）：仍需按原命令重建正式包。r137 作为一轮未通过（Core 升级后围栏失配、交还未发布，已被 R140/R229–R232/R292 取代），但其 Maven 仓库被 11 个后续构建配方引用为只读 tail（发行集 Networking `r297`、Triton `r271`、yofc-runtime `r270`、`r275`、`r266–r269`、`r216`、`r226`、`r240`），且含其他 tail 都没有的 5,882 个 jar（tycho bundles-external、netty 原生件等），删除会使这些包无法按记录命令离线重建。

## 2026-12-06 R331 reboot broker 在本版上拒绝一切非 Main 的调用；正向路径需要云命令调用方

- 发行集 Core `a04b2f5`（`yofc-gw-7`）：以 kurad 的 uid/gid/全部附加组与同等 capability 从 Main 之外运行 reboot broker 的 client，得到 `UNPAIRED_INSTALLATION`、未发出请求；nobody 读不了 helper；root 同样被拒。boot id、操作目录（空）、Main PID 与重启计数均不变。broker 的对端校验要求 PPid 为 Main、同 cgroup、命令行逐字匹配。[R331](../20261201/reboot-broker-r331/README.md)
- 正向未做：Core 内调用 `SystemAdminService.reboot()` 的只有 `CloudDeploymentHandlerV2`（云侧命令），web2 与 Core REST 均无重启入口。#3 broker 余下：reboot 正向（需云连接）、clock 正向（需 Parallels）、modem（原厂商限制）。VM 停放，完整 **5/12**。

## 2026-12-06 R330 本版发行集的日志下载经 GWT 走 typed journal export 通过

- 全新 OrbStack 来宾 `yofc-gw-7`（发行集六组件，Core `a04b2f5`、GWT `e03c807`）：真实 Chrome（Playwright）登录 web2 控制台（强制改密）→ Device → System Logs → Download，得到 `Kura_Logs.zip`（151,739 字节，`af5abd46…`，17 个条目，含 `kura_journal.log` 与 12,944 行的 `system_journal.log`）；服务端两个 `kura-journal-export@` 实例以 `kura-journal-export`、**capability 全空、NNP、ProtectSystem=strict** 运行并正常结束；审计 `UI Log Download - Success`；Main 无重启、audit 空。[R330](../20261201/journal-export-r330/README.md)
- 宿主到 NAT 网络的 OrbStack 来宾没有直达路由，本轮用 `orbctl run` stdin/stdout 做回环中继供浏览器访问。
- #3 broker 空白格：journal-export（R330）、command-executor/icmp-probe/generation-proof（R329）闭合；clock broker 正向已于 R346 在 Parallels 上通过；剩 reboot service、modem（原厂商限制）。VM `yofc-gw-7` 停放，完整 **5/12**。

## 2026-12-06 用户指令：清理本任务中间产物与不用的 VM/容器（已完成，宿主可用 10 GB → 367 GB）

- **已删除**：18 个仓库在各场景里的 130 个构建 worktree（4 个带未提交改动的旧 worktree——config-api-r61、config-audit-r64、direct-cm-r63、cloud-paho-r45——先把差异存为各场景目录下的 `worktree-uncommitted.patch` 再删）；298 个仓库 `target/`（13.2 GB）；149 个场景构建缓存（约 58 GB）；Docker 构建缓存；264 个已停容器；24 台本任务的 Parallels VM；98 台 OrbStack VM；3 个重建的 Ubuntu autoinstall ISO；`resource-cleanup-20261203/cold-vms` 的 11 个旧 VM 冷档。
- **保留**：OrbStack `yofc-publication-r21-20261201`（运行中，原 UNKNOWN 保护点）；运行中的容器 r190b、r229、r35×3、r163（暂停）；已停的 `yofc-handoff-capacity-r190-20261203`、`yofc-abplc-factory-r208-20261203`；用户自己的 Parallels VM（Ubuntu 26.04 ARM64、Windows 11）；11 月遗留的两台 YOFC Parallels VM（`YOFC Review ARM64 20261124` 挂起态 17 GB、`YOFC Modem Purge ARM64 20261125` 6.8 GB）经用户确认于同日删除（12 月台账不依赖它们；Review 上的 Ubuntu enrollment 阻塞已由 R86 四网关取代）；`parallels-fixture/media` 的 Ubuntu 源 ISO；全部检查点证据、被回执引用的正式包与 Docker 镜像/卷（卷 125 个 2.9 GB 现为无引用）。
- **保留的 Maven tail 缓存**（被各场景 `maven.sh` 引用为只读 tail）：`nm-native-handback-r137/maven` 16.5 GB，以及 camel-endpoint-r17、message-api-r50、firewall-provider-switch-r240、multi-provider-key-r213、network-lan-services-r216、network-recovery-r218、nm-delegated-lan-r226、nm-owned-services-r297、nm-vm-boot-fix-core-r276、provider-pair-successor-r261 的缓存。
- **影响**：已停放现场的 VM/容器不再可冷核，重验需按各场景脚本重新建场；Agent 的 cargo 构建缓存已清，下次构建需重新下载/编译；E2E 的 Parallels 网关 VM 已删，重跑四网关需先用保留的源 ISO 或用户的 Ubuntu VM 重建。完整父项仍 **5/12**。

## 2026-12-06 R329 typed 命令路径：真实 Main 的受管 ICMP 探测走通；冒用 Main uid 的非 Main 进程被拒

- 发行集 Core `a04b2f5`（`yofc-gw-2-r314`）：`SystemServiceImpl.isPingable` 的周期外网检查经 command-executor → generation-proof（root、capability 全空、NNP）→ icmp-probe（`kura-icmp-probe`、仅 CAP_NET_RAW）实际执行，70 秒内 8 个探测实例全部正常结束，Main 无重启。以 kurad 身份与同等 capability 从 Main 之外直接调用 client：worker 判 `UNAUTHORIZED`，client 得 `ICMP_RESULT_UNAVAILABLE`。非法族参数在 client 本地即 `INVALID_ICMP_TARGET`。[R329](../20261201/typed-command-r329/README.md)
- 未证：探测“可达为 true”（夹具无外网）；journal-export 下载、modem、reboot service 正向路径。VM 停放，完整 **5/12**。

## 2026-12-06 R328 时钟 broker：本版 Core 上真实 NTP 样本走到 broker 与内核调用；OrbStack 来宾拒绝 `clock_settime`

- `yofc-gw-2-r314`（发行集 Core `a04b2f5`，普通模式）：经正式 REST 把 ClockService 设为 `java-ntp` 指向夹具 NTP 服务器（+3 s）→ Kura `Clock update. Offset: 3000` → typed clock broker 启动，进程 **恰为 CAP_SYS_TIME 一个 capability、NNP=1**，写入 intent/prepared-context/commit-intent → 内核 `clock_settime` 返回 EPERM → broker `result.json` 记 `FAILED`/`OS_ERROR`/errno 1 并留调用前后观测 → Kura `Clock sample was not applied; preserve the original broker decision`，系统时钟未变。同机 root 直接调用同样 EPERM：OrbStack 来宾（lxc）不允许改系统时间。[R328](../20261201/clock-broker-r328/README.md)
- 含义：时钟 broker 的请求→最小权限→耐久回执→失败不谎报在本版成立（失败路径）；**正向改时间只能在 Parallels VM 核**（Docker 容器过不了自检、OrbStack 来宾过不了内核）。配置已还原、VM 停放，完整 **5/12**。

## 2026-12-06 R327 本版 Core 的 broker socket 权限矩阵（拒绝路径基线）；时钟 broker 不能在 Docker 容器里核

- 发行集 Core `a04b2f5` 现场：以 nobody 连接现存的 22 个 Kura socket **全部 `Permission denied`**；以 Main 身份（kurad，仅 net_bind_service、NNP）**恰好连通 13 个**（filemove、bind、command-executor、dhcp、firewall-publish/tables、icmp-probe、journal-export、modem-driver/reset、ownership-markers、reboot control、key-service control），对 clock 的三个 chrony/rtc socket、generation-proof、enrollment、enrollment-reader、snapshot-inventory、snapshot-validation control 被拒；探测全程 Main 无重启。只连不发协议，属拒绝路径基线，不是正向功能核证。[R327](../20261201/broker-sockets-r327/README.md)
- 时钟 broker 在该容器每次启动自检 `UNSAFE_ACTOR` 失败、start limit 后 socket 进入 failed：容器 PID 1 的 bounding set 不含 `CAP_SYS_TIME`，属环境限制、fail-closed 正确；**时钟类 broker 的正向核证必须在 OrbStack 来宾 VM 做**。
- R326 的 C 类 broker（icmp/journal/command/modem）在本版至少已具备 socket 层（监听、拒外部 uid、放行 Main）；正向 typed 请求、clock/reboot service、generation-proof 仍是空白格。容器停机，完整 **5/12**。

## 2026-12-06 R326 #3 只读冷核：本版 Core 的 60 个 privileged broker 文件里 44 个自 11 月逐 broker 核证后已改

- 把发行集 Core（`a04b2f5`）里 13 类 broker 的 60 个文件与 `docs` 下全部 JSON 回执的文件摘要逐一比对：**16 个字节相同（核证可按字节沿用）、44 个已改**；共用基座 `kura_clock_broker.py`、`kura_reboot_broker.py`、`kura_reboot_protocol.py`、`kura_journal_export.py` 在每个 broker 目录都改过。[R326](../20261201/parent3-broker-coldread-r326/README.md) · [逐文件表](../20261201/parent3-broker-coldread-r326/evidence/broker-files.tsv)
- 分层：A 可沿用——firewall-publish/tables 与 ownership-markers 的 socket 和实现脚本、command-executor/journal-export 的 socket、clock 四个 socket、reboot socket；B 已改但本版有功能实证（无字节回执）——bind/dhcp（R309–R321）、firewall service（R292）；**C 已改且本版无实证——icmp-probe、journal-export、command-executor、modem-driver、modem-reset、main-generation-proof、clock/reboot service 与共用基座**。
- “完整 privileged broker”在本版未闭合：C 类需重做，B 类需补字节回执或由用户核定按功能实证计入。只读，无状态变化，完整 **5/12**。

## 2026-12-06 R325 六个 sibling 包同 Root 原位换版（同提交后继包）与换版后冷启通过

- 父项 #3/#12。Triton、yofc-runtime、Camel、OPC UA、Cloud、Container 各从同一登记提交以新限定符正式构建后继包（revision 325，`dpkg --compare-versions` 高于已装版本），在 R323/R324 同一容器已装原包的现场停 Kura 后 `dpkg -i` 原位换版：退出 0、新版本 `install ok installed`、audit 空、登记表集合不变、**载荷路径与链接完全相同（仅 JAR 因构建时间戳不同）**、Kura 快照与 Agent 授权原件不变、合法 Main；六包全部换版后冷启（同 Root、machine-id 不变）六个新版本均 installed、启动器无 deferring。**六轮 32 个标签全部通过。**[R325](../20261201/sibling-upgrade-r325/README.md)
- 边界：后继包源码相同，只核包管理路径；未做降级回退、换版中断与包级业务配置连续性。容器停机，R21 常驻，完整 **5/12**。

## 2026-12-06 R324 六个 sibling 包的安装中断（half-configured）、同 Root 冷启时 Core 推迟其 bundle、续配通过

- 父项 #3/#12。承接 R323 同一容器：Triton、yofc-runtime、Camel、OPC UA、Cloud、Container 依次各一轮——干净 purge → 停 Kura、独占登记锁后 `dpkg -i`，postinst 等锁超时返回 1 → `install ok half-configured`（文件在盘且与配置完成后逐一相同、登记表无本包）→ poweroff 后启动同一容器（Root inode/machine-id 不变）仍为 half-configured、Agent READY、Kura 合法 Main，启动器日志 `Debian sibling '<name>' is not configured; deferring its bundles` → 停 Kura `dpkg --configure` 退出 0，登记恢复、载荷相同、合法 Main。**六轮 42 个标签全部通过。**[R324](../20261201/sibling-install-interrupt-r324/README.md)
- 边界：门禁证据到启动器日志与登记表层级，未在 OSGi 运行时逐 bundle 核对；未做 `unpacked`（postinst 前被杀）与换版。容器停机，R21 常驻，完整 **5/12**。

## 2026-12-06 R323 六个 sibling 包的已装态 purge 中断、同 Root 冷续接与保留重装通过

- 父项 #3/#12。R270/R271/R278–R281 登记“未做 dpkg 中断注入”的六个包（Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）在同一台 Debian 13 ARM64 容器（本版发行集六组件 + 各自正式 sibling 包）上依次各做一轮：停 Kura → 独占 sibling 登记锁后只派发一次 `dpkg --purge` → 文件已移除、postrm 等锁超时返回 1（`purge ok half-installed`，登记表与 7 份原件不变，Agent READY）→ 正常 poweroff 后启动同一容器（Root inode/machine-id 不变，半安装态原样）→ `dpkg --purge` 续接退出 0 → 原包 `dpkg -i` 退出 0、载荷逐一相同、合法 Main。**六轮全部通过。**[R323](../20261201/sibling-purge-interrupt-r323/README.md)
- 如实记录：OPC UA 那轮冷启后 `/` 的设备号由 `1048759` 变 `1048761`（inode 与 machine-id 不变，R241 现象），其后两轮恢复；重装把 sibling 追加到登记表末尾（条目集合不变、顺序重排），顺序影响未评估。
- 未做：这些包的安装中断（unpacked/half-configured）与换版。容器停机，R21 常驻，完整 **5/12**。

## 2026-12-06 R322 R315 结论修正：设备晚于 Kura 出现后评审约 2 分钟内自行恢复，不需要重启 Kura

- 在 R315 的同一台复现机 `yofc-gw-2-r314` 上受控复现：开机无 y289 设备 → `UNSUPPORTED: NM bus source unavailable`；relink 后 `INTERNAL` ×8（约 80 s）→ 瞬态 `CONFLICT` → **relink 后 104 s 通过，Kura 全程未重启**（R315 只观察了约 50 s）。另一个 boot 中 relink 紧跟开机，relink 后 4 s 即通过。relink 后重启 Agent 不改变 `INTERNAL`，恢复取决于 Kura 侧配置执行收敛（`NMConfigurationEnforcementHandler` Roll-back 与各接口 `Settings iface` 重处理）。[R322](../20261201/nm-r315-settle-r322/README.md)
- 修正：R315 登记项中“持续被拒、需重启 Kura”不成立；现场规则改为 reboot/relink 后重试评审直到通过（实测 ≤ 2 min）。仍成立的是**可诊断性缺口**：收敛窗口内的 `INTERNAL` 与瞬态 `CONFLICT` 不指向“Kura 仍在处理晚到设备”。
- **待用户核定（#6）**：是否把该可诊断性缺口登记为产品缺陷并做可诊断化；若不登记，#6 可执行矩阵无剩余已知缺陷，可做签收核对。VM 停放，R21 常驻，完整 **5/12**。

## 2026-12-06 R321 R318 缺陷已在分支修复并全新 VM 复验：Agent 持久化导入策略所需的 forwarding 族并启用受托开机 companion 单元

- 产品改动（`kura-management-agent` 分支 `heyoulin-kura`，HEAD `3e34e7a`；**未入 `v2026.12.0-yofc` 标签**）：新增 root 动作 `native-nm-firewall-boot persist-boot-prerequisites`——按 `Image::forwarding_families()` 幂等写 `/etc/sysctl.d/90-yofc-nm-owned-forwarding.conf`（root:root 0644）、`sysctl -p` 并读回、`systemctl enable` 四个 companion 单元并复核；`review` 增加 `bootPrerequisites` 报告；`require_forwarding` 的 FORBIDDEN 带族名/路径/修复提示。设计边界不变：只持久化导入策略已要求的族，不替系统所有者开新能力。[R321](../20261201/nm-forwarding-persist-r321/README.md)
- 全新 VM `yofc-gw-6`（发行集 Core `a04b2f5`/Networking `729c661` + Agent `0.1.0~r321.3e34e7a-1`）重做 R318 流程：commission APPLIED（175/132）、initialize/handover COMMITTED（`4db618eb…`）→ 未准备 boot 被拒 1 次 → prepare-cold 的 review 报告“需要 v4+v6、sysctl.d 无文件、v6 forwarding 现为 0”→ persist（文件 `644 root:root`、SHA `6fcb7d84…`、三单元新 enabled；再次执行 0 变更）→ **受托冷启 `b696a3ff…` REBOUND、拒绝 0、Kura 启动，未做任何手工 sysctl**。
- 同一现场续验：受托 IPv6 分片经 NAT（96/2440 字节、翻译源地址、两片 1448+1000）通过；第二次受托冷启 `3c3f168b…` REBOUND、拒绝 0；DHCP 与 v4/v6 × UDP/TCP 四条 DNS 转发通过（relink 后约 40 s 的首次出查 SERVFAIL 一次，重试通过，原件保留）；双 WAN 回归主用→切备→主用、回滚/拒绝 0。“接管时未启用开机 companion 单元”缺口随之关闭。
- **#6 签收前剩余**：R315（Kura 先于其 NM 设备启动时受托评审被拒且不可诊断）仍待用户核定是否登记为产品缺口；Wi-Fi/modem 外部延期。Agent 修复是否随下一版包/标签发布待用户核定。VM 停放（`yofc-gw-5`/`yofc-gw-6`），R21 仍常驻，完整 **5/12**。

## 2026-12-06 R320 #6 签收就绪核对（只读盘点）

- 按冻结第 6 条逐格映射当前证据：ordinary/recovery、NM/CM/runtime、双族、NAT true/false、多 WAN、DHCP/DNS、VLAN 跨 boot、packet/fragment（v4/v6）、unsupported（拒绝矩阵）、boot/netns 重建后 restore、退役/历史/再接管——均已有发行集实证；Wi-Fi/modem 外部延期。[核对表](../20261201/parent6-readiness-r320.md)
- 签收前尚缺：R318（IPv6 forwarding 未持久化，方向 (a) 已验证、[代码位置与改动清单](../20261201/nm-owned-ipv6nat-boot-r318/fix-plan.md)）、R315（设备晚于 Kura 启动时评审被拒且不可诊断）、接管时启用 companion 单元缺口。三项修复并复验后预计 6/12。
- R318 修复涉及产品有意设计的边界（forwarding 归系统所有者，`require_forwarding` 的 FORBIDDEN 是刻意的），需用户选向后实施。完整 5/12。

## 2026-12-06 R319 R318 修复方向 (a) 实机成立；受托 IPv6 分片经 NAT 转发通过

- R318 现场第二次开机自动复现失败（forwarding v6=0、v4=1）；写入 `/etc/sysctl.d/90-yofc-r319-ipv6-forwarding.conf` 并 `sysctl -p` 后重跑 `kura-management-nm-firewall-boot` → Core 冷启 REBOUND、Kura 启动：forwarding 未持久化是唯一缺口。[R319](../20261201/nm-owned-ipv6nat-recovery-r319/README.md)
- 受托 IPv6 分片：LAN `2001:db8:235::20` → WAN 侧 `2001:db8:235:237::77`，96/2440 字节 UDP 经受托 IPv6 NAT：服务端从翻译地址 `2001:db8:235:237::1` 收到完整数据报，WAN 抓包见两片（1448+1000）且 src 为翻译地址。#6 的“IPv6 受托分片经转发/NAT”格子闭合。
- R318 缺陷仍待用户核定登记与修复方向（(a) 已验证）。VM 停放，完整 5/12。

## 2026-12-06 R318 缺陷候选：含 IPv6 NAT 的受托网关冷启失败（IPv6 forwarding 未持久化）

- 全新 VM `yofc-gw-2`：双 WAN + WAN IPv6 + `firewall.ipv6.nat`，接管链通过（APPLIED 175/132、initialize/handover COMMITTED `cc686627…`）；prepare-cold 后受托冷启 `b672865b…`：`kura-networking-shared-firewall-boot.service` → `FORBIDDEN: requested address family forwarding is not enabled by the system owner` → `kura-management-nm-firewall-boot` CONFLICT（shared declarations differ from the original baseline）→ Core 冷启 `CONFLICT: Core cold boot requires original firewall restore and rebind`，Kura inactive。[R318](../20261201/nm-owned-ipv6nat-boot-r318/README.md)
- 根因：IPv6 NAT 需要 `net.ipv6.conf.all.forwarding=1`，普通模式由 Kura 运行时写入；受托接管时为 1 所以接管/评审通过，但无任何环节持久化，冷启后为 0。R317/R309 不受影响（v4 forwarding 开机即为 1）。门禁 fail-closed 正确。
- **待用户核定（#3/#6/#12）**：是否登记为产品缺口并选修复方向——(a) prepare-cold/接管提交时持久化导入策略所需的 forwarding 族（sysctl.d）并在评审时拒绝不能持久化的策略；(b) 共享基线发布在 forwarding 缺失时给可诊断拒绝并阻止 prepare-cold。
- VM 停放于冷启失败态（恢复：开机后置 ipv6 forwarding=1 并写入 sysctl.d，再跑 firewall-boot/Core 门禁；本轮未尝试，保留复现）。完整 5/12。

## 2026-12-06 R317 受托双 WAN：全新 VM 完成接管并跨受托冷启，主用 → 切备 → 主用恢复通过

- `yofc-gw-1`（原 gw-1 改名 `yofc-gw-1-r305`）按 R297 链首装，夹具加第二上游 VLAN 239，baseline 加 `y289wan2` 与两条 NAT：commission APPLIED（172/129）→ initialize COMMITTED → handover COMMITTED（`f15be64e…`）→ 未准备 boot 拒绝 1 次 → prepare-cold 后受托冷启 REBOUND、拒绝 0、五 profile activated。[R317](../20261201/nm-owned-dualwan-fresh-r317/README.md)
- 受托双 WAN 数据面：主用回显（`198.51.100.1`）→ `ip link set y289wan down` 后切备（`198.51.100.65`，回滚/拒绝 0）→ 主用 up 后回主用；NAT masquerade 各 2、forward 链含 wan2 规则。#6 的“多 WAN NAT 其他组合（两对矩阵与切备）”格子闭合。
- 未覆盖：受托 IPv6 分片经转发/NAT（baseline 无 v6 NAT）；R277b 的 CONFLICT（R316）待核定。VM 停放，完整 5/12。

## 2026-12-06 R316 R277b 复评：`UNSUPPORTED` → `CONFLICT`，与 IPv6 NAT / 第二 WAN / NAT 无关

- R277b 开机 → relinks → 重启 Kura（GWT 302、DHCP/named active、三 profile）→ 评审 `CONFLICT: native writer broker review`；依次清空 `firewall.ipv6.nat`、停用 `y277wan2`、清空 `firewall.nat` 均 `CONFLICT`；已用原请求体还原（两族 NAT 各 2、三 profile），VM 停放。[R316](../20261201/nm-owned-dualwan-r316/README.md)
- R315 的夹具规则对该现场有效（不再 UNSUPPORTED）；CONFLICT 的剩余变量是 R277b 的原位升级与多次改动历史。
- 下一步（R317）：全新 VM 按 R297 链首装 → REST 配双 WAN + DHCP/DNS LAN → 按 R315 规则评审 → 接管链 → 受托双 WAN 主备与 IPv6 分片；通过则把 R277b 的 CONFLICT 登记为“原位升级/多次改配置现场不可受托接管”（#3/#6，待核定）。完整 5/12。

## 2026-12-06 R315 根因：Kura 先于其 NM 设备启动 → 受托评审被拒；设备齐全后重启 Kura 恢复

- 同一台 VM（R314 `yofc-gw-2`）可逆复现：reboot 后 `UNSUPPORTED`；relink、kura-dhcp/named/upstream 恢复后 `INTERNAL: native writer broker review`（6 次）；`systemctl restart kura` 后通过。R312（已登记）同样 reboot 前通过、reboot 后 `UNSUPPORTED`。[R315](../20261201/nm-takeover-rootcause-r315/README.md)
- 解释全部历史：被拒（R303 R277b、R305 gw-1、R306/307 gw-2/3、R310 gw-4）均在 reboot/relink 后未重启 Kura；通过（R292/R297/R304/R309/R311/R312/R314）Kura 均在设备存在后启动。
- **待用户核定（#3/#6）**：是否登记为产品缺口——“Kura 启动时 NM 设备尚不存在（现网：USB/热插拔网卡、晚于 Kura 的 VLAN 父口）则受托接管评审持续被拒，拒绝码 `UNSUPPORTED: registered Kura handover source unavailable` / `INTERNAL: native writer broker review` 不可诊断；重启 Kura 恢复”。
- 夹具规则（立即生效）：每次 reboot/relink 后必须 `systemctl restart kura`（等 GWT 302 与 kura-dhcp/named active）再做受托评审。
- 下一步：R277b（双 WAN）开机 → relinks → 重启 Kura → 评审 → 走 R297 接管链 → 受托双 WAN 主备与 IPv6 转发分片。R314 VM 运行中，完整 5/12。

## 2026-12-06 R314 顺序对照：gw-* 顺序仍通过；前置顺序与配置形态排除

- 全新 VM `yofc-gw-2`（原 gw-2 改名 `yofc-gw-2-r307`）按 gw-* 顺序：lan-fixture → 网络配置 → baseline-history → 再补 observer（含 installed.py）与 writer root → 评审通过；追加 LAN 同口 IPv6+DHCP+NAT（PUT 200）、NM 去 dns/rc-manager 后复评仍通过。[R314](../20261201/nm-order-control-r314/README.md)
- 已排除：安装路径、运行时长（短）、远程开关、中心登记、前置顺序、配置形态、NM dns/rc-manager。gw-* 现场仍 `UNSUPPORTED`；剩余差异为 E2E 网关登记后长时间运行（数小时～一天、与中心断连）与多次配置改动的历史。
- 下一步：R314 VM 保持运行，30–60 分钟后复评（“登记后随时间翻转”假设）；不变则在 gw-4-r310 上对比 agent 侧状态（admin 目录、enrollment、remote 历史）与 R312/R314 的差异。完整 5/12。

## 2026-12-06 R312 决定性对照：完成中心登记后评审仍通过（登记排除）

- 全新 VM（临时名 `yofc-gw-4`）R297 链首装+前置 → 评审通过；启动全新中心 `yofc-r312`（E2E_ROOT `root-run3`），E2E `05-gateway-enroll` 方案 A 登记成功（Identity accepted locally，remote CONNECTED）→ 复评仍通过。[R312](../20261201/nm-enroll-control-r312/README.md)
- 至此排除：安装路径、运行时长、远程开关、中心登记。剩余差异：前置先后顺序——被拒现场都是 Kura 带网络配置运行后才补 `/etc/kura-startup`、观察包与 writer root；最可疑 writer root 在网络配置之前 provision。R313 顺序对照误先跑了标准链（已停放），未得结论。
- 夹具：GWT 口令在 `fixture-password`（`GWT_ADMIN_PASSWORD_FILE`）；`enroll-gwt.mjs` 25 s 等待过短（本地副本 180 s）；中心需新 compose 项目/PG 并跳过占用预检（本地副本）；R300 的 pki/gw 旧登记产物按 noclobber 挪开。
- 改名保留现场：`yofc-gw-4-r310`（原 gw-4）、`yofc-gw-3-r308`（原 gw-3）。VM 与中心容器已停，完整 5/12。

## 2026-12-06 R311 对照二：Kura 空跑约 6 分钟后 R309 链仍通过；剩余差异指向中心登记

- E2E 安装脚本与 `vm-install.sh` 实质相同（diff 只差 initialization.id 路径），安装路径排除。新建 `yofc-nm-time-r311-20261206`，首装后让 Kura 空跑 00:35→00:41，再跑 R309 链：评审 `UNMANAGED` → FENCED → nativeApply APPLIED（163/120）→ initialize COMMITTED（`086c1e0b…`），运行时长排除。[R311](../20261201/nm-time-control-r311/README.md)
- 剩余差异：E2E 网关完成了中心登记（`05-gateway-enroll`：CSR → 中心签发 → 导入客户端证书 → Identity accepted locally）与绑定；远程开关本身已排除（R310），登记后的身份材料未变。
- 下一步（决定性对照）：同款全新 VM 先评审（应过）→ 启动 `yofc-r300` 中心 → 对它执行 `05-gateway-enroll` → 复评；翻转即登记产品缺口“完成中心登记的网关无法被受托接管”。
- R311 VM 停放于接管中间态（FENCED、已 initialize、未 handover、无 lease），完整 5/12。

## 2026-12-06 R310 差异核对：远程开关排除；gw-4 复现；gw-3 因 R308 诊断后 Agent 启动被拒

- gw-4（E2E 安装、本版发行集）以 R309 等价配置（VLAN LAN+WAN、观察包覆盖全部接口、writer root 供给）复现 `UNSUPPORTED`；`remote.set-enabled false` 后仍 `UNSUPPORTED`（仍 bound）；重启观察包/writer socket 不变（观察包重装一项因 deb 路径写错未执行，待补）。[R310](../20261201/nm-takeover-diff-r310/README.md)
- gw-3：R308 诊断桥装/恢复后，Agent `ExecStartPre` 拒绝启动 `Kura peer authority differs from its original Root proof`（fail-closed，auto-restart）；该现场需按原迁移路径修复或作后果现场保留。
- 下一步：在 E2E 网关上补 `vm-install.sh` 的授权步骤（停 Kura/Agent → authorize-kura-peer / enrollment-reader 原迁移路径）看评审是否翻转，或反向在 R309 同款 VM 用 E2E 安装；定位后回到受托双 WAN。VM 停放，完整 5/12。

## 2026-12-06 R297 原脚本链在本版发行集的全新 VM 上完整通过（受托接管 → COMMITTED → 受托冷启 REBOUND）

- 新建 `yofc-nm-replay-r309-20261206`，R297 控制脚本原样（只改场景名），同一组发行包：commission 评审 `UNMANAGED` → FENCED → nativeApply APPLIED（163 条规则、120 条替换）→ initialize COMMITTED；handover seal→prepare→verify→stop（LAN 监听者 PID 保持）→publish→start→complete→**activate COMMITTED**；未准备 boot 被门禁拒绝 1 次；prepare-cold 后真实 boot REBOUND、拒绝 0；DHCP 租约与 v4/v6 × UDP/TCP DNS 报文通过。[R309](../20261201/nm-owned-replay-r309/README.md)
- 结论：**发行集的受托接管链可用**；R303–R308 在 gw-1/2/3、R277b 上的稳态 `UNSUPPORTED` 是安装路径/场景差异。待核对项：E2E 安装 vs `vm-install.sh`（含 authorize-kura-peer/enrollment-reader/remote-switch）、observer 与 writer root 事后补装 vs `companion-install`（`installed.py` 配对核对）、远程开关 enabled/bound vs disabled。
- 下一步：在 gw-3 上按 R309 顺序补做差异项（先关/解绑远程开关，再按 `companion-install` 重装观察包），逐项复核评审；定位后回到受托双 WAN（R277b）。VM 停放，完整 5/12。

## 2026-12-06 R308 诊断桥被 Agent 配对守卫拒绝；#6 接管需核定方向

- 在 `kura-networking 729c661` 分离工作树给 `ManagementBridge` 的 `UNSUPPORTED` 出口加告警，单 bundle 构建（jar `f7e7ebcc…`），装到 gw-3 并同步 `java-bridge.json`：Kura/桥正常启动，但 `handover review` → `INTERNAL`（Agent 拒绝配对身份不符的桥），无 `R308-DIAG` 行；原桥（`55d18528…`）已恢复，评审回到 `UNSUPPORTED`。改动未入仓。[R308](../20261201/nm-bridge-diag-r308/README.md)
- **待用户核定 #6 方向**（三选一）：(a) 新建 VM 严格按 R297 原脚本链重做对照；(b) 给 Agent 加调试日志的本地诊断构建（走 R231 保留换版路径替换 Agent）；(c) 先把“发行集网关上受托接管评审稳态 `UNSUPPORTED`”登记为产品缺口，转去推进 #1/#3/#4/#7/#8/#9 的剩余格子。
- 在核定前可继续：#3 其余 provider/launcher、#7 GUI 故障恢复、#8 旧实例形态、#9 旧防火墙 v1 原 Root。gw-1/2/3 停放，R21 仍唯一运行 VM，完整 5/12。

## 2026-12-06 R307 接管评审的通过是瞬态：稳态下三台发行集网关均 `UNSUPPORTED`（未闭合）

- gw-2 重启重建 veth 后评审回到 `UNSUPPORTED`（`y306eth` 经 REST 移除不生效）；gw-3 全新首装、一次 PUT 到 R306 的通过态配置，评审 `UNSUPPORTED`，重 PUT 后 2/5/10/20/30/60 s 七次相同。[R307](../20261201/nm-takeover-transient-r307/README.md)
- R306 的两条准入是必要条件而非充分条件；gw-2 当时的通过只能是补 WAN 后的时间窗口或中间状态。
- 以太网型 profile（gw-1 的 eth0、gw-2 的 y306eth）一旦被 Kura 持有，经 REST 移除均“接受但未应用”。
- 下一步：按 R297 原脚本顺序（vm-install → companion-install → lan-fixture → stock-resolver → await-model → baseline-history → commission）新建 VM 重做对照，通过后再逐项去掉差异；或对比 R297 的 review.raw 与现在的拒绝来源。三台 VM 停放，完整 5/12。

## 2026-12-05 R306 接管评审两条准入与以太网型 profile 的 `CONFLICT`（修正 R305）

- `yofc-gw-2`（全新首装、本版发行集）：观察包列出全部 Kura 所属接口 + Kura 配置含 WAN（VLAN LAN 1306 + VLAN WAN 1307）时 `review` 通过；观察包缺任一 Kura 接口、或只有 LAN 无 WAN → `UNSUPPORTED`。R305 的“以太网型即 UNSUPPORTED”读法撤回（当时观察包缺 eth0）。[R306](../20261201/nm-takeover-review-r306/README.md)
- 通过态上追加普通以太网 LAN（观察包完整）→ 稳定 `CONFLICT: native writer broker review`（30 s 内三次相同）；R277b（以太网 + 双 WAN、观察包完整）为 `UNSUPPORTED`。两者共同指向：受托管接管的原生评审不支持以太网型 Kura profile，失败子因不同，待定位。
- gw-1 上 eth0 一旦被 Kura 持有，经 REST 退出不生效（PUT 200、读回不变）。
- 下一步：在 gw-2 通过态（先移除 `y306eth`，不可移除则用 gw-3）走完 commissioning → handover → 受托冷启；定位以太网型的两个子因，确认后登记产品缺口。两 VM 停放，完整 5/12。

## 2026-12-05 R305 接管评审触发条件收敛：Kura 持有以太网型 profile 即 `UNSUPPORTED`

- `yofc-gw-1`（R304 前置态评审通过）加 `y304lan` 夹具并经 REST 让 Kura 持有接口后评审转 `UNSUPPORTED`；二分：仅 eth0 WAN、LAN 四步（v4 / +DHCP / +IPv6 / +开放端口）、观察包接口三取值、稳定 45 s 后——全部 `UNSUPPORTED`。[R305](../20261201/nm-owned-ethernet-r305/README.md)
- 对照：通过的 R292/R297 全为 VLAN 型 Kura profile；被拒的 R277b/gw-1 全为 `802-3-ethernet`。被拒路径与 Core 桥 `kura.firewall.origin` 的 `UnsupportedOperationException → UNSUPPORTED` 一致。
- 未完成：把 LAN 改 VLAN 的 PUT 200 但 Kura 未应用（读回不变）。下一步用新接口名建 VLAN-only LAN、不让 Kura 持有 eth0 做正面通过；若通过则登记产品缺口“真实以太网口的 Kura 配置无法被受托接管”。
- `yofc-gw-1` 现持有 eth0（WAN）与 y304lan（LAN/DHCP/DNS），普通模式，接管未开始；已停放。完整 5/12。

## 2026-12-05 R304 `handover review UNSUPPORTED` 定位：前置是必要条件，升级假设撤回

- 对照一（R300 的 `yofc-gw-1`，全新首装同版发行集、单 WAN）：原样 `UNSUPPORTED`；补齐普通 profile 参数 + 观察包 + writer root 供给后 `review` 返回 result（`UNMANAGED`）。[R304](../20261201/nm-takeover-review-r304/README.md)
- 对照二（R277b 来宾侧）：桥、`ConfigurationRevisionService`、`NetworkWriterStateService` 全部 Active 且被桥使用；无 `kura.configuration.external.pids`；防火墙持久化属性合法；Kura 日志无错误。
- 对照三（R277b 策略）：清空 `firewall.ipv6.nat`、再停用 `y277wan2` 两族，`review` 仍 `UNSUPPORTED`；已用原请求体还原（两族 MASQUERADE 各 2、三 profile activated）。
- 结论：R303 的“原位升级 Core”假设**不成立**；R277b 被拒原因待定（升级历史 / 场景形态 / 旧 Core 写的 legacy 规则文件）。下一步：在 `yofc-gw-1`（前置已齐）走完 R297 的单 WAN 接管链，再做“全新首装同配置”的 R277 对照。
- 披露：`yofc-gw-1` 因此被改动（jvm 参数、观察包、writer root），不再是纯首装态；一条命令误落默认机器 `yofc-wires-r1-20261201`（只读），已停回。两 VM 停放，完整 5/12。

## 2026-12-05 R303 双 WAN 双栈网关受托接管在评审处被拒（未闭合）

- R277b（本版发行集）上完成接管前置：经正式 REST 给 `y277lan` 启用 DHCP/DNS（`kura-dhcp`、named active）；`/etc/kura-startup/nm-owner.jvm.args` 普通 profile 参数并重启 Kura；观察包 `0.1.0~r289.017f799-1` 安装；`provision-nm-writer-root` 通过。[R303](../20261201/nm-owned-dualwan-takeover-r303/README.md)
- `handover review` → `UNSUPPORTED`，agent 日志 `registered Kura handover source unavailable`（Core 桥对 `kura.network.roles` 回 UNSUPPORTED：桥侧只有 `ConfigurationRevisionService` 未绑定或 PID 被外部 owner 持有两种来源）；真实 reboot 后相同；`network.nm.inspect` 与 `agent.status` 正常，kura-peer `APPLIED/READY`。同版发行集**全新首装**的 R297/R300 同一评审通过 → 差异指向原位升级后的 Core（缺陷候选，#3/#12）。接管未开始，无 UNKNOWN。
- `authorize-kura-peer` 重授权被围栏拒绝（`Existing control-group authority requires its original migration`），该次尝试曾短暂停掉两服务，已恢复。
- 下一步：取 Core 侧原因（桥 `revisions` 引用 / `ConfigurationRevisionService` 注册 / 日志），并与全新首装的普通模式网关做同一 `review` 对照；通过后再继续受托双 WAN 与 IPv6 转发分片。VM 停放（普通模式，LAN 带 DHCP/DNS），完整 5/12。

## 2026-12-05 R302 双 WAN 双栈网关同 Root 升到本版发行集（接管前置）

- R277b 现场（Core `cc8b30d`、Networking `9ef768b`、agent `9f54d9e`，双 WAN、`firewall.ipv6.nat` 两族 MASQUERADE）升到 `v2026.12.0-yofc` 的 Core `a04b2f5` / Networking `729c661` / Agent `017f799`（deb SHA-256 与发行清单一致），同 Root、同配置、同快照。[R302](../20261201/nm-dualwan-release-r302/README.md)
- 三条产品围栏按原样触发并满足：同批 `dpkg -i` 中 Core preinst 拒绝（Networking 未 settled）→ 单独装 Core 通过；Agent preinst 要求显式停原 agent；保留换版还要求停 Kura 并经 `prepare-material-kura-source-update` 维护号 → dpkg → `source-update-status` APPLIED。
- 升级后：主用 WAN 两族回显、主用口二层撤销后两族经备用口（对端实见 wan2 地址、wan1 零包、Kura 回滚 0）、主用恢复后两族再经 wan1；真实 reboot `e1a3aa69…` 启动器基线先于链路（34 处 kura 链、两族 MASQUERADE、forwarding 1/1）、三 profile 原 UUID 激活、拒绝 0、主用两族回显通过。VM 停放，完整 5/12。
- 夹具：探测路由只写内核（写 NM profile 会被 `NMConfigurationEnforcementHandler` 回滚）；`packets.py check` 须在根命名空间运行。下一单元：在该现场做受托接管（commissioning/stage/startup 按 `y277lan/y277wan1/y277wan2` 改写），验受托双 WAN 与 IPv6 转发分片。

## 2026-12-05 R301 受托 IPv6 WAN 与受托 IPv6 分片：writer 正式事务通过，转发受冻结策略限制

- 沿 R297 受托现场（不新建 VM）：`network.nm.writer.execute` source→prepare→apply→confirm→archive，事务 `c01eaf01…` COMMITTED，`y289wan` ipv6 `disabled→manual 2001:db8:237::1/64`，v4 `198.51.100.1/24` 与 NAT 矩阵不变；回执与 `nm/nat-confirmed.json` 指向本事务。首个实机 IPv6 typed edit。[R301](../20261201/nm-owned-ipv6-r301/README.md)
- 受托 IPv6 分片（INPUT）：LAN v6 客户端 2440 字节 EDNS0 DNS 以两片（`offset 0 more=1 len 1448` / `offset 1448 more=0 len 1000`）到达网关、重组后 named 转发上游（上游实见 4 条查询）并正确应答；编辑后冷启 `4cdc4e73…` 复验通过，`service-packets.sh` 通过；第二次冷启 `60491e5e…` REBOUND、拒绝 0。
- **边界实证（改变下一步）**：LAN→WAN IPv6 在系统转发 0/1 两种状态下均被冻结策略丢弃（`ip6 filter forward-kura` 仅 11 条 icmpv6 accept、无 LAN→WAN accept，计数 0→1）；Core `PUT firewall.ipv6.nat` → HTTP 500 `UNSUPPORTED: explicit firewall transaction required`，revision 1 / sourceDigest 不变；Core 确认视图 `y289wan ip6.status` 仍 `Disabled`，接管时确认模板不因 writer 编辑改写。IPv6 转发/NAT 规则属于接管时冻结的防火墙策略，本场景接管前未配置 `firewall.ipv6.nat`。**受托 IPv6 转发 / 多 WAN 的正面实证须从带 `firewall.ipv6.nat` 与双 WAN 的策略（R277b 现场）重新接管。**
- 披露：writer 脚本在 apply 后因 `nmcli` 冒号转义断言失败（rc=1），事务在 WAIT_CONFIRM 约 30 s 后用 prepare 回执的 token 单独 confirm/archive（窗口内，未回滚）；第一次编辑后冷启的 cold-observe 因日志重名未执行，补做第二次冷启；`vm.sh` 初稿两次不带 `-m` 的 `orbctl run` 误启了默认机器 `yofc-wires-r1-20261201`（仅 hostname/uptime/is-active），已停回。VM 停放，完整 5/12。

## 2026-12-05 R300 正式发布标签 v2026.12.0-yofc：四机复验通过，#12 本版签收（完整 5/12）

- 用户核定标签名 `v2026.12.0-yofc`。先以与发布完全相同的一组制品重跑四机终验：Networking 换为含 R297 修复的 `729c661`（Core `a04b2f5`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`、中心镜像 `fd1f9063` 不变）——12 步 12 OK、4/4 online + kuraAvailable、0 条错误日志，四份安装回执与六组件摘要一致、中心镜像配对、四个独立 CSR/证书/绑定核对（OrbStack ×4 + compose 中心，gw-1 登记经 ssh 转发）。[R300](../20261201/release-tag-r300/README.md)
- 七仓各建附注 tag `v2026.12.0-yofc` 并推送 fork、逐一 `ls-remote` 回读：kura `a04b2f5`、kura-networking `729c661`、kura-management-agent `017f799`（HEAD `757e120` 为发布后修复、未打包，不在本版）、kura-management-ui `e03c807`、kura-deployment `a893fa5`、kura-wires `36b6aff`、kura-management-console `fd1f9063`（与运行镜像配对；其后 110 个提交只改 docs/ 与 packaging/，镜像输入 0 变化）。六份 deb SHA-256 重算一致。发行记录 `docs/releases/v2026.12.0-yofc/`。
- **#12 按本版范围签收**（[逐条件核对](../20261201/parent12-signoff-r300.md)）：新源码四机复验 + 正式 VM 安装链（R274/R277）+ 组件生命周期原数据（R270/R271、R278–R281、R296）+ 全盘冷读（R293）+ 正式标签。累计 **5/12**（#2、#5、#10、#11、#12）。
- 登记：Parallels 第四台未执行；七个已实证 sibling 未打标签；Agent `757e120` 待下一版打包。四台来宾与 `yofc-r300-*` 容器已停放。

## 2026-12-05 R298 续：受托冷启后策略等价核定

- 第五次受托冷启后六张表与接管前基线相同，163 条规则 = 120 已确认 + 43 夹具，34 条 kura 链，1 条 `postrouting-kura` masquerade；开机恢复的是已确认导入模型，`yofc-t-` 标记与 `inet yofc_nm` 不跨 boot（confirmed edit 后才出现），记为模型说明而非缺陷。R290 登记项 3 关闭。完整 4/12。[R298](../20261201/nm-owned-fragments-r298/README.md)

## 2026-12-05 R298 受托网关分片 UDP 经 NAT 通过

- R297 受托现场第四次冷启（`47adcf50…`，REBOUND、拒绝 0、DHCP/DNS 约 10 s 恢复）：96 与 2440 字节 UDP 自 LAN `192.0.2.10` 至 WAN `198.51.100.20`，WAN 侧抓包见两片（`src=198.51.100.1`，offset 0/1480，同一 id），服务端从翻译地址收到完整数据报并回送一致。
- 边界：veth 命名空间内 `/proc/net/snmp` 不维护分片计数，证明以抓包与重组为准；IPv6 分片受托模式未覆盖。VM 停放，完整 4/12。[R298](../20261201/nm-owned-fragments-r298/README.md)

## 2026-12-05 R297 续：受托 DHCP/DNS 恢复时延 63 s → 10 s

- 根因：受托更新线程持有 provider 锁时 stop() 监视器，而正等待同一把锁的监视器 tick 让 `awaitTermination` 等满 60 s。kura-networking `729c661`：监视器不再 stop/start，接收确认配置后在各自线程重算（`reconcileSoon`/`refreshSoon`）。
- 实机（第三次受托冷启）：Main 启动 → 29 ms 完成更新 → 约 10 s `kura-dhcp` active；`service-packets.sh` 再次通过（租约 `192.0.2.115`，v4/v6 UDP/TCP DNS）。夹具：OrbStack 的 resolv.conf 软链每次 boot 重建，须每次 boot 重新 pin。完整 4/12。[R297](../20261201/nm-owned-services-r297/README.md)

## 2026-12-05 R297 受托 DHCP/DNS 归 Core（方案 A）修复并实机通过

- 用户核定方案 A。kura-networking `12194cb→c825c8c→39c4b0c`：受托模式 `NMConfigurationServiceImpl.update()` 改走专用路径，按 `ConfigurationRevisionService.readExternalConfirmedConfiguration()` 的 Agent 确认配置只恢复 DHCP/DNS 服务，NM/防火墙写入与网络变更事件保持拒绝；确认配置不可读时不动服务、由监视器 tick 重试。正式回归 2293 项 0 失败。
- 实机（当前候选 + 修复包，受托冷启 `a9dd4a53…`）：接管跨 LAN 监听者 PID 保持；冷启后 `kura-dhcp` 完整模型恢复、named Kura 配置监听，DHCP 租约 `192.0.2.114`、v4/v6 UDP/TCP DNS 经 named 转发到夹具上游通过。R292 续二缺陷候选关闭；#6 的 DHCP/DNS 受托组合与受托报文格子闭合。
- 夹具教训：Config Admin 在受托模式只是镜像（第一次尝试读它得到空模型并停掉服务，实机才暴露）；OrbStack 的 `/etc/resolv.conf` 是只读软链，需换成可写文件才能让 NM 提交夹具上游；`udhcpc -s` 脚本须可执行；上游查询按时间戳过滤。服务恢复约 63 s 登记为观察项。完整 4/12。[R297](../20261201/nm-owned-services-r297/README.md)

## 2026-12-05 R296 Artemis 现代包生命周期通过

- kura-artemis `29af8b9`（HEAD 正式包）+ 当前六组件在新 OrbStack 来宾首装；正式 REST 配置 BrokerInstance 起回环双向 TLS MQTT（28983）：无客户端证书/错口令被拒，QoS 1 RETAIN 发布与订阅读回一致。
- 已装态 `dpkg --purge`、包缺席 PID 1 冷启：`siblings/artemis` 消失、无监听、Main 合法；原包保留重装：10 文件逐一相同、REST 读回原配置、服务端叶子证书与 retained 载荷与 seed 相同、四份快照逐字节不变。
- 夹具：`/etc/kura` 为 0700 root，Main 读不到其下 PKCS12，复制到 `/usr/local/share/yofc-r296-artemis`（root:kurad）后经 REST 修正路径（R40 教训）。VM 停放，完整 4/12。[R296](../20261201/artemis-retention-r296/README.md)

## 2026-12-05 R295 #6 拒绝矩阵：7 类提案零副作用

受托网关（R292 现场，第四次受托 boot REBOUND）经 `network.nm.writer.execute`：NAT 矩阵不符、未知接口 → `FORBIDDEN`；未审阅确认窗口、畸形地址 → `INVALID_ARGUMENT`；过期来源摘要、对未知事务 confirm/apply → `CONFLICT`。前后 NM 检查点 `ao 0`、nft 代次 3、`203.0.113.3/24`、无事务槽。VM 停放，完整 4/12。[R295](../20261201/nm-refusal-matrix-r295/README.md)

## 2026-12-06 续接入口（截至 R320，完整 5/12：#2、#5、#10、#11、#12）

**本日闭合**：R304 定位 review UNSUPPORTED（前置必要、升级假设撤回）；R303 接管前置落地但评审被拒（见下）；#12 发行集在双 WAN 双栈网关同 Root 升级与跨 boot（R302，接管前置）；#6 受托 IPv6 WAN（writer 事务）与受托 IPv6 分片 INPUT 路径（R301）；#12 本版签收（R300 四机复验 + 正式标签 `v2026.12.0-yofc`）；#5 完整接管链（R291 Core 修复 → R292 OrbStack 整链 → 签收）；#6 的 DHCP/DNS 受托组合与受托报文（R297，用户方案 A，kura-networking `12194cb→729c661`，冷启后约 10 s 恢复）、拒绝矩阵（R295）、受托分片与策略等价（R298）；#12 的四机终验（R294，OrbStack ×4）与全盘冷读（R293）；#3 Artemis 现代生命周期（R296）。全部已提交并推送（kura `a04b2f5`、kura-networking `729c661`、kura-management-agent `757e120`、console `2d540d08`）。

**待用户核定**：(1) **R318 修复方向**（(a) 接管提交时持久化 forwarding 族并启用 companion 单元——已实机验证、代码位置见 fix-plan；(b) 仅提前拒绝；(a)+(b) 为建议）→ 选定后实施 agent 侧修复、出 deb、新 VM 复验；(2) R315 是否登记缺口；(3) 七个 sibling 是否补打 `v2026.12.0-yofc`；(4) Agent `757e120` 何时出下一版包。#6 的可执行矩阵已基本闭合（[R320 核对表](../20261201/parent6-readiness-r320.md)），上述两项缺陷处置后可签收（预计 6/12）。

**无需核定可继续**：#6 多 WAN 受托组合（把 R277 双 WAN 夹具并入 R297 受托链，含 NAT 矩阵两对与切备）；#6 受托 IPv6 转发与多 WAN：#6 受托接管：#6 受托接管：R309 已证发行集链可用；#6 其余矩阵：Wi-Fi/modem/unsupported 组合（无硬件，留待原矩阵）；受托 VLAN 跨 boot/命名空间重建；DHCP/DNS 其他恢复组合；#3 其余 provider/launcher；#1 其余 provider 重包；#7 GUI 故障恢复；#8 旧实例；#9 旧防火墙 v1 原 Root。夹具规则：每次 reboot/relink 后先重启 Kura 再评审，定位后回到受托双 WAN（R277b）；同时核对“网络 PUT 接受但未应用”的写路径语义（#3/#4）；R277b 开机后 `relinks.sh`（DHCP/named 随 y277lan 回来）+ `r302-fixture-routes.sh`，接管后验双 WAN 主用/切备与 IPv6 分片过受托转发（R301 已证本 R297 场景的冻结策略无 v6 转发，不能在此补）；#3 其余 provider/launcher；#1 其余 provider 重包；#7 GUI 故障恢复；#8 旧实例；#9 旧防火墙 v1 原 Root。外部延期不变。

**现场**：R21 唯一常驻 VM；R314 `yofc-gw-2-r314` 停放；R312 `yofc-gw-4-r312` 停放；R317 `yofc-gw-1` 停放（受托 COMMITTED `f15be64e…`）；R318/R319 `yofc-gw-2` 停放（受托 COMMITTED `cc686627…`，已持久化 IPv6 forwarding，冷启可恢复）；改名 `yofc-gw-1-r305`（原 gw-1）。改名：`yofc-gw-2-r307`（原 gw-2）。R312：`yofc-gw-4`（新 VM，已登记中心 yofc-r312，评审通过，接管未开始）；R313：`yofc-gw-3`（标准顺序至 configure-lan）；改名 `yofc-gw-4-r310`、`yofc-gw-3-r308`；中心 `yofc-r312-*` 容器已停。R311：`yofc-nm-time-r311-20261206`（接管中间态 FENCED/initialize COMMITTED `086c1e0b…`，未 handover；开机后 relink + resolver-fixture，继续从 handover 起）。R309：`yofc-nm-replay-r309-20261206`（受托 COMMITTED `11355a00…`，开机后 relink + resolver-fixture）；gw-1/2 停放（R304–R307 状态）；gw-3 停放且 Agent 启动被拒（R308 后果）；gw-4 停放（远程开关已关，Kura 持有 y310vlan/y310wan）。停放：R290（退役现场）、R292（受托 COMMITTED `e4817249…`，Core `a04b2f5`）、R297（受托 COMMITTED `d5499e1f…`，Networking `729c661`；R301 后 WAN 带 IPv6 `2001:db8:237::1/64`（writer 事务 `c01eaf01…`），开机后须 relink + 重 pin resolv.conf + 补 `r297-v6` 到 `2001:db8:237::1` 路由）、R296 Artemis、R304 的 `yofc-gw-1`（本版发行集、单 WAN、普通模式；已带普通 profile 参数、观察包、空 writer root，非纯首装态）、R303 的 R277b（本版发行集，双 WAN 双栈，普通模式；LAN 带 DHCP/DNS，观察包已装，writer root 已供给，Kura 以普通 profile 参数启动，接管未开始）R300 四机终验的 4 台 OrbStack 网关 `yofc-gw-1..4` + 中心 `yofc-r300` 容器/卷（`yofc-r294` 容器/卷保留）、Parallels 克隆 `YOFC E2E ARM64 R294 20261205`。宿主注意：企业路由覆盖 OrbStack 网段，宿主直达来宾需 `ssh <gw>@orb -L` 转发或管理员加路由；OrbStack 的 resolv.conf 每次 boot 重建软链。

## 2026-12-05 R294 续：当前候选四机终验通过（4/4 online + kuraAvailable）

- 以当前候选（Core `a04b2f5`、Networking `9ef768b`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`、中心镜像 `fd1f9063`）完成四网关部署与终验：12 步 12 OK，4/4 `online=True` 且 `kuraAvailable=True`；四个独立 CSR/证书/绑定回执、六组件安装回执、中心运行镜像与源码均核对一致。
- 环境说明：第四台改 OrbStack 来宾（用户已核定可接受；Parallels 无“干净且带 Tools”的基线：R285 克隆无 Tools，新 APFS 克隆的快照已装 Kura）；宿主到 OrbStack 网段被企业路由覆盖，登记经 `ssh <gw>@orb` 转发。
- 观察（#7，夹具）：三台首次浏览器访问登录表单未渲染，服务端在首轮期间 0 条请求（Console 已激活）——浏览器导航未连到来宾，重试通过；脚本改为等待表单最多 180 s。非产品缺陷。
- 四台 VM、中心与 PostgreSQL 容器停放保留；R21 运行。完整 4/12。[R294](../20261201/four-gateway-r294/README.md)

## 2026-12-05 R294 四机终验开跑：中心与首台网关安装通过，登记被宿主路由阻断

- 以当前候选（Core `a04b2f5`、Networking `9ef768b`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`、中心镜像 `fd1f9063`）跑 `00-run-all.sh`：01 核对、02 证书、03 中心、04 `yofc-gw-1` 六组件安装均 OK；05 登记 `GWT TLS connection timed out`。
- 归因：宿主路由把 `192.168.0.0/16` 指向企业网关 `172.20.1.1`，OrbStack 网段 `192.168.139.0/24` 与其 IPv6 均不可达；来宾内 443 返回 302、`input-kura` 全源放行。需管理员加 `/24` 主机路由或调整 VPN 后从 05 续接；现场（VM、中心容器/卷、E2E_ROOT root-run4）保留。
- E2E 脚本新增 `COMPOSE_PROJECT`/`PG_CONTAINER`（默认值不变），避免删除 2026-11-27 遗留卷；清理 42 个悬空 Docker 网络。完整 4/12。[R294](../20261201/four-gateway-r294/README.md)

## 2026-12-05 四机终验（#12/#7）前置清单已核对，待开跑

- 六组件候选均来自各仓当前 HEAD 且正式包在位：Core `a04b2f5`（`563cf2f1…`，R291 artifacts）、Networking `9ef768b`（`dc1b022a…`，R275 artifacts）、Agent `017f799`（`8810f872…`，R289 artifacts-r289；observer `f4cf113e…`）、GWT `e03c807`（`6ee7203d…`）、Deployment `a893fa5`（`38a8dc7f…`）、Wires `36b6aff`（`55bf27dd…`）；R292 已以同一组合实装闭合 #5。
- 入口：`docs/e2e-scripts-20261126/00-run-all.sh`（`GATEWAY_MANIFEST` 六组件清单 + 可选 `console: {image, revision}`；`PKG_IMAGE`、Parallels VM/关机快照或改用 OrbStack ×4 的决定；`deployment-preflight.py` 只读核对）。
- 尚缺：中心镜像需按当前服务端代码提交（`439e7aee`，含 revision 标签）重建并登记；Parallels 测试 VM/快照参数或改用 OrbStack 的核定；宿主 18 GiB RAM / 38 GiB 可用，需先停放 R292/R290 以外无用的运行 VM（当前仅 R21 运行）。
- 外部延期不变：Wi-Fi/modem/物理硬件交接、amd64、磁盘满/硬断电。完整 4/12。

## 2026-12-05 R293 全部检查点冷读复核

190 个检查点目录 `shasum -c` 全通过、86 个 `verify.py` 冷读全通过、0 失败；仅复核既有证据完整性，不替代未执行的验收条件。完整 4/12。[R293](../20261201/cold-recheck-r293/README.md)

## 2026-12-05 R292 续二：受托冷启后 LAN 服务不恢复（缺陷候选，#3/#6）

- 第三次受托 boot（`d1ae92e4…`）REBOUND、拒绝 0，但 `kura-dhcp.service` inactive、客户端 udhcpc 无租约、`wire4` 无 IPv4、`named` 以发行版默认 `named.conf.options` 运行致 IPv6 DNS SERVFAIL；普通模式 boot 对照 DHCP active。
- 根因：`NMConfigurationServiceImpl.update()` 在受托模式整体被 `NetworkOwnership.enterLegacy` 拒绝，`DhcpServerMonitor`/`DnsServerMonitor` 随 `runLegacy` 抑制，而 Agent 不管理 DHCP/DNS——受管服务在受托模式没有 boot 所有者。接管时保留的监听者只能同 boot 存续。
- 影响：#6 的 DHCP/DNS 接管组合、受托报文格子被阻断。修复方向：受托模式 Core 仍按冻结配置恢复 DHCP/DNS 守护进程、不恢复 NM/防火墙写入；需先核定受托范围内 DHCP/DNS 归属。完整 4/12。[R292](../20261201/nm-handback-chain-r292/README.md)

## 2026-12-05 R292 续 + #5 签收：再接管后受托 boot 与检查点到期，父项 #5 按原冻结范围通过

- R292 续：再接管 COMMITTED 的网关再经真实 boot（`abb47b11…`）REBOUND 合法恢复、拒绝 0；沿新号授权 prepare/apply 到 WAIT_CONFIRM，NM 检查点 39.63 s 自然释放并自动回滚到 `203.0.113.3/24`，原号 `recover` → `ROLLED_BACK / expired-rollback` → 归档。
- **#5 完整实际接管链按原冻结范围签收**（[逐阶段核对](../20261201/parent5-signoff-r292.md)）：同一 OrbStack 现场覆盖导出、成对围栏、Java drain、native 初始化、startup/Core owner、受托与普通 boot 恢复、forward/confirm、inverse、source observation、stopped、expiry、交还与再接管；R21 原 UNKNOWN 未绕过。累计 **4/12**（#2、#5、#10、#11）。
- 登记：不带权威 NAT 矩阵的提案 `FORBIDDEN`；本地套接字只回错误类别；夹具丢失 PREPARED 回执时按 `status→recover(CANCELLED)→archive` 正式结算。VM 停放。[R292](../20261201/nm-handback-chain-r292/README.md)

## 2026-12-05 R292 OrbStack 来宾：受托 → 交还 → 跨 boot → 普通恢复 → 再接管整链闭合

- 通过（4 次真实 boot，Core `a04b2f5` + Networking `9ef768b` + Agent `017f799`）：首装与受托接管 COMMITTED `d589fb77…`；未准备开机被门禁正确拒绝；准备后受托冷启 REBOUND、Main 合法、拒绝 0；受托改址 COMMITTED、停机 NAT 源、退役、逆向、**Core 发布评审/发布通过**（单字段快照）；交还释放 `NM_HANDBACK_RELEASED`；真实 reboot 后门禁 `HANDBACK_RELEASED`、普通 Main 合法恢复且发布地址生效；原代归档、新号 `e4817249…` 再接管 COMMITTED。
- 新登记（供 #5/#6 核定）：受托 writer 已下发 NAT 而提供者尚未发布时，同 boot 重启 Kura 被门禁拒绝（`imported current native source changed`）——围栏语义，交还/重启可继续。
- 仍留：受托冷启后受管 DHCP 不恢复（R290）；产品未在接管时启用开机 companion 单元（R290）；`runtime_identity.rs` 的旧 drop-in 摘要（Networking 移除豁免分支，R291）。完整 3/12。[R292](../20261201/nm-handback-chain-r292/README.md)

## 2026-12-05 R291 交还发布评审 `UNMANAGED_CORE` 根因与 Core 修复

- 根因：kura-networking `9ef768b` 改了 `kura.service.d/kura-networking.conf`（`dd9d53c2…`），Core `kura_key_store`/`kura_reboot_broker` 仍钉旧摘要 `06589b8d…`，停机 Core 检查（交还发布评审、generation 启动/恢复）与重启代理配对在已发行组合上必拒。
- 修复：kura `a04b2f5`（两处接受两份已审阅模板，新增回归；定向测试 OK，全量 discover 与基线相同），正式 ARM64 包 `563cf2f1…`。
- 核定：交还挂起期间 Core 升级被 Agent 启动档案绑定拒绝（`retained startup input changed during publication`，围栏）；因本缺陷已退役且 Core ≤ `265e788` 的网关无原位续接路径——R290 VM 停放保留。更正 R290 续的 `RECOVERY_INPUT_REFUSED` 为调试补丁副产物。完整 3/12。[R291](../20261201/nm-handback-dropin-r291/README.md)

## 2026-12-05 R290 续：交还链到 Core 发布评审阻断（UNMANAGED_CORE）

- 通过：受托 writer 改址 COMMITTED（矩阵号 284893f1…）、stopped NAT 源 REVIEWED/OBSERVED、RETIRED → RETIRED_INVERSE_APPLIED → RETIRED_HANDBACK_SOURCE_VERIFIED。
- 阻断：`publication-review` 返回 `UNMANAGED_CORE`（kura.service 属性正常、容器适配器摘要一致、无 generation receipt）；下一步用带诊断的 `kura_key_generation.unit()` 定位具体 require。
- 新缺口：受托模式冷启后 `kura-dhcp.service` inactive、`:53` 由发行版 dnsmasq 监听（`DhcpServerMonitor.monitor()` 在受托模式走 `NetworkOwnership.runLegacy` 不执行）——受管 DHCP 没有 boot 所有者，供 #5/#6 核定。
- 夹具：nft 代次按 boot 计数（接管 boot 81 vs 本 boot 读回 3）；Agent 审批 token 有使用上限（`RESOURCE_EXHAUSTED: native startup approval bounds`）。完整 3/12。[R290](../20261201/nm-cross-boot-r290/README.md)

## 2026-12-05 R290 受托网关跨真实 boot 合法恢复

R289 接管现场两次真实 boot：未准备 → 门禁正确拒绝；启用 `kura-management-nm-firewall-boot.service` 等 companion 单元后 → 防火墙恢复、REBOUND、Kura 受托合法启动、拒绝 0。登记：接管时产品未启用开机 companion 单元（需核定纳入发行步骤）；OrbStack 来宾默认无 udevd（`udevadm --settle` 挂起）。下一步：交还链（confirmed-edit → publish-original → release-plan）→ 跨 boot → 普通恢复 → 再接管。完整 3/12。[R290](../20261201/nm-cross-boot-r290/README.md)

## 2026-12-05 用户核定：OrbStack 来宾为可接受环境 → R286 修复 DHCP 单元 NNP 覆盖

kura `265e788`：为 `kura-dhcp.service` 与 `kura-dhcp-service@.service` 打包 `zzzz-kura-dhcp-no-new-privileges.conf`（同 clock broker 既有做法），`kura_clock_broker.py` 泛化为 `PRIVILEGES_DROPINS` 并支持模板实例；新增回归含 broker ≤ `MAX_BYTES`。新 OrbStack VM 首装 + 原位升级：有效 `NoNewPrivileges=yes`，DHCP apply 不再拒绝，守护进程 `NoNewPrivs=1`。剩余：handover review 仍 CONFLICT（需 agent 侧诊断途径）、`await-model` 的 DNS 监听未满足（Kura dnsmasq `port=0`，运行时配置 0 字节）。R284 VM fenced half-configured 停放。#12 四机终验的 OrbStack 环境适用性已由用户核定。完整 3/12。[R286](../20261201/nm-dhcp-container-adapter-r286/README.md)

## 2026-12-05 R285 开场：#5 跨 boot 链改在 Parallels Ubuntu 26.04 ARM64 VM 上，现场已建

按 R133 路线从 R37 快照（`{b4ab518d…}` / `{e9802f1a…}`）链接克隆出 `YOFC NM Native Cold ARM64 R285 20261205`（id `{509285e1-6dac-4b17-9877-88e7b48e73f2}`，3 GiB，三块 host-only 网卡 + 共享主网卡），克隆前/后 preflight 与源 VM 快照一致；新身份：主机名 `yofc-nm-boot-chain-parallels-r285-20261205`、machine-id `b6b9f9fb…`、Root `2050:2`、boot `aed25462…`、新 ssh ed25519 主机密钥 `SHA256:q1NzWV9I…`，新 pinned 密钥在 `.management-restart-20261201/nm-boot-chain-parallels-r285/private/`，`ssh.sh root` 可用。**环境核对：`/run/systemd/system/service.d/` 不存在、journald `NoNewPrivileges=yes`**——Parallels 来宾没有 OrbStack 那个全局 drop-in，可核证 systemd 级硬化。Kura 尚未安装，NetworkManager 尚未装（R116 的 `install-network-deps.sh` 负责）。

下一步（R285 继续）：
1. `install-network-deps.sh`（R133 版：主网卡 unmanaged、secondary 由 NM 管、`network-manager` 经 apt），记录 primary/secondary/wan 与 MAC。
2. 以 R236 的九件 pin（Core `9351c97`、Networking `d8c651b`、Agent `d958345`+observer、GWT/Deployment/Wires）经 `vm-install.sh` 首装（ssh tar 传输 + 本地 http），再用 R236 的 lan/commission 流程但把 y284trunk/trunk4/wanpar 换成物理 NIC 角色（secondary/wan/edit VLAN）。
3. 交还入口（R230–R232）→ 真实 reboot（`prlctl stop/start`，boot_id 变化）→ 合法恢复普通 Main（R235/R236 `ordinary-after-release`）→ 再接管（R233/R234 recommission/owner-archive）。

## 2026-12-05 R284 阻断登记：OrbStack 来宾把所有单元的 NoNewPrivileges 中性化

R284 在 OrbStack VM `yofc-nm-boot-chain-r284-20261205` 上推进到 commission：writer Root 已 provision（`0:0:700`）、Agent 非 root、observer 已装、LAN/VLAN/WAN 夹具与 REST 基线 200、await-model 通过；但 `native-fence-probe.py` 的 handover review 返回 **CONFLICT**。根因已定位到环境：`systemd-detect-virt` 为 `lxc`，systemd 生成全局 drop-in `/run/systemd/system/service.d/zzz-lxc-service.conf`（`NoNewPrivileges=no` 等），覆盖了 Core `kura-dhcp.service` 自带的 `NoNewPrivileges=yes`（Docker 容器镜像里没有这个 drop-in，所以 R236 得到 yes）。结果是 Kura 启动即 `DHCP configuration refused (55860af5…)`，随后交还 review CONFLICT。产品门禁的行为是对的；OrbStack 来宾不是核证 systemd 级硬化的可信环境。VM 已停放，现场保留（`.management-restart-20261201/nm-boot-chain-r284/`）。

对台账的影响：
- **#5 跨 boot 链改在 Parallels Ubuntu 26.04 ARM64 VM 上做**（R133 的先例），R284 的 OrbStack 现场作为"门禁拒绝 DHCP"的反向证据保留。
- **#12 四机终验风险**：原验收条件是 3 台 OrbStack + 1 台 Parallels；OrbStack 来宾上 `kura.service`/`kura-management-agent-v2.service` 的 systemd 级 NNP 同样被该 drop-in 置为 no（运行时 `NoNewPrivs:1` 来自 Agent 自己的 exec 路径，所以 main.sh 仍通过），但 `kura-dhcp` 这类纯 systemd 单元会被产品 DHCP 准入拒绝。四机终验前需用户核定：OrbStack 来宾是否算作可接受环境，或改用 Parallels/其它真实 VM。
- R274–R277、R282、R283 等 OrbStack/容器轮次的 main.sh 断言（`NoNewPrivs: 1`）仍成立，不受影响。

## 2026-12-05 R284 开场：#5 跨 Linux boot 交还/合法恢复/再接管链的 VM 现场已建

新隔离 OrbStack Debian 13 ARM64 VM `yofc-nm-boot-chain-r284-20261205`（id `01M91RHXVDA69GSGD2BKG8P25M`）按 R236 的九件登记 pin 经 `vm-install.sh` 首装：Core `9351c97`、Networking `d8c651b`、Agent `d958345`（`0.1.0~r235`）、GWT/Deployment/Wires 同 R236，初始化号 `93acb597-549b-4dae-9c68-072e245beaee`，Main/Agent/NM/key-recovery 全部 active，HTTPS 302，writer Root 尚未建立，`dpkg --audit` 为空；observer deb 已送入但未装（R236 的 commission-scene 会按版本配对安装）。VM 已停放保留。原始记录与脚本在 `.management-restart-20261201/nm-boot-chain-r284/`（create/stage/install 取自 R277 的 VM 路线，input-pins 与 vm-install.sh 取自 R236）。

移植计划（下一步直接执行，guest 脚本 2425 行在 `nm-interruption-r236/control/`，只有 18 处 docker 引用需换成 `orbctl run -m <id> -u root|kurad`）：
1. `lan-fixture.sh` → `commission-scene.sh`（装 observer、`provision-nm-writer-root --initialization-id`、`native-fence-probe.py`）→ `commissioning.py`，沿 R113–R116 的 VM 版本核对差异（真实 NM、udev、`/proc/sys` 可写、Root inode/主机名/命名空间 id 断言改为 VM 实值）。
2. `confirmed-edit.py`/`publish-handback.py`/`release-plan.py`/`retire-inverse.sh` 到交还入口（R230–R232 的容器版原件）。
3. **真实 reboot**（`orbctl stop/start`，boot_id 变化）：按 R130/R132 的 VM 冷启核对原 Root、接管号、四道围栏、启动代；随后 `ordinary-after-release.sh` 核定合法恢复的普通 Main；再以新接管号沿 R233/R234 的 `recommission`/`owner-archive` 做再接管。
4. 夹具约束：Kura `NMConfigurationEnforcementHandler` 会回滚外部 NM profile 修改并重新激活被断开的 WAN（R277 补证）；veth/命名空间不跨 boot，需 `relinks` 后重建。

## 2026-12-05 R283 Raw MQTT 三成员经产品 REST 连上独立 Mosquitto

`/services/cloudconnection/v1` 建栈（`cloudEndpoint`）、`PUT configurations`（字段名 `configs`）、`connect`/`isConnected`/`instances` 全部核实；Mosquitto 实见 `r283-raw-fixture (k31)`；purge kura-cloud 时连接由 Core DataService 保持，包缺席冷启端点 404，保留重装后重连成功。手工逐个建三成员时 DataService 不自动连、同 client-id 互踢，已记录。完整 3/12。[R283](../20261201/cloud-stack-r283/README.md)

## 2026-12-05 R282 OPC UA Asset 实际读取通过（REST 接线图）

通道键格式修正后，Timer→OPC UA Asset→Logger 每 2 秒读到 `sample=17511`（独立客户端一致）；直接 purge/包缺席冷启时配置保留、读值失败，保留重装后原 Asset 自动恢复。夹具教训与 REST 做法已固化在 R282 README。完整 3/12。[R282](../20261201/opcua-asset-r282/README.md)

## 2026-12-05 R282 OPC UA Asset 接线图（未通过，原因待定）

正式 REST 接线图入口与格式已核实并记录；Timer→Asset→Logger 创建成功但无报文流。下一步先开 DEBUG 看 Timer 激活与 SimpleTimerExecutor。完整 3/12。[R282](../20261201/opcua-asset-r282/README.md)

## 2026-12-05 续接入口（供下一会话直接执行）

现场：18 仓 0 ahead/0 behind，四台 VM（R274/R275/R275b/R277）停放，R21 唯一运行 VM，所有场景容器停放。R278–R281 的容器路线模板在 `.management-restart-20261201/camel-retention-r278/control/`（scene/run/payload/final-material/cold-exact/cleanup），换包只需替换 build-/stage-/purge- 与一个 REST 读回脚本。

1. **#5 跨 boot 链**：沿 R230–R236（`nm-handback-r230`…`nm-interruption-r236`）的 agent companion 包与夹具，在 VM 上贯通交还→真实 reboot→合法恢复→原号再接管；VM 路线与 `nm-vm-boot-fresh-r277/control/`（vm-install/network-fixture/route-state）同构，夹具注意：Kura 的 `NMConfigurationEnforcementHandler` 会回滚外部对 NM profile 的修改并重新激活被断开的 WAN，备用口测试须在对端命名空间做二层 down。
2. **OPC UA 业务层**：REST 入口 `PUT /services/wire/v1/graph/snapshot`（`ComponentConfigurationList`，`WireGraphService` 的 `WireGraph` 字符串属性内含组件与连线 JSON），Timer 工厂 `org.eclipse.kura.wire.Timer`，Asset 工厂 `org.eclipse.kura.wire.WireAsset`（`driver.pid`、`asset.desc`、通道属性格式待从 Core 的 wires 实现核对），Driver 实例沿 R279（`endpoint.port` INTEGER）；回环端点用 `asset-ui-r175/control/opc-peer.py` + `peer-lib` 以 `--network container:` 挂入。
3. **Cloud 三成员**：GWT `createCloudServiceFromFactory` RPC 成组创建（R185 `cloud-browser.mjs`），broker 用 `eclipse-mosquitto:2` 以 `--network container:` 监听回环 28185。
4. **Container 业务层**：R206 `provision-engine.sh`（引擎 tar `docker-console-host-r188/artifacts/docker-engine-bins.tar`、镜像 `alpine:latest abbc135a…`、`yofc-r206-docker.service`、`workload.sh`）可复用；产品路径需先经 agent 具名计划把引擎配置提交为 `CORE_COMMITTED` 再派发工厂创建号，沿 R206 的 plan/admission 原件。

## 2026-12-05 全仓推送完成

遗留本地提交已按仓库约定快进推送到各 fork heyoulin-kura（camel 3、cloud 5、container 4、deployment 7、management-ui 21、opcua 1、position 1、wires 4、plc4x 13，均 0 behind）。至此 18 仓本地与 fork 全部 0 ahead/0 behind。

## 2026-12-05 R281 Container 包实装、直接 purge、包缺席冷启与保留重装

kura-container f5e7571 正式包在新 Debian 容器实装于当前六包组合，正式 REST 读回 ContainerInstance 工厂；已装态直接 purge、包缺席 PID 1 冷启、原包保留重装通过，5 文件载荷逐一相同。无容器引擎，不主张容器激活。全部退出码 0，容器停放，R21 仍唯一运行 VM，完整 3/12。R278–R281 补齐 R270/R271 登记的 Camel/OPC UA/Cloud/Container 四个包级格子，业务层沿各自原件。[R281](../20261201/container-retention-r281/README.md)

## 2026-12-05 R280 Cloud 包实装、直接 purge、包缺席冷启与保留重装

kura-cloud 6344527 正式包在新 Debian 容器实装于当前六包组合，正式 REST 读回 7 个 Cloud 组件工厂；已装态直接 purge、包缺席 PID 1 冷启、原包保留重装通过，12 文件载荷逐一相同，工厂随包去留。未创建 CloudService 三成员栈，不主张 broker 连接。全部退出码 0，容器停放，R21 仍唯一运行 VM，完整 3/12。Container 格子仍空白。[R280](../20261201/cloud-retention-r280/README.md)

## 2026-12-05 R279 OPC UA 包实装、直接 purge、包缺席冷启与保留重装

kura-opcua 31c6363 正式包在新 Debian 容器实装于当前六包组合，正式 REST 建立指向独立回环端点（asyncua，127.0.0.1:17500）的 Driver 工厂实例；已装态直接 purge、包缺席 PID 1 冷启、原包保留重装通过，9 文件载荷逐一相同，工厂 OCD 随包去留而 Driver 配置保留。Driver 懒连接，未驱动 Asset 读取，不主张连接通过。全部退出码 0，容器停放，R21 仍唯一运行 VM，完整 3/12。Cloud、Container 格子仍空白。[R279](../20261201/opcua-retention-r279/README.md)

## 2026-12-05 R278 Camel 包实装、直接 purge、包缺席冷启与保留重装

kura-camel 9ec44ad 正式包在新 Debian 容器实装于当前六包组合（Core cc8b30d/Networking 9ef768b/Agent 9f54d9e），正式 REST 建立 Camel XML 路由器实例并实际运行；已装态直接 purge、包缺席 PID 1 冷启、原包保留重装通过，9 文件载荷逐一相同，原路由器配置按原 PID 自动恢复心跳，策略与合法 Main 全程保持。八条 rc≠0 为脚本错误。容器停放，R21 仍唯一运行 VM，完整 3/12。OPC UA、Cloud、Container 格子仍空白。[R278](../20261201/camel-retention-r278/README.md)

## 2026-12-05 本地提交推送与备用口探针补做状态

四仓（kura、kura-networking、kura-management-agent、kura-management-console）本地提交已快进推送到各 fork heyoulin-kura，推送后 0 ahead/0 behind。R277 VM 四次真实 boot 均 0 次归属拒绝；备用口跨 boot 探针前两次补做未通（原因更正：Kura 的 NMConfigurationEnforcementHandler 回滚外部 profile 修改并重新激活被断开的主口，非地址改名），第四次 boot 以夹具修正（主口二层撤销、路由只写入内核）补证通过：备用口两族回显、主口恢复后两族回显，策略全程正常。登记产品行为供 #6 核定：普通模式下被断开的 WAN 会被按缓存配置重新激活。完整 3/12。

## 2026-12-05 R277 三个修复包全新首装后跨真实 boot 无干预恢复

Core cc8b30d + Networking 9ef768b + agent 9f54d9e 在新 Debian VM 经正式 vm-install.sh 首装；真实 reboot 后启动器先于 Kura（06:15:30 → 06:15:31），链路重建前内核已有 25 条 kura 链与转发，三个 NM profile 以原名重新激活，12/12 发布实例成功、归属拒绝 0，策略 4 条 MASQUERADE，主 WAN 两族回显通过。备用口探针因夹具地址改名疏漏未复验（非产品）。agent 打包测试在 ARM64 Linux 由 4 项失败对齐后 40/40 通过（kura-management-agent 8e71fd3）。四台 VM 停放保留，完整 3/12。[R277](../20261201/nm-vm-boot-fresh-r277/README.md)

## 2026-12-05 R276 跨 boot 策略恢复修复收尾（R274 缺陷三层闭合）

R275b VM 的 NM_OWNERSHIP_UNREADABLE 定位到 Core 读取器 NETWORKING_SHAS 未含新 drop-in；kura cc8b30d1 加入该哈希并正式重打 Core（ dhcp/bind 回归先行），R275b VM 升序换版。两次真实 boot：启动器先于 Kura 完成，归属拒绝 0，22 个发布实例全部成功，NAT 策略恢复，经 wan2 两族 UDP 回显通过。三层提交：kura-networking 9ef768b、kura-management-agent 9f54d9e、kura cc8b30d1（均本地未推送）。跨 boot 后 NM 连接重选（wan1 未自动激活）与探测路由持久化为既有现象另行核定。三台 VM 停放保留，完整 3/12。[R276](../20261201/nm-vm-boot-fix-core-r276/README.md)

## 2026-12-05 R275 普通模式跨 boot 策略恢复的修复尝试（未完成）

承接 R274。启动器路径在 R274 VM 手工证实可恢复基线且其后发布全部成功。kura-networking 9ef768b（drop-in 拉起并排序 firewall.service，前代 drop-in 可升级，38 项脚本测试，正式回归 2,292 项）与 agent 9f54d9e（配对门禁要求的审阅模板更新，登记 ELF 重打）在新 VM 正式安装通过、开机序列正确；但 agent 归属读取器对 NM 归属回答 NM_OWNERSHIP_UNREADABLE，NM provider 拒绝全部更新。下一步：让读取器把遗留启动器的 boot-restore 产物识别为遗留归属，重打配对包后以同一 VM 流程复验。三台 VM 停放保留，完整 3/12。[R275](../20261201/nm-vm-boot-fix-r275/README.md)

## 2026-12-05 R274 普通模式双栈多 WAN 跨真实 Linux boot：链路与配置恢复，内核策略未恢复（缺陷候选）

父项 #6，关联 #3/#12。解除 VM 禁令，新 Debian 13 ARM64 VM 经正式 vm-install.sh 装当前六包，双栈双 WAN 主用/切备/恢复 6 次回显通过。真实重启后 Kura/Agent/NM/合法 Main、快照、NM profile 与探测路由恢复，但内核 NAT/转发策略未恢复：发布 helper 以 CONFLICT（managed rule 1 missing or out of order, ipv4/filter/INPUT）拒绝全部发布，普通模式无任何单元开机重放基线，REST 重新应用同样被拒，IPv6 转发 0、INPUT 默认 ACCEPT。记为缺陷候选，修复方向（开机重放基线或 helper 视空内核为恢复 + 操作员恢复入口）待定。VM 停放保留，R190/R21 保持，完整 3/12。[R274](../20261201/nm-vm-boot-r274/README.md)

## 2026-12-04 R273 中心状态卷丢失后对已初始化数据库的重新首设被写库前拒绝

父项 #7，关联 #8/#12。空状态卷的第二中心接同一 PostgreSQL：全新安装标识、首设态、ready 503；真实浏览器以相同数据库凭据重新首设，产品在写库前拒绝并提示原记录保留，configured 保持 false、22 张业务表不变，主中心就绪体与基线逐字节相同。卷权限、镜像换版中断、卷丢失后以备份恢复接续为其余待验格。R190/R21 保持，无新 VM，完整 3/12。[R273](../20261201/console-volume-loss-r273/README.md)

## 2026-12-04 R272 中心在 PostgreSQL 中断与启动时数据库不可达下的就绪状态

父项 #7，关联 #12。当前正式中心镜像（fd1f906）+ 独立 PostgreSQL，真实浏览器首设。运行中停库：就绪立即 503、live 200、进程不变，恢复后不重启自愈；停库状态下重启中心：fail-fast 退出码 1（名称解析失败日志），恢复后再次启动即 READY，就绪体与基线相同、22 张业务表不变。启动期 fail-fast 是否为合同预期待核定。R190/R21 保持，无新 VM，完整 3/12。[R272](../20261201/console-pg-outage-r272/README.md)

## 2026-12-04 R271 Triton 包正式实装、直接 purge、包缺席冷启与保留重装

父项 #3/#12，关联 #4。本轮台账首次实装 kura-triton（`7642e95` 正式构建，限定符 20261204142426）。4 文件逐一 SHA；已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装后载荷逐一相同，每步 dpkg --audit 为空、Main 合法、原快照不变，全部记录退出码 0；9 份停机冷读，R208/R190/R21/R229 保持，无新 VM。Camel、OPC UA、Cloud、Container 同类矩阵仍待补，完整 3/12。[R271](../20261201/triton-retention-r271/README.md)。剩余矩阵按容器可执行/需 VM/需授权三类汇总于[当前父项台账](../20261201/current-parent-audit.md#截至-r271-的剩余矩阵按可执行条件分类)。

## 2026-12-04 R270 yofc-runtime 库包正式实装、直接 purge、包缺席冷启与保留重装

父项 #3/#12，关联 #4。本轮台账首次实装 kura-yofc-runtime（`b48f7ea` 正式构建，限定符 20261204141751）。13 条目、4 文件逐一 SHA；已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装后载荷逐一相同，每步 dpkg --audit 为空、Main 合法、原快照不变；9 份停机冷读，R208/R190/R21/R229 保持，无新 VM。未做 unpacked 门禁与 dpkg 中断注入。Camel、OPC UA、Cloud、Container 的同类矩阵仍待补，完整 3/12。[R270](../20261201/yofc-runtime-retention-r270/README.md)

## 2026-12-04 R269 正式网络 REST 拒绝 NetworkManager 无法应用的接口状态、地址方式与 VLAN 值

父项 #6，关联 #4/#12。Config Admin 写入路径的 metatype 校验对受管组件取不到 OCD（FIXME），状态名、地址方式、VLAN 此前无任何写入校验。kura-networking `9a5aa22` 按 NM 转换器接受面校验：两族各五个状态名、四个 IPv6 地址方式、VLAN id 0–4094、非空父接口。正式 ARM64 包同 Root 保留升级后，未知 IPv4 状态名与非法 IPv6 地址方式均 400 且整批零写入；合法地址方式 200，NM `ipv6.method` 变为 auto。正式回归 2,292 项，52 份停机冷读，R208/R190/R21/R229 保持，无新 VM。R266–R269 闭合正式网络 REST 对 NM 转换器严格解析的全部属性的入口准入；Wi-Fi/modem/802.1X 因夹具无硬件留待原矩阵。完整 3/12。[R269](../20261201/nm-status-rest-batch-r269/README.md)

## 2026-12-04 R268 正式网络 REST 拒绝 NetworkManager 无法应用的接口值

父项 #6，关联 #4/#12。NM provider 把地址原样交 NetworkManager 异步应用，畸形值被拒而组件已持有。kura-networking `52e164b` 在写入前按键名校验地址/网关为严格 IP 字面量、前缀/MTU 为范围内整数。正式 ARM64 包同 Root 保留升级后，`999.1.2.3` 地址与 IPv6 前缀 129 均 400 且整批零写入；合法地址 200 并在 NM 生效。正式回归 2,284 项，52 份停机冷读，R208/R190/R21/R229 保持，无新 VM。状态枚举、VLAN、Wi-Fi、modem 等其余接口属性的准入待核。受托双栈和其余矩阵继续，完整 3/12。[R268](../20261201/nm-interface-rest-batch-r268/README.md)

## 2026-12-04 R267 正式网络 REST 拒绝旧解析器会丢弃的防火墙规则行

父项 #6，关联 #4/#12。R266 只校验 NAT；本轮以探针核定旧解析器对开放端口与端口转发同样静默丢行、未识别伪装开关读成 false，kura-networking `9aea735` 改为对两族六项属性做行数守恒与开关字面量校验。正式 ARM64 包在同一 Root 保留升级后，实机截断的开放端口行与 `enabled` 开关的 IPv6 端口转发行均 400 且整批零写入；正确批次 200，`input-kura` 开放 8080，`ip6tables forward-kura-pf` 出现转发规则，读回规范化后与内核一致。正式回归 2,270 项，52 份停机冷读，R208/R190/R21/R229 保持，无新 VM。`NetworkConfigurationService` 自身属性的畸形值准入待核。受托双栈和其余矩阵继续，完整 3/12。[R267](../20261201/nm-firewall-rest-batch-r267/README.md)

## 2026-12-04 R266 正式网络 REST 拒绝畸形 NAT 规则

父项 #6，关联 #4/#12。R265 登记的畸形规则 HTTP 200 但未写入已由 kura-networking `aaffc4b` 修复：整批写入前用现有解析器校验 NAT 规则能否无损往返，否则 400。旧版回归复现三处误报，修复后 18 项与正式构建 2,266 项通过。正式 ARM64 包在同一 Root 保留升级，实机截断拼接的 IPv4 规则与 `enabled` 开关的 IPv6 规则均 400，同批地址、快照、内核规则和 NM profile 零写入；正确批次 200 并与内核读回一致。52 份停机冷读，R208/R190/R21/R229 保持，无新 VM。两处探针竞态按原记录保留。受托双栈和其余矩阵继续，完整 3/12。[R266](../20261201/nm-nat-rest-batch-r266/README.md)

## 2026-12-04 R264–R265 普通 NetworkManager 双栈主备 WAN

父项 #6，关联 #4/#12。R264 受隔离网络 sysctl 只读影响，原防火墙号已派发未决并停机冷读保留。R265 从当前六件正式包独立安装，普通模式双栈双 WAN 在全 NAT 与按族停用 NAT 时主、备、恢复式新流全过，原号快照正式回滚及两族实际报文通过。14 次验证往返、265 件配对载荷、50 份关机冷读，R208/R190/R21/R229 保持，无新 VM。畸形 NAT 规则 HTTP 200 但未写入的入口缺口已登记。受托双栈和其余矩阵继续，完整 3/12。[R264–R265](../20261201/nm-dual-wan-r265/README.md)

## 2026-12-04 R261–R263 混合 provider 原加密快照正式重包

父项 #1，关联 #3/#4/#12。R261 登记现行已核 Agent ELF，正式后继安装在独立 R262。旧 worker 拒绝 Core 原快照省略 properties 的一个空配置，原号 NOT_FOUND，原件保持。Core `30f5449f35` 及发行 `b72be74ee2` 修复并绑定双前序，离线恢复 84 项通过。同 Root 正式升版后新号 SUCCEEDED，原加密快照逐字节归档，两种原 provider 在合法 Main 各自成功签回 CSR。267 件载荷与停机冷读核证，R190/R21/R208/R229 保留，无新 VM。原启动和其余 provider、中断矩阵继续，完整 3/12。[R261–R263](../20261201/provider-pair-snapshot-r263/README.md)

## 2026-12-04 R260 混合 provider 口令库原子替换后冷续接

父项 #1，关联 #3/#4/#12。当前 Core `78cd3f2` 与正式配对 Agent 在新隔离 Root 安装 PKCS12 与 PKCS#11 软件令牌工厂，正式第二代发布前后原签名公钥保持。口令库原子替换后真实中断，原号 UNKNOWN；同 Root 同 Linux boot 换 PID 1 后原待决挡住普通启动。正式原号继续至 SUCCEEDED，替换 inode、原密文和原业务保持，两种 provider 恢复签名，令牌私钥不可导出，六包 265 件载荷匹配。原快照重包因缺现行 ELF 配对在派发前拒绝，原号 NOT_FOUND，原快照字节保留。现场正常停放并冷读，R190/R21 保持，无新 VM。完整 3/12。[R260](../20261201/provider-mix-rewrap-r260/README.md)

## 2026-12-04 R258–R259 第二代绑定网关跨 Core loader 摘要冷续配

父项 #3/#4/#8/#12，关联 #7。R258 的正式 Agent 续配因旧公开 peer 与已解包的新适配器不匹配而拒绝，原号 UNKNOWN、mask 和 70 份原件停放保留。Agent `45cedea` 按经原检查器核证并落盘的续期历史逐件校验，ARM64 151 项回归通过。R259 在新 Root 实际第二代绑定，Core 解包后同 Root 换 PID 1 冷续配，Agent 正式同号两次 APPLIED。两代 CSR、第二代证书、原 SQLite/WAL、四件签名 Core 证明与 265 件实装载荷核证。中心及 PostgreSQL 原进程保持，原两笔任务和两笔新任务成功。四个隔离容器正常停放，R258/R208/R190/R21/R229 原现场保留，无新 VM。真实 Linux 跨 boot 和四网关当前候选仍待验，完整 3/12。[R258](../20261201/renewed-loader-transition-r258/README.md) · [R259](../20261201/renewed-loader-transition-r259/README.md)

## 2026-12-04 R257 已登记网关跨 Core loader 摘要的正式联合换版

父项 #3/#4/#8/#12，关联 #7。Agent `c31cb18` 保留原登记 UUID、材料授权和业务库存，ARM64 125 项回归通过。R257 以中心 `fd1f906` 及独立 PostgreSQL 登记，正式 Core 与 Agent 跨摘要同 Root 解包及续配均退出 0，错误登记 UUID 无派发。原号两次 APPLIED，37 份原文件、SQLite/WAL 和 265 份实装载荷核证。显式恢复合法 Main、原证书和原绑定，原中心任务行保持，新状态与快照两笔通过。三容器正常停放，10 份冷读，R208/R190/R21/R229 与先前原现场保留，无新 VM。已验证绑定代 1 和同 boot，续期、真实 Linux 跨 boot 及四网关当前候选仍待验，完整 3/12。[R257](../20261201/enrolled-loader-transition-r257/README.md)

## 2026-12-04 R255–R256 已授权网关跨 loader SHA 联合换版

父项 #3/#4/#12。Agent `79b55e6` 绑定两份正式归档与原授权，R255 实证拒绝错误归档与 Agent 先行，随后远程开关仍用旧摘要而拒绝。R255 原 UNKNOWN 停放保留。Agent `5fb52a0` 按原意图及签名 Core 核定权限，ARM64 110 项通过。R256 真正跨摘要，沿原 Root 冷续配 Core 后排空两个材料 socket，再正式续配 Agent，原号两次 APPLIED。原三份维护记录、四件 Core 签名、17 个原件、269 件载荷及实际 GPSD 通过。原初始化和三项授权 READY，远程 OFF。R190/R21/R229 与各原现场保留，无新增 VM。已登记凭据及真实跨 Linux boot 等矩阵继续，完整 3/12。[R256](../20261201/core-agent-joint-loader-r256/README.md)

## 2026-12-04 R254 已装网关 Core 正式升版及旧 loader 配对保持

父项 #3/#4/#12。R253 跨 loader SHA 候选在已授权网关被正式维护入口和实际 dpkg 拒绝，包版本及原授权保持，缺口继续登记。Core `78cd3f2553` 将未配置 sibling 准入放入配置生成层并保持 loader 字节，80 项 ARM64 通过。R254 旧 Agent 原位配合升序 Core 解包、同 Root 正常停机与冷续配，三份原签名回执有效。后继 Core 上 Position 未配置不装入，续配后 GPSD 原配置恢复。269 件实装载荷和 17 件原件可核，R254 正常停放，R190/R21/R229/R252/R253 保留，无新 VM。完整 3/12。[R254](../20261201/core-agent-loader-transition-r254/README.md)

## 2026-12-04 R253 原生 sibling 启动准入修复

父项 #3/#4/#12。Core `fda2db7580` 按原生 Debian 状态推迟未配置 sibling，ARM64 80 项回归通过。正式 Core 与重新绑定 loader 的 Agent 同 Root 实装，Position 经 unpacked 冷启和真实 postinst 锁超时进入 half-configured，两段合法 Main 均未加载 Position；其他组件和原 Agent 保持。正式续配退出 0 后新 Main 恢复原 GPSD 数据，两份原快照、269 件载荷和最终停机回读通过。期间一次原 Main OSGi 停机超时已留证。R190/R21/R229/R252 保留，无新 VM。既有安装的跨 loader 配对换版与剩余发行矩阵待验，完整 3/12。[R253](../20261201/native-sibling-admission-r253/README.md)

## 2026-12-04 R252 Position 正式换版、保留重装与冷启门禁缺口

父项 #3/#4/#12。当前六基础包配对下，Position 正式升序解包、同 Root 冷配、独立 purge 和同包保留重装通过，GPSD 三组实际定位及失锁、两份原快照、Agent 常驻和 269 件实装载荷可核。82 项构建测试通过。发现冷启 Main 在 Position 仍为 unpacked 时已加载后继 provider；停 Main 后正式续配退出 0，启动门禁继续待修。R252 已停放，R190/R21/R229 保留，无新增 VM。完整 3/12。[R252](../20261201/position-native-r252/README.md)

## 2026-12-04 R251 R017 原停机回执丢失后的界面核定

父项 #9，关联 #3/#12。正式安装器 `f86bb17` 按原 Root、boot、native lock 和停机后单元代际核定最终回执，41 项 ARM64 回归通过。实际 R017 停机后在原回执原子写入前被截断，新的 Cockpit 管理员会话按 Enter 核定原号 UNKNOWN→STOPPED，同号重复查询字节保持。单独显式激活成功，原停机证据、执行库和远程 OFF 保留。R251 已正常停放，终态冷读匹配。R190/R21/R229 保留，无新 VM。旧防火墙 v1、其余 launcher 与四网关待验，完整 3/12。[R251](../20261201/r017-stop-verify-r251/README.md)

## 2026-12-04 R250 R017 原启服回执丢失后的界面核定

父项 #9，关联 #3/#12。正式安装器 `dbcc070` 在实际正常启服后先保留原服务代际和原审查证据，支持对同 Root、boot 和原号补写最终回执。40 项 ARM64 回归通过。R250 实装 Cockpit 确认停机，唯一启服在终态原子落盘前真实截断。新管理员会话从 UNKNOWN 按 Enter 核定原号 ACTIVATED，普通用户无入口，原 Core/Agent 及两个 socket 代际、OFF 和执行记录不变。R250 正常停放并冷读终态。R190/R21/R229 保留，无新 VM。旧防火墙 v1 原 Root、其他 launcher、跨平台及四网关待验，完整 3/12。[R250](../20261201/r017-activation-verify-r250/README.md)

## 2026-12-04 R249 围栏释放前完成 broker 恢复及原号直接续配

父项 #3/#12，关联 #6。Core `195823bc22` 在正式围栏内恢复 clock/reboot broker 并写入签名回执。117 项 ARM64 回归通过。R249 实测释放前 Main PID 0、五个 broker socket 已启用并运行。释放后真实 dpkg 中断退出 1，同 Root 冷启 Main 和非 root Agent 自动上线，随后同一 Main 与 Agent 持续运行，原号 dpkg 直接续配退出 0。11 个 VLAN 字段、双栈、265 件实装及 16+6 件停机原件通过。R190/R21/R229 保留，无新 VM。真实跨 Linux boot、其余正式发行矩阵与四网关待验，完整 3/12。[R249](../20261201/core-broker-before-release-r249/README.md)

## 2026-12-04 R247–R248 Core 围栏释放后 Agent 冷启与原号续配

父项 #3/#12，关联 #6。R247 实证 Core 围栏释放后旧 Agent 因原标记缺席冷启失败四次。正式 ARM64 Agent `fe43055` 核对原包历史、签名 READY、postinst 和原 Root/boot 后在 R248 自动启动且零重启。Main 自启时直接续配被 reboot broker 的 UNIT_RUNNING 拒绝，正常停 Main 后按原号 dpkg 续配退出 0，同一 Agent 在 Main 复机后恢复 Core 通道。原 VLAN、265 件实装载荷、16 件停机原件、5 件唯一 phase/history 通过。R190/R21/R229 保留，无新 VM。围栏释放与 broker 恢复的正式顺序、其余发行矩阵和四网关待验，完整 3/12。[R247–R248](../20261201/core-agent-released-fence-r248/README.md)

## 2026-12-04 R245–R246 Core READY 已发布且暂存退役后的冷续配

父项 #3/#12，关联 #6。R245 捕捉到旧 Agent 冷启动仍依赖已退役的原暂存目录。Core `23d1f55c4a` 在 READY 前耐久保留原签名 capture，Agent `c1f167b` 在受限启动中核对原 READY、dpkg、postinst 与同 Root/boot。R246 正式 ARM64 postinst 深中断退出 1，同 Root 新 PID 1 冷启时 Agent 自动可用且零重启。原号正式续配退出 0，同 Agent 接回合法 Main，原 VLAN 的 11 字段、双栈、265 件实装载荷、16 件原件及 4 件阶段/历史证据通过。两个 Root 正常停放，R190/R21/R229 保留，无新 VM。围栏释放后的中断、其余发行矩阵与四网关待验，完整 3/12。[R245–R246](../20261201/core-agent-ready-retirement-r246/README.md)

## 2026-12-04 R244 Core 解包后独立 PID 1 冷启与正式续配

父项 #3/#12，关联 #6。当前 ARM64 配对在新 Root 正式解包后正常停机，19 件冷读相符。重启同容器得到新 PID 1 和 D-Bus，原 Root、Linux boot、签名记录保持，Main 为 0，Agent 自动启动且零重启。正式 postinst 在第一条用户态指令前被终止，dpkg 退出 1 进入 half-configured，原签名和 Agent 调用保持。同 Root 续配退出 0，原 Agent 接回合法 Main，VLAN 244 的 11 个字段、双栈报文、265 件安装载荷、16 件停机文件和两件正式历史通过。R244 正常停放，R190/R21/R229 保留。half-configured 独立冷启、较深中断、其余发行矩阵和四网关终验待验，完整 3/12。[R244](../20261201/core-agent-pid1-cold-r244/README.md)

## 2026-12-04 R241–R243 Core 换版期间 Agent 冷启动

父项 #3/#12，关联 #6。R241 复现旧 Agent 在 Core unpacked 时的原 peer 拒绝，容器冷启 Root 设备号变化，现场保留。R242 实证 Networking 模板已随 Core 原数据暂存，首次候选仍缺模板。Agent 本地 `2c11ef4`、`7eb8f4a` 将正式启动限定在已核签的 Core 升级与原 peer 上。R243 正式 ARM64 同 Root 解包时原 Agent 保持，重新启动 Agent 后 Main 为 0、UDS 可用、自动重启为 0。正式续配后同一 Agent 接回 Main，原 VLAN UUID、双栈 802.1Q、11 个原字段、265 件实装载荷及 16 件冷读原件通过。三测试容器正常停放，R190/R21/R229 原身份保持。独立 PID 1 冷启与其余中断矩阵待验，完整 3/12。[R241–R243](../20261201/core-agent-cold-maintenance-r243/README.md)

## 2026-12-04 R240 firewall-only 冷启动与双向切换

父项 #3/#6/#12。当前 ARM64 独占 Root 在 firewall-only 配置的登记发布前中断，dpkg 退出 1。同 Root 冷启保持 17 件原件与 Agent UDS，正式续配退出 0。旧 firewall-only 遗漏无站点文件时的已确认双栈模型。配对 Networking `64909a7`、Core `3014285b73` 和 native worker `4927ed1` 后，实装启动器产生两笔 APPLIED，原 17 件防火墙历史逐字节相符。换回完整 Networking 后原 Agent 进程、双栈标记 UDP、11 个 VLAN 字段及 265 件载荷通过。Agent 恰逢 Core 冷换版而提前启动时有六次自动重启，该常驻缺口继续内部待验。R240 正常停放并冷读 39 件，R208/R229/R190/R21 保留。完整 3/12。[R240](../20261201/firewall-provider-switch-r240/README.md)

## 2026-12-04 R239 Networking 维护期间 Agent 冷启动修复

父项 #3/#12，关联 #6。Agent 4a2a099 正式 ARM64 包明确核证 Root 移除回执和当前启动证明。未审查缺失或追加 drop-in 仍拒绝。独占 Root 的真实直接 purge 中断后，同容器 PID 1 冷启 Agent 零自动重启可用，Core 继续受门禁；正式 purge 后 Agent 再启动与独立 Main 均可用。原包重装期间 Agent PID 和 InvocationID 相同，原 VLAN、265 件载荷及 15 件停机记录通过。R238、R229、R190、R21 保留，无新 VM。完整 3/12。[R239](../20261201/networking-agent-retention-r239/README.md)

## 2026-12-04 R238 Networking 直接 purge 冷续与 Agent 常驻缺口

父项 #3/#6/#12。当前正式 Networking 在独占 ARM64 Root 直接 purge，于登记表发布前中断，正式 dpkg 退出 1，半安装态和 12 份原件冷读保持。同 Root 正式续接和原包重装成功，原 VLAN UUID、11 个配置字段、双栈报文和 265 件载荷通过。正式 Agent 在 Networking 半安装和完全缺席时冷启拒绝原 peer，重装后自行恢复；常驻缺口保留。R238 已停放，R229、R190、R21 原现场保持，无新 VM。完整 3/12。[R238](../20261201/networking-direct-purge-r238/README.md)

## 2026-12-04 R237 先换 Agent 的协议联合代际

父项 #8，关联 #3/#7/#12。独立 ARM64 正式实装先换 Agent 7c049a5→d958345，旧中心和 PostgreSQL 进程保持。同绑定和证书由旧中心读回原任务并完成状态与快照列表。随后中心 f4ad90a→fd1f906 按同卷和原围栏换版，Agent、Main、PG 原进程保持。四笔加密任务、三个连接纪元、原 CSR 和前序业务回读通过。R237 四容器已停放，R229/R190/R21 保留，无新 VM。真实旧客户库、外部 crate 发行和其余组合待验，完整 3/12。[R237](../20261201/protocol-agent-first-r237/README.md)

## 2026-12-04 R236 写者交还和归档实际进程中断

父项 #5/#6，关联 #3/#12。R235 正式 ARM64 配对在新独占 Debian Root 通过两处 SIGKILL 续接。交还中断时内核已从 83 到 84，已移动一件启动原件。原号读取进行中，按原审查续接后内核仍为 84，表外 229 条记录保持。归档在首组路径移动后中断，原号续接核对 52 个路径，普通 Main 和内核规则保持。R236 停放后七件回执冷读通过，R229、R190、R21 保留，无新 VM。真实跨 Linux boot 及其余网络矩阵待验，完整 3/12。[R236](../20261201/nm-interruption-r236/README.md)

## 2026-12-04 R235 原号 UDS 读回与新租约实际回滚

父项 #5/#6，关联 #3/#12。Agent d958345 正式 ARM64 配对沿 R229 原材料号换版。Core 停机与同 Root 复机后通用 UDS 分别读回旧 NM_OWNER_ARCHIVED 和新 COMMITTED，原路径与内核规则保持。新租约实测 VLAN .3→.4→.3、NM 检查点、对端 ARP、同号回滚和历史归档。实机交还与归档中断、跨 Linux boot 仍待。完整 3/12。[R235](../20261201/nm-original-uds-r235/README.md)

## 2026-12-04 R234 原代归档并在同 Root 实际再次接管

父项 #5/#6，关联 #3/#12。R229 原代 52 个路径按 inode 和摘要归档，修复空槽启动门禁后普通 Main 复机。新号完成正式模板、双围栏、120 条真实规则迁移、合法 Main 与新租约激活，旧交还回执保持。DHCP 和双栈 DNS 实收。激活后 UDS 通用原号查询仍返回 UNSUPPORTED，旧回执与新 COMMITTED 可由正式 native 入口核定。跨 Linux boot 和实机中断仍待验，完整 3/12。[R234](../20261201/nm-owner-archive-r234/README.md)

## 2026-12-04 R233 交还后再次接管来源审查

父项 #5，关联 #6/#12。Agent `47b3473` 的正式 ARM64 配对沿 R229 原材料号换版，普通 Main 回到原网关。正式审查绑定 R232 交还回执和当前 JVM、NM、Netfilter 来源，实查 120 条规则及 58 条链。新号准备在派发前拒绝，旧号仍可读，64 个状态路径及内核原件保持。接下来核证旧代状态归档、新代真正接管与中断。完整 3/12。[R233](../20261201/nm-recommission-r233/README.md)

## 2026-12-04 R232 原号交还与普通 Main 复机

父项 #5/#6，关联 #3/#12。Agent `b284e86` 的正式 ARM64 配对沿原材料号换版。在同 Root 同 Linux boot 下，错误摘要被拒，原 R231 计划完成正式交还。内核 83→84，拆除已归档 Agent NAT，Kura 原 NAT、表外 229 条记录及四道围栏原件保全。普通 Main、写租约、NetworkManager 实际 provider、原 VLAN profile、发布快照、DHCP 与双栈 UDP/TCP DNS 均通过。继续核证保留旧记录的新接管、实机中断和真实跨 Linux boot。完整 3/12。[R232](../20261201/nm-handback-release-r232/README.md)

## 2026-12-04 R231 原号写入权交还计划

父项 #5/#12，关联 #3/#6。正式 ARM64 Agent `b75dc63` 沿 R229 原 Root 和启动代保留换版，已确认的普通 Main 关联可参与审查。原 Core 快照发布回执、新旧快照目录、原普通启动参数与四道围栏经正式入口核定。拒绝错误恢复号和错误审查摘要，同号登记并读回 `NM_HANDBACK_RELEASE_PREPARED`，40 件原静态材料保持。准备后的实际门禁继续按退役拒绝普通 Main，写入权切换、合法 Main、再次接管及跨 Linux boot 待验。R190/R21 保留，无新 VM，完整 3/12。[R231](../20261201/nm-handback-release-r231/README.md)

## 2026-12-04 R230 原号退役逆向与 Core 快照发布

父项 #5/#6，关联 #3/#12。Agent `a71e2b6` 正式 ARM64 包沿 R229 原 Root 和启动代换版，精确归档 NAT 登记为 OBSERVED，旧停机来源恢复。实际退役、原号逆向恢复 120 条规则并保留 44 条，Core 正式发布已确认的单字段候选并按原号读回相同 inode 与回执。原快照、28 件静态原件、DHCP 地址及双栈 DNS 保持。发布后写者交还、合法普通 Main、再次接管及跨 Linux boot 待验。R190/R21 保留，无新 VM，完整 3/12。[R230](../20261201/nm-handback-r230/README.md)

## 2026-12-04 R229 同代停机来源与已确认 NAT

父项 #5/#6，关联 #3/#12。正式配对的独立 ARM64 Root 完成实际接管，VLAN 地址和 NAT 经正式 writer 同号确认归档。当前 Core 验证并暂存单字段候选，原三份快照保留。停机来源拒绝，65 项原声明和 163 条有序规则一致，实际新增对象为归档事务的 NAT 表、链和规则。停机原租约及双栈 DNS 实收。保留 R229 当前内核来源、R190 和 R21，无新 VM。正式来源核定、退役、逆向、发布、写者交还和再次接管待验，完整 3/12。[R229](../20261201/nm-stopped-nat-r229/README.md)

## 2026-12-04 R227–R228 接管后独立 DHCP 与 BIND 故障恢复

父项 #5/#6，关联 #3/#12。R227 实测旧专用 DHCP 异常退出后无自动启动和无租约，显式恢复后原租约及双栈 DNS 通过；BIND 由 systemd 自行恢复。Core `9351c9739e` 修复 DHCP 自动重启，JDK 21 正式 ARM64 包在新 R228 通过原号接管、独立故障自动恢复及显式停启。原 Core/Agent/NM/BIND、profile 与回执保持，两个现场各 23 件原件停机冷读。R190/R21 保留，完整 3/12。[R227–R228](../20261201/nm-lan-recovery-r228/README.md)

## 2026-12-04 R225–R226 正式接管期间 DHCP 与双栈 DNS

父项 #5/#6/#12。R225 以实际 D-Bus 类型核证 veth 与配置声明的 Ethernet 不符，原场景停放及 17 件冷读。R226 使用三条实际 VLAN，正式 Networking `d8c651b` 修复 IPv4 VLAN DHCP 下发 DNS 但 BIND 不监听的缺口。2,276 项 JDK 21 回归、同 Root 正式换版和实际载荷配对通过。原号接管时 Main 为 0，DHCP 及双栈 DNS 仍有报文，提交后 Main 合法、原 provider、进程与回执保持。25 件停机原件匹配，保留 R190/R21，完整 3/12。[R225–R226](../20261201/nm-delegated-lan-r226/README.md)

## 2026-12-04 R224 Core 原代启动门禁正式复验

父项 #3/#5/#12。Agent `b5a989b` 要求 `ORIGINAL_EPOCH` 与 `REBOUND` 都核对实际 Netfilter。Debian 13.7 ARM64 实装正式配对包，55 项回归及 265 件执行载荷与两项 observer 单元匹配。观察不可用时 Core 条件退出 1、Main 为 0。恢复后同 Root 合法 Main、原 provider、READY、157 条内核规则及三份快照通过，11 件证据停机冷读。R190、R21 原身份保持，真实跨 Linux boot 待验，完整 3/12。[R224](../20261201/nm-core-boot-r224/README.md)

## 2026-12-04 R221–R223 受托 VLAN 到期恢复与冷启动门禁缺陷

父项 #5、#6，关联 #3。R221 沿 R220 原 Root 实测正式恢复拒绝缺失的夹具外方回环规则，原 25 份证据保持。独立 R222 的正式 VLAN 确认通过，实际冷启动证实文件物理设备号变化会挡住恢复，也捕获了网络命名空间 inode 被复用时 Core 在空防火墙下接受 `ORIGINAL_EPOCH` 的门禁缺陷。该 Main 已停机，原回执保留。独立 R223 的 NetworkManager 检查点自然到期，先恢复两族地址和实际 VLAN UDP，再按原号 `ROLLED_BACK / expired-rollback` 结算归档，16 件证据停机冷读匹配。R190、R21 保留，未增 VM，完整 3/12。[R221–R223](../20261201/nm-vlan-expiry-r223/README.md)

## 2026-12-04 R220 非 root Agent 的正式 VLAN 写入、确认和冷恢复

父项 #5、#6，关联 #3。原接管已完成，旧 Agent 候选编译仅准入 Ethernet，导致对原 VLAN 的双栈提案返回 `UNSUPPORTED`，无事务、意图或检查点。Agent `df4e8f3` 增加受管持久 VLAN 的 IP 候选，保持原 VLAN 组和受托约束。同 Root 原材料维护配对换版，两笔真实 broker 操作分别回滚与确认，双栈 UDP 及 VLAN 220 标签通过。冷重建 VLAN 设备后原 profile、确认地址、回执、旧快照和持久在线 Agent 核证，停机冷读 25 件原证据。R190、R21 保留，未增 VM，完整 3/12。[R220](../20261201/nm-broker-vlan-r220/README.md)

## 2026-12-03 R219 正式双栈转发、NAT、分片和原快照恢复

父项 #6。正式 ARM64 六包核对 265 件执行载荷。普通双栈先验证原地址转发，再验证双族地址转换。两族 96 与 2440 字节 UDP 往返核对内容，WAN 捕获完整分片，两端内核核证重组。同 Root 重建链路后原 NM profile、规则与快照保持，正式撤回后新流未抵达 WAN。一次原快照回滚后，待 NetworkManager 重新激活原连接，两族新流通过。58 份原件停机冷读匹配，R190、R21 保留，未增 VM。完整 3/12。[R219](../20261201/network-packets-r219/README.md)

## 2026-12-03 R217/R218 缺钥恢复期间网络连续及原号启动门禁

父项 #1/#6。R217 PID 1 装载缺失凭据时排入自动重启，原钥恢复后 Main 在启动请求前上线。保留 R217 原 pending 和两套空启动台账。Core `fb984b71cc` 提前断言原钥存在，Root 凭据准入及写租约要求原恢复绑定的启动回执。R218 新 Root 实测缺钥拒绝且重启为 0，原号恢复后两处仍拒绝，正式独立启动和关闭完成。DHCP、双栈 DNS 和四个网络进程跨全过程连续，R217 七份、R218 二十一份原件冷读匹配。R190、R21 保留，未增 VM。完整 3/12。[R217/R218](../20261201/network-key-recovery-r218/README.md)

## 2026-12-03 R216 修复网络 REST 快照竞态，实装 DHCP 与双栈 DNS

父项 #6。在旧正式 Networking 上证实 PUT 200 后即时配置已改、快照仍为旧字节。Networking `8d84635` 通过 Core 批量 API 在同一次更新中持久化提交。正式 ARM64 原 Root 升级后，IPv4 DHCP 和以太网/VLAN 双栈 DNS 实际收发，停止三项服务再启动 Kura 后自动恢复，原快照和 31 项配置字段保持。正式禁用后无租约、双族 DNS 拒绝，33 份原件停机冷读。R190/R21 保留，无新 VM。其余网络矩阵及历史仍需补证。完整 3/12。[R216](../20261201/network-lan-services-r216/README.md)

## 2026-12-03 R215 正式 NetworkManager 双栈 VLAN 与原快照回滚

父项 #6。Debian 13.7 ARM64 独占 Root 内，Kura HTTPS 正式创建和换配 VLAN 215，双栈带标签 ICMP 实测通过。停 Main 和 NetworkManager、移除运行态接口后同 Root 恢复原连接 UUID 及新地址。正式禁用后两族不通，按原快照 ID 回滚后创建新连接并恢复初始双栈地址。265 份实装载荷和七份停机原件匹配。保留 R190、R21，未增开 VM。受托 VLAN、其余双栈矩阵和原历史仍需补证。完整 3/12。[R215](../20261201/network-vlan-r215/README.md)

## 2026-12-03 R213/R214 原发布拒绝和 provider 三代重包

R213 的原本机发布在 Main 已停时失败，按原号读到 INTAKE 和原生 NOT_FOUND，原现场保留。Core `5efc694265` 修复同次同步拒绝，`3fc651dd0d` 配对当前正式 Agent。R214 的两个具名 PKCS12 工厂、四条口令库记录及第二代加密快照跨正式第三代发布/重包后保持业务，双侧密文归档、24 份停机原件通过。明文格式切换的旧字节缺口已记。父项 #1/#3/#12 增量，完整 3/12。[证据](../20261201/cohort-rewrap-r214/README.md)

## 2026-12-03 R211/R212 SystemUpdate 原作业冷续与 MQTT 查询

R211 在已更新、未领取 Verifier 的间隙正式 purge Deployment，同 Root 冷启动并重装后只执行原 Verifier。旧包的原作业查询返回 404。Deployment 提交 `a893fa5` 按原发布与执行回执查询，JDK 21 回归 267 项通过。原 R211 复机设备号变化，正式后继在独立 R212 新作业通过实装、UNKNOWN、COMPLETED、错号 404 和一次终态通知，16 份原件冷读。R190/R21 保留。父项 #3/#7/#12 增量，完整 3/12。[证据](../20261201/system-update-result-r212/README.md)

## 2026-12-03 R210 Wires 直接 purge 中断、冷续接与原脚本恢复

父项 #3/#12，关联 #4。Debian 13.7 ARM64 R210 原 Root 内，正式 Wires 从 installed 直接 purge 在 postrm 登记锁超时退出 1，冷启保持 half-installed 和原 Agent READY。正式 purge 续接及相同摘要的 deb 重装成功。包缺席时原快照留存、Core 仍提供脚本校验；恢复合法 Main 后原 Filter、Conditional PID 执行通过，实装 class 和 JAR 配对。两次正常关机各冷读十份原件，R190 与 R21 保留。完整 3/12。[证据](../20261201/wires-direct-purge-r210/README.md)

## 2026-12-03 R209 AB PLC DP 保留重装与正式删除

父项 #4 原第 6、7、8 组，关联 #12。新独占 ARM64 Root 从 GWT 正式卸载 AB PLC DP，包缺席时 Main 冷启恢复原配置，再装同 SHA DP 后原 Asset 实际读回四个 CIP 值。带引用 Driver 删除在派发前被拒，随后按 Asset→Driver 具名删除，冷启后均未复活，原数据与 20 份停机原件可读。265 份实装载荷配对，R209 正常停放，R208/R190/R21 保持，无新 VM。完整 3/12。[R209](../20261201/abplc-retention-r209/README.md)

## 2026-12-03 R208 AB PLC 正式 DP 热升级通过

父项 #4 第 6 组。原热升级仅升外层 DP，内层 Bundle 版本相同，Felix 跳过载荷更新。YOFC 1d0a3d2 统一两层快照版本，Core e6dd6a93fc 生成秒级 qualifier。同 Root 同一 Main 经 GWT 升序换版，Driver 与 PreparedRead 换代，原 Asset 的无效标签单独失败，其他四个真实 CIP 值及 18 份配置原件保持。46 项通过、6 项跳过，八个 DP 版本配对。R208 正常停放，R190、R21 原现场保持，无新 VM。完整 3/12。[R208](../20261201/abplc-hot-upgrade-r208/README.md)

## 2026-12-03 R207 ContainerInstance 正式产品启动及禁用冷启

父项 #4 第 6 组，关联 #12。真实 GWT 只创建一次并启用，旧包在同 Root 冷启后仍 SATISFIED、无消费者、无业务。Container f5e7571 将该配置工厂改为 immediate，137 项正式回归和 DEB/DP 打包通过。同 Root 升序换版不重发原号，实际 HTTP 20701 在浏览器和只读观察前自行恢复；禁用、禁用冷启不复活及再启用通过。267 份载荷配对，12 份原记录和三份数据关机冷读相符，原卷 inode 与内容连续。Container 普通产品启动条件结算，AB PLC 与其他原条件继续。R193 等已通过场景不重跑，R190/R21 保持，无新 VM，本轮系统容器正常停放。完整 3/12。[R207 证据与正式 SHA](../20261201/container-startup-r207/README.md)

## 2026-12-03 R206 ContainerInstance 首次消费及实际业务生命周期

父项 #4 原第 6、7、8 组，关联 #12。旧正式 provider 在真实 Docker 29.1.3 上无法连接；原引擎配置已 CORE_COMMITTED，先留证。Container f611b69 增加共同 API 协商，d4935dc 单独补齐旧测试夹具。137 项全量回归及正式 DEB/DP 打包通过，267 份实装载荷逐件配对。同 Root 正式升序换版后不重发原配置号，原四份记录和快照保持。实际 SATISFIED 无消费者经首次消费成为 ACTIVE，真实容器 HTTP 返回 20601；冷启后原卷数据连续，具名更新至 20602、正式删除及删除后冷启均通过。原三个具名业务项已新增两项原件；ContainerInstance 无额外测试消费者时的产品启动/冷启、AB PLC、其他模式与历史原件继续验收。R190/R21 保持，无新增 VM，新场景按 systemd 正常关机，完整 3/12。[R206 原件与制品 SHA](../20261201/container-factory-r206/README.md)

## 2026-12-03 R205 Filesystem Keystore 实际工厂与保留删除

父项 #4 原第 6、7、8 组，关联 #12。复用当前六仓登记的正式包，265 份实装载荷逐件相符，JDK 21 从实际安装 JAR 编译探针。已装 GWT 具名入口完成创建、真实私钥签名和 CSR、同 Root Main 冷读、具名删除及删除后冷启，原八份配置记录和密钥库摘要与 inode 连续。服务在测试前已由 Core 消费，首次激活未冒签。ContainerInstance、AB PLC 等剩余条件保持。R017 与 R193 沿已有原件不重跑；R190 原进程和 R21 原 boot 保持，无新 VM。新现场正常退出 0，清理编译副本 2304 KiB。完整 3/12。[R205 原件](../20261201/filesystem-factory-r205/README.md)

## 2026-12-03 R204 原停机核定与同号正式续启

父项 #7，关联 #3、#8、#12。console 336d52d 增加有完整原进程、StartedAt、原信号和冻结文件证明时的固定 verify-stop 阶段，接通正式 CLI 与 Cockpit 双语入口。ARM64 正式安装器 33 项回归通过。新独占 Root 中先实测运行中核定拒绝且原记录不变，再在原进程正常退出后由新会话显式核定 UNKNOWN→STOPPED，同号正式续启 COMPLETE。原配置、证书、任务数据钥和 PostgreSQL 连续。R204 正常关机并冷读完成原件，旧 R203 UNKNOWN、R190 与 R21 原现场保持，完整 3/12。[R204 正式链](../20261201/docker-stop-review-r204/README.md)

## 2026-12-03 R203 停机观察超时与原号保护

父项 #7，关联 #3、#8、#12。当前正式 ARM64 镜像与正式新安装器在独占 Debian 系统容器通过真实 Cockpit 部署和冻结。测试暂停原 Rust 进程调度后，正式 stop 阶段发送原 pidfd SIGINT，观察超时进入 UNKNOWN。恢复调度后原中心自行退出 0，新浏览器仍读原 UNKNOWN，原 stopReceipt 缺失、无新代和解除围栏。原配置、证书、任务数据钥和 PostgreSQL 连续。R203 正常关机后冷读原记录和冻结文件相符，R190/R21 保持。完整 3/12。[R203 正式回执](../20261201/docker-stop-r203/README.md)

## 2026-12-03 R202 已配置中心五类 TLS 材料故障与原件恢复

父项 #7，关联 #8、#12。复用 R201 正式 ARM64 镜像，在独占 Root 核证活跃选择器非法 JSON、断链符号链接、后继私钥缺失、客户端 CA 缺失、同钥异证书替换。五项正式进程均拒绝启动。各次按原 inode 与摘要归位后 READY，真实新浏览器沿原激活号回读 APPLIED，原 CSR、上传、初始化、PostgreSQL 和双端后继证书保持。首次浏览器等待超时已按原号只读补证。R202 两容器正常关机，R190/R21 保持，完整 3/12。[R202 正式矩阵](../20261201/console-tls-material-r202/README.md)

## 2026-12-03 R201 活跃 TLS 选择器缺失拒绝与同 Root 原件恢复

父项 #7，关联 #8、#12。旧正式镜像在已有激活回执时缺失活跃选择器，会实际回退首装证书并重建指针，维护检查也通过。console fd1f906 增加正常启动、观察和维护共用的选择器门禁，129 项回归通过。正式 ARM64 新镜像与发行归档已绑定 Git 和实装 ELF，同 Root 缺件退出 1，原选择器按原 inode 归位后 READY、原激活 APPLIED，双端证书、原 CSR 和数据库保持。R201 三容器正常关机，R190 和 R21 原现场保持，完整 3/12。[R201 正式证据](../20261201/console-tls-selector-r201/README.md)

## 2026-12-03 R200 已配置中心的 TLS 激活回执门禁与同 Root 原号恢复

父项 #7，关联 #8、#12。当前正式 ARM64 镜像在独占 Root 验证活跃后继证书完好时，两类激活回执故障均保留 READY。首次打开的 Chrome 读回同一个 UNKNOWN 原号，正式维护检查退出 1。原回执按同 Root 原 inode 归位并冷启后，原号 APPLIED 且解除维护门禁，HTTPS、gRPC、PostgreSQL 和原 CSR 连续。R190/R21 原现场保持，R200 正常关机。完整 3/12。[R200 正式回执](../20261201/console-tls-receipt-r200/README.md)

## 2026-12-03 R199 双侧历史同时满额与原号围栏

父项 #7，关联 #1、#12。现行正式 Core/GWT 在独立 ARM64 场景核证 GWT 独立未派发历史 64 条和实际 Root 签名预约 256 条同时耗尽。新备份的原号为 UNKNOWN，无 Root 预约和业务。签名归档一条 Root 预约后，独立生成代新号得到 NOT_ADMITTED，GWT 历史仍 64 条，Root 活动预约 256→255→256。Main 同 Root 重启后原备份仍 UNKNOWN、独立号和原归档可读。R199 正常关机，旧场景均保留。完整 3/12。[R199 实装回执](../20261201/dual-history-capacity-r199/README.md)

## 2026-12-03 R198 生成代业务历史 64 条容量与同 Root 正式补位

父项 #7，关联 #1、#12。现行 Core e15d27c 与 GWT e03c807 在独占 ARM64 正式实装中产生 64 份真实生成代准备和对应取消。满额第 65 号初始 UNKNOWN，Root 原预约 RESERVED、无业务原件，GWT 管理员按原号显式关闭为 NOT_ADMITTED。原首份签名归档后活动容量由 64 降到 63，正式新号补回 64。65 组物理原件、原号和同 Root Main 冷读相符。原有现场保持，R198 正常关机，完整 3/12。[R198 验收回执](../20261201/generation-history-capacity-r198/README.md)

## 2026-12-03 R197 生成代准备派发前拒绝与正式取消后准入

父项 #7，关联 #1、#3、#12。当前旧 Core 在第一份准备未关闭时，把第二份新号写成 INTAKE 后拒绝业务，GWT 返回 UNKNOWN。旧 Root 与原号留存。Core e15d27c 改为在预约和 INTAKE 前确认没有未关闭的准备。ARM64/JDK 21 回归 71 项通过，正式 Core 包与当前 GWT 在新 Root 实装。真实第二号为 NOT_DISPATCHED，Root NOT_ADMITTED。正式取消原第一份后第三号准备成功，GWT 归档与同 Root 冷读通过。64 条生成代活动历史容量尚待正式填充。原场景和后继容器均正常关机，完整 3/12。[R197 实装回执](../20261201/generation-preflight-r197/README.md)

## 2026-12-03 R196 满额未派发历史的原号终态与正式 GWT 换版

父项 #7，关联 #1、#12。GWT e03c807 复用 Root 预约/关闭证据，为本地独立未派发簿已满的新请求保存明确终态。旧版三条回归复现，修复后 50 项相关回归、正式 reactor 561 项通过。新 ARM64 独占容器正式换版后，实际 GWT 首次响应 NOT_ADMITTED，原号通过 Root 回执和归档确认，64 条旧回执与同 Root 冷读连续。R195 原 UNKNOWN、R190 原 Root 和 R21 原 boot 保留，R196 正常关机。完整 3/12。[R196 实装回执](../20261201/no-dispatch-terminal-r196/README.md)

## 2026-12-03 R195 独立未派发历史容量及同 Root 原号验证

父项 #7，关联 #1、#12。当前正式 Core/GWT 在独立 ARM64 场景由实际浏览器生成 64 条未派发历史。第 65 号保持 UNKNOWN，无原业务和预约，未重发。原首号经正式签名归档释放 1 条，新生成代准备的独立未派发证据补回 64 条。Main 重启后 65 份物理回执、被归档原号和独立 Root 围栏冷读保持。R190 和 R21 保留，R195 正常关机。完整 3/12。[R195 回执](../20261201/no-dispatch-capacity-r195/README.md)

## 2026-12-03 R194 已配置中心的活跃后继 TLS 缺件与同 Root 恢复

父项 #7，关联 #8、#12。现行 ARM64 镜像通过真实 React 生成并激活外签后继 CSR。在独占 Root 有完整首装证书时，活跃后继叶证书缺失使正式进程退出 1。原叶按原 inode 归位后同 Root READY，HTTPS 与 gRPC 恢复原后继证书，PostgreSQL 和原初始化、上传、激活及 CSR 原号只读连续。R190 和 R21 保留原现场，R194 正常关机，完整 3/12。[R194 正式回执](../20261201/console-active-tls-r194/README.md)

## 2026-12-03 R193 已发布引导半凭据拒绝与原 CSR 续接

父项 #7，关联 #8、#12。现行 ARM64 中心镜像在独立 Docker 状态卷已发布引导证书缺失或同钥异指纹时拒绝启动及安装凭据读取。原证书按同 Root 原 inode 归位后，真实新浏览器读回原 CSR 与原上传，首次配置只派发一次。实际原外签 TLS、独立 PostgreSQL 单笔安装与单管理员经同 Root 重启保持，原 CSR `INSTALLED`、原初始化 `APPLIED`。R193 正常关机，R190 与 R21 原现场保留，完整 3/12。[R193 正式回执](../20261201/console-published-identity-r193/README.md)

## 2026-12-03 R192 当前固定交接容量闭环、API2 和 R017 原件核对

父项 #7，关联 #1、#12。Core `5a188710ed`、GWT `8899f7d` 与七包装配共核对 273 件已装载荷。真实浏览器签撤 32 份授权，第 33 份有 Root `NOT_ADMITTED` 签名回执、GWT `NOT_DISPATCHED` 原回执。归档及采纳后成功补位，活动名额 32→31→32，33 份物理原件保持，同 Root Main 重启后原归档和拒绝回执仍可读。R192 已关机，R190 与 R21 原现场保留。[交接实装](../20261201/handoff-capacity-r192/README.md)

并行情景补 #4 和 #9。13 个 Deb 与 8 个 YOFC DP 的 34 个实际消费者共 43 条 API2 接线通过，11 个延迟工厂按 PID 和实现类对齐源码与发货件。五组 R017 原件 208 项冷核通过。旧防火墙 v1 Root 连续性缺口保留。完整父项仍是 #2、#10、#11，共 3/12。[包级核证与历史原件](../20261201/api2-and-r017-r192/README.md)

## 2026-12-03 R191 满额拒绝有签名终态，浏览器历史满后可继续

父项 #7，关联 #1、#12。Core `5a188710ed` 修复 GWT 固定交接满额时缺少 Root 终态，ARM64 容量回归 23 项通过。GWT `8899f7d` 修复已结算历史达到 32 条后无法重新发放，JDK 21 构建 558 项通过。新 ARM64 隔离 Root 正式安装七包，核对 273 个已装载荷。实装浏览器在 32 条合成本地已结算历史下确认原号并签发新号，两份真实授权及撤销经原 Root 核定。正式归档和 GWT 同号证明采纳通过，Main 重启后独立 HTTPS 同号冷读通过。当前双包的 32 份实际满额联合补位仍待核，完整 3/12。[R191](../20261201/handoff-capacity-r191/README.md)

## 2026-12-03 R190 实装交接凭据满额、归档释放和原号读回

父项 #7，关联 #1、#12。现行七个 ARM64 包共 273 件载荷逐件相符。真实 GWT 同一准备签发 32 份独立交接授权，独立 HTTPS 逐号撤销。第 33 份无 Root 授权、发布或启动记录，实装计算为 CAPACITY，GWT 留本地发送意图。归档原撤销号后活动项 32→31，32 份物理回执保持，GWT 确认同一归档证明，独立 HTTPS 从新会话按原号读回。Root 归档后与 GWT 确认证明后两次实际补位均未生成 Root 预留或授权。两个隔离现场原件保留。#2、#10、#11 完整通过，共 3/12。[R190](../20261201/handoff-capacity-r190/README.md) · [按共同场景归组的剩余条件](../20261201/current-parent-audit.md)

## 2026-12-03 R189 保留 R21 原围栏并核定 Docker 原启动

父项 #1、#7、#12，关联 #8。R21 在原 Root、原 boot、原锁只读核实。持久前缀已写入到 Main drop-in，worker 投影目录不可写、发布仍 UNKNOWN、启动未受理。普通预检拒绝，原号和现场继续保留。新的 Debian ARM64 独立 Root 用正式 Cockpit 复现 Docker 启动成功后就绪观察失败。撤销独立故障后，新会话按同一维护号核定 COMPLETE，原 PID、StartedAt、中心卷和数据库连续。完整仍 3/12。[R189 回执](../20261201/original-fences-r189/README.md)

## 2026-12-03 R188 正式 Cockpit Docker 中心部署和原号维护

父项 #7，关联 #8、#12。安装器本地提交 `6ebcda6` 接收两代正式 Docker 发行回执，ARM64 打包与控制 27 项通过。真实 Cockpit 核证错配拒绝、两次归档导入、前代 pair→operations、原号冻结和 pidfd 停机、正式换代，以及新浏览器观察同一原号后的显式同镜像恢复。三代实际 Main 载荷、HTTPS、原管理员、独立 PostgreSQL 和原配置代、证书与任务数据钥连续。完整仍 3/12。[R188 回执](../20261201/docker-console-host-r188/README.md)

## 2026-12-03 R187 GWT Asset CSV 克隆持久化

父项 #4，关联 #12。实际旧 GWT 保存成功后目标独有通道仍在。正式 GWT `8b28a4b` 同 Root 升序续配后，源 CSV 合并保留目标独有通道，中文替换删除该通道，源配置保持。目标实际写入从 18731 变为 18777，源保持 18711。Main 重启后新中文会话、两个 OPC UA 端点及快照读回通过。正式 JDK 21 reactor 558 项通过，八包 279 件载荷与归档相符。完整仍为 3/12。[R187 回执](../20261201/asset-clone-r187/README.md)

## 2026-12-03 R186 GWT 多字段编辑状态修复

父项 #4，关联 #12。在 R185 同一持久 Root 以正式 GWT `36a860c` 升序换版。JDK 21 正式 reactor 555 项通过，七包 273 件已安装载荷配对。实际界面交叉撤回文本、布尔和选择字段均保留其他草稿，全撤回才禁用 Apply。keep-alive 31→37 只确认一次，原七份快照保留，新快照和中文重启 readback 通过，受限 SSL 选择后撤回零写入。完整仍 3/12。[R186 回执](../20261201/gwt-dirty-r186/README.md)

## 2026-12-03 R185 原 GWT 云三成员与受限 SSL

父项 #4，关联 #12。当前七包在新 Debian 13.7 ARM64 systemd 隔离现场核对 273 件实装载荷。正式浏览器验证 Raw 三成员、单次写入后的五次回读失败和中文恢复、SSL 旧版本拒绝后中文保存、真实回环 MQTT ACK 及同 Root Main 重启后的连续性。复现撤回一个字段会错误禁用其他未提交改动，零更新。完整仍为 3/12。[R185 回执](../20261201/cloud-stack-r185/README.md)

## 2026-12-03 R184 通道 CSV 双语错误与原 14 组核证

父项 #4，关联 #12。正式 GWT 旧版在 OPC UA 通道 CSV 含错误命名空间时返回 500。后继本地提交 `46b9da5`、`d18b904` 通过 JDK 21 正式 reactor 552 项，实装同 Root 正式换版。错误文件两次返回 400，英文和中文均显示原记录号，零暂存读回和配置写入。正确文件应用、导出、Main 重启及实际 OPC UA 读回通过。八包 279 件载荷配对，逐项对照原 14 组及 API2 来源，完整 3/12。[R184 回执](../20261201/asset-csv-r184/README.md)

## 2026-12-03 R183 Cockpit 双原生中心整机维护

父项 #7，关联 #8、#12。两代正式 ARM64 原生中心与配对安装器在新的 Debian 13.7 系统容器验证错配拒绝、独立 setup pair→operations、冻结后取消、同原号停两套服务、批准后继换版及显式重启。两个 Main 与后继包配对，原设置代、两套独立 PostgreSQL 管理员记录、证书及任务数据钥保持。容器正式维护及当前候选四台 VM 仍待验。完整 3/12。[R183 回执](../20261201/native-console-host-r183/README.md)

## 2026-12-03 R182 GWT 128 条长历史并发读取

父项 #7，关联 #1、#4、#12。隔离 Debian 13 ARM64 正式 GWT 创建 64 份备份并归档首份。真实三会话在旧版复现后台预约列表导致的目标读失败。GWT 本地提交 `da26626`、`69c518f` 分段持锁和延长本地只读等待。JDK 21 正式 reactor 550 项通过，同 Root 原制品升序安装。运行态与系统容器冷启各 21 次目标读取和 3 份同时进行的后台列表通过，128 条历史无重漏，64 份原件及原归档保持，零写入与 273 件载荷核对通过。完整 3/12。[R182](../20261201/gwt-concurrent-history-r182/README.md)

## 2026-12-03 R181 修复 Deployment 门禁期间的 Agent 冷启动

父项 #3、#12，关联 #9。Agent 本地提交 `30d02f5`，Linux ARM64 99 项回归通过。采用正式 `native-nonroot-v1` 后继包在独立 Root 重现 Deployment 直接 purge 的半安装状态。同 Root 冷启时原门禁继续拒绝 Main，非 root Agent 已 active，真实本机 socket 可用。沿原 dpkg 状态完成 purge 和重装后合法 Main 恢复，Agent 保持冷启调用，原授权和 273 件实装载荷通过。完整仍 3/12。[R181](../20261201/deployment-agent-fence-r181/README.md)

## 2026-12-03 R180 Deployment 直接 purge、冷续接与 Agent 启动缺陷

父项 #3、#12，关联 #9。真实 FileMove 作业完成后从已装态直接 purge，登记锁导致 postrm 退出 1，包半安装。原 Root 冷启保持正式 Main 断言，旧 Agent 冷启因该断言退出。按同 Root 原 Debian 状态续接，完成 purge 并保留重装，实际 Main、FileMove provider 和 15 份原件回读通过，旧 Agent 在完成 purge 后恢复。完整仍 3/12。[实装](../20261201/deployment-direct-purge-r180/README.md)

## 2026-12-03 R179 已绑定网关的正式配套与原任务连续性

父项 #3、#9、#12，关联 #4、#7、#8。独立 Debian 13 ARM64 已绑定网关通过原 R017 同号停启和 Core 与 Networking 正式配套换版。只配置 Core 拒绝原号完成，两包配置后原号 APPLIED，原三项授权 READY。签名交接验证原数据目录 inode，原证书与执行库和 WAL 保持。显式恢复远程后同绑定代复连，三笔原任务逐行不变，两笔后继任务通过。实装七包 273 件载荷和实际 Core 脚本 provider 核验通过。完整仍为 3/12。[R179 证据](../20261201/enrolled-companion-r179/README.md)

## 2026-12-03 R178 Core 与 Networking 正式配套和原 R017 激活

父项 #3、#9、#12，关联 #4、#5。当前 Core 与新 Networking 正式档案在新独立 Root 配套登记。仅 Core 已配置时原号完成拒绝，两包妥后按原号发布，peer、材料读取和远程开关三份原授权 READY。原 R017 号经实际 Cockpit 显式激活，合法 Main、非 root Agent、原 H2 业务和 273 件载荷通过。待验边界与故障原件见证据，完整仍为 3/12。[R178](../20261201/core-companion-r178/README.md)

## 2026-12-03 R177 SQLCipher 原生发行与 R017 加密业务保全

父项 #9，关联 #3、#4、#12。恢复 125 项 H2 与 SQLite provider 回归所需的共同测试合同。修复 SQLCipher DP 原生声明及正式 Core 的私有框架缓存。实际 JVM 保持 /tmp noexec，按制品摘要加载 JNI。用当前 Core 与 Agent 的新授权现场通过 GWT DP 安装、R017 原号停启、Deployment 和原生库独立 purge、重装及原加密业务读回。原现场的直接换版为旧 peer scope 拒绝，无 R017 派发。历史 v1、其余组合和最新候选四机继续待验，完整 3/12。[R177](../20261201/r017-sqlcipher-r177/README.md)

## 2026-12-03 R176 linked-runtime 迁移、R017 与 H2 原数据

父项 #9，关联 #3、#4、#12。实际 linked-runtime 正式拒绝直接迁移，按已装 Cockpit 停 Main、Networking 正式移除、配对迁移、原包重装后成为 disabled vendor。相同 R017 回执经 Core 当前后继正式解包、配置和单次显式激活。原文件型 H2 数据和原配置号读回，七包 273 件载荷及 API2 核对通过。历史 v1 原根与围栏、其他组合及候选四机继续待验，完整 3/12。[R176 证据](../20261201/r017-linked-migration-r176/README.md)

## 2026-12-03 R175 实装 OPC UA 专用编辑和实际读写

父项 #4 原第 3、5 组，关联 #3、#12。新 Debian ARM64 隔离 Root 正式安装七包。英文 GWT 实际创建 Driver 和 Asset，配置端口、导入导出 CSV，拒绝错类型数据。独立 OPC UA 客户端确认正式读写。正常重启同 Root Main，原快照摘要及通道保持，英文和中文新会话均可读回。本轮签收这一条路径，完整父项仍为 3/12。[R175](../20261201/asset-ui-r175/README.md) · [逐项缺口](../20261201/current-parent-audit.md)

## 2026-12-03 R174 中心与 Agent 协议联合换版

父项 #8，关联 #3、#7、#12。两个中心版本和两个 Agent DEB 核对同一原协议归档。在新 ARM64 隔离现场先冻结并更换中心，再按原号保留式升级 Agent，完成三种实际组合。原绑定、密文和密钥保持，七笔实际任务成功，前五笔原结果可读。完整 3/12。[R174](../20261201/protocol-lineage-r174/README.md)

## 2026-12-03 R173 正式 Docker 任务数据钥状态与恢复

父项 #8，关联 #7、#12。正式中心状态入口与启动使用同一数据钥路径，无须设置旧变量。实际浏览器通过原钥备份、轮换、旧备份拒绝、匹配备份暂存和同卷恢复。原三笔任务重新加密后可读，恢复前后密文和结果保持。完整 3/12。[R173](../20261201/center-task-key-r173/README.md)

## 2026-12-03 R172 中心发布地址和网关新地址联合验收

父项 #7，关联 #3、#8、#9、#12。正式 ARM64 中心发布新 HTTPS 地址并按原号读回，旧地址写入 403。改址前后网关 socket、PID 与原连接纪元保持。网关随后经 Cockpit 换址并实际重连；中心同卷重启后按新地址登录，原回执和三笔原任务保持。实际发现 Docker 首装的任务数据钥状态仍读取旧环境变量，列入 #8。其余原条件继续验收，完整 3/12。[R172](../20261201/center-origin-r172/README.md)

## 2026-12-03 R171 已绑定网关迁移同一中心主机名

父项 #7，关联 #3、#9、#12。已装 Cockpit 拒绝同 CA 异公钥的新 HTTPS 地址，原地址保持。发布实际同中心新主机名后，同一绑定代 mTLS 恢复、原维护号 READY、合法 Main、原 CSR 及三笔 PostgreSQL 回执保持。中心发布地址维护及最终候选部署仍待，完整 3/12。[R171](../20261201/transport-host-r171/README.md)

## 2026-12-03 R170 原维护号跨 Core 后继及临时启动策略

父项 #9，关联 #3、#12。Debian ARM64 `enabled-runtime` vendor Main 经实装 Cockpit 明确停机。当前 Core 后继正式解包、配置，原 `STOPPED` 回执未变。新浏览器按原号显式激活，原四单元恢复，实际 Java Main 持写租约，启动选择和原快照及执行库保持。完整 3/12。[R170](../20261201/r017-runtime-upgrade-r170/README.md)

## 2026-12-03 R169 条件计划的工厂类型准入

Core `74ac9271a9` 在派发前按已登记静态 metatype 核对工厂属性。两项旧代码回归均失败，修复后配置模块 311 项通过。正式 ARM64 七包实装核对 273 件载荷。已装 GWT 对错类型原号返回 `REJECTED / INVALID_ARGUMENT`，CM、服务和快照保持，未创建派发意图。合法 MQTT 前后真实投递，同 Root 新 Main 只读核对原拒绝号。完整 3/12。[R169](../20261201/factory-types-r169/README.md)

## 2026-12-03 R168 MQTT 延迟工厂和原回执跨 Main 重启

父项 #4 原第 4、6、7 组。Debian ARM64 实装正式七包，核对 273 件载荷。已装 GWT 具名创建后由 Core 消费 MQTT transport，独立订阅者收到两次 QoS 1。正常重启 Main 后逻辑 PID、原操作和快照摘要保持，底层 CM 实例号如实记录变化。直接服务端入口的错误类型准入仍待修复。历史延迟工厂清单及其他 provider 继续待核。完整 3/12。[R168](../20261201/factory-lifecycle-r168/README.md)

## 2026-12-03 R140 交还候选最终摘要与发布续接

R140 正式 ARM64 Core 已落地交还候选的最终摘要检查。登记提交 116 项通过，安装载荷专项 8 项通过，独立现场正式暂存、准备和无来源拒绝通过。R139 的真实 NM 写者交还、换内核启动代与 Main 冷启待验，完整 3/12。[证据](../20261201/nm-handback-publication-r140/README.md)

## 2026-12-03 R138 Core 升级保留原 framework 围栏

R138 已修复 Core 换版丢失原 framework 围栏。Debian 13 ARM64 隔离 systemd 容器以正式 dpkg 验证三次 iF 中断及原号续配，原目录和两个围栏身份、ctime、内容连续。独立 VM 的真实 NM 交还、冷启与再次接管待验；完整 3/12。[实装](../20261201/nm-framework-r138/README.md)

## 2026-12-02 R137 Core 升级后原启动围栏失配

R137 正式 ARM64 Agent 和 Core 完成实装。Core 换版后，原 framework 目录 inode 改变且两份围栏缺席，Agent 原号核验拒绝，交还未发布。升级前关机快照和升级后现场均保留，父项仍为 3/12。[实机证据](../20261201/nm-native-handback-r137/README.md)

## 2026-12-02 R136 Core 正式接收候选与退役网络来源核验

在 R133 原机，Core 验证并收下候选，准备同号恢复计划。正式 ARM64 Agent 在原锁内证实 NM 事务、双份逆向回执与当前持久和已应用字段。原普通发布器拒绝以网络证明取代恢复 Main 停机回执。下一步接入退役交还发布授权、核验中断、冷启和再次接管。完整 3/12。[R136](../20261201/nm-native-handback-r136/README.md)

## 2026-12-02 R135 已确认网络配置的交还候选

R133 原快照仍保存 LAN .10，已归档真实 NM 事务与当前同 UUID 的实际地址均为 .12。在原网关验证独立候选仅改一个字节，安装版 Core 成功解码并核对原件。写者交还、正式冷启与再次接管待验。补 #3、#5、#6、#12，完整 3/12。[R135](../20261201/nm-native-handback-r135/README.md)

## 2026-12-02 R134 派发已落盘而内核未接受的真实中断

新 ARM64 网关的原接管号在派发文件持久发布后中断，实际规则集与内核代际保持。重复 apply 通过原意图检查后因缺少下一代回读退出 1。原号继续 OUTCOME_UNKNOWN。冷启恢复已确认防火墙和 NAT，保留旧派发文件，新启动代无逆向派发。R133 成功现场用于后续交还与再次接管。补 #3、#5、#6、#12，完整 3/12。[R134](../20261201/nm-native-interruption-r134/README.md)

## 2026-12-02 R133 退役逆向两处真实进程中断

独立 ARM64 实机在批准后派发前、内核生效后回执前分别终止了安装版 CLI。原号分别读到 PREPARED 和 OUTCOME_UNKNOWN，沿原锁正式续接后内核只从 3 增至 4；新冷启的独立回执、原号、三口 profile 与自动 NAT 均已核验。派发记录已落盘但内核尚未接受的中断窗口、正式交还和再次接管待核。补 #3、#5、#6、#12，完整 3/12。[R133](../20261201/nm-native-interruption-r133/README.md)

## 2026-12-02 R132 正式退役逆向、原号与下一次冷启

正式网关按已准备摘要执行真实逆向。120 条规则恢复，43 条共享规则和 2 条自动 NAT 保持。首次响应丢弃后同号查询、重复调用和同 Root 冷启均通过，原证据和退役围栏保留。正式交还、再次接管与进程中断矩阵待核。补 #3、#5、#6、#12，完整 3/12。[R132](../20261201/nm-native-inverse-r132/README.md)

## 2026-12-02 R131 退役后逆向批次与隔离内核实测

R131 正式安装的 ARM64 Agent 沿 R130 原接管号核验退役后逆向批次。两次审查和独立重算的摘要一致。在独立网络命名空间实测内核应答，120 条规则恢复原始参数，43 条共享规则和 2 条自动 NAT 保持。原网关的正式逆向派发、冷启交接与再次接管待核。补 #3、#5、#6、#12，完整 3/12。[R131](../20261201/nm-native-inverse-r131/README.md)

## 2026-12-02 R130 正式退役及同 Root 冷启

R130 在独立 ARM64 网关验证正式退役。真实 NM 写入处于 WAIT_CONFIRM 时拒绝退役，沿原号回滚归档后退役成功。同 Root 冷启后 Core 启动受阻，Agent、NetworkManager、原 NAT 和退役回执均经实测。跨启动原生逆向及重新接管待核。补 #3、#5、#6、#12，完整 3/12。[R130](../20261201/nm-native-retirement-r130/README.md)

## 2026-12-02 R129 原接管的停机态来源只读实机验收

Agent `b1b016a` 增加绑定原接管号和确认令牌的本机 Root `stopped-source`。ARM64 正式包沿 R128 原 Root 保留式升级，新冷启后实际停服完成两次一致的来源复核。已装 Agent 与 NetworkManager 持续运行，原围栏、内核 NAT、确认指针及历史回执保持。运行态、非 Root 和错误 ID/令牌均拒绝；合法 Core 原 FD9 重启与 broker 登记通过。正式退役与原号逆向仍待核。补 #3、#5、#6、#12，完整 3/12。[R129](../20261201/nm-native-stopped-r129/README.md)

## 2026-12-02 R128 实机多 WAN、实际 NAT 命中及冷启复验

独立 ARM64 现场按正式制品完成一 LAN 双 WAN 接管。非 root Agent broker 拒绝缺少备用口的提案，接受完整 schema 2 矩阵并确认归档。主、备、恢复三个阶段在初次和同 Root 冷启后共六次收到真实 UDP 回包，逐包命中对应 Agent NAT，确认回执和管理路由保持。首轮冷启拒绝、夹具修正和最终关机均已留证。补 #3、#5、#6、#12，完整 3/12。[R128](../20261201/nm-native-nat-r128/README.md)

## 2026-12-02 R126–R127 已确认自动 NAT 冷启与正式保留升级

Agent `edbe152` 将原确认 NAT 随原防火墙在同代际批次中恢复，`72692b2` 修复正式保留升级对固定 NM 启动模板的包校验。R124 同 Root 以原维护号正式升版，再两次冷启通过。合法 Main、原双口配置、原确认 NAT 与原回执连续，重复恢复不改内核代际。登记后正式 broker 后继实际写入并回滚、归档。补 #3、#5、#6、#12，完整 3/12。[R126–R127](../20261201/nm-native-nat-restore-r127/README.md)

## 2026-12-02 R125 已确认自动 NAT 的同 Root 冷启缺口

R124 原安装冷启，系统转发关闭时保留防火墙与 Core 的拒绝证据。由夹具系统所有者持久启用转发后，原共享基线、legacy NAT、合法 Core、两份实际 NM 配置及原回执恢复。直接 `nft` 证实已确认的 `inet yofc_nm` 仍缺席；等待真实 JVM 登记后正式 writer Review 和 Source 返回 `UNSUPPORTED`。原事务与原件保持，VM 正常关机。补 #3、#5、#6、#12，完整 3/12。[R125](../20261201/nm-native-nat-cold-r125/README.md)

## 2026-12-02 R124 正式非 root broker 的自动 NAT 与原号回滚

ARM64 新实机按真实 Kura LAN/WAN 角色完成原接管。相反方向被拒，正向分别实写、创建内核 MASQUERADE、回滚并退役新表，以及确认保留并绑定归档回执。原租约、原规则、WAN profile 和主路由保持。已正常关机，原件保留。逐包判定、多 WAN、NAT 冷启与退役逆向仍待核。补 #3、#5、#6、#12，完整 3/12。[R124](../20261201/nm-native-nat-r124/README.md)

## 2026-12-02 R123 真实 NM WAIT_CONFIRM 与 R017 停机拒绝

Agent `94aeae8` 修正 R017 对正式 writer Root 和原事务组的核验。ARM64 正式包在隔离实机完成接管和持久写入。真实 broker 事务待确认时，正式停机命令用旧、当前审查摘要均退出 1，服务、数据库、原意图和检查点保持。同号回滚归档后恢复允许停机。两台本轮测试 VM 已先后正常关机，原现场保留。补 #3、#5、#6、#9、#12，完整 3/12。[R123](../20261201/nm-native-r017-r123/README.md)

## 2026-12-02 R122 同 Root 自动冷启与规则等价补证

ARM64 隔离实机定位 dracut 早期 DHCP 并限制夹具隔离口。冷启后原持久配置自动激活，合法 Core Main、真正的 NM broker 写入、回滚及原回执连续通过。重复发布前后规范内核见证、双族摘要、代际和三份回执一致。旧 R017 在原生事务目录上误用组身份，已记录实际拒绝。补 #3、#5、#6、#9、#12，完整 3/12。[R122](../20261201/nm-native-cold-r122/README.md)

## 2026-12-02 R121 独立共享基线、同 Root 冷启恢复与实际写入

R121 在新 ARM64 隔离网关验收原 Networking 基线独立发布、43 条共享规则和 114 条 Agent 托管规则、同 Root 同原号恢复与 rebind、正式 Core Main 重新登记。隔离网口冷启另选连接，原持久 profile 保持。经正式 NetworkManager 激活原 profile 后，实际 broker 再写入、回滚、归档通过。原租约及原事务保持。自动激活、重复调用时的原始输出比较、NAT/R017 与逆向仍待核。补 #3、#5、#6、#12，完整 3/12。[R121](../20261201/nm-native-cold-r121/README.md)

## 2026-12-02 R120 Core 冷启门禁实机正负验收

R120 以正式 ARM64 修正版完成独立实机正负验收。首个受管 JVM 完成原号到 COMMITTED，Agent 实际写入并归档。新启动代的共享基线仍缺，Core 条件退出 1，未派发 JVM。NM 与非 root Agent 正常，broker 拒绝，原状态保持。下一轮实现独立发布再复验冷启恢复及 rebind。补 #3、#5、#6、#12，完整 3/12。[R120](../20261201/nm-native-cold-r120/README.md)

## 2026-12-02 R119 洪泛规则实证与首次受管启动准入

R119 实机逐条核定早期 Networking 洪泛防护为 IPv4 17 条、IPv6 26 条。正式 Core 新准入在普通启动允许 JVM，在首次受管启动因准入进程组不符拒绝。原启动意图已发出，回执缺失，保留原号。实机以指定组和空能力集单独冷读同启动代成功，源码已修正。补 #3、#5、#6、#12，完整 3/12。[R119](../20261201/nm-native-cold-r119/README.md)

## 2026-12-02 R118 ARM64 正式包冷启与共享基线拒绝

R118 正式配对包在隔离 ARM64 实机完成同原号跨冷启复验。恢复单元早于 NM 和 Core，因 43 条原共享规则的独立基线缺失，在写入前返回 CONFLICT。原租约及原 NM 事务回执保持，Core 仍启动。补 #3、#5、#6、#12，完整 3/12。下一轮核定独立发布方及 Core 冷启准入。[R118 实机及证据](../20261201/nm-native-cold-r118/README.md)

## 2026-12-02 R117 同 Root 冷读与 native firewall boot 候选

R116 持久 NM、原接管租约和三笔历史跨启动保持。新 JVM 已注册，实际 broker 来源返回 CONFLICT，冷启规则为空，停机态拒绝当前所有者。已生成接入固定 Root 的正式 ARM64 boot 候选，待新现场验证真实内核恢复及 rebind。补 #3、#5、#6、#12，完整 3/12。[R117 实机和候选](../20261201/nm-native-cold-r117/README.md)

## 2026-12-02 R116 正式非 root Agent 的实际 NM 写入

Core vendor 启动配对通过。真实、同原号的双围栏、Java 排空、内核与策略初始化、启停、新 JVM 归属和租约提交均通过。正式 Agent 经 broker 对同一隔离网卡完成实际写入、显式回滚、确认、到期恢复和三笔原号归档。退役后的原 native inverse、跨 boot 恢复、停机态观察、真实 NAT 和 R017 待核。补 #3、#5、#6、#12，完整 3/12。[R116 源码、制品和原号证据](../20261201/nm-native-startup-r116/README.md)

## 2026-12-02 R115 已安装 Agent 启动准入与 Core 助手

R114 ARM64 正式包在独立实机的 Agent 预启动检查返回 0，Core 合法 Main 与非 root Agent 注册通过。Core 的独立防火墙助手拒绝该 Main drop-in，双族规则未生成，到此尚未创建接管 Root 或原号。R115 来宾正常关机。补 #3、#5、#6、#12，完整 3/12。[R115 实机证据](../20261201/nm-native-startup-r115/README.md)

## 2026-12-02 R114 正式配对的启动配置

正式 ARM64 包加上可审查的 opt-in Core 启动配置，Rust 310 项和 Root Python 41 项通过。实机核对包内容及有效配置。首装遇到克隆回环解析，续跑的路径错误导致 SSH 中断，ACPI 超时后 R114 被强停停放。尚无实际 startup peer 准入和 broker 写入证据。补 #3、#5、#6、#12，完整 3/12。[R114 证据](../20261201/nm-native-startup-r114/README.md)

## 2026-12-02 R113 正式启动准入

ARM64 Agent 接入原号启动控制器，正式打包和软件包实装通过。Core 合法 Main 启动并持锁，Agent 正式预启动检查拒绝新增 JVM 参数 drop-in。未生成 writer Root、围栏或原接管 ID。下一轮补正式包准入，再核证新 JVM 提交原租约和实际 broker 写入。补 #3、#5、#6、#12，完整 3/12。[R113 实装与拒绝证据](../20261201/nm-native-startup-r113/README.md)

## 2026-12-02 R112 实际 Kura JVM 读取原模板与策略

正式 ARM64 非 root Agent 为同一注册 JVM 提供原确认视图。双围栏完成、策略未初始化时双拒绝，初始化后按同原号验证真实密文、结构化策略修订 1 和实际内核布局。错误计划和越界分片拒绝。接管仍 FENCED，缺租约禁写。补 #3、#5、#6、#12，完整 3/12。[R112 证据](../20261201/nm-native-core-views-r112/README.md)

## 2026-12-02 R111 实际 Kura 排空、内核转交和策略初始化

正式 ARM64 非 root Agent 在实际双围栏和 JVM 排空后完成原 nft 批次，114 条原规则带接管标记且规则总数不变。初始化修订 1 与原号读回通过，接管仍 FENCED。无租约时业务 broker 禁写。补 #3、#5、#6、#12，完整 3/12。[R111 证据和产物](../20261201/nm-native-transfer-r111/README.md)

## 2026-12-02 R110 正式非 root Agent 的双围栏

ARM64 实机核对实际注册 JVM、原号和 Root 权限后一次发布两份围栏，原号 FENCED，原件与摘要在重复请求拒绝后保持。无提交租约时 broker 保持禁写。补 #3、#5、#6、#12，完整 3/12。[R110 源码、制品和实装](../20261201/nm-native-fence-r110/README.md)

## 2026-12-02 R109 真实 Kura 防火墙配对源与加密接管准备

ARM64 正式 Agent 同 Root 续配后，实机两族 writer 源通过，正式预览覆盖 58 条链、114 条原规则。过期摘要被拒绝，真实 Kura 模板 READY，原号接管 PREPARED 并可原件冷存。未发布围栏，实际 broker 写入仍待验。补 #3、#5、#6、#12，完整 3/12。[R109 现场、制品和回执](../20261201/nm-firewall-source-r109/README.md)

## 2026-12-02 R108 新 writer Root 与注册 Kura 接管入口

正式 ARM64 Agent 验证专用 Root 原号初始化和接管预览。实际 JVM 在 writer 模型查询返回 UNSUPPORTED，原角色和存储防火墙读取成功，未创建导出或接管意图。ARM64 定向 164 项通过。补 #3、#5、#6、#12，完整 3/12。[R108 源码、制品和实证](../20261201/nm-commissioning-r108/README.md)

## 2026-12-02 R107 受托入口与 R017 写入日志门禁

正式 ARM64 Agent 的受托入口在缺原租约时禁写。正式 R017 从独立写入 Root 读到当前协调器的 PREPARED 夹具后拒绝停机。真实 Kura 租约及经 broker 的实机写入仍待验。补 #3、#5、#6、#9、#12，完整 3/12。[R107 源码、制品和实装](../20261201/nm-delegated-writer-r107/README.md)

## 2026-12-02 R106 五种 NetworkManager 副作用绑定原事务

ARM64 正式包、141 项定向回归、实际 NM 确认和回滚、换锁后保留原意图均已核证。正式 broker 仍拒绝无接管租约时的写入。补父项 #3、#6、#12，完整 3/12。[R106 制品和实机证据](../20261201/nm-bound-effects-r106/README.md)

## 2026-12-02 R105 正式 broker 绑定当前 Kura 所有者

新 ARM64 实装核对 READY、合法 Java Main、注册 JVM 和原系统变更锁。在缺原接管回执时保持禁写，拒绝调用者伪造所有者。ARM64 定向回归 146 项通过，5 项忽略。父项 #3、#5、#6、#12 补证，完整 3/12。真实原租约正向、五种动作、NAT 与 R017 继续待验。[R105 产物和实证](../20261201/nm-kura-owner-r105/README.md)

## 2026-12-02 R104 非 root Agent 写入审查实装

独立 ARM64 实装正式 Agent 和配套包。在实际服务中验证原锁交接、无接管记录时拒绝写入、锁竞争、未授权直接对端及配套移除重装。父项 #3、#5、#6、#12 补证，完整 3/12。实际 Kura 授权和五种动作的正式派发待接通。[制品与实机证据](../20261201/nm-writer-review-r104/README.md)

## 2026-12-02 R103 写入 broker 的原锁交接

Linux 从原描述符核对实际独占锁。ARM64 上验证独立进程接收后维持原锁，另开同 inode 的描述符被拒绝。跨 UID 试验核对私有路径无需 DAC 读取覆盖。父项 #3、#6、#12 补证，完整累计 **3/12**。正式接管授权和派发仍待核验。[制品和回归](../20261201/nm-lock-handoff-r103/README.md)

## 2026-12-02 R102 原系统变更锁实机复验

协调器回归 132 项、Linux ARM64 串行锁测试 7 项通过。正式 Agent 和观察包在隔离 Parallels 实装，真实 NetworkManager 确认与回滚通过。换锁后无检查点或配置改变，原意图未决保留。父项 #3、#6、#12 补证，完整累计 **3/12**。[实机、制品与退出码](../20261201/nm-lock-r102/README.md)

## 2026-12-02 R101 真实 NetworkManager 写入及检查点回执

独立 Ubuntu ARM64 实测持久写入、设备应用和原回滚应答后的激活竞态。正式两代 Agent 同 Root 升级后按原号核定回滚，新配置及新操作分别回滚和确认。保留三份原回执、实装包、失败及修复记录。正式非 root 窄委托与实际 Kura 所有权、NAT 及 R017 继续待核。父项 #3、#6、#12 补证，完整累计 **3/12**。[实装和回执](../20261201/nm-mutation-r101/README.md)

## 2026-12-02 R100 NetworkManager 持久有线配置实装预览

新 Ubuntu ARM64 Parallels 已确认同一持久有线配置的正式 Agent 预览、真实来源变化和冷启后的过期摘要拒绝。预览保持地址、路由、持久配置及设备应用版本，冷启时先拒绝外部临时配置，激活原 UUID 后复验通过。父项 #3、#6、#12 补证，完整累计 **3/12**。[实装、源码、制品和退出码](../20261201/nm-wired-preview-r100/README.md)

## 2026-12-02 R94 原生系统写入与停机并发门禁

新 Debian ARM64 在实际原锁上核证写入先持锁时停机拒绝、停机先持锁时原生写入被阻塞且共享观察继续。真实 systemd 停机、同号回执和单独激活通过，原数据连续。补 #9 与 #12，完整累计 **3/12**。[实装、制品和原件](../20261201/maintenance-lock-r94/README.md)

## 2026-12-02 R93 NetworkManager 事务停机门禁

将 NetworkManager 协调及接管原件纳入 R017。在新 Debian ARM64 实装，协调器生成的 PREPARED 测试日志使 Cockpit 和后台拒绝停机，原单元、路由与数据库连续。补父项 #9 与 #12，完整累计 **3/12**。[实装、制品和原件](../20261201/nm-maintenance-r93/README.md)

## 2026-12-02 R92 R017 持久原意图与同号维护

新 Debian ARM64 在正式 Cockpit 实装验证确认停机、刷新后按原号核定、隔离授权与单独激活。真实停机回执缺失时原号保持 UNKNOWN，原数据和开机策略连续。父项 #9 和 #12 补证。完整累计 **3/12**。[实装及原件](../20261201/maintenance-stop-r92/README.md)

## 2026-12-02 R91 Cockpit 网关停机前审查

独立 Debian ARM64 正式安装 Agent、Core、五个 Java 配套组件与 Cockpit。管理员读取真实执行库和 16 个事务域，普通用户拒绝，前后同 Root 的进程与数据摘要一致。父项 #9 和 #12 补证。持久原意图、明确停机和原号恢复链仍待接通。累计 **3/12**。[实装、制品和命令退出码](../20261201/maintenance-review-r91/README.md)

## 2026-12-02 R67 配置 reader 配对发行与原快照冷升级

独立 Debian 从 R65 解包 R67 后停机，同 Root 原号配置完成，后继 Main 实际恢复原 19 组件快照且单次通知。累计 3/12。[R67 实装](../20261201/reader-upgrade-r67/README.md)

## 2026-12-02 R66 正式 Core 回滚预检与成功事件

修复 R65 延迟服务获取后配置锁等待。新 Debian ARM64 实装两次快照及一次成功回滚各收一条事件，回滚返回原第一份快照 ID。累计 3/12。[复验原件](../20261201/rollback-owner-r66/README.md)

## 2026-12-02 R65 正式 Core 实装与回滚预检的锁等待

正式包 17 次构建通过。实装 Main 的快照通知和显式回滚拒绝零通知通过，成功回滚被延迟服务激活期间的元数据锁阻塞。累计 3/12。[实装和原始线程栈](../20261201/config-deb-r65/README.md)

## 2026-12-02 R64 配置修改事件与实际 CM 来源

快照与回滚被拒时不再提前通知，正常两次快照一次回滚实收三条会话事件。两个直接写入方的标准 CM 事件均引用 CM provider。累计 3/12。[证据与剩余范围](../20261201/config-audit-r64/README.md)

## 2026-12-02 R63 直接 CM 写入及原 14 组逐项核证

按保留的逐项原文拆回全部 14 个编号。原第 7 组补验直接 CM 写入后旧修订拒绝、非 DS 注册更替后原配置投递。累计 3/12。[逐项表](../20261201/original-groups-current.md) · [R63](../20261201/direct-cm-r63/README.md)

## 2026-12-02 R62 七个 API2 迁移项与四包实际接线

21 个消费者的 26 条接线已核对，OPC UA/Wires 的 LONG 精度与 Position 独立超时均通过。父项 #4 仍开放，累计 3/12。[七项与原件](../20261201/api-wiring-r62/README.md)

## 2026-12-02 R61 配置 API 历史客户端配对

父项 #4 补验 1.2/1.8 客户端对当前 1.9 导出与真实配置服务的配置读取，49 个现行配置及回执测试通过。完整父项 3/12。[运行原件](../20261201/config-api-r61/README.md)

## 2026-12-02 R60 Wires 下载服务缺席提示

GWT 本地主线 789e6f9 经正式升级，在实装 Chrome 中验证 XML、服务缺席 503 提示与恢复后的 JSON。完整父项仍为 3/12。 [R60 实证](../20261201/wires-download-error-current.md)

## 2026-12-02 R59 实装备份满额后的原预约关闭与归档

64 份成功原件经归档、新号准入及冷启保持；满额原号经正式关闭并保留独立元数据回执。父项 #7、#1 补证，累计 **3/12**。 [R59 核验](../20261201/gwt-backup-capacity-current.md)

## 2026-12-02 R58 GWT 备份归档与同 Root 冷读

父项 #7 增补首份备份的正式归档、Root 原件、同 Root 冷读及原下载摘要。第二原号 UNKNOWN 只读保留。容量上限及满额后继续准入仍在原台账内，累计 **3/12**。 [R58 证据](../20261201/gwt-history-archive-current.md)

## 2026-12-02 R57 中心生成 CSR、原上传回执与旧格式核证

当前正式 ARM64 中心和新 PostgreSQL 实测中心生成 CSR、外部签发、错误和成功上传的响应分别中断、刷新按各自原号读回。首次配置只引用中心 CSR，原号 APPLIED，实际证书和原私钥经同卷重启保持。新续期申请验证旧上传格式，服务器 SIGNED，浏览器在缺独立上传编号的原跟踪中保持 UNKNOWN，实际 TLS 未变。历史登记路径缺失已留证。中心和库正常退出，补 #7、#9、#12，完整累计 **3/12**。 [实装、三类原号及证据](../20261201/server-csr-origin-current.md)

## 2026-12-02 R56 中心首次凭据续接

Rust 本地提交 `80897d5` 改用同卷私有准备目录，完整同步后一次发布。实际旧镜像遇签发失败保留旧两文件、重启拒绝；新镜像复验保留旧无凭证对照。独立新卷签发失败后，同容器重启保持原私钥和请求配置，再次重启保持完整凭据。Chrome 使用原安装 ID 一次配对、一次初始化，PostgreSQL 仅一笔提交，原回执 APPLIED。现行 ARM64 镜像、运行中 ELF、两停机和目录清理均核对。补父项 #7、#12，完整累计 **3/12**。 [源码、镜像和实装证据](../20261201/console-bootstrap-recovery-current.md)

## 2026-12-02 R55 中心首次配置与首个 TLS 原号核定

正式 ARM64 中心使用独立 PostgreSQL 和两个独立卷。React 实测发布地址与证书不匹配时原号拒绝且空库无业务表，更正后原号 APPLIED。首次 TLS 生效的回执写入故障在新卷独立注入。新证书已经实际呈现，原号保持 UNKNOWN；同容器和原卷正常重启，新浏览器仍只读原号，审计只有一次请求。历史原现场的安装、原号和围栏原件未能配齐。中心与库均正常停放。补父项 #7、#8、#12，完整累计 **3/12**。 [制品、故障、截图和退出码](../20261201/console-tls-first-current.md)

## 2026-12-02 R54 实装 GWT 中心地址暂存与冷读

新 Debian 13 ARM64 独立 Root 先装正式 Agent，再装 Core 和 GWT。Kura 生成新 CSR，外部 CA 签回，浏览器实测材料缺失无派发、非 HTTPS 拒绝、合法地址暂存、不同地址覆盖拒绝和原号回读。修正 Agent 单元仅临时启动的夹具设置后，完全关机冷启证实 Main 与 Agent 自启、远程仍关闭。新浏览器只读恢复同一暂存和逐字节相同的公开 CSR。隔离 VM 已正常关机。父项 #7、#9、#12 补证，完整累计 **3/12**。 [现场、失败复核与退出码](../20261201/gwt-center-address-current.md)

## 2026-12-02 R53 实装 GWT 部署包与快照下载

在独立 Debian 13 ARM64 以四份正式包实装 GWT、Deployment 和 Wires。Chrome 验证本地文件和 URL 安装、25 MiB 上限、竞争返回 429、三个实际 OSGi 包全部 ACTIVE、Wires 下载的 503 与恢复，以及指定 PID 的快照下载。四份 DEB、七个已装 JAR、合法 Main 和 Core READY 回执核对通过。测试 VM 已正常关机。补父项 #7、#12，完整累计 **3/12**。 [实装、失败复核和退出码](../20261201/gwt-file-boundaries-current.md)

## 2026-12-02 R52 Core JWT 实装与父项 #11 通过

当前 ARM64 Core 正式安装后，实测 JWT 签发、续期、旧代撤销、改密、删除重建和并发控制。同 Root 冷启后两张仍未到期的旧刷新凭据都被拒绝，原签名证书与改后的口令保持，READY 验签通过。重核 18 仓来源、11 个官方及 CloudCat 独立已审查游标，按原冻结范围核证 #11；完整累计 **3/12**。隔离 VM 已关机。 [实装、源码游标和退出码](../20261201/core-jwt-family-current.md)

## 2026-12-02 R51 原 GWT 冻结上游条目与实际可选服务

GWT 已在本地 `c2e6320` 合入按请求发现与附加 Wires 成对厂商校验。JDK 21 正式 clean install 共 548 项测试通过。独立 Debian 13 ARM64 实装 Wire Graph 与 Drivers and Assets，实际服务缺席时入口隐藏，恢复后 HTTP GWT RPC 均回到成功。同一 Main、Web2、三个 servlet 及 READY 写租约均核对。测试 VM 已正常停放。补父项 #4、#7、#11、#12，完整累计 **2/12**。 [12 项处置、截图与退出码](../20261201/frozen-gwt-current.md)

## 2026-12-02 R50 消息 API 2.0 删除项和实际 BIRTH

现行 Core 和 Cloud 已包含上游等价迁移。JDK 21 的 17 次正式构建全部完成，21 个生产消费者、1 个可选配置 fixture 核对通过。独立 Debian 13 ARM64 以正式包启动 Core 和两只 Cloud provider，READY、最小权限和实际 API 接线均通过。实际 Kapua 和 EclipseIoT 各送达 JSON、Protobuf 两条 QoS 1 BIRTH，旧、新字段兼容。测试 VM 已停放。补父项 #4、#11、#12，完整累计 **2/12**。 [制品、报文和退出码](../20261201/message-api-current.md)

## 2026-12-02 R49 Core、Networking 与 Agent 原授权配对

独立 Debian 13 ARM64 现场通过正式配对入口，同 Root 和 boot 原号从 `UNKNOWN` 到 `APPLIED`。仅 Core 就绪时完成请求被拒，原围栏保持。两包配置后原 peer、只读材料授权、密钥和数据连续。完全关机再启动后两服务自启，2700 ms 软件刷新、NetworkManager 和真实 UDS 回读通过。Core 已进入本地 `9b76757599`。补父项 #3、#4、#5、#11、#12，完整累计 **2/12**。 [制品和原号证据](../20261201/core-watchdog-companion-current.md)

## 2026-12-02 R48 Core Main 的 systemd watchdog

Core 隔离提交 `9b76757599` 新增软件 watchdog。六包实装后按原号冷续配，正式 ARM64 制品通过八份前代及主单元配对审核。实机 PID 1 证实启用、关闭和单次超时后恢复 Main，原配置和写租约连续。Agent 按原 peer proof 拒绝新 Main 摘要，待独立现场经正式 companion update 补齐联验。父项累计 **2/12**。 [证据与下一步](../20261201/core-systemd-watchdog-current.md)

## 2026-12-02 R47 共享 Paho IPv6 TLS 和 WSS

Core 本地 `9f6e625cc7` 构建共用 Paho `1.2.5-yofc.1`，Cloud 本地 `3fe51ee` 增补四项 IPv6 集成回归。正式 Core ARM64 绑定八份前代，原号冷续配验证 READY、合法 Main、Agent 自启及原数据。实际 Cloud/Sparkplug 通过 12 条 QoS 1 投递和 8 条 IP 证书拒绝。完整父项累计 **2/12**，本轮补 #3、#4、#11、#12。 [源码、制品与退出码](../20261201/paho-ipv6-current.md)

## 2026-12-02 R46 Core TLS 端点身份与原号冷续配

Core 本地 `76226c0495` 在共同受管入口修复 TLS 字面 IP 身份，保留三份已签名启动器及模板字节。ARM64 新件绑定七份前代，正式 iU 同 Root 同围栏冷续配到 ii，原信任库、快照和密钥连续，READY 验签与合法 Main、Agent 自启通过。54 项回归通过。实际 Cloud/Sparkplug 有 8 条正对照和 4 条 IPv4 证书拒绝，Core 直接 IPv6 TLS 两条通过，共享 Paho 的 4 条 IPv6 用例在 SNI 阶段失败并登记。补父项 #3、#4、#11、#12，累计 **2/12**。 [制品、原号、日志及退出码](../20261201/core-tls-endpoint-identity-current.md)

## 2026-12-02 R45 Paho 1.2.5 与 Sparkplug WSS

Cloud 本地 `0cbaaa6` 修正 Sparkplug WSS 的 TLS factory 选择及 Kura 主机名验证策略，Core `27924e6e31` 更新 Paho 1.2.5 NOTICE。437 项单测与 14 项 Equinox 集成测试均通过。在新 Debian 13 ARM64 的同 Root 冷续配后，两类实际 provider 各一次连接、三次 PING 和 7 秒后 QoS 1 送达，旧快照、信任库、实装 API2 与 READY 核对。字面 IP 策略另待补证。补父项 #4、#11、#12，累计 **2/12**。 [制品、实传与退出码](../20261201/cloud-paho-websocket-current.md)

## 2026-12-02 R44 GWT 会话分配与 Core 上游核对

GWT 本地 `7ae1817` 在凭据通过后分配会话。JDK 21 正式构建下 GWT 545 项、Core REST/watchdog 265 项测试通过。独立 Debian 13 ARM64 实装经 Chrome 核验匿名无会话、首次改密轮换会话及 Agent 本机状态读取。原盘冷启后 Core、非 root Agent 自启，READY 验签与原密码连续性通过。补父项 #3、#4、#7、#11、#12，完整累计 **2/12**。 [源流、制品、失败和复验](../20261201/core-gwt-session-current.md)

## 2026-12-02 R43 CloudCat 原配置迁移

Cloud 本地 `82ea366` 适配 CloudEndpoint，保留原控制订阅语义及旧 CloudService 入口。正式包 437 项测试通过。独立 Debian 13 ARM64 在同 Root 冷续配，原配置、实装 API2/JAR、READY 与合法 Main 均核对。真实 Kapua 与 broker 覆盖双向转发、停用、旧过滤撤回、保留消息和旧入口。补父项 #4、#11、#12，累计 **2/12**。 [源流、制品和退出码](../20261201/cloudcat-endpoint-current.md)

## 2026-12-02 R42 PLC4X 依赖与 BACnet 分段接收

PLC4X 本地 `657e1de4af` 完成 BACnet 分段接收、Go 依赖及四个 Maven 依赖版本。97 个 Java 模块完成测试与安装，Go 短测 14,467 个通过事件，实际下游 DP 的 37 个 PLC4J JAR 逐件核证。独立 CloudCat 上游出现端点接口和控制订阅默认值变化，待现行配置和实际转发验证。补父项 #11、#10、#12，完整累计 **2/12**。 [源码、制品与退出码](../20261201/plc4x-dependency-bacnet-current.md)

## 2026-12-02 R41 SLMP 原逻辑组和上游核对

PLC4X `4c0a4a72d4` 补齐从原祖先遗漏的 SLMP 随机写、多块写及局部 bit 范围保留，五笔上游改动按逻辑顺序应用。Java、Go 和 .NET 用固定报文核证，.NET 1,226 项、Java 89 项、Go 短测 14,462 个通过事件，默认 vet 通过。另核对 18 仓、11 个官方远端和三个变动引用，逐条记录最新提交。补父项 #11、#10、#12，完整累计 **2/12**。 [源码、制品及退出码](../20261201/slmp-upstream-current.md)

## 2026-12-02 R40 Artemis XML MQTT 保留式独立 purge

新 Debian 13 ARM64 Root 用已登记的 R38 Core 和 R37 Artemis 等六个配对包实装。以实际双向 TLS 写入并验证一条 QoS 1 保留消息。Artemis 独立 remove、purge，原 Core 可用。经 `iU` 关机和同 Root 冷启，注册锁竞争的原配置进入 `iF`，释放后正式续配至 `ii`，通过 Core READY 验签及合法 Main、原只读配置和原消息回读。现场停放，补父项 #3、#4、#12，完整累计 **2/12**。 [现场、退出码与 SHA-256](../20261201/artemis-retained-current.md)

## 2026-12-02 G021/G022 闭环

PLC4X `fd5670f184` 已按正式入口重生和核验。Go 默认 vet 从基线 27 条诊断降到 0，完整短测 14,460 个测试通过事件，72 个跳过。G021 的 27 项 LDAP 实测和 5 个配置周期、G022 三类非 Java 模板、可选生成和 .NET 包证据均已核对。父项 #10 关闭，完整累计 **2/12**。 [命令、制品和退出码](../20261201/g022-byte-fields-current.md) · [12 父项现状](../20261201/current-parent-audit.md)

## 2026-12-01 四网关联合终验与 R39 冷续配

R37 三台 Debian 13 OrbStack 和一台 Ubuntu 26.04.1 Parallels 四网关终验 **4/4**，由中心 API、React 和独立 PostgreSQL 交叉核对，HTML 与 PPTX 已归档。独立 R39 Debian ARM64 的 R37→R38 实装完成原 Root、原号冷续配，READY 验签、合法 Java Main、原钥和 Wires 原业务数据连续性通过。补父项 #1、#3、#7、#8、#9、#12，完整累计 **1/12**。 [R37 终验、截图及手册](../20261201/current-release-e2e-r37.md) · [R39 后继升级](../20261201/core-cold-successor-r39.md) · [12 父项现状](../20261201/current-parent-audit.md)

## 2026-12-01 R38 Core 私有 JAR 可重现打包

十二个父项的当前实证及仍缺范围见 [逐项核证](../20261201/current-parent-audit.md)。

Core `8c063090c3` 在正式暂存时归一两份私有 JAR 的 ZIP 权限元数据。`umask 077` 正式 ARM64 包通过六份前代绑定，720 个实际载荷条目逐项核对，只有清单新增精确 R37 摘要。macOS 和 Linux ARM64 各 34 项通过。补父项 #1、#12，完整累计 **1/12**。 [提交、制品、命令与核验](../20261201/private-jar-reproducibility-current.md)

## 2026-12-01 R37 当前候选与已完成现场停放

18 仓当前候选完成隔离 JDK 21 的 17 次 reactor、ARM64 Rust Agent 和七件正式 Debian 包。五份 Core 前代清单均经过正式绑定。三台 Debian 均已实装并实际绑定上线，独立 Ubuntu 已进入正式系统安装。停放 6 台已完成验收的旧 VM 及 2 个专用 Docker 容器，保留原件和数据。当前四网关终验继续推进，完整父项累计 **1/12**。 [R37 制品、实装与后续](../20261201/current-release-e2e-r37.md) · [停放与内存变化](../20261201/r37-fixture-parking.md)

## 2026-12-01 R26 G022 C-Bus 高字节与 KNX Go 生成

PLC4X `7072744d92` 修复 C-Bus 高字节被截断和 KNX 生成器的不可达读分支。Java 和 Go 对两条固定测量报文逐字节往返，KNX 原始字节回退通过。默认 Go vet 从 30 条降到 27 条，剩余均为既有接口和 mock 的 `stdmethods` 签名诊断。当前默认退出 1，其他分析器退出 0。Go 测试记录 6,861 个通过事件，Java 4,093 项、35 跳过、0 失败。补父项 #10，累计 **1/12**。 [源码、制品及退出码](../20261201/go-vet-current.md)

## 2026-12-01 R25 G022 KNX 公共编号及 Go 复合值兼容

PLC4X `046c0a8b6a` 保留 356 个已发布 DPT 和 843 个制造商常量及编号，新增四种 DPT、15 个制造商。正式重生 Java、Go，实际证实原号回读和四种新增 DPT 字节往返。修复 Go 复合值按字段名解码和序列化，旧 RGB 与属性版本报文通过。Java 4,012 项、2 跳过、0 失败，Go KNX 短模式通过。YOFC-IOT 43 项测试通过，实际部署包内嵌当前 KNX 驱动。默认 Go vet 30 条旧诊断继续内部待办。补父项 #10，累计 **1/12**。 [源码、制品和退出码](../20261201/knx-data-compatibility-current.md)

## 2026-12-01 R24 当前六件制品四网关部署终验

3 台 Debian 13 OrbStack 和 1 台 Ubuntu 26.04.1 ARM64 Parallels 使用同一六件候选，实际 **4/4** 在线且 Kura 可用。Ubuntu 关机快照按原测试 UUID 还原后复核同 Root、新 boot。四台分别从原 GWT 生成新 CSR，经外部 CA 签发、中心登记、GWT 原号绑定。中心 API、真实界面和独立 PostgreSQL 对上四条身份。补 #3、#7、#8、#9、#12，完整父项累计 **1/12**。 [提交、制品、退出码、截图和手册](../20261201/current-release-e2e-r24.md)

## 2026-12-01 当前双代密钥浏览器固定交接与 GWT 原号回查

新 Debian 13 ARM64 Root `95:257` 真实 GWT 下载并核验双代加密备份，签发固定交接。独立恢复页的发布与另号启动分别只发送一次，模拟响应丢失后新会话查回同号，真实 Main 与原 Wires 投递通过。修复组合查询与历史列表抢锁的 `BUSY`，GWT `6e78516` 45 项测试通过。正式后继包解包、同 Root 冷启及续配后，首次浏览器查询即读回原工作流，原 Root 回执与加密快照保持。补 #1、#7、#12，累计 **1/12**。 [交接截图、制品和退出码](../20261201/browser-generation-handoff-current.md)

## 2026-12-01 当前 OrbStack 独立恢复服务与双代原钥冷恢复

Core `408fed301e` 在已审查的 LXC 运行时为恢复单元安装固定的凭据和沙箱配置，保留对任意覆盖的拒绝。新 Debian 13 ARM64 Root `87:257` 正式升级及重装 Wires 触发 Core 均通过。双代活动钥/keyring 缺失时，同 Root 冷启的实际 9443 按原备份恢复两份原件，独立服务重启后仍能只读回查。同一 Root 另号启动合法 Main，实际 Wires 使用原图继续投递。普通冷启同时核验独立 9443 与合法 Main。Linux ARM64 185 项通过。补 #1、#3、#12，累计 **1/12**。 [本轮制品、原号及回执](../20261201/orbstack-cold-recovery-current.md)

## 2026-12-01 当前 Camel 云工厂同 Root 冷续配

Camel `89b93a3` 让现有 Camel 工厂实例同时提供 CloudEndpoint 和 CloudConnectionManager，保留原 CamelCloudService。正式 API2 包在新 Debian 13 ARM64 Root `86:257` 从 `c122e2a` 解包、关机并正式续配。原加密快照、HTTPS 证书和逻辑 PID 保持。实际 OSGi 新旧订阅共享一路，带版本的工厂新建、冲突、改名、换代、删除均通过。69 项测试通过。首次冷启 Core 自启动及独立密钥恢复单元退出均留证。补 #4、#11、#12，累计 **1/12**。 [本轮源码、制品及实证](../20261201/camel-cloud-provider-current.md)

## 2026-12-01 当前 Camel 命名路由 CloudEndpoint 实装

Camel `c122e2a` 从上游移植命名路由对 CloudEndpoint 的发送和订阅，并保留原 CloudService 路由。正式 API2 配对 Core、Cloud、Camel 在新 Debian 13 ARM64 Root `85:257` 使用实际 Kapua 和回环认证 MQTT。两种路由分别送达，原 CamelContext 断线重连后仍回送，正式删路由后取消订阅并无回送。67 项测试通过。补 #4、#11、#12，累计 **1/12**。继续适配反向 CamelCloudService、工厂和默认解析。 [提交、制品及实证](../20261201/camel-cloud-endpoint-current.md)

## 2026-12-01 当前 Jetty 配置更新响应与 HTTPS 端口迁移

Core `91e68da558` 新增最长 5 秒的连接排空。旧单次 TLS 用例失败，候选 Jetty 管理 16 项通过。正式 Debian 13 ARM64 在 Root `84:257` 核实独立 REST 允许列表在未经登记的 8447 保持 404。同一候选在 Root `113:257` 先登记新允许端口，随后关闭 80 并迁移 443→8447，两次 Jetty 配置请求均从原 HTTPS 入口完成 HTTP 200。正常冷启读回原加密快照与新允许列表。补 #4、#12，累计 **1/12**。两现场已停放。 [制品、实际调用和退出码](../20261201/jetty-reload-response-current.md)

## 2026-12-01 当前 PKCS#11 正式实装与离线冷启

Core `fb6cf875e9` 正式 Debian ARM64 在新 Root `83:257` 使用 SoftHSM2 不可导出服务端密钥。实际 Jetty TLS 1.2/1.3 验证同 Main 切换、在线吊销和拒绝旧签名 CRL。发布源离线冷启后，原 token 对象、加密快照和 CRL 缓存保持，握手规则保持。补 #1、#11、#12，累计 **1/12**。Jetty 更新时响应中断通过只读核证及同 Root 冷启确认，响应处理继续待办。 [制品、现场和回执](../20261201/pkcs11-crl-current.md)

## 2026-12-01 当前 Core CRL 在线吊销与同 Root 离线冷启

Core `fb6cf875e9` 适配上游 CRL 管理改动，保留默认验签。Keystore 115 项测试通过。新 Debian 13 ARM64 Root `79:257` 的正式包通过 Jetty TLS 1.2/1.3 在线吊销及旧签名列表拒绝。Main 在线保持。正常冷启后发布源离线，仍读回同一已签名缓存并拒绝已撤销客户端。补 #1、#11、#12，累计 **1/12**。本轮 FILE 实装通过，当前 PKCS11 实装和 Jetty 更新响应继续待办。 [源码、制品和现场回执](../20261201/crl-lifecycle-current.md)

## 2026-12-01 旧中心协议 0 的受控过渡

从历史 Git 重建协议 0 正式包，在新 Debian 13 ARM64 Root `76:257` 实测。真实旧 `prerm` 在排队任务检查前停了原服务。新版安装器在 `QUEUED` 和实际 PostgreSQL 锁忙两类情况下先拒绝、旧 PID 保持。任务结清后原号停机，PostgreSQL 锁复核和持久 mask 跨同 Root 新 boot，正式原号 Debian 操作为 `APPLIED`。同一数据和原端口启动新服务，数据库 schema 10→32，原账号及加密任务可读。补 #7、#8、#12，父项累计 **1/12**。[本轮源码、制品、命令与回执](../20261201/legacy-protocol-zero-current.md)。

## 2026-12-01 当前管理协议归档和 ARM64 配对实装

中心与 Agent 加入 Git 绑定的协议 crate 发行及消费入口。归档可重现，实际本地 Cargo 仓库消费通过，篡改归档被拒。新 Debian 13 ARM64 Root `81:257` 实装六组件，Agent 先于 Core。真实 GWT 新 CSR、外部签发、先登记后绑定和 mTLS 上线通过，中心两项原只读任务 `SUCCEEDED`，实际 PostgreSQL 终态一致。已关闭远程通道并停放本轮现场。原合同的协议 0 是中心旧 Debian 维护协议，旧 `prerm` 先于新 `preinst` 的在线过渡仍待验。补 #4、#8、#12，累计 **1/12**。[本轮实装、归档及退出码](../20261201/protocol-release-current.md)。

## 2026-12-01 当前中心 PostgreSQL GUI 与独立库恢复

新增停机窗口的双语 HTTPS 备份恢复入口。在本轮独立的 ARM64 PostgreSQL 16.15 双容器现场，实际浏览器验证令牌、Origin、未决任务、篡改归档和占用目标拦截，最终候选在同一中心状态卷读回原号 `APPLIED` 并正常停机。正常中心启动到恢复库，原管理员、网关和加密任务历史可读，原库摘要及会话保持。补父项 #7、#8、#12。真实旧客户库、协议 0、带校验和的协议 crate 正式发行和跨组件代际继续待验。累计 **1/12**。[本轮验收、现场、制品和截图](../20261201/database-recovery-current.md)。

## 2026-12-01 当前 Agent 独立保留 purge 与 Core 独立运行

新 Debian 13 ARM64 Root `74:257` 用当前六组件正式装机。实际未授权 remove 被拒绝，随后沿同一新维护号完成 Agent remove、独立 purge、解包、正常关机和同 Root 冷续配。Agent 缺席时合法 Main 持写租约，原 Wires 图实际投递。冷续配后同一原号 `REINSTALLED`，原三项授权 READY，68 条原路径指纹保持。现场发现首次 REST 改密返回 204 时角色快照尚未保存。Core `228e0f2e4d` 修复后在独立 Root `75:257` 正式实装，204 返回时快照已存在，6.836 ms 后请求正常停机，冷启新口令 200、初始口令 401。两夹具已停放。补父项 #3、#7、#9、#12，累计 **1/12**。[本轮记录与证据](../20261201/agent-retained-current.md)。

## 2026-12-01 当前 G021 实装及 G022 生成复验

G021 在新 Debian 13 ARM64 Root `58:257` 的正式 Core、Cloud 和独立 ARM64 Equinox 上通过 27 项实际 OSGi LDAP 查询，以及 5 个真实 Config Admin 配置创建、读取和移除周期。G022 修复 Python 可选字段生成及 PLC4Net Modbus 模型漂移，三个非 Java Maven Invoker 通过，.NET 1,166 项测试通过，11 个 NuGet 包通过指纹核对，KNX 和 OPC UA 可选生成 reactor 34 个模块通过。按 Apache 原顺序移植并实测四个 BACnet 修复，Go build 通过，默认 vet 从 31 条降为 30 条，余下诊断与实际 Apache 对照一致。KNX 新增四个 DPT 实际编解码通过，133 个既有枚举的数值兼容性继续内部待办。父项累计 **1/12**。[本轮现场、提交、制品和退出码](../20261201/g021-g022-current.md)。

## 2026-12-01 父项 #2 本版实装验收通过

本版单网关方案 A 在新 Parallels Root `64512:2` 通过 GWT 后端生成首装与续期两个 CSR、独立 CA 签发、真实中心单台登记与续期、GWT 暂存和原编号回执链。真实 Agent mTLS 两次上线，代际 1 和 2 均 `online=true`、`kuraAvailable=true`。两进程保持。客户端信任根默认双人审批、历史策略和退役写入入口已核证。当前父项累计 **1/12**；四网关当前候选部署终验仍待完成。[本轮联合实证](../20261201/client-ca-release-acceptance.md)。

## 2026-12-01 新 Parallels 原生 systemd 与冷恢复 HTTPS

新 Ubuntu 26.04 ARM64 Parallels Root `64512:2`，在完全关机后还原自有 `poweroff` 基线并复核同 Root、新 boot。JDK 21 六件配对制品按 Agent、Core、四 sibling 正式安装。Main 停机时独立 Core 恢复服务加载真实 systemd 凭据，TLS 9443 返回 200。随后正式启动常驻 Agent 和 Main，Agent 远程 OFF。保留原暂停测试机及新机安装阶段的 panic 和恢复证据。补父项 #1、#3、#9、#12，冻结 **0/12**。[本轮证据](../20261201/parallels-native-systemd.md)。

## 2026-12-01 实装 PKCS12 与密码存储跨代核证

新 Debian ARM64 Root `49:257` 以首轮 Core/GWT 实装件创建合成 PKCS12。经正式双代发布、独立启动、停机后执行一次 `store.save` 跨代重加密，保留原密文。Main 重启后原 PKCS12 同 inode、同 SHA-256、同公钥可签新 CSR。旧启动门禁拒绝及原编号状态已留证，夹具正常停放。补父项 #1，冻结 **0/12**。[本轮证据](../20261201/provider-store-rewrap.md)。

## 2026-12-01 父项 #2 本版采用单网关方案 A

中心取消批量签发、批量登记和保管策略编辑入口，授权管理员可按原编号读取旧回执。单台登记和续期使用外部签发的公开证书。客户端信任根换代保留双人审批，已生效策略按原门槛执行。机构多人保管交接和这些批量流程退出本版门禁。[本版范围](../20261201/client-ca-release-scope.md)。

## 2026-12-01 当前独立 Core 双代发布、原快照重包与原钥恢复

新 Debian ARM64 隔离 Root `45:257` 用首轮正式 Core、GWT、Wires，在 Agent 缺席时完成独立启动。真实 Root sender 准备、验证并发布双代，独立启动确认后对原加密快照跨代重包，保留原密文。在停放两份 canonical 原件后用原备份正式恢复活动钥和 keyring，同 Root 原六号只读为 `SUCCEEDED`，同一 HTTPS 证书和原 Wires 图再送达。夹具已正常停放。独立冷恢复 HTTPS 在 OrbStack 全局 `LoadCredential` 覆盖下失败，保留为内部待核；`store.save` 及其他 provider 继续补证。

补父项 #1，冻结 **0/12**。[现场说明](../20261201/key-generation-original-restore.md)及[制品与退出码](../20261201/key-generation-original-restore.json)。

## 2026-12-01 当前六组件首装与 Wires 后继同 Root 冷续配

登记 18 仓 `heyoulin-kura` 当前源码。在新的 Debian 13 ARM64、Root `44:257` 隔离机器完成六组件正式 APT 首装，Agent 先于 Core。Wires 祖先 `ff26c25` 到后继 `78a8ddd` 通过 Debian 版本比较、一次 `iU` 解包和新 boot 的原 Root 一次配置。原 Agent 三个编号 `READY`、远程 OFF。合法 Main 加载当前 Wires REST，原合成 Timer→Logger 图再送达，注册表、快照及数据连续性核验通过，已正常停放。保留首次冷启动 Main 自启及配置前置检查退出的原记录。

补父项 #3、#4、#9、#12，冻结 **0/12**。[现场说明](../20261201/wires-cold-resume.md)及[制品与退出码](../20261201/wires-cold-resume.json)。

## 2026-11-27 合并后源码四网关 E2E 一次跑通与 HTML 手册

18 个仓库归一为 heyoulin-kura 后，从合并后的源码重新编译三个交付物（Core `56f59db2`：`kura/build-all.sh` 17 次 Maven 调用全部成功、195 个模块结果 0 失败；agent `3a713f5`；管理中心 `871f60f`），在清空的环境中由 `docs/e2e-scripts-20261126/00-run-all.sh` 一次跑完：12 步全部 OK，3 台 OrbStack（Debian 13）+ 1 台 Parallels（Ubuntu 26.04）网关全部 online=true 且 kuraAvailable=true，用时 18 分 25 秒。全部日志扫描错误类 0 行，警告类 20 行均出自第三方依赖包的维护脚本（setserial、chrony、ca-certificates）。证据与截图在 `docs/manual/evidence-e2e-20261127/`、`docs/manual/screenshots-e2e-20261127/`，手册为 `docs/manual/e2e-deployment-manual-20261127.html`（同目录有 `.pptx`）。

本轮产品改动一项：agent 启动子进程遇 ETXTBSY 即失败（`src/process.rs`，由并发测试偶发暴露；修复前 5 轮全量并发有 4 轮出现偶发失败、新增回归测试必败，修复后 5 轮每轮 808 通过 0 失败）。其余都是脚本修正：网关两个 deb 改由 apt 直接安装本地 deb（不再 `dpkg -i` 报错后用 `apt-get install -f` 收敛）；04/05 脚本在 OrbStack 网关上成功后退出码为 1；Parallels 文本终端切换时按需启动的 getty 冲掉刚写的内容；OrbStack 创建虚拟机取镜像索引的瞬时 EOF 加 3 次重试。

此前“Ubuntu 上 bind 的 INVALID_ARGUMENT 是平台问题”“snapshot-switch 延迟生效”两个结论已撤回，见手册“过程中撤回的两个结论”。本记录只覆盖从零安装与登记这一条链；Root/防火墙、网络事务、配置写入、升级/移除矩阵、12 父项的其余缺项与 external deferred 均不变。

## 2026-11-26 OPC UA 与 Position 秒级时间戳后继同代换版

补齐此前未入场的两笔同代换版，均改用已入场 API2 配对（基线为 `wip/api2-admission-20261125` tip：OPC UA `62c5514-1`、Position `284058a-1`，Core `c65c047` 七包组合与 `api2-opcua-purge` 一致）。两个 API2 tip 均无后继，各自新建本地分支 cherry-pick 时间戳修复构建后继（`4f2fbd1`、`462c8df`，均未推送）。

**OPC UA** `2.0.0+api2~git20261126090823.4f2fbd1-1`（SHA-256 `2c8dad8d…`）：VM `yofc-opcua-tsfix-20261126`（Root `204:257`）unpack 返回 0 无降级警告，一次 configure 后 installed、audit 空，注册表 `204:22970` 与 SHA `5f9a669f…` 保持，合法 Main（PID 802）探针确认 `org.eclipse.kura.driver.opcua.provider 2.0.0.202611260908` ACTIVE×251，VM 停放。与新包唯一 JAR 差异为 Bundle-Version qualifier（reactor 新鲜构建）。

**Position** 首次构建嵌入过期缓存 spi（API1 comm `[1.0,2.0)`），现场 Main 在 Equinox 配置发布处拒绝（证据 stale-spi-attempt-0912/）。从 cohort release-source 恢复配对 spi（与旧包内嵌逐字节一致）重建为 `2.0.0+api2~git20261126091631.462c8df-1`（SHA-256 `dbd36b7c…`）：VM `yofc-position-tsfix-20261126`（Root `193:257`）unpack 返回 0 无降级警告，一次 configure 后 installed、audit 空，注册表 `193:22968` 与 SHA `cfef5eee…` 保持，合法 Main（PID 831）探针确认 `org.eclipse.kura.linux.position 2.0.0.202611260916` ACTIVE×249，VM 停放。脚本断言曾停留旧构建时间戳（configure 成功后修正，仅补只读取证，包动作重放 0）。

两轮无业务派发，构建 target 已清理。完整目标 active，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[OPC UA 交接](../../../../.management-close-20261116/core-rtc-hotplug-20261120/opcua-tsfix-samegen-20261126/HANDOFF.md) · [Position 交接](../../../../.management-close-20261116/core-rtc-hotplug-20261120/position-tsfix-samegen-20261126/HANDOFF.md)

## 2026-11-26 秒级 Networking 后继包实装验证与错误 lineage 修正

上节"尚未执行"已完成。e4ae919 属 heyoulin-kura 主线而非 firewall lineage 后继（与 98ce414 的 merge-base 为 81534f1），实装被 Core cohort 围栏正确拒绝（Generation-reader package is not paired，证据 wrong-lineage-e4ae919-refusal/）；误用 c65c047 基线的首现场同样被拒（baseline-c65c047-refusal/），两现场删除留证。修正为 15ebcda + cherry-pick = 8f921f8（本地分支 wip/net-tsfix-samegen-20261126，未推送），构建 3.0.0~git20261126084746.8f921f8-1（SHA-256 94fb00f2…，已归档）。

隔离 ARM64 VM yofc-net-tsfix-20261126（Root 203:257，machine-id SHA b37e9294…）六包首装（旧 Networking 98ce41482f，Core 6341906）后：unpack 返回 0 无降级警告（dpkg 真实判定为升级），一次 configure 后 installed 新版、audit 空，注册表 203:22941 与 SHA de4cff48… 保持，合法 Main（PID 3436）探针确认 org.eclipse.kura.nm 2.0.0.202611260847 ACTIVE、bundle 245，探针撤下，Main/Agent disabled，VM 正常停放。前两次观察因旧探针 jar 硬编码路径未落盘，记录保留。清理：现场构建 target 约 44MB 删除，worktree 保留。本轮无业务派发。完整目标 active，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[本轮交接](../../../../.management-close-20261116/core-rtc-hotplug-20261120/debian-snapshot-timestamp-20261126/HANDOFF.md)

## 2026-11-26 秒级 Networking 后继包构建与版本比较

Networking e4ae919 按 Git/JDK21 构建为 3.0.0~git20261126081718.e4ae919-1，SHA-256 308ff7aa18dd6eba8b6ea84fa64be6b6d1155ac835c33a589cec1e9c22b0b4fb。Debian dpkg 确认它大于 14 位旧版 20261125044831.98ce41482f 和 12 位旧版 202611251924.15ebcda。OrbStack VM 启动等待超时，正式 unpack/configure 尚未执行；原现场未动。

完整目标 active，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[构建回执](../../../../.management-close-20261116/core-rtc-hotplug-20261120/debian-snapshot-timestamp-20261126/build-receipt.json)

## 2026-11-26 Debian 发行快照改为秒级时间戳

Networking 98ce414 到 15ebcda 的同代替换已停放，不重跑。dpkg 把后继判成降级，因为 12 位 `202611251924` 的数值小于历史 14 位 `20261125044831`。各 sibling 的 debugBuild 发行快照改为 `yyyyMMddHHmmss`，与 Core 发行包一致。OSGi 的 `kura.build.qualifier` 仍是 12 位，本轮不改 bundle 限定符宽度。定向测试 2 项通过。新包尚未实装。本地提交未推送。

补父项 #3/#12。完整目标 active，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

## 2026-11-26 Networking 同代直接后继换版

隔离 ARM64 VM yofc-net-samegen-20261126，ID 01M8BCDBHMTT8S0RGGMR84DWBT，Root 192:257。Core 6341906 上首装 Networking 98ce414，Git 直接后继 15ebcda 一次 unpack 返回 0。dpkg 警告这是降级，因为后继时间戳 202611251924 的数值小于前版 20261125044831。正常关机后新 boot 只 configure 一次，返回 0，installed 3.0.0~git202611251924.15ebcda-1，审计空。注册表 inode 192:22941 和 SHA-256 de4cff488db2c46543d27bfe8a0697562c2ed02d35e3d1dd1a8abf6b838466cd 保持。合法 Main PID 933 只读确认 org.eclipse.kura.nm 2.0.0.202611251924 ACTIVE，bundle 数 245。探针撤下，Main/Agent disabled/inactive，VM 正常停放。业务派发 0。

补父项 #3/#6/#12。完整目标 active，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[Networking 交接](../../../../.management-close-20261116/core-rtc-hotplug-20261120/networking-same-generation-upgrade-20261126/HANDOFF.md)

## 2026-11-26 Triton 同代直接后继换版与确认不用的缓存清理

隔离 ARM64 VM yofc-triton-samegen-20261126，ID 01M8BB6BGSY628KECK8GMBJSPD，Root 191:257。API2 Core c65c047 不 Breaks Triton。旧包 1b6d15b 一次首装后，直接后继 bea8871 一次 unpack 返回 0。正常关机后新 boot 只 configure 一次，返回 0，installed 2.0.0~git202611211325.bea8871-1，审计空。注册表 inode 191:22964 和 SHA-256 fef68eb9955076dafc321e3b4dae1278af8a6a925fed9c4adf2f5ab2d7241896 保持。合法 Main PID 824 只读确认 org.eclipse.kura.ai.triton.server 2.0.0.202611201423 ACTIVE，bundle 数 246。探针撤下，Main/Agent disabled/inactive，VM 正常停放。业务派发 0。

同日已闭环但此前未入官方台账的两笔不重跑：Deployment Root 142:257 后继 8da586b，Main PID 1534，deployment.agent ACTIVE；Artemis Root 145:257 后继 1bcdc5d，Main PID 1749，artemis.xml ACTIVE。两台均已停放。

确认不用项只删除无挂载容器 unruffled_beaver，并 prune 未使用 Docker 构建缓存。60 台 VM、115 个数据卷、个人 MariaDB/Redis、证据容器和镜像保留。docker builder prune 报告 5.66GB。宿主可用空间从 158496616448 增至 163672588288，实际增加 5175971840 字节。

补父项 #3/#12。完整目标 active，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[Triton 交接](../../../../.management-close-20261116/core-rtc-hotplug-20261120/triton-same-generation-upgrade-20261126/HANDOFF.md)

## 2026-11-26 正式恢复输入跨Core独立purge与原围栏冷续配

前轮3624摘要cold通过后，复用独立ARM64 Root141:257、VM yofc-core-published-upgrade-20261126、ID01M8B2WK54GHEFX4ZDDDGJY2BF，新增VM为0。正式Git/JDK21七包保持，生产源码改动0。准入核对264文件、59份Core HMAC、17份凭据/history和原binding完整stamp。

复制真实23712字节factory snapshot到Root私有目录，经已装Core正式Root UDS及只读FD预检。唯一rec-3a502d0d-0895-4979-93d6-90d2e0eb5fac只执行一次正式stage，返回RECOVERY_INPUT_STAGED。原receipt.json、snapshot和源副本双侧归档。模式plain、策略legacy，恢复应用请求0。

五个依赖各一次remove，Core一次remove返回0到config-files。原data inode25472停放并保持原文件完整stamp，当前packages无完成回执，正式钩子复制dpa.properties至retained。原维护fb6a4f6e-2ff6-48c0-a57b-cacccd48a090及packageTag HMAC配对本Root。正常关机cold后，第二boot沿原围栏一次独立purge返回0，再次正常关机cold。第三boot同Root同原围栏一次unpack/configure正式结算，五依赖一次联合重装，七包installed且audit空。

三个阶段的恢复输入原件、回执和源副本完整stamp保持。重装后仅同Root同rec号original只读返回原STAGED回执。新增19份Core HMAC，累计78份含READY/configured。17份凭据/history及binding inode22731完整stamp保持，原published launcher/drop-in字节恢复。6份应用文件在维护前与依赖移除后各双侧归档，共12份应用归档及19份retained归档保留。

合法Main4443读取原legacy和发布代密文，以原活动钥写读新KURA2，10provider/JAR、Cloud transport、原client/job/name/requester/publisher作用域和GET原1412601的NOT_FOUND通过。原COMPLETED回执继续从历史双侧归档冷读，实际EXEC lifetime仍为1。本轮业务派发0、key mutation0，原四个key UUID仅只读SUCCEEDED。UID995、NNP1、五cap集合0x400、真实FD9 writer租约及HTTPS302通过。Main正常stop并PIDFD退出，Main/Agent disabled/inactive，VM正常停放。最终293保护文件、78份Core HMAC和74份companion/provider资产与控制纳入cold。

准备阶段all-clean断言遇到三个仓库九份Finder元数据，逐份记录并保留。首次Agent setup inventory在stage前返回FileNotFoundError，后继使用已装Core正式Root验证协议完成预检。Core remove成功后继承观察器误要求无完成回执的packages也进入holder，依据正式capture_history/retained_trees/park源码改为独立只读核验真实原围栏和复制原件，包动作重放0。原错误、日志和内容寻址控制器保留。

复用封存JDK21探针，新增编译及字节码缓存0。本轮可删除构建产物0，目录减少0，宿主可用空间独立计量见cleanup.json。18份既有输出按原消费者保留，18主仓按真实初态复核，完整57台身份/状态及原三网关running保持。原Root1048585/1048587/1048588的不可变cold执行，原452文件/154终态/103HMAC及既有业务闭环保持。所有原现场、个人配置/密钥/数据、运行集、六组件/rtc0和7fd最后disabled、正常停机、41输入16回执封存保留。本地台账提交，推送0，父vault双笔记官方CLI追加并精确全文读回。

补父项#1/#3/#9/#12，覆盖已发布代、七包共装下plain/legacy恢复输入跨Core remove、独立purge与原围栏冷续配保全。六组件自身实际换版、更多进程中断点、其他恢复模式、完整typed brokers/provider/launcher与十二父项继续内部待验。Networking managed model初始化和真实接管链仍内部待验。完整目标active，冻结 **0/12**。外部延期仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[本轮正式恢复输入保全及停机入口](../../../../.management-close-20261116/core-rtc-hotplug-20261120/core-staged-recovery-input-maintenance-20261126/HANDOFF.md)。

## 2026-11-26 发布代携带完成Deployment历史的Core独立purge与原围栏冷续配

前轮3370摘要cold通过后，复用独立Debian13 ARM64 Root141:257、VM yofc-core-published-upgrade-20261126、ID01M8B2WK54GHEFX4ZDDDGJY2BF，新增VM为0。正式Git/JDK21 Core6341906、Networking15ebcda、Deployment8da586b、Cloud329d420及同批UI/Wires/Agent七包输入保持，生产源码改动0。本轮新增业务派发0、key mutation0，原业务1412601和四个key UUID保持历史闭环且仅按原号读取。

准入核对原251保护文件、40份Core HMAC、17份凭据/history及binding完整stamp。10份user/data/packages原件在维护前和五个依赖移除后各双侧归档。五个依赖各一次remove返回0，Core一次remove返回0到config-files，原data inode22487、packages inode21242及其原文件完整stamp保持。原维护800bae04-70bd-43d8-90b1-24310fe89ab7及packageTag HMAC绑定本Root和原目录。末尾观察器误要求已删vendor unit的UnitFileState为disabled而退出1，原Core动作已成功。修正后独立只读观察要求空UnitFileState、vendor缺席、PID0/inactive，完整核验原围栏/记录和27份retained双侧归档，包动作重放0。

正常停机cold通过后，新boot沿原Root、原维护号和原围栏一次独立purge返回0，正式清除该合成夹具应用树及产品完成历史。captured/completed两份HMAC配对原publication6f2e56ca、三个launcher及drop-in cohort，17份凭据/history、原40份Core签名和Root binding保持，全部应用原件双侧保留。第二次正常停机cold通过后，第三boot同Root原围栏一次unpack/configure返回0，正式结算原维护号，五个依赖一次联合重装，七包installed且audit空。新增19份Core签名，累计59份含READY/configured，原published launcher/drop-in字节恢复。

后继合法Main4440通过原legacy及发布代密文读取，以原活动钥写读新KURA2。10provider ACTIVE且JAR逐项对正式包，实际UID995/NNP1/五cap集合0x400/真实FD9共享writer租约及HTTPS302通过。GET-only观察器逐项对原client E6:5F:9F:FC:F5:D8、job/name/requester/publisher，GET原1412601返回NOT_FOUND且Felix原业务缺席，原COMPLETED和returned-phase完成凭证从双侧归档读取。原四个key UUID只读SUCCEEDED，原实际EXEC lifetime仍为1。Main正常stop并PIDFD确认退出，观察bundle及runtime按原归档后退役。

最终264保护文件、59份Core HMAC、74份companion/provider资产与控制脚本、20份应用归档副本及27份retained归档停机cold通过。17份凭据/history及binding inode22731完整stamp保持。Main/Agent disabled/inactive，VM正常停放。完整57台身份/状态保持，原三网关running，18主仓台账前与初态一致，原Root1048585/1048587/1048588的不可变cold全部执行，原452文件/154终态/103HMAC及既有真实换版/默认完成历史purge保持。

初始host准备调用macOS缺席的dpkg-deb，在guest产品动作前失败，改用ar/tarfile继续。首次cold误在returned-phase原凭证查找COMPLETED文本，已修正为分别校验原凭证字段和封存正式GET。三处观察/准备失败、原输出与源码均保留，实际业务和包动作没有因观察失败重派。

仅清理本轮1个观察类及3份正式classpath输入的4文件编译目录，逐文件对保留JAR/正式输入、lsof及VM挂载核验。目录分配减2322432字节，宿主同期可用增2318336字节，清理后157377024000字节。18份既有输出按原消费者保留，原现场、个人配置/密钥/数据、运行集、六组件/rtc0及原7fd最后disabled、正常停机、41输入16回执封存保持。本地台账提交，推送0，父vault双笔记经官方CLI追加并精确全文回读。

补父项#1/#3/#9/#12，本轮闭环发布代携带完成Deployment历史的Core独立purge和跨两个正常停机点的原围栏重装。六组件自身实际换版、更多进程中断点、完整typed brokers/provider/launcher及十二父项继续内部待验。Networking managed model初始化及真实接管链仍内部待验。Agent共装、remoteOFF且无旧恢复引用的重加密已在Root136及替换后中断Root137闭环，已有恢复引用等余下组合按原证据继续。完整目标active，冻结 **0/12**。外部延期仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

## 2026-11-26 发布代和完成Deployment历史跨Core真实换版

前轮3105摘要cold通过后，新建独立Debian13 ARM64 Root141:257，VM yofc-core-published-upgrade-20261126，ID01M8B2WK54GHEFX4ZDDDGJY2BF。复用Git/JDK21 Core99ffac0→直接后继6341906、Networking15ebcda、Deployment8da586b、Cloud329d420及同批UI/Wires/Agent七包，生产源码改动0。两版generation manifest对象和provider输入相同，实际Debian/Git版本迁移已验证，其他manifest/ABI组合继续内部待验。

合法Main11385沿新现场唯一业务号1412601执行一次真实EXEC并完成。只读Main12105确认原COMPLETED、Felix DP/payload ACTIVE和实际Cloud transport，逐项对原回执client/job/name/requester/publisher。prepare1dc999e4、verifyd70e0956、publish6f2e56ca和explicit-start64abce90各一次且SUCCEEDED。发布正式排空Main12105并PIDFD确认，后继Main13050读取原密文、原业务及活动代KURA2。敏感原响应和口令仅留Root私有目录，四个原号后续只读。

10份原user/data/packages文件及metadata双侧归档，17份凭据/history、原启动器和registry建基线。一次Core unpack返回0，签名capture绑定Root、旧/新版本、新preinst和原data/packages身份。原维护7a167f17-bc43-42bf-9353-6d2c8ed35559保持。正常关机cold核验50保护文件、19份HMAC、原围栏和3105摘要。新boot同Root、同原围栏一次configure返回0，正式恢复发布代launcher并结算维护，新增21份HMAC含READY/configured，累计40份。

后继合法Main3154读回原密文和原发布代密文，使用原活动钥写读新KURA2，原1412601只读COMPLETED。10provider ACTIVE且JAR逐项对包，Cloud transport、原连接身份、UID995/NNP1/五cap集合0x400/真实FD9共享writer租约及HTTPS302通过。原data inode22487、packages inode21242及其文件完整stamp保持，17份凭据/history和binding inode22731完整stamp保持。原10文件字节/UID/GID/mode/mtime均保持，4份user文件经正式COPY改变inode/ctime，差异留档。三个发布代launcher和drop-in原字节恢复，registry原字节保持。

最终251保护文件、40份Core HMAC及74份companion/provider资产和控制脚本停机cold核验，七包installed、audit空。Main/Agent disabled/inactive，VM正常停放。完整57台准入后执行原不可变Root1048585/1048587/1048588 cold，原452文件/154终态/103HMAC、前轮真实换版及完成历史purge保持。首版builder局部变量重名及只读适配argv误传的失败均保留，分别在实装和产品操作前修正，实际包动作和业务各一次。

补父项#1/#3/#9/#12，完整目标active，冻结 **0/12**。发布代携带完成历史的Core purge、六组件自身实际换版、更多中断点及完整typed brokers/provider/launcher矩阵继续内部待验。Networking未初始化managed model的FW/NM警告保留，真实网络接管链继续内部待验。外部延期仍仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

仅清理本轮3个观察类、3个正式classpath输入及fixture.dp的7文件编译目录，逐文件对保留JAR/正式输入、lsof及VM挂载核验。目录分配减2347008字节，宿主同期可用增2334720字节，清理后157392654336字节。18份既有输出按消费者保留，18主仓台账前保持，原56台身份/状态及原三网关running保持。所有原现场、个人配置/密钥/数据、运行集、六组件/rtc0和原7fd封存保留。本地台账提交，推送0，父vault双笔记官方CLI全文精确回读。

## 2026-11-26 独立Core带完成业务历史的purge与原围栏冷续配

前轮2742摘要联合cold通过后，补矩阵新建Debian13 ARM64 Root1048588:257，VM yofc-core-history-purge-20261126，ID01M8B1FAENWET0FKVTK7HW3SMX。复用封存Git/JDK21 Core6341906、Networking15ebcda、Deployment8da586b、Cloud329d420及同批UI/Wires/Agent七包，生产源码改动0。

原业务号10485882601唯一一次实际EXEC完成，独立同Root GET确认COMPLETED，Felix DP/payload ACTIVE、Cloud transport及10provider/JAR配对。首版探针在EXEC前失败，原日志、JAR/源、go及/tmp载荷保留。原线程终止、两个严格先于doExec的持久标记均缺席及发布/完成回执缺席，构成同Root正式非准入依据。正常stop/PIDFD退出后补齐listener导入，沿原号和原host意图继续首次实际EXEC，随后仅GET，原失败保持留档。

10份user/data/packages原文件及metadata双侧归档。移除五个Core依赖包后一次Core remove返回0，原data inode22487、packages inode21242及完成回执完整stamp保持。正式remove记录的packageTag验签，原维护5ccc483a-b898-4e1c-8842-723610ad5809绑定本Root和两个目录。正常关机cold通过58保护文件及19份HMAC。

第二boot沿原Root/原围栏一次独立purge返回0，正式删除此新现场的应用树与完成历史，双侧原件及4份canonical/journal凭据和Root binding保持。再次正常关机cold后，第三boot同Root、同原围栏一次unpack/configure完成正式结算，恢复七包installed、audit空。新增19份签名，累计38份含READY/configured。

后继合法Main4418解回原密文，10provider ACTIVE且JAR对包，UID995/NNP1/五cap集合0x400/真实FD9 writer租约和HTTPS302通过。补充只读Main5152从实际DataTransportService读取clientId，逐项对原完成回执的client/job/name/requester/publisher，GET原号返回NOT_FOUND，Felix原业务缺席。原号维持历史闭环，原COMPLETED从双侧归档冷读。两个Main均正常stop并PIDFD退出。

最终213保护文件、38份HMAC、79份配对companion/provider资产及控制脚本、原10份应用原件和前Core remove归档各双侧核验。原4份凭据及kernel-fh-v2 binding inode22731完整stamp保持。Main/Agent disabled/inactive，VM正常停放。原55台身份/状态保持，原三网关running，18主仓台账前与初态一致。只读准入核验完整56台后执行原不可变Root1048585和1048587 cold，原452文件/154终态/103HMAC及原完成历史、前轮真实换版保持。

仅清理本轮5个观察类及3份输入等9文件的编译目录，先逐类对保留JAR、输入对正式包、lsof无占用及VM挂载核验。目录分配减2367488字节，宿主同期可用增2359296字节，清理后158788354048字节。18份既有输出按实际消费者保留。所有原现场、个人配置/密钥/数据、运行集、六组件/rtc0和原7fd封存保留。本地台账提交，推送0，父vault双笔记经官方CLI追加及精确全文回读。

补父项#3/#9/#12，本轮闭环独立默认Core凭据模式、六组件加Cloud共装时的完成历史purge及跨remove/purge两个正常停机点续配。发布代携带业务历史的purge、实际换版、更多中断点和完整typed brokers/六组件/provider/launcher矩阵继续内部待验。Networking初始managed model未初始化的FW/NM警告已留档，网络接管矩阵继续内部待验。完整目标active，冻结 **0/12**。外部延期仍仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

## 2026-11-26 独立Core真实Git换版与原维护号冷续配

前轮2563摘要cold通过后，新建独立Debian13 ARM64 Root1048587:257，正式安装Git99ffac0包，再一次dpkg --unpack升级到直接后继6341906。两个真实Debian版本、控制脚本、初始化CLI、配对manifest和相同provider/JAR均预先对原Git包核验，JDK21观察bundle编译通过。完整目标active，冻结0/12。

初始合法Main9879经真实CryptoService/ConfigurationService产生独立样本后正常stop并PIDFD退出。7份原应用文件双侧完整归档，凭据与journal key共4份建完整stamp基线。正式preinst签发原维护9a2c8aae-e485-46c4-9c93-21dc2339f6b8，签名capture绑定Root、旧/新版本及新preinst摘要。解包后正常关机，中间cold核验34文件、19份Core签名及原capture/围栏。

同Root新boot仅一次configure返回0，正式结算原围栏并产生21份新签名，累计40份含READY/configured。原7文件字节/UID/GID/mode/mtime保持，5份经正式COPY改变inode和ctime，data inode22487保持，packages目录inode21242→22986据实记录。原4份凭据及kernel-fh-v2 binding inode22732完整stamp保持。初始化固定CLI在旧版返回INITIALIZED，新版沿同域返回EXISTS，原Scope3994f2043ec1913100345e4a3cea0c41d630326563c592a8ab63f527864dca34保持。

后继合法Main3076解回原密文，两个Core provider ACTIVE且JAR对包，实际UID995/NNP1/五cap集合0x400/FD9 writer租约通过，随后正常stop且PIDFD确认退出。143保护文件、40份Core HMAC、原签名capture、两包四控制/完整manifest/units/native cohort及控制器私有源快照已停机cold通过。Core installed、audit空，Main disabled/inactive、VM正常停放。显式key/FW/Deployment任务均0。

创建新VM首次等候镜像索引约九分钟，原create随后成功。原Root1048585的旧cold直接执行因全局清单54→55数量断言退出，失败保留。INVENTORY-ADMISSION.md及只读适配先核验完整55台身份/状态，再执行原Root全部检查，452保护文件、154终态、103HMAC及原完成业务历史通过。原检查器/回执保持。18主仓台账前与初态一致，原54台身份/状态保持，原三网关running。所有原现场、个人配置/密钥/数据、运行集、六组件/rtc0及7fd最后disabled、正常停机、41输入16回执封存保留。

仅清理对原包/JAR且lsof确认闲置的本轮probe编译目录，目录分配减2215936字节，宿主同期可用增2195456字节。18份既有构建输出按原消费者保留，全部原包/源码/档案/控制器保留。本地台账提交，推送0。

补父项#3/#9/#12，覆盖独立Core默认凭据模式及两个provider的99ff→634真实换版和unpacked后正常停机续配。发布代换版、六组件实际换版、完成Deployment历史的Core purge、更多中断点及完整typed brokers/provider/launcher矩阵继续内部待验。完整目标active，冻结 **0/12**。外部延期仍仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

## 2026-11-26 完成Deployment历史跨独立purge与原门禁冷续配

固定ARM64 Root1048585:257、原machine-id及kernel-fh-v2 Scope，先通过前轮2383摘要cold。复用Git Core6341906、Networking15ebcda、Deployment8da586b和原七包/JDK21探针。原业务10485852601只读GET，本轮显式FW apply/inverse及业务派发均0。

合法Main973读原COMPLETED/Felix DP/payload/真实Cloud transport、原密文和10provider后正常stop且PIDFD确认。已装Deployment四控制及11载荷对原包。实际dpkg remove一次返回0到config-files，独立purge一次返回0到not-installed，原data inode22539、packages inode25555及完成回执/归档/Job原件保持，FileMove原remove围栏跨purge保持。

同包一次unpack返回0，产品原Main transition锚点90442139525a420596b7f8fa54a56b64和generator inode30367保持，真实Main启动被断言拒绝。正常关机中间cold通过417文件、146终态、103HMAC及原transition/FileMove围栏。新boot同Root核验原记录完整stamp，再次真实断言拒绝后，一次configure返回0并正式结算原门禁和FileMove围栏。后继合法Main1497 GET原业务仍COMPLETED，原payload/transport、原密文/快照、10provider/JAR、kurad/NNP1/五cap集合0x400/FD9租约/HTTPS302通过。

418份原基线中417份完整stamp保持。注册表原字节归档，正式remove删除deployment行，configure标准追加到末尾，最终顺序变化据实记录。两boot自动新增16组（4 APPLIED/12 UNCHANGED），最终154终态（38 APPLIED/116 UNCHANGED）、452保护文件及103份Core HMAC停机cold通过。首次两次只读prepare误用归档权限和kurad主组而失败，均在Main/包动作前。后继按正式Core代码权限root/kura-key-control、0750/0640核验，原失败及全部cohort保留。

Main/Agent disabled/inactive，VM正常停放。新编译/字节码缓存0，18份既有构建输出按原消费者保留，删除0、目录减少0。宿主同期可用变化-16384字节。18主仓台账前保持，54台VM身份/状态恢复初态，原三网关running。所有原现场、个人配置/密钥/数据、运行集、六组件/rtc0及7fd最后disabled、正常停机、41输入16回执封存保持。

补#3/#6/#9/#12，完整目标active，冻结 **0/12**。本轮补齐当前v2组合的Deployment完成历史独立purge。Core带完成业务历史的purge、实际版本转换、更多中断点及完整typed brokers/六组件/provider/launcher矩阵继续内部待验。外部延期仍仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

## 2026-11-26 原IPv6规则实际报文与联合冷启动

固定ARM64 Root1048585:257及原kernel-fh-v2 Scope，前轮2259摘要cold通过后，仅一次正式firewall restore及合法Main925。原IPv6号1f17114d-09cf-4e80-bf62-c8bd4796c4ff、IPv4号886f19b4和Deployment10485852601均已闭环，本轮显式apply/inverse与业务派发均0。七份Git包和JDK21探针复用。

原IPv6 UDP49528/source fd7a:d0c0:128::2/128/interface yfd0，经自有无默认路由netns/veth完成正常DAD及ND。两笔唯一载荷分别得到指定源ECHO、其他源TIMEOUT，私有尾部drop计数增1，server仅收到指定源载荷。原接受规则没有counter，该计数不可观测。首服务tentative时bind失败、原脚本要求接受计数1以及只读观察器state语法差异三处失败全部留档。后继只继续缺失服务与只读核对，额外报文0。

Main925读原密文、原IPv6快照，READY、10provider/JAR、kurad/NNP1/五cap集合0x400/FD9租约/HTTPS302联合通过。GET-only只读原业务10485852601为COMPLETED，原Felix DP/payload及真实Cloud transport ACTIVE。原401文件及130组终态完整stamp保持，自动启动新增8组，为2 APPLIED/6 UNCHANGED。最终418保护文件、138终态（34 APPLIED/104 UNCHANGED）及103份Core HMAC停机cold通过，完整manifest/units/控制/native cohort/Cloud JAR和各执行源码配对。

自有进程PIDFD确认退出，私有drop/table/netns回收，原nft结构及默认路由保持。Main/Agent disabled/inactive，VM正常停放。18份既有构建输出按原消费者保留，新编译/字节码缓存0，删除0、目录减少0，宿主同区间可用变化+65536字节。18主仓台账前保持，54台VM身份/状态恢复初态，原三网关running。全部原现场、个人配置/密钥/数据、运行集、六组件/rtc0及7fd最后disabled、正常停机、41输入16回执封存保持。

补#3/#6/#9/#12，完整目标active，冻结 **0/12**。实际版本转换、更多中断点、完成Deployment历史purge及完整typed brokers/六组件/provider/launcher矩阵继续内部待验。外部延期仍仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

## 2026-11-26 IPv6真实未决发布的包维护拒绝与原号结算

固定隔离ARM64 Root1048585:257，先通过该Root前轮1832摘要/373文件/117终态/103HMAC停机cold，继承独立Core purge轮2072摘要。复用Git Core6341906、Networking15ebcda、native0.1.17及原七包/JDK21探针。13份原user/data/packages文件完整归档，原IPv4模型及Scope保持。

本boot合法Main924经原ConfigurationService只触发一次IPv6 UDP49528/source fd7a:d0c0:128::2/128/interface yfd0。正式worker完成1条真实Netlink命令和ACK、sync原staged后，在rename入口中断。原号1f17114d-09cf-4e80-bf62-c8bd4796c4ff、原staged inode29915及原sender/意图四字段配对。真实dpkg remove、purge kura-networking各一次，由已装prerm返回1，日志均为原发布pending。393保护文件、同Main/Invocation、内核规则及七包实际installed保持，dpkg desired选择变化据实记录。

一次正式outcome沿同Root/Scope/原号发布原staged inode和精确原字节为APPLIED，trace无Netlink写。后继终态查询无Netlink及rename。恢复install选择后，原Main正常stop且PIDFD退出，同boot后继合法Main2452经已装IPv6构造器结算原sender并发布原candidate。原密文、READY、10provider/JAR、kurad/NNP1/五cap集合0x400/FD9租约/HTTPS302通过。

原ConfigurationService调用记录Provider read deadline expired，原failure保持。早期观察器在成功续接后比较内部bootModel，以及恢复后压缩IPv6字符串匹配的两次断言失败均留档。后继只读完成对外字段合同和IPv6网络地址类型核对，包动作、任务和Main启动各一次。所有执行cohort按SHA配对到Root私有0400快照。

最终130全终态为32 APPLIED/98 UNCHANGED，原117组完整stamp保持，新增12组自动启动为2 APPLIED/10 UNCHANGED。401保护文件中旧373基线仅正式IPv6模型改变，其余372份stamp保持。旧IPv6原文由真实sender.previous完整留存，摘要对原基线。103份Core HMAC及完整manifest/units/控制/native cohort/10JAR/应用归档停机cold通过。Main/Agent disabled/inactive、VM正常停放。显式配置1、inverse0，IPv6报文数据面继续待验。

仅清理32字节自测输出宿主重复副本，guest原观察副本保留。目录分配减4096字节，宿主同区间可用变化-4096字节。18主仓台账前保持，54台VM身份/状态恢复初态，原三网关running。个人配置/密钥/数据、原现场、运行集、六组件/rtc0及7fd最后disabled、正常停机、41输入16回执封存保持。

补#3/#6/#9/#12，完整目标active，冻结 **0/12**。实际版本转换、更多中断点、完成Deployment历史purge及完整typed brokers/六组件/provider/launcher矩阵继续内部待验。外部延期仍仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

## 2026-11-26 独立 Core 已发布代跨 remove、purge 与原围栏冷重装

前轮1832摘要cold先通过。按完整矩阵新建独立Debian13 ARM64 Root1048586:257，仅正式安装Git Core6341906，JDK21。初始合法Main9885经真实CryptoService/ConfigurationService产生原密文。prepare77b3aafc、verify967f32b1、publish6f1534ec、explicit-start3ebb6bbb各一次，真实SUCCEEDED。发布代Main10660解回原密文，发布原文及敏感响应留Root私有目录。

新现场七份应用文件在维护前完整归档，17份canonical凭据/history建基线。Main运行时一次dpkg remove返回0，PIDFD确认退出，Core为config-files。原维护32a1fe66-0fe8-4c18-82f9-6fd31e215508、firstAction=remove及retained签名保留。正常停机cold后，第二boot沿同Root/围栏一次独立purge返回0，正式captured/completed HMAC对绑定原publication、retained receipt及三个launcher/drop-in cohort。应用HOME/retained实际清除，原应用归档及17份凭据/history完整stamp保持。

再次正常停机cold后，第三boot沿同Root/原围栏一次unpack及configure均0，Core installed且audit空，真实完成purge签名驱动原发布代恢复。后继合法Main3092解回原密文，两个Core provider ACTIVE且JAR对包，三个实际JVM的kurad/NNP1/五cap集合0x400/FD9租约通过。四个原key UUID仅只读SUCCEEDED。三份launcher及generation drop-in字节与原签名cohort保持。

观测修正完整留档，涉及镜像缺Python、重复JAR扫描、默认enabled/inactive、purge签名目录及平台全局drop-in。平台manager NoNewPrivileges=no，正式exec-java以prctl设置NNP，实际三个JVM均NNP1。所有失败控制器、issued/returned及日志保留，包动作及任务各一次。最终79保护文件、38份Core持久HMAC及另存purge签名对cold通过，Main disabled/inactive，VM正常停放。显式key任务4、FW0、Deployment0。

仅清理配对原包且lsof无占用的本轮build，目录分配减2215936字节，宿主同期可用增2211840字节。18主仓台账前保持，既有53台VM身份/状态保持，唯一新增VM已stopped。原三网关running，Root1048585及所有原现场、个人配置/密钥/数据、运行集、六组件/rtc0及7fd最后disabled、正常停机、41输入16回执封存保持。

补父项#1/#3/#9/#12，目标active，冻结 **0/12**。本轮覆盖独立Core两个provider。实际版本转换、更多purge中断点、完成Deployment历史purge、IPv6真实未决中断及完整typed brokers/六组件/provider/launcher矩阵继续内部待验。外部延期仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

## 2026-11-26 原完成 Deployment 历史跨 Core remove 与原围栏冷重装

固定隔离 ARM64 Root1048585:257，保留原 kernel-fh-v2 绑定及七份 Git 正式包。原 FW886f19b4、业务10485852601均已结算，本轮显式业务派发0，仅 GET 原业务号。实际 APT 模拟及 installed 控制配对后，Networking、Deployment、Wires、GWT、Cloud 各一次正式 remove，Networking prerm 停止合法 Main 且 PIDFD 确认退出。一次 Core remove 返回0，进入 config-files，原维护号 d87f0c17-a1ce-410b-86ef-c102956ecf60、签名 removal-home 和 Main-state 原件保留。

原 data inode22539、packages inode25555 经正式 holder 停放，318文件原始基线及移除态359文件归档保留。移除后正常停机 cold 通过。新 boot 先验同 Root/Scope/原围栏及原文件，再沿该围栏一次 unpack、一次 configure，均返回0。只读 inotify 捕获产品临时 package-history-handoff 原件及签名，HMAC、captureTag 与原 packages 身份核对通过。累计103份持久 Core phase HMAC，含21份新增及 READY/configured。前轮将临时 package-history 签名计入持久 phase 组的 prose 错误在本轮单独澄清，原封存证据保持。

五依赖各一次正式 install 恢复原注册顺序。Cloud 包配置追加36字节，为4个LF及 kura.have.cloud.connection=true 加LF。原888字节是现924字节的精确完整前缀，原末值与新增值均true，UID/GID/mode保持。其余317份基线文件字节及属主/模式保持，data/packages目录和原发布文件完整stamp保持。差异及原文件留档，无手工改写custom。七份文件随正式复制/重建更换inode，custom/registry/drop-in三份mtime变化均记录。

后继合法 Main4699 以 GET-only JAR 读原10485852601为COMPLETED，Felix原DP1.0.0、payload及真实Cloud transport ACTIVE。原密文/49528快照、10provider/JAR、UIDkurad/NNP1/五cap集合0x400/FD9 writer租约/HTTPS302联合通过。维护前、依赖移除后、Core removed、恢复后四阶段实测原UDP规则指定源ECHO、其他源TIMEOUT。两boot新增16组自动启动记录，为4 APPLIED/12 UNCHANGED，最终117终态（29 APPLIED/88 UNCHANGED），原101组保持，显式FW apply/inverse均0。

原观察器的custom全文件相等断言、共享模块导入及首版native runner语法失败均保留。后继执行源以完整SHA配对到Root私有0400快照，只推进未发起阶段，全部包动作和任务均未重跑。最终停机cold核验373保护文件、117终态、103持久HMAC及另存的真实临时签名、完整manifest/units/控制/native cohort、Cloud八JAR和七包installed，audit空。Main/Agent disabled/inactive，VM正常停放，自有报文资源及探针磁盘载荷按归属收回留档。

本轮复用正式包，无新构建或字节码缓存可清，删除0、目录减少0。宿主计量区间可用变化+151552字节，末次162557583360字节，单列观测。18主仓台账前保持，其他VM身份/状态与初始一致，原三网关running。原现场、个人配置/密钥/数据、运行集、六组件/rtc0及7fd最后disabled、正常停机、41输入16回执封存保持。

补#3/#6/#9/#12，完整目标active，冻结 **0/12**。Core purge、实际换版、IPv6真实未决中断及完整typed brokers/六组件/provider/launcher矩阵继续内部待验。外部延期仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[Core remove retained-history evidence](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-deployment-history-remove-20261126/HANDOFF.md)

## 2026-11-26 原完成 Deployment 历史跨 Core 正式冷续配

固定隔离ARM64 Root1048585:257、原machine-id和kernel-fh-v2绑定保持。原真实未决防火墙号886f19b4已经结算，本轮沿原模型被动验证。补齐Git329d420的正式Cloud API2包后，原生七包组合中的真实Deployment handler经JDK21探针仅派发一次新测试号10485852601，Felix安装fixture.corehistory.1048585 1.0.0，产品完成通知、归档、注册表和.done均实际生成，无pending。

251份完整维护前基线覆盖user/data/packages及原文件。运行Main时一次Core6341906正式unpack返回0、PIDFD证明Main退出。原维护号3dd1059f-c7b7-4f1c-b82e-5b49d14076fe的签名capture声明原data及packageHistoryDirectory。283文件/93终态/61份Core签名中间cold通过后，同Root新boot沿同围栏一次configure返回0，新增21份签名含READY/configured，累计82份。

后继合法Main3365以独立GET-only JAR只读原业务号COMPLETED，Felix原DP及payload bundle ACTIVE，实际Cloud MQTT transport provider ACTIVE且JAR对包。data inode22539、packages inode25555保持，原归档/完成回执/注册表/Job文件的inode、摘要、属主、模式保持。251份原文件的字节/UID/GID/mode保持，其中HOME下14份维护前mtime保持，六份配置/keystore/快照文件随正式复制更换inode。

原密文、49528快照、10provider/JAR、kurad/NNP1/五cap集合0x400/FD9共享writer租约/HTTPS302联合通过。维护前、unpacked、恢复后三阶段原UDP规则实测指定源ECHO、其他源TIMEOUT。两boot及一次前置Main重启新增22组自动启动记录，4APPLIED/18UNCHANGED，最终101终态（25APPLIED/76UNCHANGED），原79组保持，显式FW apply/inverse均0。

初次Cloud前置误选ABI版本标记更新前归档，被Core Breaks拒绝配置，后继使用正式+api2包完成标准升级。初版unpack观察遗漏ctimeNs字段及cold使用Cloud逻辑路径的错误均保留，修正观察后只继续未执行阶段。一次业务派发、一次Core解包、一次原围栏configure均有原始日志。无补造成功回执。

最终cold核验318保护文件、101终态、82份HMAC、完整manifest/units/控制/native cohort和Cloud八JAR、七包installed且audit空。Main/Agent disabled/inactive，VM正常停放。清除已对原包/JAR且lsof确认闲置的本轮编译输出，目录分配减2338816字节，宿主同区间可用增2322432字节。18主仓台账前状态相同，其他VM状态与原三网关running保持。原现场/个人配置/密钥/数据/运行集/六组件/rtc0及7fd最后disabled、正常停机、41输入16回执封存保持。

补#3/#6/#9/#12，目标active，冻结 **0/12**。实际换版、完成Deployment历史的Core remove/purge、IPv6真实未决中断及完整typed brokers/六组件/provider/launcher矩阵继续内部待验。外部延期仅真实NM/cloud-init/物理交接、amd64、磁盘满/硬断电。

[原完成历史、正式围栏和最新停机入口](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-deployment-history-core-20261126/HANDOFF.md)

## 2026-11-26 已结算防火墙跨 Core remove 与原数据冷重装

固定 ARM64 Root1048585:257，复用 Git Core6341906、Networking15ebcda 和 native0.1.17。前轮620hash cold通过，实际依赖核验四包后，Networking/Deployment/Wires/GWT 的移除作为 Core remove 前置。合法 Main945 经正式 Networking prerm 同步停止，PIDFD确认退出。一次 Core remove 返回0并进入config-files，正式原维护号235ad522-4ce2-44ff-abf6-8cef8c2708bc、removal-home 和 Main-state 原件保留。

192份维护前完整基线覆盖 user/data/packages 与原191文件，原data目录按正式holder停放，inode22539保持。228文件/71终态/原40份Core签名中间cold通过后，同Root新boot沿原remove围栏一次unpack和一次configure均返回0，新增21份正式签名含READY/configured及retained-data交接，累计61份。四依赖按原注册顺序各安装一次，六包installed，audit空。

后继合法 Main4543 读回原密文、49528快照，10provider/JAR对包、UID/NNP1/五cap集合0x400、FD9 writer租约和HTTPS302通过。维护前、依赖移除后、Core removed、恢复后四阶段原UDP规则实测指定源ECHO、其他源TIMEOUT。192份原文件最终字节/UID/GID/mode全部匹配，data身份保持，packages按正式COPY从inode24034到25555，dpa.properties逐文件原字节保持。custom/registry/Networking drop-in的正式原子重建使inode和mtime更新，差异完整留档。

两boot新增16组正式自动启动回执，4APPLIED/12UNCHANGED，最终79终态（21APPLIED/58UNCHANGED），原63组精确保持。显式业务配置和撤回任务均0，原886f19b4及8a9ab5ee保持封存。Core移除期间身份观察使用同包原ELF仅检查当前Root内核身份。初版观察器遗漏包属drop-in正常删除及共享脚本首次导入SyntaxError均原样留档，后继脚本经12份宿主/guest编译与摘要配对，只继续尚未派发阶段。

247保护文件、61份Core签名、完整manifest/units/控制/native cohort及10JAR已最终停机cold核验。Main/Agent disabled/inactive，VM正常停放。复用正式包，无新构建/字节码缓存可清，删除0，目录减少0、同区间宿主可用变化0，末次162594590720字节。18主仓台账前保持，原三网关仍running，其他原VM和Core219/Deployment225等原场景保持。个人配置/密钥/数据、运行集、六组件、rtc0及7fd最后disabled/正常停机/41输入16回执封存保留。

补父项#3/#6/#9/#12，完整目标active，冻结 **0/12**。本轮完成Core remove的保留数据冷重装。Core purge、实际换版、完成Deployment历史的完整维护、IPv6真实未决中断和完整typed brokers/六组件/provider/launcher矩阵继续内部待验。外部延期仍仅真实NM/cloud-init/物理交接、amd64、磁盘满/硬断电。

[原号冷重装与最新停机入口](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-core-remove-retained-20261126/HANDOFF.md)

## 2026-11-26 已结算防火墙跨 Core 同包解包与原维护号冷续配

固定隔离ARM64 Root1048585:257，在前轮516hash/47终态/136文件基础上，复用Git Core6341906、Networking15eb和native0.1.17。合法Main913实际运行时，一次dpkg --unpack同版Core634包返回0，PIDFD确认Main退出。正式preinst生成原维护号8a9ab5ee-d53c-4e7e-87fb-03f411b20920、Root私有围栏及签名capture，原136文件在正式.old-home或原外部路径按inode/摘要精确核对。55终态及156文件中间cold通过后，同Root新boot只一次configure返回0。

新维护号有21份真实签名含READY/configured和runtime-data交接，原19份保持，累计40份HMAC。后继合法Main3386读回原密文和原快照，10provider/JAR与正式包配对，UID/NNP1/五cap集合0x400、FD9 writer租约和HTTPS302通过。原规则UDP49528在维护前、解包后和冷续配后三阶段实际验证指定源回包、其他源超时。原47组原生意图/回执和模型/绑定精确，两个boot新增16组正式启动记录，最终63终态（17APPLIED/46UNCHANGED）。显式配置及撤回任务均0，原886f19b4未重发。

原data目录inode22539保持。六份HOME文件含custom、两份keystore、两份快照和registry随正式复制更换inode，字节/属主/模式及mtime保持。控制器初次把packages目录也要求inode连续，configure成功后在观察阶段退出。原签名capture仅声明runtimeDataDirectory，源码仅对已有完成Deployment发布哨兵声明packageHistoryDirectory，当前按正式COPY路径使packages inode21303→24034、UID/GID/mode保持。原失败/源码/补充依据保留，只继续未派发的Main。本控制器未为packages建立新的维护前逐文件基线，该目录逐文件保持与完整已有Deployment历史的Core维护仍按矩阵待验。

最终停机cold核验191保护文件、63终态及原47组、40份Core签名、完整manifest/units/Core与Networking四控制/native cohort、10JAR和六包installed，audit空。自有UDP/site/netns按归属回收，Main/Agent disabled/inactive、VM正常停放。当前最新入口为firewall-core-unpack-20261126/cold.py。前轮Networking及真实pending的cold入口均转为各自历史状态。

本轮复用Git包，无新构建/字节码缓存可清，删除0，真实目录减少0、宿主同区间可用变化0，末次162657546240字节。18主仓台账前保持，原三网关仍running，Core219、Deployment225/57225、137和旧229保持停放。个人配置/密钥/数据、运行集、六组件夹具、rtc0及原7fd最后disabled/正常停机/41输入16回执封存保持。

补父项#3/#6/#9/#12，完整目标active，冻结 **0/12**。本轮为同版本dpkg upgrade路径及unpack后正常停机续配。实际换版、Core remove/purge、其他中断点以及全部typed brokers、六组件、provider/launcher完整矩阵继续内部待办。外部延期仍仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[同包解包、原围栏冷续配与最新停机入口](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-core-unpack-20261126/HANDOFF.md)

## 2026-11-26 已结算防火墙跨 Networking remove、purge 与冷续配

固定隔离 ARM64 Root1048585:257 先通过前轮398hash cold，两次复机均核验原 machine-id、kernel-fh-v2 绑定及原文件。沿原 Git Core6341906、Networking15ebcda和native0.1.17，仅使用被动probe，显式配置/撤回任务均0。原号886f19b4-e32c-48b8-a795-88eceb090342及原31组终态的意图、回执、模型、绑定和sender原文归档保持。

合法 Main912 实际运行时一次 dpkg remove 成功，原控制器的PIDFD确认该Main退出，Networking进入config-files。独立purge成功到not-installed，同一正式包一次unpack后正常关机。中间停机cold核对114保护文件、39终态及19份Core签名。新boot沿同Root一次configure成功，原capability token正式退役，custom原字节/属主/模式恢复，唯一networking注册项和配对vendor drop-in恢复。custom原子编辑inode23025→23438→23578，三个Networking provider JAR重装inode更换，原摘要/属主/模式保持。

只建本VM虚拟yfd0/yfd1与无默认路由namespace，复用原UDP49528规则。维护前、remove后、purge后、unpack后及冷续配后五阶段均实测指定源198.18.28.2回包、其他源198.18.28.3超时，原模型/回执和site规则保持。自有UDP服务、site规则和netns均按归属回收。原Main停止后，观察器曾把IPv6路由expires倒计时误作配置变化，原失败与源码留档；只修正只读规范化，再继续尚未签发的purge/unpack，没有重跑remove。

冷续配后的合法Main1121读回原密文和快照，10个provider/JAR对包、UID/NNP1/五cap集合0x400、FD9 writer租约及HTTPS302通过。两boot正式启动新增16组记录，为4 APPLIED/12 UNCHANGED，最终47组全部终态（13 APPLIED/34 UNCHANGED），原31组完整元数据保持。136保护文件、19份Core HMAC含READY、完整manifest/units/四控制/native cohort及六包installed已停机cold核对，audit空。Main/Agent disabled/inactive，VM正常停放。当前冷读入口为firewall-networking-retained-20261126/cold.py。

本轮复用Git正式包，无新增构建/字节码缓存可清，清理复核删除0，真实目录减少0、宿主同区间可用变化0，末次162664779776字节。原始含审计写入的计量另行保留。18主仓台账前与原状态一致，原三网关仍running，Core219、Deployment225/57225、137和旧229保持停放。个人配置/密钥/数据、运行集、六组件夹具、rtc0及原7fd最后disabled/正常停机/41输入16回执留档保留。

补父项#3/#6/#9/#12，目标active，冻结 **0/12**。本轮正常停机边界为Networking unpack后冷续配。Core维护、IPv6真实未决中断及其他typed brokers、六组件、provider/launcher完整矩阵继续内部待办。外部延期仍仅真实NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[原生维护、报文与最新停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-networking-retained-20261126/HANDOFF.md)

## 2026-11-26 真实未决防火墙发布的原生拒绝与原号结算

原隔离ARM64机器复机先核验Root仍1048585:257及原kernel-fh-v2绑定。沿已装Git Core6341906、Networking15ebcda和配对native0.1.17，正式Main924经原ConfigurationService只触发一次IPv4 UDP49528。worker1849实际完成1条Netlink命令并生成真实ACK/staged后，在结果rename入口中断，原号886f19b4-e32c-48b8-a795-88eceb090342及sender pending保留。

真实dpkg remove、purge kura-networking均由installed prerm退出1，日志为原发布pending。81保护文件及原staged/意图/sender保持，Main924和InvocationID保持active。dpkg desired选择变为deinstall/purge的实际记录保留，随后只恢复install选择，六包实际installed保持。

正式worker沿同Root/Scope/原号/摘要将原staged inode23295及原字节发布为APPLIED，trace无Netlink写。随后终态只读查询无Netlink/rename。原Main正常退出后，同boot合法Main2835经已装构造器只查询原pending号、恢复原candidate并完成sender。新增6个启动记录均UNCHANGED/0命令。10provider/JAR配对、原密文、writer租约、HTTPS302通过，最终31终态（9APPLIED/22UNCHANGED）。本轮无报文流量实测，原ConfigService读取超时及控制器比较断言错误均原样留档，未补写成功文件或重派任务。

Main/Agent disabled/inactive，VM正常停放。cold核验94保护文件、31原生记录、19份Core签名含READY、完整manifest/units/控制/native cohort和10JAR、六包installed。当前机器的最新冷读改用firewall-pending-maintenance-20261126/cold.py，前轮62文件/16记录入口属于历史。清理32字节可再生自测文件，真实目录分配减4096字节，宿主清理区间可用增4096字节，符号链接du的原计量错误和修正均留档。

原三网关继续运行，18主仓台账前保持，Core219、Deployment225/57225、137和旧229未重放。原7fd沿最后disabled、正常停机、41输入/16回执封存，个人配置/凭据/数据、运行集、六组件和rtc0保留。补#3/#6/#9/#12，完整12父项及typed brokers、六组件、provider/launcher全维护矩阵继续，目标active，冻结 **0/12**。独立config-files、其他中断点及平台仍按原范围待验，外部延期仍仅真实NM/cloud-init/物理交接、amd64、磁盘满/硬断电。

[真实未决、原号结算与最新冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-pending-maintenance-20261126/HANDOFF.md)

## 2026-11-26 正式 Core/Networking 新 v2 Root 联合链

隔离Core6341906、Networking15ebcda按Git/JDK21构建并实装同一ARM64 Root1048585:257。Core固定新域CLI校验Core/actor资产和PID1配对idle Main，持dpkg/admission/exclusive writer围栏、继承FD3；运行/启动中Main不能借缺席锁被绕过。两包控制与helper锁定同一native0.1.17/F11归档。36项Linux定向通过，旧F11的207hash冷读保持，未推送。

Core19份HMAC含READY验核，Agent安装前正式初始化v2域，绑定跨后继五包APT保持。合法Main实际Crypto/配置及10provider/JAR与正式包配对，UID/NNP1/0x400/FD9和HTTPS302通过；运行Main时初始化入口实际拒绝且绑定保持。正确firewall引导后同Scope产生8组正式记录。正常停机冷启先核验原绑定与当前内核对象，再同Root原8号只读确认，43文件inode/摘要/属主/模式保持。冷Main读回原密文，10原provider/JAR保持；最后16组native全终态（6APPLIED/10UNCHANGED），原8号保持。device仍1048585，未计为重分配实证。

Main/Agent disabled/inactive、测试JAR移出后留档，VM正常停放，62保护文件、19签名、完整manifest/units/控制及10JAR可冷读。控制器的APT前/Main前及只读观察错误均原样留档，只继续未发起阶段，没有补造成功回执。仅清理确认闲置的本轮缓存和编译组装输出，目录减1,860,972,544字节，宿主清理区间可用增1,424,924,672字节；源码/归档/夹具/共享缓存保留。

本轮显式apply/inverse任务为0，真实未决FW下的原生remove/purge及中断仍待，不能用本轮全终态或前轮合成标记替代。原Core219、Deployment225/57225、137、229均未重放；18主仓台账前保持，原三网关仍运行，个人数据/运行集/六组件/rtc0及7fd封存保留。补#3/#6/#9/#12，完整目标active，冻结 **0/12**；12父项、typed brokers、六组件、provider/launcher全维护矩阵继续。外部延期仍仅真实NM/cloud-init/物理交接、amd64、磁盘满/硬断电。

[正式新域联合链及冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-root-domain-core-20261126/HANDOFF.md)

## 2026-11-26 新现场持久 Root 域 native 候选

隔离Agent工作树本地f11d66f生成0.1.17 source crate，标准Cargo归档的VCS及全部Git源码核对，复用同一ARM64缓存。新格式只在空历史、固定Core FD3排他writer围栏下显式初始化，绑定当前Root/publication内核对象；原v1公式、opaque wire和已签发意图保持，不接受调用方Root或旧号。原暂存字节以RENAME_NOREPLACE发布，普通构造器在操作路径前检查未完/外来绑定；独立Python包维护门禁不依赖worker。

Git归档完整15项crate回归和11项ARM64合成文件系统场景通过，含实际renameat2 EINTR与原暂存inode续接、共享租约拒绝、非空v1拒绝及worker缺席的remove/purge helper门禁。没有真实业务派发或成功回执。新原机146:257正常停机重启后Scope/绑定/合成哨兵保持；整机克隆保留machine-id和inode但内核身份不同，无操作号的scope/inspect及独立门禁均拒绝，trace未读哨兵。两台已正常停放并cold核对。原机device未变，不计为同源重分配实证；OverlayFS显式拒绝且未写marker，持久支持仍内部待验。

正式Core/Networking仍是原pin，本轮未实装新格式。下一步另开源码与全新Root，完成正式入口、配对包及Core/OSGi、READY、合法Main/provider和真实回执联合链。原229不追认、不迁移、不跨Root查询；Core219和Deployment225已闭环场景不重跑。旧e155观察夹具冷读保持，原18仓除台账外17仓保持，原三网关仍运行，个人数据/运行集/六组件/rtc0和原7fd封存记录保留。

仅清理确认闲置的本轮构建副本，目录减少1,122,304字节，宿主清理区间实际可用增加1,146,880字节；源码、归档、ELF、夹具与共享缓存保留。首轮FD3 harness、tmpfs模式和完整workspace离线打包失败均留档，后继验证通过。补#3/#6/#9/#12，完整目标active，冻结 **0/12**。其余12父项、typed brokers、六组件、provider/launcher维护矩阵继续；外部延期仍仅真实NM/cloud-init/物理交接、amd64、磁盘满/硬断电。

[新格式、合成边界与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-root-domain-v2-20261126/HANDOFF.md)

## 2026-11-26 RootScope 持久身份审查与只读观察候选

正式 worker 的v1 Scope绑定machine-id及Root/publication的device/inode，原号比较在操作路径读取前。Root229复机变78会改变真实Scope，仍禁止查询原号、重派或换号。原现场保持停放；当前观测不能追认旧意图的授权。

Agent隔离工作树本地 `e155065` 增加 --inspect-root-identity，只持目录锁读取Root和publication FD的filesystem type/fsid/不透明句柄，不读操作文件、不派发Netlink；legacy-v1 Scope公式和wire保持，输出authorizesMigration=false，不接受调用方Root或句柄。15项完整crate回归通过，按Git构建与测试源码及ELF一致；复用同一ARM64缓存。正式Core包仍沿原worker，持久Scope协议尚未启用。

新建两台无Kura业务的隔离ARM64元数据夹具。克隆保持同一machine-id、Root inode257及私有控制目录inode16076，内核文件系统身份不同；原机正常停机重启后观察保持。两台另建的publication目录与独立C探针一致，cap清空、NNP1；合成mode000哨兵证明观察不读操作文件、错Scope在哨兵前拒绝。它不是真实待结算回执，业务派发0。Docker OverlayFS的C和native观察均明确不支持、无替代身份。本次正常启动未复现device重分配，不能记成该边界已验，也不影响原三网关以制造条件。

两台均正常停放并cold复核，原始观察、合成哨兵、源码和ELF保留；清除确认闲置、可从Git和原锁文件重建的测试副本，目录计量及清理区间宿主可用均改善282,624字节。原三网关、六组件夹具、原219/223/224/225/137、个人数据和共享rtc0保留，7fd沿用最后disabled/正常停机/41输入16回执封存。

补#3/#6/#9/#12的有限源代码与内核证据。完整12父项及typed brokers、六组件、provider/launcher矩阵继续，目标active，冻结 **0/12**。下一步是版本化持久Scope的正式合同、未知/克隆/对象替换/不支持边界以及配对Core/Networking打包与Core/OSGi、READY、合法Main/provider联合实装，不能把观察工具记作续接修复。OverlayFS覆盖仍内部pending；外部延期仅真实NM/cloud-init/物理交接、amd64、磁盘满/硬断电。

[源代码、观察边界与冷读交接](../../../../.management-close-20261116/core-rtc-hotplug-20261120/root-scope-persistence-20261126/HANDOFF.md)

## 2026-11-26 有效 typed firewall 跨 Core API1→API2 联合升级

独立 Debian 13 ARM64 Root `143:257` 用保留的 Git/JDK21 正式包建立六组件 API1 基线，再实装 Core `18380316cc-2`、Deployment `8da586b`、GWT `9f226c0`、Wires `f0a95c6` 的四包 API2 联合升级。Networking `98ce414`、Agent `f78610a` 保持。维护号 `b75f24fc-5c43-4b9c-a776-72089b1018ba` 有 21 份新签名含 READY/configured，原 19 份保持，总 40 份 HMAC 冷验通过。合法 Main 的 UID/NNP/0x400/FD9 writer 租约、九个实际 JAR 与包、完整 manifest 与控制脚本已核对，HTTPS302，六包 installed，audit 空。

实际 ConfigurationService 各发布一次双栈新用途 UDP49526 放行，原号 `340c8f43-164b-438f-be70-37580475c7e7`、`8fd400c0-b408-4f87-975e-89f1f535f0ce` 只有一次 apply。探针误判 IPv6 压缩/展开文本后停 Main，保留原 failure 及缺失结果文件；同 Root 原号 native outcome 均为 APPLIED，实际批准源 ECHO、其他源 TIMEOUT。按正式依据只继续未派发的维护和撤回。新 Main 恢复原快照 `1795627476348`，有效模型文件身份和正反向流量跨升级保持；两个新撤回各 APPLIED，四源全拒绝，模型内容恢复基线，总 24 组意图/结果齐全，原十号保持。

首次 APT 的 --no-download 本地路径解析在解包前明确返回100，原包及签名组保持；随后标准绝对路径 APT 实装成功。本轮升级从 inactive/disabled Main 开始，不计为包维护停止运行中 Main 的因果证据。原四份用户/安全/初始快照文件在包复制后 inode 更换，字节/属主/模式/mtime 保持；原数据目录在配置完成时核验保持。收尾即时 veth 检查失败后仅补只读观察确认已消失，业务步骤没有重跑。Main/Agent disabled/inactive，VM 正常停放，清理后冷读一致。

原机器 `229:257` 复机预检发现实际 Root 为 `78:257`，机器 ID 和 machine-id 摘要保持。已在业务前停止，零业务派发、零原号查询，正常停放后原 22 组记录及冷读覆盖的 8 份升级签名保持。持久 Root 身份与正式续接依据仍内部 pending；停机字节审计不能替代运行态 Root 准入，不迁移旧回执或重标 Root。新143没有借用原密钥、配置、意图或回执。

仅清理确认闲置的重复别名和编译输出，目录计量减少 738,529,280 字节，宿主清理区间实际可用增加 363,655,168 字节；95份未配对的OS缓存包保留。原三网关、其他原现场及原7fd封存记录保持。补 #3、#4、#6、#9、#12，完整目标 active，冻结 **0/12**；其余 typed brokers、六组件、provider/launcher 与12父项全矩阵继续内部待办，外部延期仍仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[正式联合链、失败边界和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-firewall-live-model-20261126/HANDOFF.md)

## 2026-11-26 原发布代跨 Core 原生解包、冷续配与 provider 恢复

原 ARM64 Root `137:257` 将正式 Core 从 `a047e63a77` 原生升级至 Git `18380316cc` 的 `-2` 包。构建对已审查的 service 摘要对加入精确单向兼容关系，仍需实际原 manifest pin，其他 service 改动、逆向迁移及稳定 reader/unit/protocol 差异拒绝。111 项 ARM64 Linux/JDK 21 定向通过，按 Git 构建成功。原生 unpack 后旧 Main PIDFD 确认退出，14 份文件在实际暂存树保持；正常停机冷读后同 Root 新 boot 沿 `2f4990fc-f063-4970-ba5f-de7133698bc0` 一次 configure，新增 21 份签名含 READY/configured，旧 19 份保持，七包 installed，dpkg audit 空。

实装代码在 Main 首启前建立 Root 0600 空 writer 锁，后继合法 Main FD 9 持有同一 inode，维护独占申请被阻止。只读探针经真实 CryptoService 解出原 KURA2 样本，经原 ConfigurationService 恢复原快照；原证书 TLS 1.2 双向握手、两种 TLS 拒绝、错误 MQTT 口令拒绝及新主题 QoS 1 送达通过。原重加密及四个密钥号仅只读保持原 SUCCEEDED。包维护更换 site、snapshot_0、原业务快照三份文件 inode，字节/属主/模式/mtime 保持；原 intent/archive/completed 和凭据保持。Main/Agent disabled/inactive，VM 正常停放，40 份 Core HMAC 和保护文件停机核对。仅移除确认重复且无占用的候选输入硬链接，清理后读回与终态逐字节一致。

Root 137 最新入口改为本轮 `cold.py final`，旧 `api2-artemis-rewrap-interrupt` 的入口属于升级前历史，不能对当前 Root 重跑。18 仓盘点发现 Camel、Container、Wires 有未提交内容，本轮未修改或提交这些仓。补 #1、#3、#4、#9、#12，冻结 **0/12**，目标 active。其余 typed brokers、六组件、provider/launcher 及原 12 父项全矩阵继续内部待办；外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[原生联合链、精确兼容边界与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-artemis-core-upgrade-20261126/HANDOFF.md)

## 2026-11-26 Artemis 快照实际替换后中断与原号冷续办

隔离 Debian 13 ARM64 Root `137:257` 以原 Core `a047e63a77`、Agent `f78610a-1`、Artemis `1bcdc5d-1` 等七包在 JDK 21 下实装。正式重加密 `81095c06-4449-44ea-905d-68de5022ca69` 仅 apply 一次，实际快照替换成功后 SIGKILL，原暂存 inode 已发布、完成回执缺席。观察器 PIDFD 五秒等待失败后仅补观察，原签名、pending 和归档保持，正常停机冷读 UNKNOWN。首次新 boot 续办在准入阶段因 `/run/kura-key-service/writers` 缺失拒绝，trace 无 Java 和 rename，原号保持。

Core 本地 `d016e78cbe` 修复独占维护锁的冷启动初始化，108 项 ARM64 Linux/JDK 21 定向通过。Git 候选与原包的 50 份 Python 文件仅 service 文件不同。保留原安装包及 cohort，按正式续接依据使用候选兼容 CLI 沿同一 Root、同号结算 SUCCEEDED。零 Java 重加密、零快照替换，一次正式完成回执；原 snapshot/intent/archive inode 和摘要保持。两份 43,412 字节 XML 逐字节相同，新件仅凭新活动钥读取。合法 Main 用原证书和用户完成 TLS 1.2 双向认证及 MQTT QoS 1。原 Agent 状态、锁 inode、profile、远程 OFF 保持，19 份 Core 签名保持，七包 installed，Main/Agent disabled/inactive，VM 正常停放。清理后冷读与终态留档逐字节一致。

仅清除七份确认重复且无占用的包硬链接，目录计量减 390,250,496 字节；宿主清理区间可用变化 −40,960 字节，原证据与候选保留。本轮候选仅用于兼容 CLI 续办，正常 dpkg 升级、READY/Main/provider 联合实装仍待。补父项 #1、#3、#4、#9、#12，冻结 **0/12**。原 Deployment `225:257` 的 `57225` 已闭环证据保持，本轮不重放。其余 typed brokers、六组件与 provider/launcher 全矩阵继续内部待办，外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[实际中断、Git 修复、正式续接与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-artemis-rewrap-interrupt-20261125/HANDOFF.md)


## 2026-11-25 Deployment 原号 57225 定向复核

按同一机器 ID 从停机的 ARM64 Root `225:257` 读取，`verify-current-stopped.py` 输出与已留档 JSON 逐字节一致。原实装 `c012586-1` 的真实待结算发布使原生 `dpkg --remove` 和 `dpkg --purge` 各由 `prerm` 退出 1。随后同 Root 对原号 `57225` 仅 GET 得到 `COMPLETED`。原 DP 与终态回执摘要保持，现装 `c012586-2` 的四份维护脚本、门禁 helper 和四个 JAR 与实测载荷一致，六包均为 installed。现场全程停机，未重放发布或包维护。临时冷读副本已自动清理。独立 config-files 状态的 postrm 拒绝证据仍使用合成标记。冻结 **0/12**。 [原生实证与停机复核](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-deployment-receipt-20261125/HANDOFF.md)

## 2026-11-25 API2 Artemis 与运行中 Native Agent 的快照重加密

隔离 Debian 13 ARM64 Root `136:257` 实装 Git 构建的 Core `a047e63a77`、Agent `f78610a-1`、Artemis `1bcdc5d-1` 等七包，实际 JDK 21。Core 持 dpkg 后端锁、Agent 初始化锁及原 `system-change.lock`，校验正式 unit、运行进程、挂载视图并检查恢复引用。新签名意图绑定原 Agent profile、状态目录及锁 inode，保留独立 Core 旧意图续办。60 项 ARM64 合同测试通过。正式发布代的快照重加密 `faf94ff5-74f5-46a1-998d-d3fcfedc10f9` 返回 SUCCEEDED，Agent PID、invocation 和两项 inode 保持，原密文归档为 Root 0400。两份 43,412 字节 XML 逐字节一致，新件仅靠新活动钥读取。

Artemis 原生 remove、独立 purge、同包解包及正常停机后，同 Root 新 boot 一次 configure。合法 Main 通过原 TLS 1.2 双向证书及原 MQTT 用户表完成 QoS 1 送达，原四个密钥号和重加密号均只读回原终态。七包 installed，19 份 Core 签名保持，Main 与 Agent disabled/inactive，停机冷读在清理前后一致。本轮实装覆盖配对 Agent 运行、远程 OFF、无旧恢复引用的模式。已有恢复引用的拒绝和重加密中断续办由合同测试覆盖，仍待进一步原生故障验证。

Deployment 原 Root `225:257` 仅停机读回，原归档和终态回执摘要与留档一致。实测 `c012586-1` 的真实待结算发布使原生 remove、purge 均由 installed prerm 退出 1。同 Root 原号 `57225` 的只读 GET 为 COMPLETED。原包和回执保持，后继 `c012586-2` 的四份钩子、门禁 helper 和四个 JAR 字节一致。独立 config-files 的 postrm 拒绝证据使用合成标记。补父项 #1、#3、#4、#9、#12，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[正式实装、合同测试和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-artemis-agent-rewrap-20261125/HANDOFF.md)

## 2026-11-25 typed reboot 跨 Core API1 → API2 联合升级

隔离 Debian ARM64 Root `1048593:257` 在 Git 发行 API1 Core `df5ae00aac` 上由 JDK 21 正式 OSGi Main 单次触发重启。首个新 boot 取得原号 `738c16f4-5178-4141-a330-4d1ee33d88ef` 的 ACCEPTED/MANAGER_ACCEPTED，原 intent、pending 和 actor 回执封存。OrbStack 命令通道恢复后在同 Root 的后续 boot，以正式 Main 只读结算同号，sender 落盘 completed 并清除 pending。

正式 APT 一次换版 Core `f8c61e4e27`、Deployment、GWT 和 Wires。旧 Deployment 的 FileMove `prerm` 退出 1，候选 `failed-upgrade` 接管。六包 installed，dpkg audit 空，原 19 份记录及新维护号 `aed2b23e-f432-4ee0-8b10-df4afc34973e` 的 21 份记录含 READY/configured 核对。后继正式 Main 实际四项 OSGi API 均为 2.0.0。原 actor intent、actor receipt、sender completed 的 inode、摘要保持，只有一笔原 actor 操作且无 pending。Main 和 Agent disabled/inactive，VM 正常停放，清理前后冷读一致。

Deployment 原 Root `225:257` 的原号 `57225` 再次停机读回与留档一致。真实 remove、purge 的拒绝覆盖已安装包的 prerm，同 Root 同号 GET COMPLETED；独立 config-files 的 postrm 证据使用合成标记。补父项 #3、#4、#9、#12，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。

[正式实装和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/reboot-api2-upgrade-20261125/HANDOFF.md)

## 2026-11-25 API2 Artemis 双向 TLS 跨密钥发布、快照重加密和包维护

隔离 Debian ARM64 Root `1048592:257` 以 Git 构建的 Core `c65c04741e`、Networking `98ce41482f-1` 和 Artemis `1bcdc5d-1` 实装独立 Core 模式。合法 Main 只提交一次 Artemis XML 设置，原加密快照 `1795596925259`。正式密钥发布 `86421b1e-13f4-44e2-8472-511cfb4e4d24` 排空旧 Main，另行批准后 OSGi CryptoService 用新活动钥写读 KURA2，原用户表与双向 TLS 仍可用。

Main 停止后，正式快照重加密 `17a89193-b45a-425b-8972-dec0d9ba6570` 发布原快照的新代 KURA2 密文，原密文归档 `original.save` 为 Root 0400，原摘要保持。独立 Java reader 使用原 ring 读归档，只用新活动钥读重加密件，两份 42,662 字节 XML 逐字节一致。原生 remove、独立 purge 后，合法 Main 仍读到该快照，Artemis XML bundle 和监听缺席。同包解包正常停机，同 Root 新 boot 一次 configure，三个包恢复 installed。后继合法 Main 的实际 TLS 1.2 证书指纹和 MQTT 用户表与原件相符，验证两种 TLS 拒绝及错误 MQTT 口令，恢复主题实际收到新 QoS 1。原四个密钥号和重加密号均只读回原终态，原密文及 19 份 Core 维护签名保持。Main disabled/inactive，VM 正常停放，重复冷读一致。

补父项 #1、#3、#4、#9、#12，冻结 **0/12**。本轮覆盖独立 Core 模式的 Artemis XML 双向 TLS 和加密快照。Agent 共装时的安全重加密、其他协议及余下 typed brokers、六组件与 provider/launcher 矩阵仍为内部待办。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式证据和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-artemis-mtls-rewrap-20261125/HANDOFF.md)

## 2026-11-25 API2 Artemis XML 双向 TLS 跨原生清除与冷续配

隔离 Debian ARM64 Root `1048591:257` 实装 Git 构建的 Core `c65c04741e`、Artemis `1bcdc5d-1` 和配对五包。JDK 21 下合法 Main 只提交一次 XML broker 配置，保存加密快照 `1795596595869`。实际 TLS 1.2 双向认证核对原服务端和客户端证书指纹，服务端拒绝缺客户端证书，客户端拒绝不受信任的服务端，正确双向 TLS 下 MQTT 仍拒绝错误口令。正确凭据经独立 Paho 客户端在回环完成一条 QoS 1 送达。

正式 remove 到 config-files，独立 purge 到 not-installed。缺包时合法 Main 仍读原加密快照，Artemis XML bundle 与监听均缺席。一次同包解包并正常停机，同 Root 新 boot 一次 configure。后继 Main 的 XML provider ACTIVE，恢复原快照、原 TLS 配置和原用户表，重复验证双向证书及 MQTT 鉴权，并在恢复主题送达一条新消息。原快照、两套密钥库和信任库、原提交及 19 份 Core 维护签名保持。七包 installed，dpkg audit 为空，Main 和 Agent disabled/inactive，VM 正常停放，重复冷读一致。

补父项 #1、#3、#4、#9、#12，冻结 **0/12**。本轮覆盖 Artemis XML 的 MQTT 3.1.1 与双向 TLS 1.2。共装 Agent 的快照重加密、其他协议及余下 typed brokers、六组件与 provider/launcher 矩阵保持内部待办。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式证据和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-artemis-mtls-maintenance-20261125/HANDOFF.md)

## 2026-11-25 API2 Artemis XML 跨正式发布代与原生续配

隔离 Debian ARM64 Root `1048590:257` 实装 Core `c65c04741e`、Artemis `1bcdc5d-1` 及其余五包。JDK 21 的合法 Main 只提交一次 XML broker 配置，生成加密快照 `1795596044567`。正式密钥发布 `fe7085bd-d44b-448a-8058-192857b02242` 排空原 Main 并要求显式启动。另行批准启动后，正式 OSGi CryptoService 写读新活动钥的 KURA2 样本，Artemis 仍可凭原加密快照中的原用户表运行。

包内快照重加密入口对原号 `dbbe0e5f-bfb1-444e-b2fe-c7b55dc0c3a8` 返回 `AGENT_GENERATION_UNAVAILABLE`。同 Root 同号只读返回 `NOT_FOUND`，无操作目录，原快照保留原 inode 和摘要。保留共装 Agent 和原意图，后续包维护使用原密文。一次原生解包后正常停机，同 Root 新 boot 一次 configure，七包 installed，dpkg audit 为空。正式 Main 在首装、密钥发布后及续配后三次均拒绝错误口令，原用户以不同主题分别完成一次实际 MQTT 3.1.1 QoS 1 送达。19 份 Core 签名保持，四个密钥操作在新 boot 仅按原号查询且均为 SUCCEEDED。两服务 disabled/inactive，VM 正常停放，清理前后冷读一致。

Deployment 原 Root `225:257` 继续停放。原号 `57225` 的真实 installed prerm 对 remove、purge 的退出 1 和同 Root 同号 GET COMPLETED 已冷读复核，原归档、原回执和六包保持。原号未重发。独立 config-files 的 postrm 拒绝仍限于合成标记。

补父项 #1、#3、#4、#9、#12，冻结 **0/12**。Artemis 与 Agent 共装的快照重加密、TLS/其他协议及余下 typed brokers、六组件与 provider/launcher 矩阵仍为内部待办。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式证据和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-artemis-generation-20261125/HANDOFF.md)

## 2026-11-25 API2 Artemis XML 独立清除与原加密快照恢复

隔离 ARM64 Root `1048585:257` 正式实装 Core `c65c04741e` 和 Artemis `1bcdc5d-1`。JDK 21 合法 Main 只提交一次 XML broker 设置，原加密快照 `1795595635374` 保留用户表。首次探针在 QoS 1 读回后的监听字面断言处退出。只读观察核对 IPv4 映射回环地址和 Main 的 socket inode，原发布标记保持。

正式 remove、独立 purge 后，合法 Main 仍能读取原加密快照，Artemis XML bundle 和监听缺席。同包解包并正常停机，同 Root 新 boot 一次 configure。后继 Main 用原用户表拒绝错误口令，两个 Paho 客户端实际完成恢复主题 QoS 1。有效配置接线 1.9.0，同 JVM 的 message API 2.0.0。七包 installed，原快照和 19 份 Core 签名保持，Main 与 Agent disabled/inactive，VM 正常停放并重复冷读一致。

补父项 #1、#3、#4、#9、#12，冻结 **0/12**。Artemis 跨代换钥、TLS/其他协议及其余 typed brokers、六组件与 provider/launcher 矩阵继续内部待验。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式证据和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-artemis-xml-purge-20261125/HANDOFF.md)

## 2026-11-25 API2 Cloud Raw MQTT 独立清除与跨停机恢复

隔离 ARM64 Root `1048584:257` 以正式 Core `c65c04741e` 和 Cloud `329d420-1` 实装，JDK 21。合法 Main 只创建一次 Raw MQTT 工厂，保留原工厂和 broker 设置快照。独立订阅端通过隔离 Mosquitto 实际收到一条 QoS 1 消息。原生 remove 到 config-files，独立 purge 到 not-installed。缺包时正式 Main 仍读得原快照，Raw MQTT bundle、endpoint 和工厂服务均缺席。

同包解包后正常停机，重复冷读一致。同 Root 新 boot 一次 configure，七包 installed 且 dpkg audit 为空。后继正式 Main 经 OSGi message API 2.0.0 接线，以原工厂和原 DataService、DataTransport PID 向恢复主题实际送达一条。两份原快照、原标记、19 份 Core 签名和两份凭据保持，站点属性精确保全。Main 和 Agent disabled/inactive，隔离 VM 正常停放，清理前后冷读一致。

Deployment Root `225:257` 的 `57225` 原生 installed prerm 对 remove、purge 的拒绝与同号 GET COMPLETED 证据再次冷读一致，原文件和回执保持。补父项 #3、#4、#9、#12，冻结 **0/12**。本轮覆盖 Raw MQTT 回环 QoS 1，其他 Cloud provider、TLS MQTT 及原矩阵继续内部待验。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式证据和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-cloud-mqtt-purge-20261125/HANDOFF.md)

## 2026-11-25 API2 Camel 独立清除、注册锁超时与跨停机原路由恢复

隔离 ARM64 Root `1048582:257` 用正式 Core `c65c04741e` 和 API2 Camel `b999d44-1` 实装，JDK 21。合法 Main 只创建一次 XML 路由工厂 `fixture.api2.camel.retained`，原快照 `1795594257048`，Timer→File 实际送达一条。原生 remove 进入 config-files，独立 purge 进入 not-installed。Camel bundle 和工厂缺席时，合法 Main 保存新快照 `1795594289434`，六个配置字段保持，消息文件无新增。

同包解包后在实装注册锁上出现实际等待和约 30 秒超时，dpkg 为 half-configured。正常停机，两次冷读一致。新 boot 同 Root 核对原锁和注册表后只成功续配一次，八包 installed，dpkg audit 为空。正式 Main 恢复原路由，经实际 OSGi message API 2.0.0 接线送达第二条。两份快照、原提交、78 份 Core 签名和此前 OPC UA 的原快照及实装载荷保持，Main 和 Agent disabled/inactive，VM 正常停放。

补父项 #3、#4、#9、#12，冻结 **0/12**。本次覆盖 XML Timer→File 路由。其余 provider/launcher 和六组件矩阵继续内部待验。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式证据和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-camel-purge-20261125/HANDOFF.md)

## 2026-11-25 API2 OPC UA 独立清除、跨停机续配与原工厂恢复

隔离 ARM64 Root `1048582:257` 的正式 Core `c65c04741e` 与 API2 OPC UA `62c5514-1` 在 JDK 21 下实装。合法 Main 只创建一次工厂 `fixture.api2.opcua.purge`，原快照 `1795593886179`。一次原生 remove 到 config-files，独立 purge 到 not-installed。缺包时正式 Main 的 ConfigurationService 能读原快照，provider bundle 与 Driver 服务缺席。

同包解包正常停机，冷读两次一致。新 boot 同 Root 一次 configure 恢复七包 installed。后继合法 Main 恢复原工厂，实际 OSGi channel 接线 API 2.0.0，经隔离 Milo 回环读取原产品名及更新后的服务器 UTC。原快照、两份提交标记、78 份 Core 签名、两份凭据及两个应用归档保持。Main 和 Agent disabled/inactive，隔离 VM 正常停放，清理前后冷读一致。

补父项 #3、#4、#9、#12，冻结 **0/12**。签名加密和订阅仍内部待验。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式证据和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-opcua-purge-20261125/HANDOFF.md)

## 2026-11-25 执行器与 ownership 跨正式 Core 移除、独立 purge 和原号重装

隔离 ARM64 Root `1048582:257` 的正式 Core `c65c04741e` 真实 OSGi 执行器运行一条长命令时进行原生 remove。返回时原 Main、命令、执行器 worker、ownership reader 的四个 PIDFD 均确认退出，原回调为 `EXECUTOR_RESULT_UNAVAILABLE`，三个 socket 已撤下。旧命令仅实际派发一次。随后独立 purge、正式解包与正常停机，同 Root 新 boot 沿 `33b4116b-6983-46f2-b665-712be604df31` 一次续配。六包 installed，新增 19 份验签，59 份既有签名、两项凭据和原应用数据归档保持。

后继合法 Main 的正式 OSGi 执行器 `id -un` 返回 `kura`。维护前后 ownership 两个只读请求均返回缺席，同 UID 非 Main 均被拒。Main 与 Agent disabled/inactive，VM 正常停放，两次冷读一致。补 #3、#9、#12，冻结 **0/12**。外部延期仅原三项。 [正式证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/icmp-core-maintenance-20261125/HANDOFF-EXECUTOR-PURGE.md)

## 2026-11-25 typed ICMP 跨正式 Core 独立 purge 与同号重装

隔离 Debian ARM64 Root `1048582:257` 保持 Agent installed，按正式依赖顺序移除四个组件，Core `c65c04741e` 原生 remove 后独立 purge。实际 ICMP 单元和客户端缺席。新围栏 `a31a36df-5991-4fed-a374-9fe2338cb414` 跨 purge、原生解包及正常停机保持，原 40 份签名和两项凭据保留。新 boot 同 Root 一次续配，19 份新记录含 READY/configured 验签，六包恢复 installed。

正式 Core ConfigurationService ACTIVE，实际 Main 通过 writer lease 和双族 ICMP，同 UID 外部进程被拒。原应用数据 tar 保持，重装后逐项比对见证据。Main/Agent disabled/inactive，VM 正常停放，重复冷读一致。补父项 #3、#9、#12，冻结 **0/12**。外部延期仅原三项。 [正式证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/icmp-core-maintenance-20261125/HANDOFF-PURGE.md)

## 2026-11-25 typed ICMP 跨 Core 原生解包与新 boot 原号续配

隔离 Debian ARM64 Root `1048582:257` 实装 Core `f8c61e4e27` 等六包。JDK 21 正式 Main 活跃时原生解包后继 Core `c65c04741e`，旧 Main PIDFD 证实退出，ICMP worker 和 socket 回收。正常停机后，同 Root 新 boot 沿同一围栏 `f91e8d96-24ea-4ed6-8157-cbbf7ee63276` 一次续配。六包 installed，dpkg audit 为空，21 份新记录含 READY/configured 验签，19 份原签名与两项凭据 inode 和摘要保持。

前后正式 Main 的 Core ConfigurationService 均 ACTIVE，FD 9 匹配实际 writer lease，独立非阻塞独占申请被拒。双族回环通过，同 UID 非 Main 均拒绝。worker UID 986、NNP 1、仅 `CAP_NET_RAW`。Main 和 Agent disabled/inactive，VM 正常停放，重复冷读一致。补父项 #3、#9、#12，冻结 **0/12**。外部延期仅原三项。 [正式证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/icmp-core-maintenance-20261125/HANDOFF.md)

## 2026-11-25 API2 Position 正式 HTTPS 与 Core REST bundle 修复

隔离 ARM64 Root `1048581:257` 的实装配置关闭 Basic，三条 Position 路径匿名及 Basic 均返回 401。正式会话登录曾因 REST 请求体限流器的 OSGi 导入缺项返回 500。Core `c65c04741e` 显式导入 Commons IO 的 function 包，JDK 21 下 REST 模块 150 项通过。ARM64 正式 deb 与旧包逐项比对，载荷仅 REST JAR 的 manifest 变动。原 Root 一次原生升级，七包 installed，dpkg audit 为空，新维护号 `fd7a11f0-b86b-491b-8063-840e5000056c` 的 21 份记录验签。 [原生升级、测试及冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-position-gpsd-maintenance-20261125/HANDOFF.md)

合法 Main 的三路 Position GET 在会话认证后、授权前均为 403，授权后实际 GPSD 定位、锁状态和与 GPSD 报文一致的毫秒 UTC 均为 200。锁失效后 `isLocked=false`，定位和时间返回现有的 500 未锁定响应。删除身份后旧会话三路均为 401，最新快照已确认清除全部探针身份。Core 升级时四份历史快照及快照目录重新落盘，快照字节、权限及数据目录 inode 保持。原锁文件撤下，注册表顺序保持。原 19 份 Core 记录与 Agent 原号 READY/OFF 保持，VM 正常停放。补父项 #3、#4、#9、#12，冻结 **0/12**。外部延期仅原三项。 [停机核对](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-position-gpsd-maintenance-20261125/rest-fixed-cold.json)

## 2026-11-25 API2 Position 独立 purge、跨停机续配及 GPSD 定位恢复

隔离 Debian ARM64 Root `1048581:257` 以 JDK 21 实装 Core `f8c61e4e27`、Position `284058a-1` 和其余五个网关包。正式 Main 只提交一次 GPSD 配置，原快照 `1795590907086` 读到伪终端经真实 gpsd 提供的定位。原生 remove 到 config-files，再独立 purge 至 not-installed。缺包时合法 Main 仍读得原快照，PositionService 和三条 Position bundle 均缺席。同包解包后正常停机冷读，同 Root 新 boot 一次 configure，恢复七包 installed，dpkg audit 为空。后继 Main 从原快照恢复并读到一组新定位和毫秒 UTC，随后定位锁正常失效。四条实际 OSGi 接线均指向 API 2.0.0，四个实装 JAR 与原 deb 成员匹配。原快照 inode 与摘要、19 份 Core 签名记录、14 项保护条目和 Agent 原号 READY/OFF 保持。Main、Agent、gpsd disabled/inactive，VM 正常停放，重复冷读一致。

补父项 #3、#4、#9、#12，冻结 **0/12**。实际 gpsd 使用夹具伪终端，Position REST 已核对 ACTIVE 和接线，HTTP 请求继续内部待验。外部延期仅原三项。 [正式包维护和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-position-gpsd-maintenance-20261125/HANDOFF.md)

## 2026-11-25 typed Journal 跨 Core API1 → API2 原位升级

隔离 Debian ARM64 Root `1048580:257` 在 JDK 21 的正式 Main 运行中，以一次 APT 联合升级将 Core `df5ae00aac` 换为 `f8c61e4e27`，同步升级 Deployment、GWT 和 Wires。旧 Main 已有序退出。六包 installed，dpkg audit 为空，原 19 份和新 21 份 Core 阶段记录通过核对。正常停机后同 Root 新 boot，由后继正式 Main 通过 typed Journal 只读导出原 boot 的唯一消息。原 8 MiB 归档 inode、SHA-256、消息 cursor 和两份凭据指纹保持。实际 OSGi channel、comm、driver、message 均导出 `2.0.0`，Journal worker 为 UID 987、NNP 1、五组 capability 全零。Main、Agent disabled/inactive，VM 正常停放，停机冷读两次一致。

补父项 #3、#4、#9、#12，冻结 **0/12**。APT 模拟报 `Conf Broken kura-core:arm64`，实际联合升级返回 0，并经 dpkg 候选 `failed-upgrade` 钩子处理旧 Deployment `prerm` 的警告。其余 typed brokers、六组件与 provider/launcher 矩阵继续内部待验。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式升级、原归档与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/journal-api2-upgrade-20261125/HANDOFF.md)

## 2026-11-25 typed Journal 跨 Core 独立 purge 与同号重装

隔离 Debian ARM64 Root `1048579:257` 沿原 Journal 归档继续。依赖的四个 addon 正式 remove 后，Core 原生 remove 至 config-files，再独立 purge 至 not-installed，Journal 客户端、actor 和 socket 实际缺席。原归档、原消息和同 Root 的应用数据备份保持。沿原围栏 `bf0c811d-a0f2-4bef-abd6-5c606370624a` 重新解包、正常关机并在新 boot 一次续配，19 份新记录含 READY/configured 验签，原 40 份记录及两份凭据指纹保持。

APT 本地归档路径报错发生在四个依赖改动前，同 Root 用四份原 deb 一次原生安装恢复。后继正式 JDK 21 Main 通过 typed Journal 只读查到原 boot 的唯一消息，原归档 inode、摘要、消息 cursor 保持。worker 实际 UID 987、NNP 1、五组 capability 全零。六包均 installed，Main、Agent disabled/inactive，VM 正常停放并重复冷读。补 #3、#9、#12，冻结 **0/12**。跨 Core 版本验证继续内部待办，外部延期仅原三项。 [完整证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/journal-core-maintenance-20261125/HANDOFF-PURGE.md)

## 2026-11-25 typed Journal 跨正式 Core 解包与新 boot 续配

隔离 Debian ARM64 Root `1048579:257` 实装 Git 构建的 Core `f8c61e4e27-1` 等六份配对包，使用 JDK 21。合法 Main 通过正式 typed Journal 导出一次写入的夹具消息。封存的原生 journal 保留同一 inode、摘要及消息 cursor。同版实际 `dpkg --unpack` 有序回收旧 Main 和 Journal socket，包在同一维护围栏内停于 unpacked。正常关机冷读后，在同 Root 新 boot 沿 `def33172-fa7a-42ee-8dfe-7fc5131e08f1` 一次续配。新 Main 通过同一正式 broker 只读查到原 boot 的唯一消息。同 UID 的非 Main 调用明确拒绝。两次实际 worker 均为 UID 987、NNP 1、五组 capability 全零。原 19 份签名记录、两份凭据指纹及六份实装部件保持，新 21 份记录含 READY/configured 验签。六包 installed，Main、Agent disabled/inactive，VM 正常停放，重复冷读一致。

补父项 #3、#9、#12，冻结 **0/12**。Journal 的不同版本与 remove／purge 组合继续内部待验，外部延期仅原三项。 [原生归档、验签及冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/journal-core-maintenance-20261125/HANDOFF.md)

## 2026-11-25 Deployment 原号 57225 停机复核

隔离 ARM64 Root `225:257` 的正式 Deployment `c012586-1` 已用真实待结算发布验证原生 `remove` 和 `purge`。两次均由已安装包的 `prerm` 退出 1，包载荷仍为 installed。原发布只派发一次，正式 Main 恢复后在同 Root 对原号 `57225` 仅执行 GET，结果为 COMPLETED。独立 config-files 的 postrm 拒绝证据仍限于合成标记。 [原生拒绝与原号结算](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-deployment-receipt-20261125/HANDOFF.md)

本轮按机器 ID 在停机态复核，输出与留档逐字节一致。原 DP 和终态回执摘要保持。当前 `c012586-2` 的四份维护脚本、门禁 helper 和四个 JAR 与实测版本相同，六包均 installed。夹具保持正常停放，原三网关运行。补父项 #3、#9、#12，冻结 **0/12**。 [停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-deployment-receipt-20261125/current-stopped.json)

## 2026-11-25 API2 六组件内 GWT 与 Wires 独立清除和原图续配

新隔离 Debian ARM64 Root `1048578:257` 实装 Core `f8c61e4e27`、GWT `9f226c0`、Wires `f0a95c6` 等六份正式包。Core READY/configured 共 19 份记录验签，Agent 原配对号 READY/OFF。JDK 21 正式 Main 只提交一次 Timer→Logger 图，原快照 `1795589035000` 实际送达。

GWT 与 Wires 各自原生 remove 到 config-files，再独立 purge。GWT 缺席时 HTTPS 404，Wires 原图仍实际送达。GWT 先重装后 HTTPS 200，Wires bundle、工厂和图服务缺席且无送达，Core 仍读到原快照。四个 GWT conffile 在 remove 后保留、purge 后撤下、重装后与原摘要一致。Wires 解包后正常停机，同 Root 新 boot 核对注册锁和原图，只 configure 一次。六包恢复 installed，实际 Main 和两类 provider 恢复，GWT 与 Wires 五条选定导入接线 API 2.0.0，原图再次送达。原快照和提交标记、14 份保护条目、19 份 Core 记录以及 Agent 原配对保持，VM 正常停放，重复冷读一致。

补父项 #3、#4、#9、#12，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [本轮交接与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-six-gwt-wires-20261125/HANDOFF.md)

## 2026-11-25 ARM64 Alpine API2 镜像内 YOFC DP 与同卷换容器

从 Git 构建 Docker `ad4b77f`，使用正式 Core `f8c61e4e27`、Deployment `8da586b` 及配对 GWT、Wires 四份 deb。默认四份镜像内 DP 为 YOFC runtime、api-comp、apps-comp、apps-opcuaserver。首次启动四个 bundle 均 ACTIVE，归档与构建输入同摘要。原卷 Root `39:10239737` 正常停放后换容器，Felix DeploymentAdmin 再次读到原四份 DP，五条 channel／driver 接线均为 API 2.0.0。

复核容器 PID 1 为 JDK 21 Java、UID 122、NNP 1、CapEff 0，回环 HTTPS 200，原卷实例锁在运行时拒绝独立非阻塞取锁，停机后可取得。原注册表、TLS keystore 和凭据共七份文件的 inode、权限与摘要保持，两容器正常停放，重复冷读一致。默认镜像的 Cloud handler 和所需 MQTT transport 均未注册，此处覆盖本地 DeploymentAdmin 与镜像内 DP，远程 provider 和依赖现场配置的 DS 行为继续内部待验。

补父项 #3、#4、#9、#11、#12，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [本轮交接与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-alpine-dp-20261125/HANDOFF.md)

## 2026-11-25 API2 Triton 独立 purge、跨停机续配与原工厂配置恢复

隔离 Debian ARM64 Root `249:257` 实装 Core `f8c61e4e27` 和正式 Triton `5abdd65-1`，使用 JDK 21。合法 Main 通过 ConfigurationService 只创建一次 `fixture.api2.triton.remote`，原快照 `1795588222040`。同 Root 原生 remove 到 config-files，独立 purge 到 not-installed。缺包期间 Core 仍读到原快照，Triton bundle 与原实例服务缺席，回环测试端点无新增 RPC。

同包原生 unpack 后正常停机，新 boot 核对同 Root 和原快照、提交标记后一次 configure。恢复 14 包 installed，已装 JAR 与正式 deb 成员同摘要。合法 Main 自动恢复同一实例，实际 InferenceEngineService 对隔离回环 gRPC 的三项读回与维护前一致。21 份 Core 记录摘要和三份保护文件的 inode、权限与摘要保持。Main、Agent disabled/inactive，VM 正常停放，重复冷读一致。

首次启动测试端点因夹具目录权限失败，修正前未调用配置 API 或执行包维护。覆盖 Triton 的包生命周期和回环 gRPC，NVIDIA 服务及 GPU 推理继续内部待验。补父项 #3、#9、#12，冻结 **0/12**。外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [本轮交接与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-triton-purge-20261125/HANDOFF.md)

## 2026-11-25 API2 Deployment 原生 remove、独立 purge 与原围栏重装

隔离 ARM64 Root `250:257` 对已装正式 Deployment `8da586b-1` 执行一次 remove 到 config-files，再独立 purge 到 not-installed。其余 13 包保持 installed。缺包时合法 Main 的 Core ConfigurationService ACTIVE，四份 Deployment bundle 和正式 handler 均缺席。原四个 DP 归档、终态回执和数据指纹保持。

同包解包到 unpacked 后，正常停机前后均由同一原锚点和 PID 1 正式断言拒绝 Main。新 boot 核对原围栏后一次 configure 恢复 14 包 installed，dpkg audit 为空。四个发行 JAR 与原 deb 同摘要，实际 Deployment Core 和 REST provider ACTIVE。后继 Main 只读查询 `25025001` 至 `25025004` 均为 COMPLETED，四个 YOFC bundle 均 ACTIVE 并实际接线 API 2.0.0。原归档和回执 inode 与摘要保持。Main、Agent disabled/inactive，VM 正常停放并重复冷读。

补父项 #3、#4、#9、#11、#12，冻结 **0/12**。本次覆盖已结算 DP 的 Deployment 独立 purge。其余包维护矩阵继续内部待办，外部延期仅原三项。 [本轮交接与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-dp-deployment-purge-20261125/HANDOFF.md)

## 2026-11-25 API2 Core 原生解包、跨停机续配与四份 YOFC DP 保全

隔离 Debian ARM64 Root `250:257` 在四份正式 YOFC DP 已实装的 Main 运行中，原生解包同版 Core `f8c61e4e27-1`。实际旧 prerm 有序停服，返回 0 时原 Main PIDFD 已退出。原维护号 `ce41c531-999b-4aed-b13e-70b71bdabc98` 停在 unpacked。正常停机冷读确认原围栏及注册表、四份 DP、四份终态回执均保持。

同 Root 新 boot 核对原围栏 inode 和摘要后只续配一次。同号 21 份记录验签，40 份前序记录保持，14 包 installed 且 dpkg audit 为空。原 packages 和 data 目录及受保护文件 inode 保持。合法 Main 只读查得 `25025001` 至 `25025004` 均 COMPLETED，四个 bundle 均 ACTIVE 并接线 API 2.0.0。Main、Agent disabled/inactive，VM 正常停放，官方冷读重复一致。

补父项 #3、#4、#9、#11、#12，冻结 **0/12**。含正式 DP 的独立 remove/purge、其他中断和剩余包维护矩阵继续内部待办，外部延期仅原三项。 [本轮交接和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-dp-core-maintenance-20261125/HANDOFF.md)

## 2026-11-25 四个 YOFC API2 DP 正式实装与同 Root 只读复验

隔离 Debian ARM64 Root `250:257` 在已配对的 14 包正式 Main 下，从 YOFC Git `a652e29910` 构建的 api-comp、apps-abplc、apps-comp 和 apps-opcuaserver 四个 DP 各派发一次。首号 `25025001` 的早到 GET 返回 NOT_FOUND，有原归档和已落盘终态回执后沿原号只读确认。其余三号分别为 `25025002` 至 `25025004`。四个 Felix bundle 均 ACTIVE，四条 channel 和三条 driver 接至实际 API 2.0.0。

同 Root 正常停机后重新启动，原四号只读均为 COMPLETED，四个 bundle 仍 ACTIVE。21 份 Core 签名记录、四份归档和四份回执摘要保持，归档和回执 inode 保持。Main 与 Agent disabled/inactive，隔离 VM 再次正常停放并重复冷读。原 `225:257` 的 `57225` 仅做停机复核，原实测拒绝和回执保持。

补父项 #3、#4、#11、#12，冻结 **0/12**。含 DP 的 Alpine、依赖现场配置的 DS 行为及剩余包维护矩阵继续内部待办。外部延期仅原三项。 [本轮交接和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-yofc-dp-20261125/HANDOFF.md)

## 2026-11-25 API2 正式发行门禁、原位联合升级与跨停放续配

八个 Git 候选的实际 Debian 控制档带 `+api2`。Core `f8c61e4e27` 与七个 sibling 的版本、Breaks、Pre-Depends、Conflicts 按真实 ARM64 归档核对，独立 Netplan 包版本格式保持。正式归档与 YOFC 构建产物合计 286 个 Equinox bundle 和 34 个直接消费者解析通过。Core launcher 18 项、Deployment ARM64 维护 9 项通过。

隔离 Root `249:257` 正式拒绝不允许移除的单升 Core，旧 Core 也拒绝 API2 Wires 的预依赖。首轮联合升级停在旧 Deployment 的 `deconfigure` 围栏冲突，标准 dpkg abort 已释放原围栏。正常停放后沿同 Root 正式解包 Deployment `8da586b` 并续配 14 包。另一个隔离 Root `250:257` 用修复后的候选一次 APT 升级完成，在原两个 deconfigure 围栏上续办，保留原数据和历史回执。两处各 21 份 Core 配置记录验签、正式 Main 独占写租约、30 个实载 API2 直连消费者和九个选定 provider 检查通过。

`250:257` 的旧 Core 反向解包被 dpkg 拒绝。旧 Wires 手工解包可到 iU，configure 被拒绝，PID 1 的正式 Main 在发布 Equinox 配置前拒绝实际 API1 导入。原配置 inode 和摘要一致，恢复匹配包后 Main 复验通过。两处 VM 均 disabled、inactive 后正常停放，冷读通过。ARM64 Alpine 镜像拒绝两个混装方向，同代镜像的无 DP 运行通过。四个 YOFC 直接消费者的 DP 实装仍是内部待办。

原 `225:257` 只做停机读回，`57225` 原归档、COMPLETED 回执和装包记录一致。真实 remove／purge 拒绝的范围为 installed prerm，独立 config-files postrm 沿用合成标记试验。补父项 #3、#4、#11、#12，冻结 **0/12**，外部延期仅原三项。 [当前交接和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-admission-20261125/HANDOFF.md)

## 2026-11-25 API2 联合 Debian 实装与混装门禁缺口

Core `ab25377373` 及十二个 sibling 的候选包和重建的 YOFC 产物，在隔离 Equinox 中解析 286 个 bundle、34 个 API2 直接消费者。首轮 Position 因旧快照 Comm SPI 被拒绝，使用配对 Core 发行输入重新组装通过。JDK 21 Core 宿主报告 2177 项（2 项跳过），ARM64 2177 项（零跳过），均零失败、零错误，包含 81 项 Failsafe。

独立 Debian ARM64 Root `251:257` 一次正式 APT 安装 13 个候选 deb 加 Agent，14 包 installed。Core `32c25d68-cf3a-4ecc-96cf-5e3566f270c4` 的 READY、configured 等 19 份记录验签。正式 Main PID 12200、UID 995、NNP 1、内核独占写租约通过。30 个在装消费者 JAR 对包且均 ACTIVE，实际接线至 API 2.0.0，九个选定 provider ACTIVE，配置 API 1.9 仍有 65 个消费者。四个 YOFC 直接消费者已有构建和解析，实际 DP 安装激活待验。Main 与 Agent disabled/inactive，VM 正常停放，两次冷读一致。

真实归档的 APT 模拟分别放行 API1 Core 配 API2 siblings、API1 Wires 配 API2 Core。旧 ABI Core 的 Debian 版本排序更高。双向混装拒绝、原位换版、跨停机续配、remove/purge 仍待。原 Deployment ARM64 Root `225:257` 停机复核一致，沿用原号 `57225` 真实的 installed prerm 拒绝和同 Root 同号 GET COMPLETED，原归档、终态回执保留。

补父项 #3、#4、#11、#12。冻结 **0/12**，仅原三项外部延期。 [实装、APT 门禁对照与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-cohort-20261125/HANDOFF.md)

## 2026-11-25 API2 正式归档解析与 YOFC 消费者

以七份正式 deb 为输入，隔离 JDK 21 Equinox 的九个选定消费者在发行组合全部解析，仅替换 API2 实验 JAR 后全部解析失败。核定四个受影响的包导出及两类、七个公开描述符的删除，记录 28 个正式归档 JAR 的相关导入和引用检查。Position REST 实装 JAR 直接导入 message，Comm 导入缺席。

从 YOFC Git `a652e29910` 构建四个 JAR 及四个 DP。javac 实际加载的 API JAR 与正式归档同摘要，四个 channel 导入为 `[1.4,2)`，其中三个另有 driver `[1.0,1.1)`。这四个 JAR 的精确常量池和 DS XML 检查未发现已删项的直接引用。四个 Core、OPC UA、Position Comm、Wires 共七个冻结变更的正式联合切换、完整消费者和 provider 激活继续内部待验。关联父项 #4、#11、#12。

停机复核再次核对 Deployment `225:257` 原号 `57225` 的归档和回执。真实 remove、purge 拒绝覆盖 installed 的 prerm。独立 config-files 的 postrm 拒绝证据使用合成存在标记。当前正式钩子在建立围栏前和锁内检查发布回执，尚无受支持的现场转换可将同一真实未结算发布带入 config-files。保留该组合的证据边界。冻结 **0/12**，外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [核对与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/api2-release-resolver-20261125/HANDOFF.md)

## 2026-11-25 活跃 Chrony 的正式 Core 包维护

隔离 Debian ARM64 Root `214:257` 的正式 Core `0823d14779-1` 实测 chronyd 正在接收回环 NTP 时同版原生解包。原 PID 1622 的 PIDFD 未退出，有效回包从 1 增至 13。沿原维护围栏 `383addd3-fbb6-498c-beb5-d3783a76d22d` 一次 configure 返回 0，已装包的 broker 配置阶段有序停止 chronyd 并维持 disabled。21 份原号阶段记录验签通过。后继正式 Main 通过原 ClockService 恢复配置，三笔新操作均 APPLIED。38 份旧文件的字节与身份保持。Core 和 Chrony installed，两服务 disabled/inactive，VM 正常停放，冷读 84 项重复一致。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/chrony-running-core-maintenance-20261125/HANDOFF.md)

## 2026-11-25 普通执行器在正式 Core 解包期间回收

隔离 Debian ARM64 六组件 Root `232:257` 实装 Core `df5ae00aac-1`。正式 Main 通过 OSGi 普通执行器派发一条长运行命令，实际命令和 worker 同属 `kura`、NNP 1、能力全零。命令运行中原生 `dpkg --unpack` 同一正式包，真实旧 prerm 管理停服，返回 0 时两个 PIDFD 均就绪，两个 socket 已撤下，原回调为 `EXECUTOR_RESULT_UNAVAILABLE`。沿 `8450a592-51b2-4980-90cc-095d4b706793` 正常关机并在同 Root 新 boot 一次续配。READY/configured 验签，新 Main 经同一 API 运行独立的 `id -un`，返回 `kura` 和退出 0。六包与可选 SoftHSM installed，Main、Agent disabled/inactive，VM 正常停放，停机读回一致。

25 项受保护条目逐项核对。两份既有 `token.object` 在两次 Main 运行阶段内容摘要变化，文件身份、属主和权限保持。四份快照随包恢复复制更新 inode，内容及权限保持。原长命令只派发一次。补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [正式取证与停机读回](../../../../.management-close-20261116/core-rtc-hotplug-20261120/executor-core-unpack-20261125/HANDOFF.md)

## 2026-11-25 RTC 原成功回执跨 Core 移除、清除和重装

隔离 Parallels ARM64 子 Root `2049:263807` 的正式 Main 使用已装 ClockService 客户端单次写入虚拟 DS1307。原号 `1d6f9778-af64-4dcb-ae6d-13641aa732ad` 已为 APPLIED / RTC_SET_RETURNED，本地保留 pending。正式 Core `df5ae00aac-1` 原生 remove、purge、同包 unpack，子机与外层 VM 正常停机。新 boot 校验同 Root、两套原维护围栏、原 sender 归档和原 actor 回执后，一次 configure。后继 Main 在试验 RTC 缺席时结算原号，五份原 actor 文件保持，仍只有一笔操作。两份子 Root 原凭据、外层 27 份保护文件和共享 rtc0 保持。Main disabled/inactive，子机及 VM 正常停放，停机冷读一致。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [实装与停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/rtc-applied-purge-20261125/HANDOFF.md)

## 2026-11-25 正式 RTC 成功回执跨 Core 解包与完整内核重启

隔离 ARM64 ext4 Root `2049:2` 的正式 Main 用已装 OSGi ClockService 的客户端单次写入虚拟 DS1307。原号 `1bff9494-6fce-4c24-949a-e347024cf9a4` 已为 APPLIED / RTC_SET_RETURNED，sender 保留 pending。Core `df5ae00aac-1` 同版原生解包后正常关机，同 Root 新 boot 核对两套原维护围栏后一次续配。后继 Main 在试验设备缺席时只结算该原号。actor 仍只有一笔操作，五份原 actor 文件保持。20 项保护文件核对通过，OCI 快照由包恢复复制后 inode 更新。四包 installed，Main disabled/inactive，VM 正常停放，重复冷读一致。

补父项 #3、#9、#12。正向 RTC 回执的 remove/purge 组合已在独立子 Root 补验，见上节。冻结 **0/12**，外部延期仅原三项。 [实装与停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/rtc-applied-package-maintenance-20261125/HANDOFF.md)

## 2026-11-25 FileMove 跨完整内核重启的原号结算与包维护

隔离 Parallels ARM64 ext4 Root `2049:2` 实装 Deployment `c012586-2`。实际 Main 通过正式 OSGi provider 单次派发 MOVE `120252948901`。原目标与回执落盘后丢失回复，Main 收到 UNKNOWN，源文件仍在。实际 remove 与 purge 均由原 prerm 退出 1。正常关机并重新开机后，新 boot ID 下原目标 inode、源文件和回执保持。原号经包内低权限恢复与本机确认到 ALREADY_APPLIED。随后独立 remove、purge、同包解包与配置通过，14 项原号文件、另 6 份保护文件及 rtc0 复核通过。Main 和 FileMove socket disabled/inactive，VM 正常停放。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [实装与停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/filemove-kernel-reboot-20261125/HANDOFF.md)

## 2026-11-25 正式 GWT 批量续期子回执与第 2 代 mTLS

同一 ARM64 Root `245:257` 以正式中心和 PostgreSQL 17 接通第 1 代，双管理员审批真实签发批次。现装 GWT 对中心原样子回执的浏览器拒绝已复现。后继 `cafc758` 的 JDK 21 共 539 项测试与 ARM64 实装通过，实际 GWT 原样提交一次。Agent 与 GWT 对原号 `880c92cd-0c33-4d8e-a31c-d0fb0eaea028` 只读查得 APPLIED，提交时远程 OFF。随后第 2 代在原独立端口与正式中心 mTLS 成功，真实 `agent.status` 同号查得 SUCCEEDED。再次明确 OFF，原证书与回执保留，Main、Agent、中心、PostgreSQL 及 VM 正常停放，冷读重复一致。

补父项 #2、#3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [正式浏览器、中心与停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/gwt-bulk-renewal-live-20261125/HANDOFF.md)

## 2026-11-25 GWT 正式首绑、独立端口与后继证书暂存

同一 ARM64 Root `245:257` 由正式浏览器生成原 CSR、暂存、首次绑定，Agent 原回执的 actor 为 `kura-uid:995`。原号分端口配置 APPLIED/READY。实际 Agent 重启后连接地址为 41744，原登记地址保持 41743。GWT `6501d1b` 补齐正式无 schema 的 v2 API 回执，539 项回归通过，候选原位升级。正式浏览器已暂存后继 CSR 与证书，原身份第 1 代、远程 OFF，续期尚未派发。六包 installed、Main/Agent/socket disabled/inactive，VM 正常停放并冷读。

补父项 #2、#3、#9、#12。新中心回执的浏览器提交及真实 mTLS 继续内部待办。冻结 **0/12**，外部延期仅原三项。 [实装、浏览器与停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/gwt-enrollment-transport-20261125/HANDOFF.md)

## 2026-11-25 GWT 接受中心实际 v2 续期回执

中心原生 v2 APPLIED 回执含 `rejectionCode: null`，旧包解析两份真实回执均拒绝。GWT `3ffb80e` 接纳该字段为 null，仍拒绝非 null 或额外字段。JDK 21 共 537 项测试通过，正式 deb 实装隔离 ARM64 Root `245:257`，实际 Main 的 ACTIVE web2 bundle 对包并读入两份原回执，没有续期写入。六组件 installed，两服务 disabled/inactive，正常停放及重复冷读通过。

补父项 #2、#3、#9、#12。真实浏览器、分端口与 mTLS 联合验收继续内部待办。冻结 **0/12**，外部延期仅原三项。 [正式回执、实装与停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/gwt-center-renewal-receipt-20261125/HANDOFF.md)

## 2026-11-25 正式 Main 的 rootless OCI 启停与 Container 包维护

既有隔离 Parallels ARM64 Root `2049:2` 使用 Docker 29.1.3、委派的 systemd 用户服务和实际 runc。原系统级 rootless 对象因无用户 cgroup 明确拒绝并保留。新独立对象经正式 Container `9a7cda7-1` OSGi provider 一次启动，原 PID 和启动时刻跨 Main 停服、provider remove/purge、缺席启动和正式重装保持。后继实际 Main 沿原容器号和快照查回，单次 TERM 停止、exit 0。原五份保护文件、快照及网络保持，临时引擎、用户及 AppArmor 配置清理。VM 正常停放，停机档案读回一致。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [实际 OCI、包装维护与停机核对](../../../../.management-close-20261116/core-rtc-hotplug-20261120/container-oci-positive-parallels-20261125/HANDOFF.md)

## 2026-11-25 SoftHSM Debian -5 原位解包及跨停机续配

Root `232:257` 正式从 `-4` 原生解包 `-5`，正常关机冷读为 unpacked。同 Root 新 boot 只续配一次并达到 installed。实际 `build-origin` 权限由 0666 收紧至 0644，模块字节保持。正式 Main 用原两张证书验签，四份快照、16 项令牌的文件身份、发行版库和试验库、原站点配置与六组件保持。Main 和 Agent disabled/inactive，正常停放，重复冷读一致。

补父项 #1、#3、#12。冻结 **0/12**，外部延期仅原三项。 [实装和停机读回](../../../../.management-close-20261116/core-rtc-hotplug-20261120/softhsm-debian-mode-upgrade-20261125/HANDOFF.md)

## 2026-11-25 Alpine 原版 SoftHSM 令牌的同卷迁移及返回

从 Git 构建 ARM64 双库过渡镜像，完整 CTest 7/7。独立 Compose Root `39:10180694` 从 Alpine SoftHSM `2.7.0-r0` 生成并保存两个原文件令牌。正式 Main 经双库镜像将两个原配置合批切换至可选库，仅可选镜像同卷重开并用原证书验签。再经双库镜像一次合批切回发行版库，原镜像同卷重开及原证书验签通过。两份新快照与 19 份原文件保持，14 个令牌文件的 inode 和权限保持，只有两份 `token.object` 字节随库重开变化。五次正常停机，最终原版容器停放，冷读一致。

补父项 #1、#3、#12。冻结 **0/12**，外部延期仅原三项。 [实际 Compose、原卷与停机核对](../../../../.management-close-20261116/core-rtc-hotplug-20261120/softhsm-alpine-stock-migration-20261125/HANDOFF.md)

## 2026-11-25 Alpine 正式镜像的 SoftHSM 可选模块与同卷恢复

Core `f5f978f491` 和 Docker `ff4ed22` 用同一份 Git 固定源码构建可选原生模块。ARM64 Alpine CTest 7/7，原正式镜像入口和四份 deb 清单保持。独立同卷 Root `39:10164771` 在正式 PID 1 JVM 用原快照和原证书验签。目标令牌缺席时原槽拒绝，另一槽持续可用。同 inode 归位后原、新句柄在同 JVM 均恢复。换回基础镜像时两槽明确返回 `SERVICE_UNAVAILABLE`，切回可选镜像后两份原证书验签。19 份文件指纹、14 个令牌文件的 inode 和权限保持，四个容器正常停放，冷读一致。Debian 新修订 `-5` 的 CTest 7/7，和原版对照的成员字节相同，provenance 归档权限由 0666 收紧至 0644，新修订待实装。

补父项 #1、#3、#12。冻结 **0/12**，外部延期仅原三项。 [镜像、原卷和停机核对](../../../../.management-close-20261116/core-rtc-hotplug-20261120/softhsm-alpine-release-20261125/HANDOFF.md)

## 2026-11-25 SoftHSM 可选 ARM64 包及原配置续验

Core `424175c489` 的可选 SoftHSM 文件令牌模块从 Git/JDK 21 构建出 ARM64 `-3`、`-4` 两版，CTest 均 7/7。隔离 Root `232:257` 初次实装的低权限 Main 无法遍历 `/etc/kura`，修正到独立配置目录后沿原两份迁移快照只读续验。实际 dpkg 升级、移除与重装完成。移除后独立 purge 确认包已缺席，两个原 OSGi 配置均返回 `SERVICE_UNAVAILABLE`。重装后正式 Main 用原两份证书验签，16 个令牌条目、四份快照、原试验库和发行版库保持。六组件 installed，Main 与 Agent disabled/inactive，VM 正常停放，冷读通过。

补父项 #1、#3、#12。冻结 **0/12**，外部延期仅原三项。 [构建、实装、冷读和清理](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-module-release-20261125/HANDOFF.md)

## 2026-11-25 SoftHSM 原生候选的完整回归差异复核

SoftHSM 2.6.1 原测试的两个 fork 子进程在父令牌目录继续执行套件。同环境上游和候选未修正版各输出四份 77 项报告。上游 `c1b7273` 和候选 `670e97d` 只改同一份测试，等待并核对子进程退出。同条件下两边各两轮 CTest 均 7/7，p11test 每轮 77 项通过，运行库摘要在测试修复前后保持。复刻构建的运行库与 Root `232:257` 正式 Main 实装候选逐字节相同，这次完整 CTest 也通过。100 次原生初始化和结束后，候选每次释放所有四个令牌描述符。原正式现场仍停放并冷读。

补父项 #1、#10、#12。SoftHSM 正式发行接入继续内部待办。冻结 **0/12**，外部延期仅原三项。 [回归、原制品和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-native-regression-20261125/HANDOFF.md)

## 2026-11-25 SoftHSM 文件令牌原件归位后同 JVM 恢复

SoftHSM 原生候选 `b6388cf372` 固定 Linux 原目录与 token.object，缺席和同字节异 inode 替换均拒绝，原件归位后同 JVM 新取钥及旧句柄均恢复验签，另一槽持续可用。隔离 Debian ARM64 Root `232:257` 正式六包 Main 以 UID 995、NNP 1 和 CapEff 0x400 实测同一 JVM、同一 OSGi 服务及原证书。两份配置各创建一次，两份快照和先前 Deployment 三份保护材料保持。候选仅在夹具实装。上游与候选完整 CTest 仍有 p11test 失败和差异，四个隔离差异用例均通过。Main 和 Agent disabled/inactive，VM 正常停放、重复冷读。

补父项 #1、#3、#12。冻结 **0/12**，外部延期仅原三项。 [Git、原生候选和正式 Main](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-native-hot-return-20261125/HANDOFF.md)

## 2026-11-25 Deployment 载荷移除后原 postrm 跨关机续办

隔离 Debian ARM64 Root `232:257` 实装六包，Core `df5ae00aac-1`、Deployment `c012586-2`。持真实 sibling 注册表锁，原生 remove 已删除 Deployment 载荷，postrm 锁超时使 dpkg 退出 1 并保留 half-installed。原 postrm、注册表、围栏和锚点保持，Main 被断言拒绝。正常关机冷读后，同 Root 新 boot 仍由原断言拒绝 Main。一次续办只触发原 postrm，进入 config-files，独立 purge 到 not-installed。同一归档原生解包、配置后六包 installed，两个发行 Deployment bundle ACTIVE，REST 服务由原 provider 注册。三份保护材料保持，Main 与 Agent disabled/inactive，VM 正常停放、冷读重复一致。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [原围栏、实际钩子和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/deployment-postrm-interrupt-20261125/HANDOFF.md)

## 2026-11-25 Firewall 正式发布代理拒绝路径内存

隔离 ARM64 Root `2049:2` 同 boot 实测旧 Core 两族 PREPARE 的预期 CONFLICT 触发 Ubuntu Python Apport 路径，两个发布实例触及 64 MiB cgroup 限额并被内核终止。Core `df5ae00aac` 将预期拒绝收口为固定日志和退出 1。3 项定向测试通过，Git/JDK 21 构建候选的 233 个 JAR、原 Rust worker 和单元保持。原生解包、续配后实际 Main 两笔 SCOPE 成功，两族同类 CONFLICT 均正常拒绝，四实例保持 64 MiB，内核无 OOM。直接峰值仅采到一个实例。无新发布意图或回执，原 modem 三文件及两份凭据保持。两包 installed，Main disabled/inactive，VM 正常停放并重复冷读。

补父项 #3、#6、#10、#12。冻结 **0/12**，外部延期仅原三项。 [正式候选、运行日志和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-worker-memory-20261125/HANDOFF.md)

## 2026-11-25 正式 watchdog 设备及原生维护

隔离 Parallels ARM64 Root `2049:2` 正式 Main 以 kurad、NNP 1 和 CapEff 0x400 持有真实 Linux 软件 watchdog。同包原生解包的设备调用实证保活及 Magic Close，Core 进入 unpacked，正常关机后在原 Root 一次续配。实际关键组件超时使 Main 进入 REBOOT_REQUESTED，代理不可达返回 UNKNOWN，300.8214 秒后停止保活，内核软件 watchdog 到期且按设置抑制重启。另测 nowayout=1 时原生 dpkg 拒绝解包，原 Main PID 和五份文件保持。两包 installed、原 modem 三份文件和两份凭据保持，Main disabled/inactive，VM 正常停放，停机冷读重复一致。Core `64316e9c7b` 补齐现行 Main recovery 条件的严格测试期望，7 项定向通过。

另发现正式 firewall 初始模型 CONFLICT 后，发布 worker 在两次 Main 启动均触及 64 MiB cgroup 限额，保留实际内核与 systemd 日志，列为 #6、#10 内部待查。 补父项 #3、#12。冻结 **0/12**，外部延期仅原三项。 [实装、清理和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/watchdog-formal-device-20261125/HANDOFF.md)

## 2026-11-25 SQLCipher ARM64 跨 ABI 热维护

Core `5a31199e23` 使用 SQLCipher SDK 的 pkg-config 编译和链接参数。Debian .so.1 JNI 与原发行件逐字节一致，Ubuntu .so.2 DP 由 Git/JDK 21 构建。首次 DP 更新事件成功时，实装 Felix 对相同 Bundle-Version 跳过驱动替换。Core `21b4a09f8c` 以发布限定符和 JNI 摘要区分驱动版本。

隔离 ARM64 Root `230:257` 六包正式实装。两次热转换各在同一正式 JVM 实读 4.13.0→4.6.1 和 4.6.1→4.13.0。原生 remove 旧系统库后同 Root 冷启，新引擎读回原明文、密文及页完整性。后续 purge 报告旧库已缺席。两库、三份快照和 AES 原凭据完整指纹保持，六包 installed，VM 正常停放，重复冷读一致。补 #1、#3、#12，冻结 **0/12**。 [实装、冷读和清理](../../../../.management-close-20261116/core-rtc-hotplug-20261120/sqlcipher-abi-maintenance-20261125/HANDOFF.md)

## 2026-11-25 真实待结算 modem Reset 跨联合 purge

新 Parallels ARM64 Root `2049:2` 从验签的 Ubuntu 26.04 镜像联合实装正式 Core `b75eb19368-1`、Networking `98ce41482f-1`。正式 Main 通过真实 ModemManager 对回环虚拟 CDC ACM 派发一次 Reset，原号 `0d00e0b2-e0f3-464b-a6e3-500c0f341206` 等待结果中断并返回 UNKNOWN。真实两包 remove 和 purge 均成功，原 actor intent/result 与 sender 保留归档保持。Core 解包并正常关机后，在同 Root 新 boot 一次续配，装回 Networking，原 sender 按原号和原字节恢复。后继正式 Main 在无临时 modem 的条件下只读原号 APPLIED 并确认送达。原 receiver 两份文件 inode、权限和摘要保持，两份凭据及测试数据归档保持。两包 installed，Main disabled/inactive，VM 正常停放，冷读复跑一致。

补父项 #3、#6、#9、#12。冻结 **0/12**，外部延期仅原三项。 [跨包实装与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/modem-joint-purge-20261125/HANDOFF.md)

## 2026-11-25 正式 modem Reset 与原号结算

独立 Parallels ARM64 审查副本 Root `2050:2` 联合实装 Core `b75eb19368-1` 和 Networking `98ce41482f-1`，原 Agent 的 43 份文件保持。正式 Main 的 ACTIVE OSGi provider 经发行版 ModemManager 向仅在回环中的 CDC ACM 虚拟设备派发一次 Reset。原号 `18cc1bd8-2cab-4b38-bbc3-711317c2a936` 返回 UNKNOWN，后继正式 Main 在同一 Root 只查原结果 APPLIED 并确认送达。原 intent 和 result 的 inode、权限及摘要保持，虚拟端合计只收到一次 Reset。副本正常停放，原 Ubuntu 保持挂起。

补父项 #3、#6、#9、#12。真实未决 modem Reset 的两包联合维护随后在独立 Root 2049:2 实测。冻结 **0/12**，外部延期仅原三项。 [实装和停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/modem-installed-virtual-20261125/HANDOFF.md)

## 2026-11-25 防火墙配对升级与 Networking 保留维护

隔离 ARM64 Root `229:257` 的旧 Core 实际允许普通 Depends 候选解包，configure 和 Main 启动均拒绝。Networking `fa4a4e9afc` 的 Pre-Depends 将门禁提前。旧 Core 下原生解包被拒，原已装 JAR 保持。正式 APT 联合升级确认 Core `b75eb19368` 先 configured，八份阶段含 READY 验签，随后 Networking 解包并安装。

正式 Main 发布双栈后，Networking 实际 remove、purge、unpack 和同 Root 跨正常关机续配。八笔旧回执、模型与原 Core 证据始终保持。新 boot 两笔 firewall 恢复 ACK。Main 的零内核命令发布原先替换模型 inode，后继 `98ce41482f` 修复并通过 88 项 JDK 21 定向测试。正式实装后六笔 UNCHANGED 保持模型 inode 和时间戳。最终 22 笔操作、9 个 ACTIVE bundle 与六包冷读通过，VM 正常停放。冻结 **0/12**。 [实装及冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-capability-upgrade-20261125/HANDOFF.md)

## 2026-11-25 正式防火墙首装及双栈流量验证

Networking `0ff9d17989` 将首装模型交给 typed broker。Core `b75eb19368` 配对 receiver `7ea511e`，核对同代内核链、标准跳转、站点与原历史。86 项 JDK 21 和 15 项 ARM64 源码包测试通过。与前版相比，正式 Core 233 个运行时 JAR 字节一致。

隔离 ARM64 Root `224:257` 六包首装。正式 Main 首次发布双栈模型，实际 veth UDP 仅放行每族指定来源。探针计数器断言提前停服后，沿同 Root、同 boot 读回原规则和回执，后继 Main 的启动回执均为零内核命令。原始放行各派发一次，两笔撤回经独立 ACK 验证，全部来源恢复阻断，站点规则保持。正常关机后同 Root 新 boot 由正式 firewall 服务恢复两族模型，Main 停用，原回执保持。六包 installed，正常停放，20 份原号冷读通过。

补父项 #3、#6、#12。冻结 **0/12**，外部延期仅原三项。原 `223:257` 继续保留首次拒绝现场。 [正式实装与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-managed-initial-model-20261125/HANDOFF.md)

## 2026-11-25 正式防火墙首装前态拒绝

隔离 ARM64 Root `223:257` 正式首装六包，Core `78b75b44ad-1`、Networking `83f237e-2` 由 systemd Main 实载。独立 veth 上 IPv4 与 IPv6 各两个源地址在基线均无法投递 UDP。正式 OSGi 的一次 IPv4 配置提交在 typed broker PREPARE 被拒绝，默认规则也遇到同类冲突。内核只有首装链框架，Java 前态却包含默认规则。保留原配置快照，内核规则保持，receiver 无新意图或结果，Root 正常停放。

补父项 #3、#6、#12 的负向证据。首次托管规则的前态准入、正向流量及撤回待验。冻结 **0/12**，外部延期仅原三项。 [正式拒绝与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/firewall-typed-packets-20261125/HANDOFF.md)

## 2026-11-25 正式 Docker 同卷升级与 PKCS#11 归位恢复

Docker `766590c` 从 Git 用 JDK 21 和 Maven 重建正式 ARM64 前驱与候选，Core 由 `dc1b0cbbf4-3` 升到 `78b75b44ad-1`，GWT、Deployment、Wires 摘要保持。隔离同卷 Root `39:10057850` 的首个 PID 1 Main 保存两份 PKCS#11 原快照。候选 Main 同卷读回，注册缓存失配和同名占用均被拒绝，另一槽及原槽重取得到原证书验签。Alpine SoftHSM `2.7.0-r0` 的目标令牌缺席、同 inode 归位后，原 JVM 的取钥均为 `NO_ENTRY`，旧句柄均失败，另一槽持续验签。同一候选镜像新进程通过只读 OSGi 探针再次用两份原证书验签。两份快照、TLS 和 16 份持久文件完整指纹保持，8 个 ACTIVE bundle 对包通过。

正常停放并通过只读冷读。补父项 #1、#3、#12，冻结 **0/12**。同 JVM 热恢复仍待，外部延期仅原三项。 [Docker 联合验收与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/docker-pkcs11-current-20261125/HANDOFF.md)

## 2026-11-25 PKCS#11 注册修复的六包实装与同号跨关机续配

隔离 Debian ARM64 Root `222:257` 先以六组件正式装入 Core `dc1b0cbbf4-3`，在正式 Main 保存两个 PKCS#11 工厂配置、写入两份原快照并按原证书完成验签。Core 候选 `78b75b44ad-1` 一次解包并正常关机，停机读回 `unpacked` 及原围栏，新 boot 沿 `368dc18b-cb86-450d-8666-57069b270e97` 一次续配，8 份阶段记录验签通过。正式 JDK 21 Main 读回原两份快照，同名 JCA 注册占用和缓存失配均返回 `SERVICE_UNAVAILABLE`，外部占用保持，独立同库槽的旧句柄与新取钥验签通过。释放占用后原 OSGi 服务继续用原钥验签。10 个 ACTIVE bundle 与正式包匹配，AES 往返、Main 写租约、HTTPS 302、Agent 原号 READY/OFF 均通过。

原 data 与令牌目录保持，两份原快照字节和权限保持，inode 随恢复更新。空 Deployment 注册目录重建。Main 和 Agent 及 VM 正常停放，停机复核 21 份文件。补父项 #1、#3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [联合实装与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-formal-main-20261125/HANDOFF.md)

## 2026-11-25 PKCS#11 provider 注册归属及同库隔离

Core `78b75b44ad` 校验 JCA 进程级注册的实际对象。名称已被占用时返回 `SERVICE_UNAVAILABLE`，缓存发现注册被替换时拒绝读取，停用只释放仍归属本服务的对象。101 项 Keystore 单测通过。独立 Debian ARM64 / JDK 21 的两个 SoftHSM 槽实测旧版接受同名冲突并移除了原注册。修复版拒绝，原句柄和新取钥均继续验签，同库另一槽与受控替换后的注册保留，当前所有者可以正常释放。正式 ARM64 候选 `78b75b44ad-1` 由 Git 构建，Keystore 35 个类与动态实测逐字节一致，其余 232 个 JAR、原 7 个受保护 JAR 和 13 个原生载荷不变。

补父项 #1、#3、#12。候选实际 systemd Main、六组件联合包维护和 provider 热恢复还需继续。冻结 **0/12**，外部延期仅原三项。 [候选制品、原生对照与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-provider-registration-20261125/HANDOFF.md)

## 2026-11-25 SoftHSM 原件归位后的进程内失效

独立 Debian ARM64 以签名索引取得的 SoftHSM `2.6.1-3` 与 JDK 21，使用两个临时不可导出 RSA 令牌。目标目录短暂缺席期间仅读同库另一槽时，目标原 inode 归位后原 JVM 可继续验签。缺席时访问目标则复现槽仍呈 present、`C_GetTokenInfo` 返回 `CKR_GENERAL_ERROR`、证书枚举为零。同 inode 归位后原 JVM 保持该状态，新建 SunPKCS11 provider 初始化同样失败。原 JVM 仍运行时，子进程可按原证书公钥验签，原 JVM 随后仍失败，另一槽各阶段持续验签。匹配的 Debian 源码表明文件目录刷新失败后 OSToken 保留无效状态。原 Root `207:257` 全程停机，上一轮正式 Main 冷读仍逐字节通过。

补父项 #1、#3、#12。产品同 JVM 热恢复及令牌替换继续内部待验。冻结 **0/12**，外部延期仅原三项。 [独立探针、发行源码与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-cache-boundary-20261125/HANDOFF.md)

## 2026-11-25 三代快照下 PKCS#11 软件令牌运行期缺席和原件恢复

原 ARM64 Root `207:257` 的正式 Core `87328bb-1` 中，实际 Main 在三份原快照及发布凭据下通过原 SoftHSM 不可导出私钥验签。保持同一 JVM、调用和 OSGi 服务，移存软件令牌目录时重新取钥为 NO_ENTRY，旧句柄签名返回 JCA ProviderException。同 inode 归位后原 JVM 仍为 NO_ENTRY，正常重启一次后用原证书恢复签名验签。原 data 与令牌 inode 保持，20 份保护记录、三份快照和原密钥、重加密回执保持。六份令牌文件完整指纹保持，token.object 摘要变化并留证。Main disabled/inactive，VM 正常停放，provider JAR 与原发行包一致并通过冷读。

补父项 #1、#3、#12。冻结 **0/12**，外部延期仅原三项。 [原令牌、同 JVM 观察与停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-runtime-absence-20261125/HANDOFF.md)

## 2026-11-25 历史配置 API 1.2 和 1.8 消费者接入正式 1.9

隔离 ARM64 Root `225:257` 的正式 Core `dc1b0cbbf4-3` 导出配置 API `1.9.0`。从原 Git 1.2/1.8 配置 API 子集编译两个 Java 11 目标消费者，分别核对 59/106 个公开 JVM 描述符，再在同一正式 Main 实接线读取原 Wires 快照和两项修订。1.9 消费者经正式 provider 核对存储图、逻辑读及配置边界拒绝。实录 45 个发行消费者和三份观测 bundle 的正式包接线，含当前 GWT、Networking、Wires、Deployment 和 Agent bridge。六包、原 69 份保护文件及 Agent 原号阶段保持。VM 正常停放，停机核对原 120 项及匹配正式包的 API JAR。

补父项 #4、#12。冻结 **0/12**，外部延期仅原三项。 [历史编译、正式接线和停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/installed-config-api-compatibility-20261125/HANDOFF.md)

## 2026-11-25 三代凭据现场 Agent 保留式清除和跨关机续配

三代凭据 ARM64 Root `225:257` 的正式 Agent `f78610a-1` 未授权 remove 被原 prerm 拒绝。随后沿 `e2e8e0ef-3344-4ceb-bfc9-70864901183c` 保留式 remove/purge，Agent 缺席时正式 Main 读回三代原密文和九个 ACTIVE bundle，Wires 原图继续送达，HTTPS 302。同一原归档解包 INSTALL_ADMITTED 后正常关机，停机读回 120 份文件。新 boot 同 Root 一次续配至 REINSTALLED。55 条 Agent 状态路径和另外核对的 69 份保护文件保持，原本机 peer、材料、远程开关三授权仍 READY，实装 Agent 保持同代次 OFF/UNBOUND、五组能力为零。六包 installed，VM 正常停放并通过终态冷读。

补父项 #1、#3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [原 Agent 维护、独立 Main 和停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/published-generation-agent-retained-20261125/HANDOFF.md)

## 2026-11-25 三代凭据正式 Main 的 BIND 双栈发布与恢复

隔离 ARM64 Root `225:257` 用当前三代 Core `dc1b0cbbf4-3`、Networking `83f237e-2` 的正式 OSGi provider 发布 BIND 双栈 LAN。named 实际仅监听获准的两个 LAN 地址，IPv4/IPv6 客户端四次 TCP/UDP 查询都到达同一独立 IPv6 上游并取得预期 A/AAAA 响应。通过正式 provider 撤回并恢复原 named 配置，内容、权限和属主保持，替换更新主配置 inode。三组原 intent/result/delivered 同 Root 停机读回。原六份 DHCP 文件、两笔 Deployment 回执等 56 份保护文件保持。六包 installed，Main 和 Agent disabled/inactive，VM 正常停放。

补父项 #3、#6、#12。冻结 **0/12**，外部延期仅原三项。 [BIND 实装、DNS 查询与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/published-generation-bind-dual-20261125/HANDOFF.md)

## 2026-11-25 已发布三代凭据的 DHCP 原号交接与 BIND 状态

隔离 ARM64 Root `225:257` 的当前已发布三代 Core `dc1b0cbbf4-3` 与 Networking `83f237e-2` 验证 DHCP 原号交接。原 apply `91d07fe8-82cd-4d77-a13f-59471b18614e` 仅派发一次。正式 Main 正常停服前后，原 dnsmasq 的 PID、invocation、启动 ticks、配置保持，隔离客户端两次实际 DORA 均获 `192.0.2.83`。后继 Main 的通用 compare 在未确认送达阶段返回 UNKNOWN，pair 查询后原号确认一次，原意图与结果保留原 inode 和摘要，未重发。独立 inverse 还原配置及 DHCP inactive。两次正式 OSGi Main 均只读核对同一 named 实例，未写 BIND。六包 installed，50 份保护文件保持，VM 正常停放，官方冷读原 89 项、两笔新操作的六份文件和十个实装载荷。

补父项 #3、#6、#12。冻结 **0/12**，外部延期仅原三项。 [DHCP 原号、两次租约和停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/published-generation-dns-dhcp-20261125/HANDOFF.md)

## 2026-11-25 三代凭据的 GWT 与 Wires 联合升级和半配置续办

三代凭据 ARM64 Root `225:257` 用 GWT `b881a3a-2`、Wires `277954b-2` 正式联合升级。两个维护修订的业务载荷与 Git 来源正式归档逐字节一致。联合解包后 GWT 配置成功，Wires 的真实 postinst 注册锁等待 30 秒超时，留下半配置。正常关机冷读 89 项后，同 Root 新 boot 仅续配 Wires 一次。正式 Main 读取三代密文，九个 ACTIVE bundle 对包，原 Wires 快照 `1795544897896` 再送达，GWT 回环 HTTPS 302。原注册表、三快照、四个皮肤 conffile 和 43 份保护记录保持，含两笔 Deployment 原归档和回执。六包 installed，VM 正常停放，终态冷读 89 项。

补父项 #1、#3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [联合升级及冷读证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-gwt-wires-upgrade-20261125/HANDOFF.md)

## 2026-11-25 正式 Main 普通执行器的超时与停服回收

隔离 ARM64 Root `225:257` 的正式 Core `dc1b0cbbf4-3` 中，实际 Java API `UnprivilegedExecutorService` 核对 `kura` 身份、工作目录、环境、字面参数与标准流。12 秒超时返回 143、`timedOut=true`，原命令与 worker 两个 PIDFD 均确认退出。实际 Main 正常停服回收另一异步命令及 worker，两个 socket inactive，同 UID 独立进程保持，回调返回 `EXECUTOR_RESULT_UNAVAILABLE`。四份正式执行器文件对包，六包 installed，原 Deployment 两笔归档与回执所在的 43 份保护记录及三个快照保持。VM 正常停放并通过冷读。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [Java API、原进程和冷读证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/typed-executor-lifecycle-20261125/HANDOFF.md)

## 2026-11-25 已发布代通用 Core 的原位升级与跨关机续配

Core `dc1b0cbbf4` 使用 Git、JDK 21、Maven 与原 Bundle-Version 限定符 `202611230517` 生成 ARM64 `-3`。7 个受保护 JAR 和全部 233 个运行时 JAR 逐字节匹配，标准发行清单绑定 `225:257` 原前驱，专用布局计划为空。实装沿 `db47e1ec-2991-40b7-97ab-fd4d64b75b7a` 解包、正常关机、停机读回和同 Root 新 boot 续配，8 份阶段记录含 READY/configured 验签通过。数据和 Deployment 目录原 inode、43 份保护记录保持，三份快照内容和权限保持且 inode 随恢复复制更新。正式 Main 读回三代密文，9 个 ACTIVE bundle 对包，原 Wires 图继续送达，HTTPS 302，Agent 原号 READY/OFF。六包 installed，VM 正常停放，停机读回 73 项。

补父项 #1、#3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [原位升级、验签和停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/core-standard-published-successor-20261125/HANDOFF.md)

## 2026-11-25 当前 Core 通用 ARM64 构建与六组件首装

Core `dc1b0cbbf4` 经 Git、JDK 21 与 Maven 正式生成通用 `dc1b0cbbf4-2` ARM64 deb，两处维护钩子的专用续接计划为空。新隔离 Root `221:257` 一次 APT 首装当前六包，dpkg 审计为空。Core 凭据 READY，合法 Main 和 Agent 实际 NoNewPrivs 1，Main 的 FD 9 与原生写租约锁配对。九个选定 OSGi bundle ACTIVE 且实装 JAR 对包，AES 往返和 HTTPS 302 通过。Agent 新原号配对 READY/OFF，六包保持 installed，正常停放。233 个 JAR 中 188 个与基线字节相同，其余 45 个仅 Bundle-Version 字段变化。通用首装包的已发布代合同有 7 个 JAR 摘要差异，原 `225:257` 保持原配对及版本。原 `219:257` 保持停放。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [通用发行、首装和停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/core-standard-release-20261125/HANDOFF.md)

## 2026-11-25 当前 Core 原生合同与 Core/OSGi 制品一致性

Core `dc1b0cbbf4` 从 Git 导出到无网络 Debian ARM64/JDK 21 夹具，84 个原生合同模块共 1,294 项通过，macOS ARM64 生成规则另有 7 项通过。需独立 systemd 或宿主编排的 12 个入口逐项保留。相较已验 Core `0823d14779`，Git 差异仅在发行目录，Core 打包 POM 仅新增两个 systemd 单元映射。原 `219:257` 专用前向包及 `225:257` 三代正式包与 82 模块、2,173 项既有 Core/Equinox 基线的配对发行包有 233 个逐字节相同的 JAR。当前 Git 的 13 项运行时改动在 `225:257` 实装全部匹配。原 `219:257` 停机读回确认保留专用续接载荷。两处保持停放。

补父项 #3、#12。冻结 **0/12**，外部延期仅原三项。 [原生合同、发行一致性及停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/core-current-native-and-osgi-parity-20261125/HANDOFF.md)

## 2026-11-25 Wires 缺席时保存快照并从新快照恢复原图

隔离 ARM64 Root `225:257` 使用正式 Wires `277954b`。正式 Main 只提交一次 Timer→Logger 测试图并实际送达，原图快照 `1795544874310`。原生 purge 后两个 provider bundle、工厂服务和图服务缺席，Core 一次保存新快照 `1795544897896`，图摘要、Timer 间隔、Logger 设置保持，缺席期间零送达。VM 正常关机后读回 Wires `not-installed` 和新快照。新 boot 同一 Root 重装同一正式归档，只读显示从新快照恢复原节点与 `0→0` 边，Logger 实际收到事件，两份实装 provider JAR 与 deb 一致。原快照、33 份保护记录、两笔 Deployment 原回执及 Agent READY/OFF 保持。六包 installed，正常停放。

补父项 #1、#3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [业务、快照与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-wires-absent-snapshot-20261125/HANDOFF.md)

## 2026-11-25 三代凭据六组件现场的 GWT 移除与跨关机续配

隔离 ARM64 Root `225:257` 使用 Git `b881a3a` 正式 GWT 包，实际 remove、purge、解包。GWT 缺席时正式 Main 的 Core、Deployment、Networking、Wires 八个选定 bundle 保持 ACTIVE，回环 HTTPS 返回 404。重装在注册锁处中断 postinst，正常关机并读回 `half-configured`。同 Root 新 boot 仅续配一次，其他注册行顺序及元数据保留，GWT 唯一注册行恢复。正式 Main 九个选定 bundle ACTIVE，Web2 实装 JAR 与正式归档摘要一致，HTTPS 302 至 `/admin/console`。33 份保护记录、两笔 Deployment 原归档和回执、原数据 inode 与 Agent READY/OFF 保持。六包 installed，VM 正常停放并通过停机冷读。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [实装与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-gwt-maintenance-20261125/HANDOFF.md)

## 2026-11-25 Deployment 升级拒绝、同号结算及 config-files 清除门禁

三代凭据六组件 Root `225:257` 的新业务号 `57226` 仅派发一次。Java 正式归档落盘后保留 `phase=returned`，待发布注册表仍未交换。实际 `dpkg --unpack` 候选 `c012586-2` 在旧版 `prerm upgrade` 和候选 `prerm failed-upgrade` 均拒绝。旧版 `-1` 保持 installed，17 份已装文件、四份发布材料及 33 份保护记录通过原位核对。正式 Main 启动恢复后，同 Root 同号仅 GET 确认 `COMPLETED`，同一 `-2` 归档随后正式升级至 installed。原 `57225` 的归档和终态回执保持。Main、Agent 和六包夹具正常停放，停机冷读通过。独立 ARM64 Debian 以合成存在标记实测 `config-files` 的 `postrm` 拒绝直接 purge，撤除标记后原生 purge 通过。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [正式验收与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-deployment-upgrade-20261125/HANDOFF.md)

## 2026-11-25 真实待结算 Deployment 发布拒绝原生包维护

三代凭据六组件 Root `225:257` 正式升级 Deployment 至 `c012586`。实际 Java 发布原号 `57225` 已写入 `phase=returned`，归档已提交，注册表仍待交换时中断该 JVM。原生 `dpkg --remove` 和 `dpkg --purge` 各一次均由 Deployment 钩子退出 1，包负载仍 installed，四份现场文件及 33 份保护记录保持。显式启动正式 Main 后，启动恢复将原回执和待发布注册表以原 inode 落位。只含 GET 的 OSGi 探针对同一原号查得 COMPLETED，Felix 读回原包版本。Main 和 Agent 正常停放，六包 installed，停机读回通过。

补父项 #3、#9、#12。冻结 **0/12**，外部延期仅原三项。 [正式拒绝与同号只读结算](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-deployment-receipt-20261125/HANDOFF.md)

停机复核确认 `57225` 原归档和终态回执摘要保持。当前在装的是 `c012586-2`，四份维护脚本、发布门禁 helper 和四个 Deployment JAR 与实测 `c012586-1` 一致。六包仍为 installed。使用 Python 3.12 再次在停机态读回，输出与留档一致。 [当前停机读回](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-deployment-receipt-20261125/current-stopped.json)

## 2026-11-25 原 219 已签发布局正式同号续配

在独立 Root `226:257` 通过正式包联合验收后，Core `dc1b0cbbf4` 已在原 Root `219:257` 沿 `b372aa65-d749-4af0-9a28-eb934b4ed978` 和原围栏正式 unpack、configure 到 `ii`。原三份签名的字节和 inode、23 份保护文件、原数据 inode `219:23851` 保持。追踪确认原 layout 零重派，原 returned／complete 缺席，历史结果 UNRESOLVED，独立效果证明、READY 和 configured 验签通过。正式 JDK 21 Main 读回两代密文，三个 OSGi bundle ACTIVE，回环 HTTPS 404。Main disabled、VM 正常停机，停机文件复核了版本、postinst 和七份记录。

补父项 #1、#3、#12，冻结 **0/12**，外部延期仅原三项。 [原号联合验收及停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/issued-layout-forward-20261125/HANDOFF.md)

## 2026-11-25 原已签发布局的同号前向续接包

Core `dc1b0cbbf4` 增加 Root、原号、原三份签名、旧控制与候选控制绑定的 forward 包路径。新效果证明保留原 layout 结果为 UNRESOLVED，原 returned／complete 保持缺席。108 项 ARM64 测试及原生小包 dpkg 状态探针通过，正式候选数据归档与 `22e54511df` 完全一致。原 `219:257` 停放，原包续接和 READY、Main、OSGi、provider 联合验收仍待。

补父项 #3、#12，冻结 **0/12**，外部延期仅原三项。 [正式候选与证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/issued-layout-forward-20261125/HANDOFF.md)

## 2026-11-25 原 219 布局效果核对与 PID 1 签发门禁

Core `55c973efc2` 在发布配对 vendor unit 并刷新 PID 1 后核验 LoadState，再允许签发布局意图。106 项 ARM64 定向测试通过。原 `219:257` 停机实读仍 iF，正式 postinst 和 14 个 vendor unit 对包匹配，六个 shell 文件仍是 0644，`.data`、`data` 缺席。原号、原围栏和原历史保持。前向效果核定的准入与允许写入已列出，续接包和原号 READY、Main、OSGi、provider 待验。

补父项 #3、#12，冻结 **0/12**。其余 typed brokers、六组件和 provider/launcher 矩阵保持内部待验，外部延期仅原三项。 [停机原包实读与原号前向续接设计](../../../../.management-close-20261116/core-rtc-hotplug-20261120/issued-layout-review-20261125/HANDOFF.md)

## 2026-11-25 三代凭据的 Networking 移除及配置中断续接

正式 Core `7a176edd6a` 的三代凭据 Root `225:257` 以原 Networking `83f237e-2` 正式 remove、purge、解包和中断续配。Networking 缺席时实际 Agent 依原配对拒绝，独立 Main 读回三代密文并返回 HTTPS 302。精确终止注册锁等待者后 dpkg 为 half-configured，同 Root 一次续配恢复原 vendor、唯一注册表行及原号 READY/OFF。33 份原记录、原 data inode 和第三代均保持。恢复后 OSGi 实装 8 个 ACTIVE bundle 逐一与正式 deb 匹配，Agent 实际无能力且 OFF/UNBOUND。两服务及 VM 正常停放。

补父项 #1、#3、#9、#12。原 `219:257` 官方停机回读实证 iF，原三份签名和围栏在，仍无可信返回。其余 typed brokers、provider/launcher 与六组件矩阵仍待。冻结 **0/12**，外部延期仅原三项。 [三代现场 Networking 原生维护与停机读回](../../../../.management-close-20261116/core-rtc-hotplug-20261120/three-generation-networking-maintenance-20261125/HANDOFF.md)

## 2026-11-25 已发布代下一代发布和同号恢复

Core `9e962dc502` 接入正式 Networking 依赖声明，`7a176edd6a` 接入现代 Agent 包中准确且未启用、未配置的旧服务文件。ARM64/JDK 21 最终 60 项通过。隔离 Root `225:257` 两次正式原位升级，六包 installed，READY/configured 和原数据交接验签。原准备与验证两号跨后继版按 inode、摘要保持。正式新发布 `47b3d57c-b80c-4496-90a2-36a4c80e8d84` 在首份 LXC 投影已落盘后中断，经原签名检查点沿原号恢复，保留原两代条目并增至三代。独立启动门禁和实际 OSGi 新旧密文读回通过。Agent 保持原 READY/OFF，原数据与 reboot 回执保持，Main 与 VM 正常停放。

补父项 #1、#3、#12。原 `219:257` 的布局意图仍缺可信返回，原号和围栏保留。完整 typed brokers、provider/launcher 及六组件矩阵仍待。冻结 **0/12**，外部延期仅原三项。 [同 Root 原号发布、正式启动及冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/generation-networking-20261125/HANDOFF.md)

## 2026-11-25 已发布代正式重启及原号结算

Core `b992c87a39` 对发布代 Main 核对 Root 0400 私有声明和 systemd 加载状态。ARM64 118 项通过。独立 Debian ARM64 Root `225:257` 正式升级六包共存场景，READY/configured 和原数据交接验签。正式 Main 的同 UID 外部进程先被拒绝，随后正向只派发一次重启。首个新 boot 冷读原号 `6b29f751-8c48-474d-b3b1-70f4584ccf4f` 为 ACCEPTED。正常恢复 OrbStack 命令通道后，正式 Main 只读结算原号，原 actor intent 和回执的 inode、字节未变，pending 清除。Main disabled，VM 正常停放。

补父项 #3、#9、#12。原 `219:257` 仍为签发后未决，原号和原围栏保留。其余 typed broker、provider/launcher 与完整六组件矩阵仍待。冻结 **0/12**，外部延期仅原三项。[正式已发布代重启、原号结算和停放](../../../../.management-close-20261116/core-rtc-hotplug-20261120/reboot-published-layout-20261125/HANDOFF.md)

## 2026-11-25 已发布代低权限 Journal、执行器及双族 ICMP

Core `c8e04fa570` 通过 ARM64 定向 87 项。PID 1 将专用 Root 0600 核验连接交给低权限 worker。Root 绑定 PIDFD、实际 worker 身份、vendor unit、cgroup 和 Main invocation，核对正在使用的私有声明。隔离 Root `225:257` 沿 `89d10916-8b4f-45c9-a79f-2b586508b041` 原位升级，六包 installed，READY/configured 及原 data 交接均验签。正式 OSGi Main 读回两代密文，ownership、Journal、IPv4/IPv6 回环与普通执行器有实际通过证据。普通执行器的私有工作目录被内核拒绝，使用其可遍历的 `/usr` 补证成功。专用 socket 拒绝直接 kurad 和非配对 Root，Main/Agent 与验证 VM 已停放。

补父项 #1、#3、#9、#12。独立 reboot broker 的发布代 actor 和 client 配对仍拒绝。原 `219:257` 已签发布局仍未决。冻结 **0/12**，外部延期仅原三项。 [低权限 broker 正式证据与停机冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/typed-generation-proof-20261124/HANDOFF.md)

## 2026-11-24 已发布代 Core 与 Networking 原位升级、ownership 恢复

Core `07a5b74b8f` 严格核验 Root 0400 凭据声明，`de68644b3b` 允许已发布代凭据预检配对实际 Networking 的 vendor 依赖声明。ARM64 定向 87 项及发布/恢复 58 项通过。隔离 Root `225:257` 的首候选在生成升级副本和签发布局前明确拒绝，旧版仍 installed。同 Root 沿 `2fcbddca-4a83-4bf4-b659-0255b7450aea` 由后继正式包解包配置，READY、configured 和原数据交接验签。原 data inode、四份数据、23 份保护文件和 Agent READY/OFF 授权保持。正式 OSGi Main 读回两代密文，ownership 通过。低权限 journal 和 IPv4/IPv6 回环 ICMP 仍拒绝，Main/Agent 与 VM 正常停放。

补父项 #1、#3、#9、#12。原 `219:257` 布局意图保持未决。typed brokers、六组件及 provider/launcher 的完整矩阵仍待，冻结 **0/12**，外部延期仍仅原三项。 [同围栏原位升级、ownership 与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/broker-published-main-20261124/HANDOFF.md)

## 2026-11-24 已发布代 Core 的六组件加装与 Deployment 独立升级

Core `4b7531d437` 的已发布代 Root `225:257` 正式加装五组件。Agent `f78610a` 加入配对 Core 0400 凭据 drop-in 核验，ARM64 定向共 150 项通过。正式 Agent 新维护 APPLIED，原初始化保持，原配对号检查 NOT_FOUND 后落盘 READY，三份本机授权保持 OFF。Deployment `1642074 → 2bdb66d` 独立升级，解包时实际断言拒绝启动，配置后退役。升级前后正式 OSGi Main 各核对 8 个 ACTIVE bundle，23 份原保护记录、原 data inode 和授权保持，Main/Agent 停放。

补父项 #3、#9、#12。同一后继 JVM 的 ownership、journal 和双族回环 ICMP 读请求因共用单元核定拒绝。原 219:257 的布局意图仍缺可信返回。冻结 **0/12**，typed brokers、六组件及 provider/launcher 其余矩阵继续内部待验，外部延期仅原三项。 [六包、Deployment 断言和 typed broker 拒绝](../../../../.management-close-20261116/core-rtc-hotplug-20261120/six-published-companion-20261124/HANDOFF.md)

## 2026-11-24 跨 reader manifest 保留重装及跨关机续配

Core `4b7531d437` 把已核验的双前序 manifest 和原启动回执门禁接入保留重装，ARM64 104 项通过。隔离 ARM64 Root `225:257` 的被移除 reader 与原发布 reader 摘要不同，后继正式包沿新号 `f4f9930d-70ca-4751-a222-785d7ea37090` 解包后正常停机，再沿原围栏续配至 ii。原保留签名、数据 inode 225:25464、四份原数据文件、23 份保护记录及三个 launcher 保持。实际 READY/configured 验签，正式 OSGi Main 读回两代密文，Main disabled，VM 已停放。已修正通用首装尾注对自动启动的错误承诺。

补父项 #1、#3、#12。原 `219:257` 签发后的布局停点仍缺可信返回，保留原号、数据和围栏。typed brokers、六组件及 provider/launcher 继续内部待验。冻结 **0/12**，外部延期仍仅原三项。 [跨 reader manifest 保留重装、原围栏和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/cross-cohort-retained-20261124/HANDOFF.md)

## 2026-11-24 已发布代跨 reader manifest 正式 purge 后重装

Core `1202b49461` 允许带原 purge 完成签名、两份受审前序 manifest 和同一发布原启动回执的后继 reader。ARM64 81 项通过。705 个发行载荷成员只有 manifest 列表变更，233 个 JAR 保持。隔离 Root `225:257` 沿新号 `327316f8-83dc-4afc-b3be-b5f2af93687d` 完成真实 remove、purge、后继解包配置和 READY。合成数据先归档，再正常走 purge。22 份原凭据及历史、三个原 launcher 保持，正式 Main 实际读回原两代密文，正常 disabled 停放。本场被移除发行与原发布发行的前序摘要相同，双摘要分别缺失时的拒绝已由定向单测覆盖。

补父项 #1、#3、#12。原 `219:257` 已签发意图仍缺可信返回，保持原号未决。跨代保留重装与其它 typed brokers、六组件、provider/launcher 尚待。冻结 **0/12**，外部延期仍仅原三项。 [跨 reader manifest 的正式实装与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/cross-cohort-purge-20261124/HANDOFF.md)

## 2026-11-24 保留重装签发布局意图前同步 PID 1

Core `419d1e5578` 在已配对 vendor unit 持久发布后、layout 意图签发前执行 PID 1 刷新。ARM64 定向 76 项通过，正式 deb 按 Git 重建且原数据归档逐字节一致。隔离 ARM64 Root `225:257` 沿独立原号 `085bb890-38af-45c3-8243-a2f20ac116a3` 完成真实保留重装。追踪核对 vendor 发布、刷新返回 0、签发和一次派发的先后，dpkg ii、READY/configured 验签。显式 Main PID 15472 实载 Crypto、配置 facade、快照 provider 并读回两代密文。原数据 inode、23 份凭据和历史记录保持，Main disabled，VM 正常停放。

补父项 #1、#3、#12。原 Root `219:257` 的 `b372aa65-d749-4af0-9a28-eb934b4ed978` 仍为 iF，原 layout 意图和围栏保留。现有签名缺可信阶段返回，原号前向续接待审查。完整 typed brokers、六组件和 provider/launcher 的维护矩阵仍待。冻结 **0/12**，外部延期仍仅原三项。 [本轮正式联合链和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/retained-layout-pid1-20261124/HANDOFF.md)

## 2026-11-24 正式 ARM64 Core 原号解包续接与 layout 停点

独立 Root `219:257` 以正式 `9de1c6201e` 首装、实际两代密文与 provider 配对读写，再沿保留号 `b372aa65-d749-4af0-9a28-eb934b4ed978` 实际中断候选 `22e54511df` 的 postinst 发布。dpkg 保持旧 Version / half-installed，原 HMAC 续接在正式重试中达 iU，原两份签名记录的字节及 inode 保持。后续 configure 在 layout 退至 iF，停于原签名 layout 意图。确认同一配对 vendor unit 在 PID 1 为 LoadState=error / EBUSY，单独 daemon-reload 恢复 loaded，原意图保持，READY 与后继 Main 仍待。

原数据 inode、两代密文、23 份原记录及四个密钥操作保持，新夹具 Main disabled、正常停放。临时产物清理并核对候选可重建。补父项 #3、#12，冻结 **0/12**，外部延期仍仅原三项。

[正式解包与原 layout 停点](../../../../.management-close-20261116/core-rtc-hotplug-20261120/native-dpkg-control-resume-20261124/HANDOFF.md)

## 2026-11-24 签名保留重装的 dpkg 控制脚本发布中断

真实 Debian ARM64 dpkg 1.22.22 在独立小包数据库中复现候选 postinst 已发布而旧 Version 仍为 half-installed。进程中断后沿原小包和测试回执续至 iU、ii。Core `22e54511df` 先核对同 Root 原签名 intent 与精确续接回执，再接受此唯一错位，拒绝缺签名、篡改、其它状态及未知或反向错配控制。旧版同一回归失败，修复后 64 项 ARM64 单测通过；Git 重建的 ARM64 候选维护控制已核对，原数据归档字节保持。正式 Core 的此停点并入后续联合验收。原 `218:257` 完成记录和四网关归档再次冷读通过，独立 runner 与重复候选已清理，宿主清理段实增 197.58 MiB。

补父项 #3、#12。冻结 **0/12**，外部延期仍仅原三项。

[独立 dpkg 中断、候选与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/retained-layout-dpkg-interruption-20261124/HANDOFF.md)

## 2026-11-24 保留重装原签名意图的受控续配

Core `2cbb34996b` 的正式 ARM64 控制脚本修复沿原 `218:257` 和 `134c4a66-1da1-4e65-9453-1f9b4b1399a1`，只允许精确前序 deb 且完全相同的数据载荷、原 HMAC intent、未发布的 Main 布局。正式 preinst 追加签名续接回执，原 intent 字节保持，正式 dpkg 续配 ii，READY 和 configured HMAC 通过。63 项定向通过。实装 Main PID 3507 读回两代密文并写读同代 KURA2，回环 HTTPS 404。原数据 inode 和 25 份原凭据及回执保持，正常 disabled 停放。清理段宿主实增 589.89 MiB，正式包和原证据归档。

补父项 #1、#3、#12。跨 cohort 的 purge／恢复、签名续接额外中断窗口和其它原维护矩阵仍待。保留全部 12 项，冻结 **0/12**，仍限原三项外部延期。

[原签名意图、正式续配和只读证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/retained-layout-control-repair-20261124/HANDOFF.md)

## 2026-11-24 已发布代际的后继包原位升级和保留重装停点

Core `9de1c6201e` 接入发布 cohort 的明确前序清单核定、原启动和后继维护回执。正式 ARM64 Root `218:257` 以真实 dpkg 解包，正常关机后沿原维护 `1d184ade-6217-4481-9f3e-66d03d050939` 续配。READY HMAC 验证、三个启动器字节、25 份原凭据及回执与原数据 inode 保持。后继正式 Main PID 3103 实际读两代密文且生成并读回同代新密文。79 项 ARM64 定向通过，2 项跳过，233 个 JAR 未变化。

同 Root 正式保留移除 `134c4a66-1da1-4e65-9453-1f9b4b1399a1` 成功并记录两份发布和实装清单。重装在 layout 派发前被旧的局部 profile 校验拒绝，原签名 intent 和 postinst 摘要、两个原密文及 25 个文件均可核对。Core iF、Main not-found、正常停放。源码 `361457aa9a` 将恢复复用正式精确 profile 门禁，72 项 ARM64 定向测试及真实 13 个单元清单只读对照通过。原停点受控续接、完整保留重装与 purge 仍待。宿主清理段可用增 211.69 MiB。12 项保留，冻结 **0/12**，仅原三项外部延期。

[原号升级、保留移除与 iF 停点](../../../../.management-close-20261116/core-rtc-hotplug-20261120/published-cohort-successor-20261124/HANDOFF.md)

## 2026-11-24 OrbStack 运行凭据随正式换代发布并沿原号续办

Core `8ff7e6eaaf` 将已配对 LXC 的活动钥、ring 和代际回执副本纳入原换代事务，按固定 POSIX ACL 只授权 Main 读。ARM64/JDK 21 定向 99 过、2 跳过，233 个 JAR 字节一致。独立 Root `218:257` 在首装后、Main 首启前升到正式后继包。一次联合链路在 Root 持有的首个副本落盘后实际中断，原号 `fddba1f9-6fcf-4f8a-8125-089851681134` 跨密钥服务重启按原签名恢复，已落盘 inode 保持。正式 Main 无需手动同步副本，实际读旧密文并写、读新代 KURA2，正常 disabled 停放。旧 Root `207:257` 的原换代、软件令牌及重加密证据冷读一致。

补父项 #1、#3、#12。旧已发布 cohort 的受控升级、有关的清除重装，以及实际令牌运行期缺席或替换仍待验。全部 12 父项与原三外部延期保留，冻结 **0/12**。本轮清理宿主临时构建实增 423.31 MiB，保留新验收 VM 与原号证据。

[本轮正式包、同号续办和停放](../../../../.management-close-20261116/core-rtc-hotplug-20261120/container-generation-credentials-20261124/HANDOFF.md)

## 2026-11-24 PKCS#11 软件令牌跨代发布与快照重加密

Core `87328bbb6d` 将正式换代校验接入已审查的 LXC systemd 适配配对。ARM64 定向 81 项通过、2 项跳过，正式 deb 的 233 个运行时 JAR 与先前版本字节一致。原 ARM64 Root `207:257` 按已核对的原准备和备份验证发布新 keyring。首次启动接受后因 OrbStack 的运行凭据副本停在旧代被正式准入拒绝。停机用正式本地入口同步副本，保留原启动和发布回执后正常启动实际 Main，写新代快照并从同一软件令牌验签。

同 Root 正式重加密 `d487b019-0eb7-4890-922e-cf4de4c01d93` 成功。旧代快照 `1795525159966` 的原密文归档，40,953 字节 XML 原样恢复，结果仅用新代 active key 可读。重启后的合法 Main 读回旧代、新代及重加密快照，原 PIN 等值、同一令牌签名通过。原数据及 slot inode 保持，七份令牌文件中六份摘要不变，`token.object` 摘要变化的原因未归因。原始快照 `1795524804668` 在前轮验收时是 XML，PIN 字段为 Base64 编码，本轮才经正式入口转为整文件加密。

Main disabled，隔离 VM 正常停放，临时构建已清理。关闭缺口仍包括正式换代自动同步运行凭据及其中断恢复、运行期间令牌拔出/替换、其他 provider 和完整维护矩阵。补父项 #1、#3、#12，全部 12 父项保留，冻结 **0/12**，外部延期仅原三项。

[本轮原号、只读证据和停放](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-generation-rewrap-20261124/HANDOFF.md)

## 2026-11-24 PKCS#11 软件令牌保留重装与缺席恢复

沿既有 Debian ARM64 Root `207:257`，用当前正式 Core `0823d14779`、Deployment `2bdb66d` 完成新 PKCS#11 provider 场景。独立 SoftHSM2 令牌一次配置并以不可导出私钥验签。软件令牌停机移存后，原号 `5b4779f6-86a4-46bd-b6b2-469c6bfac251` 实际 remove、unpack、configure 并保存 READY。原数据 inode、七份令牌文件与原 XML 快照 `1795524804668` 保持。缺席时实际 OSGi provider 取钥报 SERVICE_UNAVAILABLE；迁回同一 inode 后正式 Main 从同一快照读取原 PIN 并再次验签。旧独立静态 Main 维护回执仍可读。

同发行的 97 项 Keystore 单测与 13 项集成测试沿用，一次实际联合验收完成，正式 provider JAR 配对。复用现成 VM，清理可重建缓存。Main disabled、正常停放。补父项 #1、#3、#12，运行期拔出/替换及跨代重加密仍待验。全部父项保留，冻结 **0/12**，外部延期仅原三项。

[本轮证据、冷读和停放](../../../../.management-close-20261116/core-rtc-hotplug-20261120/pkcs11-retained-software-token-20261124/HANDOFF.md)

## 2026-11-24 正式静态 Main 保留重装与 Deployment 提前断言

Deployment `2bdb66d` 在 vendor Main 仍为 not-found 时即可建立同 Root 的启动断言，覆盖 Core 解包后到 Deployment 配置结束的启动窗口。5 项 ARM64 Deployment 单测通过，Core `0823d14779` 的 65 项同版定向单测沿用。新隔离 Root `207:257` 的原移除号 `63edb403-9239-4d9d-b65c-d4db32a6c2ae` 从静态 Main 完成正式保留重装。Core READY 后仍由独立 Deployment 门禁拒绝启动，配置完成后门禁正常退役。原数据身份和摘要保持，Main 显式启动为 JDK 21 Equinox，HTTPS 实测，正常 disabled 停机。

前一独立 Root `217:257` 的 `bee7dc1d-75e8-42b6-9d1f-47d22c74b266` 仍保留只有 layout 意图、无成功凭证的原停点，只读核定实际断言与保留数据。用户批准的三台四网关测试 VM 已删除，正式归档、原回执及截图冷读一致，删除时实增 2.63 GiB。以上为独立证据，父项 #3、#12 补证，全部 12 父项继续保留，冻结 **0/12**，外部延期仍限原三项。

[正式包、原号、主进程及停机](../../../../.management-close-20261116/core-rtc-hotplug-20261120/deployment-early-main-assertion-20261124/HANDOFF.md) · [早期 layout 停点和清理](../../../../.management-close-20261116/core-rtc-hotplug-20261120/static-main-deployment-20261124/HANDOFF.md)

## 2026-11-24 两台正式 Agent 导入批量续期回执

复用同发行的 10 项中心定向单测和 Agent 107 项打包单测，运行一条隔离 Debian ARM64 全链。当前中心正式 deb、独立外部测试 CA、两位管理员和两个正式 Agent 同属批次 `3853039d-617d-4cd0-913a-1ae641424868`。两个真实本机入口分别可读各自原 v2 收据，按原 Root 从第 1 代到第 2 代，APPLIED 时保持 OFF。其后各显式开启，中心观测新证书和新会话，两个 `agent.status` 均 SUCCEEDED 且 Main 可用。正常 OFF 停机，冷读原批次、两代本机证据、中心子回执及任务。

本轮覆盖 Root 操作员的 UDS 和同址直连，GWT 联合导入及独立端口配置仍需保留。本轮无生产代码变更，已清理 304.14 MiB 的 APT 缓存及临时输入。原 7fd 当前 Docker 端点无法定位，41/16 与 disabled 仍是历史证据，应只读继续定位。真实机构和人员 CA 保管、全部发行维护及平台矩阵继续内部待办。父项 #2、#3、#7、#8、#9、#12 补证，冻结 **0/12**，外部延期仍为原三项。

[本轮交接、两个原号和只读证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/ca-native-pair-renewal-20261124/HANDOFF.md)

## 2026-11-24 中心侧批量续期及各网关原 v2 回执

Console `7b0884a` 将批量 CSR 续期绑定各现有网关的原证书指纹和代际。按原号双人批准，复用既有单证书回执、未决写和历史门禁，整批在同一 PostgreSQL 事务换代。最终 React `cd1e502` 分别显示原和回执代际。

10 项 ARM64 定向单测通过。一个隔离 ARM64 正式 deb 提取载荷联合场景完成 Chrome CSR、离线签回、两人批准、换代和实际 mTLS。原 `f84d487e-4726-427d-b920-69f7073681da` 为 APPLIED，两个 v2 回执经浏览器下载并与 PostgreSQL、原签回 PEM 和指纹一致；网关从 1 到 2，新证书收到 Welcome，旧证书为 FORBIDDEN。对另一个提案模拟一台网关原代际变化，`a8f37ce5-8b24-46b1-a021-8ef23cae21b0` 原号 REJECTED，整批回滚，另一网关无写入或子回执。最终包在同一 Root 仅 GET 原号重取真实截图。

父项 #2、#7、#8、#9、#12 补证。两台正式本机联合回执导入、真实组织多人保管与原发行维护矩阵仍待验，冻结 **0/12**。本轮临时资源已清理。

[交接、截图、v2 回执与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/ca-bulk-renewal-20261124/HANDOFF.md)

## 2026-11-24 批量公开 CSR 交接与原号签回

Console `3272255` 的批量交接固定 PKCS#10 原号、网关主体及公钥摘要。下载只含原公开 CSR 和清单，提交签回证书时按原列表、原主体和原公钥逐项核对。0031 将签发清单与原批量登记回执绑定，纳入已接通的保管人审批。原直接批量登记入口保留。

7 项定向 ARM64 单测通过。正式 deb 提取载荷用一次整链完成真实 Chrome CSR 整理、原 tar 下载、无网络独立测试 CA 签发、同号签回和双人批准，原 `06ca34b2-49f2-4663-b322-48063d1f02af` 为 APPLIED。两个新测试身份收到真实 mTLS Welcome，浏览器材料、外部签发输入与数据库的原清单摘要一致。中心未读取设备或 CA 私钥。已保留原号、实际截图及制品，临时容器与可重建输出已清理。

父项 #2、#7、#8、#9、#12 补证。真实跨人实体保管、批量续期和完整原发行矩阵待办，冻结 **0/12**，外部延期仍三项。

[交接、两张截图、正式制品及冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/ca-csr-signing-handoff-20261124/HANDOFF.md)

## 2026-11-24 外部签发证书的原号批量登记

Console `2d71dbb` 以当前生效的 mTLS 验证器、CA 代际和保管策略接收 2–32 份公开签回证书。单个保管人投票后无登记，两人按原编号批准后整批写入。唯一约束冲突回滚包括前缀网关、审计和事件在内的整个批次，并保留原号拒绝回执。

16 项 ARM64 定向单测通过。正式 ARM64 deb 提取载荷通过真实 Chrome 双管理员、受限 PostgreSQL 0030 和两台 mTLS 客户端的单条全链。原 `f926ca6c-cf68-4a4c-894c-60c11a16e33e` 为 APPLIED，冲突批次 `0e9dd7be-400b-48a0-accc-a29d1e5a219b` 为 REJECTED，各一条批次决定审计。进程 UID 65534、有效能力为零，无法读取独立试验签发和设备私钥。真实截图、原号、代码来源和 ARM64 deb 已保留。

父项 #2、#7、#8、#9、#12 获增量证据。真实多人实体保管、批量 CSR 整理与续期仍待验，其他 12 项合同保留，冻结 **0/12**。已清理本轮临时容器和可重建输出，原三现场继续运行。

[交接、真实 Chrome 截图、制品及冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/ca-bulk-enrollment-20261124/HANDOFF.md)

## 2026-11-24 CA 保管名单与策略管理

Console `de0b25c` 用迁移 0029 管理租户内的保管名单和门槛。现行成员通过原提案审批，达到原门槛才原子发布新版本。旧策略下未执行的 CA 激活提案失效，已 APPLIED 的原号继续可读。React 源 `afef74e` 展示名单、审批和原号查询；响应暂未确认时保留原编号。

ARM64 13 项单测通过。一个隔离 PostgreSQL／HTTPS／mTLS 整链中，现行两人发布新的三人策略，随后三位名单内成员批准 CA 联合切换。原号 APPLIED 及旧连接断开已当场核验。原探针误用了切换后的服务端信任锚；修正后用同 Root 的 ARM64 deb 载荷重启读取原号并验证新证书 Welcome、旧证书被拒。原策略发布和原 TLS 请求分别仅一条对应审计。最终制品和真实 Chrome 原提案截图可冷读。

已清理本轮专用构建、PG 和可重建输出，原三现场仍运行。父项 #2、#7、#8、#12 获增量证据；跨人实体保管和批量流程待办。冻结 **0/12**，外部延期仅原三项。

[交接、制品与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/ca-custodian-policy-20261124/HANDOFF.md)

## 2026-11-24 CA 激活持锁与原审批证明

Console `25c2239` 在正式 CA 联合切换期间持 PostgreSQL 提案、审批、账号和策略锁。新 v2 意图归档原租户、门槛和批准者，既有 v1 与 HTTP 回执延续原合同。11 项 ARM64 单测和两项真实 PostgreSQL／HTTPS／mTLS 验证通过。并发策略写入和禁用审批人等待事务，原号意图、数据库两份审批和原回执一致。Linux ARM64 release 可冷读。补父项 #2、#12，冻结 **0/12**。

[正式源码、回执及真实整链](../../../../.management-close-20261116/core-rtc-hotplug-20261120/ca-quorum-publication-20261124/HANDOFF.md)

## 2026-11-24 已初始化六组件保留重装跨关机续配

原 ARM64 Root `215:257` 的正式 Main 创建独立 PKCS12。当前六组件实际移除，Agent 和四附加包经 purge，Core 沿原签名围栏保留数据。Core 与四附加包解包后正常停机。新 boot 同 Root 核对四个围栏对象，先配 Core 和四附加包，再沿原 Agent 号重装。六包 installed，dpkg audit 清洁。原数据 inode、四份 provider 文件、三份快照和原三授权保持，正式 Main 冷启从原库验签，Agent OFF / UNBOUND。56 项 Core/Deployment ARM64 单测通过，Agent 引用同版 107 项。补父项 #1、#3、#9、#12，冻结 **0/12**。

[六组件、原围栏和实际 provider](../../../../.management-close-20261116/core-rtc-hotplug-20261120/six-cohort-retained-peer-20261124/HANDOFF.md)

## 2026-11-24 未绑定网关原授权随 Agent 清除和重装保留

Agent `e473e02` 提供未绑定且有正式本机 peer 的保留移除准入。107 项 ARM64 单元测试通过。原 Root `215:257` 先实际升级后继 Agent，原 Core/Networking 回执保持。使用同一新归档完成一次 remove、purge、解包和原号续配。58 个受保护路径，原号五份阶段回执同意图绑定，最终 REINSTALLED。三份授权 READY，Main 与 Agent 显式启动后仍 OFF / UNBOUND，六包 installed，原 Root 正常停放。补父项 #3、#9、#12，冻结 **0/12**。

[同 Root 合并验收、制品和冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/unbound-peer-retained-removal-20261124/HANDOFF.md)

## 2026-11-24 Docker 启动器首装 HTTPS 凭据中断恢复

Docker `766590c` 将未发布的 keytool 输出放在原卷 Root 私有目录，启动器在既有锁下将文件单次改名发布。旧版 ARM64 回归复现中断后的拒绝，修复版 30 项通过。JDK 21、Maven 3.10.2 正式 ARM64 镜像使用当前 Core `0823d14779`、三个附加 deb 和四份 YOFC DP。隔离 Root `39:9800421` 实际首装和移除后的同卷重部署，四个业务 bundle ACTIVE，后继正式 Main 的 HTTPS 登录入口返回 200，11 个保护对象指纹一致，容器与原卷正常停放。补父项 #3 和 #12，冻结 **0/12**。

[交接、正式镜像和停机证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/docker-tls-bootstrap-recovery-20261124/HANDOFF.md)

## 2026-11-24 未绑定且 OFF 网关的六组件联合维护

Agent `6c1977c` 支持保留已发布的原远程开关授权。88 项 ARM64 单元测试通过。独立 ARM64 Root `215:257` 六组件首装通过，随后沿同一维护号 `72db3290-afa5-49c6-8974-417375394adc` 实装 Core `0823d14779` 与 Networking `83f237e-2`。验收脚本修正准备回执的字段假设后只读确认原意图，续办尚未开始的包操作。终态 APPLIED，原配对、快照、AES 凭据与 OFF 决策保持。正式 Main/Agent 显式启动均为 NoNewPrivs 1，实载的 8 个 ACTIVE bundle 与正式包核对，Agent 保持 OFF / UNBOUND。两服务 disabled 并正常停放。父项 #3、#9、#12 补充实装证据，其余边界沿原合同，冻结 **0/12**。

[交接与制品、回执和停放证据](../../../../.management-close-20261116/core-rtc-hotplug-20261120/unbound-switch-companion-20261124/HANDOFF.md)

## 2026-11-24 当前 Core 在 ARM64 上的完整 Core/OSGi 与发行包核对

Core `0823d14779` 从 Git 导出，在隔离 Debian ARM64、JDK 21.0.12.1、Maven 3.10.2 下以普通用户离线执行 `-Posgi-it verify`。82 个模块成功，259 份 XML 与 Maven 输出均为 2173 项通过，含 68 项真实 Equinox，失败、错误和跳过均为零。

实际 Equinox JVM 7368 的 3449 条打开记录覆盖全部 69 份暂存 bundle，配置与密钥库 bundle 同本轮模块产物逐字节一致。正式 ARM64 deb 中 41 个 Core 插件的 1210 个 class 全部一致，其他归档差异仅有 Bundle-Version 时间限定符，另外 176 个第三方插件与两个只读 Maven 缓存逐项相同。离线恢复工具同一组 84 项用例另用正式包内四个依赖 JAR 验证，重建工具的 14 个 class 和全部其他归档条目一致。

旧 Chrony 及组件回执沿原交接。当前 OrbStack 查不到原 7fd，Docker Desktop 连接不可用，旧归档仍记录最后正常停放的 41 输入、16 回执。本轮未切换引擎。

已回收本轮构建器的 0.95 GiB 可写层。宿主清理当时可用实增 1076 KiB，后台回收后的复测相对清理前实增 980.48 MiB，整轮可用空间净减 3744 KiB。历史 Core target 下 116 个 deb 目录计量约 22.13 GiB，未发现逐字节相同的归档。 Chrony 实际正向校时、当前完整六组件矩阵及原有其余父项继续内部待办。冻结 **0/12**，外部延期仅原三项。 [交接与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/current-core-osgi-0823d14-20261124/HANDOFF.md)

## 2026-11-24 正式 Main 的 Chrony 启动、热重启与回环源切换

97 项 ARM64 单元测试通过。复用原隔离 Root `214:257` 和已安装的正式 Core `0823d14779`，同 Root 旧 STOP 回执先行核对。

同一正式 Main PID 712 先发布回环源 A，再启动 Chrony。实际 chronyd PID 1488 收到 127.0.0.2 的有效回复。配置发布为源 B 后，实际 daemon 单次热重启至 PID 1909，读回 127.0.0.3 的有效回复。两个进程均带 `-x` 且实际权限集没有 CAP_SYS_TIME。typed STOP 结束 daemon，随后经原配置入口恢复配置字节，试验用启动选项也已复原。

原 STOP 回执保持逐字节一致。五笔新操作全部 APPLIED，actor 与 caller 冷读一致，无 pending。Main 和 Chrony disabled，独立夹具正常停放，试验中生成的 Chrony drift 文件和配置原件保留。Root `213:257` 的 UNKNOWN 继续封存。

工作区清理 2164 KiB，宿主清理时实增 2152 KiB，夹具另清 8 KiB；整轮宿主可用净减 4872 KiB。 实际正向校时、其他平台与整套维护矩阵继续待验。冻结 **0/12**，外部延期仅原三项。 [交接与核验](../../../../.management-close-20261116/core-rtc-hotplug-20261120/chrony-active-source-20261124/HANDOFF.md)

## 2026-11-24 正式 Main 的 Chrony 授权与 Core 清除重装

Core `0823d14779` 将只针对时钟代理的 NoNewPrivileges 配置交给正式 deb 管理。Chrony 准备服务操作前核对 PID 1 有效属性，Polkit 规则内容及授权范围保持。ARM64 157 项单元测试通过，39 个现有成员及一个新配置与实装逐项核对，233 个运行时 JAR 字节一致。

新独立 ARM64 LXC Root `214:257` 从干净环境首装。正式时钟代理实际 NoNewPrivs 1，五组 capability 仅 CAP_SYS_TIME。PIDFD 查询证实 Polkit 允许停止 Chrony，拒绝停止 named。正式 Main PID 10927 只派发一次 STOP，原号 `5bb0660e-b1a6-41bc-ad1e-c3dfc686785f` 为 APPLIED / CHRONY_STOPPED，发送方无 pending，Chrony 启动时间戳始终为 0。

同一 Root 实际 remove 和 purge，deb 所有的配置和 Polkit 规则消失，时钟意图及回执仍在。原 deb 重新解包后停在 unpacked 检查点，再正常 configure，原编号和 namespace、actor 文件字节及 inode、发送方两份记录、授权配置均重新核对。原 Root `213:257` 的 UNKNOWN 只读取既有证据，现场始终停放。新现场 Main disabled 且正常停放。

工作区清理 210.66 MiB，宿主清理时实增 210.65 MiB，夹具另清 256.79 MiB。保留新夹具和正式包后，宿主可用本轮净减 1.13 GiB。 Chrony 启动、step、配置热重启，以及全量组件维护与真实 modem 仍属原矩阵。冻结 **0/12**，外部延期仅原三项。 [交接与只读核验](../../../../.management-close-20261116/core-rtc-hotplug-20261120/chrony-service-authority-20261124/HANDOFF.md)

## 2026-11-24 Chrony 与 modem 准入和时钟代理内核约束

Core `91cbb30eef` 将 Chrony 和 modem 的 systemd 适配核对收口至既有准确路径、内容和 LXC 校验。ARM64 143 项通过。正式包在原隔离 Root `213:257` 升级后，正式 Main 的 modem readiness 通过。实际 NetworkManager D-Bus 与 daemon 配对后，以 `NOT_A_MODEM_DEVICE` 拒绝 veth，未生成写入意图。ModemManager 的发行单元按 `ConditionVirtualization=!container` 保持停用。

Core `8dbf60c0ce` 为四个时钟服务在进程入口设置 NoNewPrivs。ARM64 154 项通过。原 Root 同 boot 续升，实际 clock actor 以 UID 993、内核 NoNewPrivs 1、五组 capability 均仅 CAP_SYS_TIME 运行。两版实装分别核对 42 和 9 个更新成员，233 个运行时 JAR 字节相同。

正式 Main 的 Chrony STOP 仅派发一次，原号 `00658861-c2df-49eb-8a71-171f3c22b670` 已有 prepare、提交意图和发送标记，终态缺失，按 UNKNOWN 保留。独立 pkcheck 返回未授权。Polkit 按 systemd 单元属性核对 NoNewPrivileges，当前 LXC 适配置为 no。内核进程标志已恢复，授权链修复仍待验证。Chrony 一直 inactive，启动时间戳为 0。原重启、BIND 和 DHCP 回执保持。Main disabled，原 Root 正常停放。

工作区清理 418.70 MiB，宿主清理时实增 418.52 MiB，夹具另清重复包和探针 391.44 MiB。保留两份正式包后，宿主本轮可用净减 401.80 MiB。 继续保留真实 modem reset、Chrony 授权和完整安装维护矩阵。冻结 **0/12**，外部延期仅原三项。 [交接与只读核验](../../../../.management-close-20261116/core-rtc-hotplug-20261120/native-chrony-modem-pairing-20261124/HANDOFF.md)

## 2026-11-24 正式 Main 的 DHCP 租约与 BIND 转发及回退

72 项 ARM64 单元测试通过。保留已安装 Core `ff1364d6e4` 与 Networking `83f237e`，直接复用独立 Root `213:257`，本轮沿原包和隔离围栏验证。

同一正式 Main 内的 OSGi 探针经生产 typed broker 发布 BIND LAN 配置和专用 DHCP。两个网络 namespace 由专用 veth 连接，真实客户端收到 DHCPACK、租约 198.51.100.104、网关与 DNS 198.51.100.1，并用 DHCP 提供的 DNS 地址经 BIND 转发读回测试答复。named 仅对测试 LAN 监听。两份配置随后恢复到原字节，恢复 stock named active 和 DHCP inactive。五笔新操作按各自原号配对读回并确认交付。旧 DHCP、重启回执均保持，Main disabled 并正常停放。

工作区清理 1588 KiB，宿主清理时实增 1564 KiB，夹具另清探针重复件 16 KiB。整轮宿主可用净减 28972 KiB。 完整网络矩阵和生产调用方验证继续内部待办，接口验收范围为正式 Main 到生产 broker 和服务。冻结 **0/12**，外部延期仍仅原三项。 [实装与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/native-bind-dhcp-lan-20261124/HANDOFF.md)

## 2026-11-24 正式 Main 的 BIND 状态与专用 DHCP 生命周期

Core `ff1364d6e4` 为 BIND 接入精确的已核验 LXC 适配及原 Debian 包核对，专用 DHCP 单元用固定只读挂载向 dnsmasq 提供配置，保留 NoNewPrivs 与原账号。96 项 ARM64 单元测试通过。

在原独立 ARM64 Root `213:257` 标准升级 Core 并首装 Networking `83f237e`。同一正式 Main 读回 BIND active 且当次 named 未重启，实际经 typed broker 在独立测试接口启用 DHCP，校验 daemon 装载的只读配置与受保护源逐字节相同，再停用。两笔操作同 Root 各自原号完成配对读回和交付确认，停放后冷读验证两代回执。原重启回执、安装状态与数据 inode 保持，Main disabled；另一 Root `212:257` 的 UNKNOWN 保持停机封存。 工作区清理 209.61 MiB，宿主清理时实增 209.59 MiB，夹具另清重复发行包 204.69 MiB。保留正式包后，宿主本轮可用净减 222.18 MiB。BIND 带写入的业务路径、DHCP 客户端互通及完整网络和组件维护矩阵仍属内部待验。冻结 **0/12**，外部延期仅原三项。 [证据与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/native-bind-dhcp-projection-20261124/HANDOFF.md)

## 2026-11-24 typed broker 共用启动和单元配对

Core `e119ff5794` 为十个 worker 保留内核 NoNewPrivs，统一校验已核验的 LXC 适配，配对和角色范围保持。110 项 ARM64 定向测试通过。后继正式包在原 ARM64 Root `213:257` 标准升级，77 项更新成员实装验同，233 个 JDK 21 运行时 JAR 字节一致。

同一正式 JVM 验过所有权标记、回环 IPv4 ICMP 和只读日志导出。所有权代理内核 NoNewPrivs 1、capability 全零。原重启意图、actor 终态、本地完成回执及 data inode 保持，dpkg 审计为空。原 Root 正常停放，测试探针移除。工作区清理 209.79 MiB，宿主当时增加 209.77 MiB，夹具另清 195.71 MiB，保留正式包后本轮宿主可用净减 199.02 MiB。冻结 **0/12**，外部延期仅原三项。[实装与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/broker-common-pairing-20261124/HANDOFF.md)

## 2026-11-24 正式重启持久回执及跨 boot 结算

原隔离 Root `212:257` 的正式 OSGi 调用触发系统重启，关机中断留下原号 `fd4fe58c-095f-489a-92f9-3156191edafc` 的意图与 pending，终态缺失按 UNKNOWN 封存。Core `806ad2e97a` 以可控的 systemd 停止顺序保护在途回执，ARM64 定向 74 项通过。后继 40 个关联包成员重新配对，233 个运行时 JAR 字节保持。

新独立 ARM64 LXC Root `213:257` 正式 Main 单次提交 `a643ae0b-a395-428b-954a-2fc79e6ef6ff`，实际重启后首个新 boot 读回原号 ACCEPTED/MANAGER_ACCEPTED。随后在同 Root 正常启动，由正式 Main 核定同号、落盘本地完成回执并清除 pending。原 actor 回执的字节与 inode 保持，操作目录只有此笔。两 Root 均正常停放。工作区清理 208.15 MiB，宿主当时实增 208.14 MiB，正向夹具另清 151.84 MiB；保留正式包和夹具后，本轮宿主可用净减 1.05 GiB。冻结 **0/12**，外部延期仅原三项。[证据与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/reboot-systemd-accepted-20261124/HANDOFF.md)

## 2026-11-24 正式重启代理启动与 Networking 配对

Core `2140aa546a` 的正式单元在进程启动时设置内核 NoNewPrivs，并与已配置 Networking 的受审 vendor drop-in 精确配对。73 项 ARM64 定向单测通过。后继包同步了九组 broker 辅助代码与清单，233 个运行时 JAR 字节保持。

原隔离 ARM64 Root `212:257` 当前 boot 内完成 Core 后继升级、Networking 首装和合并验证。正式 Root actor 实际 NoNewPrivs 1、能力全零，继承原监听 FD；正式 Main JVM 从只读挂载视图配对，同 UID 独立进程连接后被拒。原重启 namespace、密钥和授权保留；出厂快照字节和权限保持，inode 变化。无新操作，Main disabled，现场正常停放。清理工作区 208.72 MiB，宿主当时实增 208.71 MiB，夹具另清重复包 204.68 MiB。保留正式包，宿主本轮可用净减 214.59 MiB。冻结 **0/12**，外部延期仅原三项。[全链证据与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/reboot-projection-20261124/HANDOFF.md)

## 2026-11-24 时钟与重启代理的 systemd 配对

Core `8dc92abf7f` 将时钟和重启代理的容器兼容入口限定于已核验的运行时路径、Root 保护、完整摘要和 LXC 环境。ARM64 定向测试 79 项通过；本轮原生合同合计 ARM64/JDK 21 通过 1265 项，另补 7 个 Node 合同。12 个独立 systemd 或宿主场景其他入口单列。

独立 ARM64 Root `212:257` 正式 Core 首装通过，两个 socket active。实际策略核对已装代码、时钟 actor 副本及有效单元通过，未登记类型覆盖使两边均拒绝，撤回后配对恢复。原适配文件摘要一致，操作目录为空，Main disabled，夹具正常停放。233 个 JDK 21 运行时 JAR 与上版逐个相同。工作区清理 698.33 MiB，宿主当时实增 698.30 MiB，夹具另清 151.84 MiB；本轮保留正式包与夹具，宿主可用净减 1.03 GiB。冻结 **0/12**，外部延期仅原三项。[证据与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/core-native-current-contracts-20261124/HANDOFF.md)

## 2026-11-24 正式 Main 的 NoNewPrivs 和写租约

Core `898e4565fa` 在共同启动入口于凭据和写租约请求之前设置 Linux NoNewPrivs。Root 密钥服务校验非 root 申请者内核标志及原进程身份。ARM64 定向单测 99 项通过。正式包按源码更新两个 Python 入口和校验清单，233 个 JDK 21 运行时 JAR 字节一致。

独立 ARM64 Root `211:257` 通过 Agent-first 六包首装和合并启动验证。正式 JVM 与 agent 均实测 NoNewPrivs 1，JVM FD 9 与原 boot 的 Root 写租约和锁 inode 相符，回环 HTTPS 302，密钥指纹保持。三个授权在正常停放后同号只读为 READY，远程 OFF、未绑定。工作区清理 208.09 MiB，清理时宿主可用实增 208.08 MiB，隔离夹具缓存另清理 151.84 MiB。保留正式制品与新夹具，本轮宿主可用净减 1.23 GiB。冻结闭环 **0/12**，外部延期仅原三项。[全链证据与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/core-main-no-new-privs-20261124/HANDOFF.md)

## 2026-11-24 Core 密钥服务的 systemd 配对

Core `0737f63e38` 把密钥服务覆盖检查约束到正式单元和准确的 LXC 适配，Agent 存在不再放行同类型、层级和单元覆盖。97 项 ARM64 定向测试通过，前两项基线失败修复。正式制品只改变两份策略、校验清单和必要控制脚本，233 个 JDK 21 运行时 JAR 与基线一致。

独立 ARM64 Root `208:257` 先安装 Agent 后首装六包成功。正式 Main 和 agent 启动，Root 密钥状态可读，回环 HTTPS 302，原密钥指纹保持。原三授权在停机后均 READY，远程 OFF、未绑定，密钥操作表为空。Main 与 agent disabled，夹具正常停放。OrbStack Main 仍实际 NNP 0，Agent NNP 1。宿主实增 612.87 MiB，夹具缓存少 151.84 MiB。冻结闭环 **0/12**，外部延期仅原三项。[实装、包配对与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/core-unit-admission-20261124/HANDOFF.md)

## 2026-11-24 Deployment 门禁交接、原号续配与六组件 purge

Deployment `1642074` 用可核对的 systemd 启动断言阻止 Main，同时保留真实启用状态。旧掩码迁移绑定原 Root、transition 和锚点。Core `93bba1d8c4` 修复保留静态 Main 的属性比较并只承认精确的维护断言。ARM64 Deployment 4 项、Core 50 项单测通过。本场继续用已解包的 Core `f9cebce8af`，只引入后继 Deployment 制品。

独立 ARM64 Root `209:257` 沿 `c26d7bfa-5505-4c10-9442-1676c49f1432` 从 PREPARED 续配，原目录交接回执和历史相同。Core 解除围栏后 Deployment 断言仍实测拒绝 Main 启动。随后四个 addon 配置成功，六包 installed，Main disabled，dpkg 审计为空。原 `data/` inode、provider 文件和快照保持，正式 Main PID 3701 使用同一原 PKCS12 签名验签。测试夹具六包一次 purge，应用目录清除，原历史与交接回执保持，新 purge 围栏保留，网关正常停放。宿主实增 420 KiB，夹具清除先前计量 373224 KiB 的 Core 安装树。冻结闭环 **0/12**，外部延期仍原三项。[全链证据与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/deployment-assertion-resume-20261124/HANDOFF.md)

## 2026-11-24 Core 保留重装原 provider 数据与联合维护卡点

Core `f9cebce8af` 使移除签名围栏保留原 `data/` 目录，保留重装在同一文件系统原子交换，沿原号恢复。ARM64 定向 41 项通过。扩展 77 项有两项既有 systemd drop-in 合同失败，前一提交复现同名两项。

独立 ARM64 Root `209:257` 六组件首装、正式 Main 创建业务夹具 PKCS12 并验签、Core 与四个 addon 移除通过。原维护 `c26d7bfa-5505-4c10-9442-1676c49f1432` 已签原目录交接，`data/` inode 及四份 provider 文件的完整指纹保持，三份快照的摘要和主要元数据保持。联合重装停在 Core PREPARED，Deployment preinst 的临时掩码与 Core 保留的 disabled 状态冲突，Core half-configured，四个 addon unpacked，无 READY 或终态历史。原号、原 Deployment 门禁及数据完整，夹具正常停放。本场后续续配、验签和 purge 见本页首项。宿主实增 3.87 MiB，夹具 APT 缓存少 151.84 MiB。冻结闭环 **0/12**，外部延期仍仅原三项。[制品、现场及冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/core-retained-provider-20261124/HANDOFF.md)

## 2026-11-24 已绑定网关联合升级合并验收

独立 ARM64 Root `206:257` 干净首装六组件，完成正式绑定与 mTLS。Core `3db1687127` 包含 `fd67e48f5c` 及原目录交接修复，agent 为 `0227dc9937`。显式 OFF 后，同一 Root 和维护 `0ce55235-7cf3-4ab8-833e-126bc3f4283c` 完成 Core 与 Networking 联合换版，原号 `APPLIED`、无 pending。签名原目录交接通过，`data/` inode 和登记子树元数据保持。原四份授权 READY，原加密 SQLite 及非空 WAL 经正式检查器认证。

显式启动 Main 和 agent 后，中心用同一证书建立新会话，原配置任务 `0f87a2db-1f21-4ed1-ae14-61d421c43dfd` 同号 `SUCCEEDED`，数据库只有原一条派发。远程切回 OFF，两个服务及隔离中心正常停放。旧 `205:257` 原 UNKNOWN 封存。宿主实际可用增 241.76 MiB，独立网关减少 356.53 MiB 的可重建缓存和暂存重复件。第 3、9、12 项补证据，冻结闭环 **0/12**，外部延期仍仅原三项。[验收、制品与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/companion-bound-fixed-20261124/HANDOFF.md)

## 2026-11-24 已绑定联合维护实装与 Core 原目录交接修复

独立 ARM64 Root `205:257` 六包首次安装、真实绑定、mTLS 和一笔已认证配置任务通过。维护 `2fb3356c-4f2f-418c-af8d-385902cc12f0` 以正式检查器认证原 SQLite 与 WAL，两个后继包已配置。完成入口拒绝，因为旧 Core 从恢复副本重建了 `data/` 中 16 个 inode，全部内容和其余 65 项一致。原号 UNKNOWN、无 source result、无当前指针。原任务一次成功，现场和独立中心正常停放。

Core `91975c537d` 增加同物理路径的原目录原子交换和签名交接，Agent `0227dc9` 校验入站支持并只接受证明所列的 `data/` ctime。26 项 Core 单测、87 项 Agent 回归通过，最终又核对 9 项联合维护单测。修复正式包的后续合并验收见本页首项。父项闭环 **0/12**，外部延期保持原三项。[实装差异与修复交接](../../../../.management-close-20261116/core-rtc-hotplug-20261120/companion-bound-full-chain-20261124/HANDOFF.md)。

## 2026-11-24 已绑定网关的后继联合维护实现

Agent `109741da9c` 的 Core 与 Networking 联合升级加入原首代绑定和材料授权保留。复用已装检查器对原加密 SQLite/WAL 副本认证，固定既有证书、授权、OFF 与未决任务。已提交的来源链与同一份持久维护意图约束当前 Main 指纹。ARM64 128 项包装单测通过，含来源指针已发布时中断和原号续办。测试按用户要求合并，实装登记与业务保全纳入下一次整链。现有现场保持停放，测试容器退出时清理。第 3、9、12 项新增实现和单测证据，冻结闭环 **0/12**，外部延期维持原三项。[实现交接与单测](../../../../.management-close-20261116/core-rtc-hotplug-20261120/companion-retained-enrollment-20261124/HANDOFF.md)。

## 2026-11-24 当前配对下 Core 与 Networking 后继联合升级

Agent `48f7310f3f` 补齐无额外能力的受审 Networking drop-in 后继升级。允许 Core unit 字节相同，两个 Debian 版本仍分别递增，继续核对原 Root、boot、归档、脚本、loader、授权与能力范围。43 项 ARM64 单元测试通过，覆盖连续代次、拒绝与部分发布续接。按用户调整，单项路径通过单测覆盖，实际发行做一次合并全链。

独立 ARM64 Root `210:257` 完成六包首装、原配对、Core 与 Networking 本地候选 `-1 → -2` 联合换版、原号 `APPLIED` 与 Main/agent 启停。两份候选仅 Debian 修订变化，载荷和维护脚本保持。原配对 READY/OFF、原快照与原 AES 保持。正式 Main 实载 8 个所选 bundle。新夹具正常停放，宿主可用增 261.60 MiB。第 3、9、12 项继续补充证据，冻结闭环 **0/12**，外部延期维持原三项。[合并链、停放与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/six-companion-current-update-20261124/HANDOFF.md)。

## 2026-11-24 当前六组件 Networking 移除、purge 与配置中断

独立 ARM64 Root `204:257` 用修复后的 agent `bd6b3d0`、Core `fd67e48f5c` 和四个 addon 完成首次 APT。正式 Main 实载 8 个 bundle。已有本地配对下，Networking 实际 `remove → purge → unpack` 后原回执 `APPLIED`、当前 `REFUSED`、远程 OFF，正式 agent 启动被拒绝。终止同一注册锁的 postinst 等待者，dpkg 进入 `half-configured`。沿同一 Root 一次 `dpkg --configure`，正式 drop-in 恢复，原配对号重新 `READY`。普通快照、业务标记、原回执和选定元数据保持，Core AES 从 purge 前开始核对。再次实际加载的 8 个 JAR 与正式包逐项一致。agent UID 499、五组 capabilities 全零、NNP 1。两服务与新实例正常停放。夹具可重建缓存减少 151.84 MiB，宿主同期波动 −464 KiB。

第 3、9、12 项各补子场景证据，冻结闭环 **0/12**。外部延期仍仅原三项。[实装交接与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/six-networking-purge-20261124/HANDOFF.md)。

## 2026-11-24 当前 ARM64 六组件配对与 Wires 分阶段续接

独立 Root `203:257` 首次 APT 安装六组件通过。修复 agent 提前清空 `DropInPaths` 导致 Networking 合法 drop-in 校验失败的缺陷，agent 本地 `bd6b3d007f`，ARM64 定向 29 项通过。同 Root agent 在原号下从 `unpacked`、运行时 mask、`UNKNOWN` 续配到 `APPLIED`，留存原初始化。原配对号确认 `NOT_FOUND` 后获 `READY`、远程 OFF。正式 Main 两次实载 8 个 Equinox bundle，续配后的实装 JAR 与相应正式 deb 逐项字节一致。OrbStack 实测 UID 999、`CAP_NET_BIND_SERVICE`、`NoNewPrivs=0`。

停机将 Wires `4f13cf1 → 277954b` 分两阶段续接至已配置，原快照、组件注册顺序及 agent 指针保持。两服务正常停止，新夹具已停放。按轮清理可重建副本 46.04 MiB，宿主可用实测增 46.03 MiB。第 3、9、12 项补充子场景证据，冻结闭环 **0/12**。完整升级、移除、purge 与其余中断组合继续内部待办。原三项外部延期不变。[现场与冷读](../../../../.management-close-20261116/core-rtc-hotplug-20261120/six-current-native-20261124/HANDOFF.md)。

## 2026-11-24 ZCode 审查后的实际修复与父项重核

正式 CA 激活接入独立管理员 quorum，审批绑定原编号、CA 代次、当前代与待发布版本。隔离真实 HTTPS、mTLS、PostgreSQL 定向测试通过。跨格式快照冷读恢复，ARM64 agent 重建归档与四现场的 18 个已装资产逐项相同，原 deb 档案摘要保留。

新建三台 OrbStack 和一台 Parallels 空白快照副本。Core fd67e48f5c 与 agent 393051e 四台首装一次通过，核定凭据探测脚本实装摘要、空 dpkg audit、四枚 leaf pin、四份原绑定及 4/4 心跳与 Kura 可用。中心首个测试提交被单证书约束拒绝；另起空卷初始化得到 APPLIED。发现浏览器 Origin 主机名大小写导致登录 403，修复后沿原卷读回原回执，四机自动重连，Chrome 登录 200，四张真实截图与认证 API 记录已替换旧附件。新现场正常停放，历史现场按原状态保留。清理可重建产物 1.32 GiB，宿主实测可用增量 1.26 GiB。

逐项核定保留原 12 项，冻结闭环 **0/12**，外部延期仅原三项。11 月 22 日的 12/12 关闭声明以本次复核为准。见 [父项证据与缺项](parent-status-review-20261124.md)、[操作手册与截图](../../e2e-deployment-guide-20261122.md#第十阶段2026-11-24-审查后四网关复验) 和 [本轮冷读与现场交接](../../../../.management-close-20261116/core-rtc-hotplug-20261120/review-fixes-20261124/HANDOFF.md)。


## 2026-11-23 E2E 全链部署（Docker console + OrbStack 网关）

管理中心 Docker 容器（console deb + PostgreSQL 16 + React UI）+ 3 台 OrbStack Linux machine 网关（kura-core + agent deb）。Console HTTPS (8443) + gRPC (9443) 运行正常。3 台网关注册到 console API 成功（含 identity bundle 签发和下载）。3 台网关 kura-core + agent 全部 ii，agent 服务 active。

发现并修复 4 处 LXC adapter 兼容性 bug（OrbStack 全局 service.d drop-in 触发安全检查拒绝），涉及 kura preinst、clock_broker、reboot_broker 和 agent runtime_setup.py。

OrbStack LXC 环境限制：systemd LoadCredential 不可用导致 kura.service ExecStartPre 失败，enrollment 流程依赖 kura.service 首次启动因此无法完成。在物理网关或完整 VM 上可正常工作。

操作手册和部署指南见 docs/e2e-deployment-guide-20261122.md（a7d3114）。
## 2026-11-22 快照导入跨格式转换核定与实装

本轮核定并实装普通快照导入的跨格式合同：发布文件必须与普通目录当前格式一致；差异方向不再拒绝而是在发布内转换（plain→aes 用当前代密钥按 Main 写路径加密、aes→plain 解密），XML 文档内容永不改写，legacy 表示仍由正式 Main 加载时转换。转换在意图落盘前以内存完成，失败留下干净拒绝（SNAPSHOT_CONVERSION_REFUSED：摘要不符、按计划 passwordPolicy 解码失败、输出超过 32 MiB、工具失败）。意图/就绪/回执新增 publishedSha256/publishedSize/publishedMode，指纹用发布值；计划核对与回执血缘继续用源 snapshotSha256。

Core `b66ee2b13c`（台账 HEAD `5c07618f77` 含测试追加）：正式 ARM64 deb `6.0.0~git20261122195734.b66ee2b-1`，217 个插件路径配对（41 个仅 Bundle-Version 时间限定符、176 个逐字节相同），verified assets 与资源树逐字节一致。Java 84/84（新增 convert 双向、策略拒绝与 25×1MiB 超大拒绝）、ARM64 Python 80/80 通过。agent `3880841dd1`：正式 deb `0.1.0~cohort20261122122144.3880841-1`，fixed_main_health 的 challenge 与 report 交叉核对改用 publishedSha256（无转换时回退源摘要），受保护 outcome 增至第 10 字段；受保护 Main 的普通装载准入（admitNormalLoad）绑定 Main 实际读取的工件摘要，CM_APPLIED、启动回执、写释放决定与健康回执的血缘摘要链保持源值。

独立 ARM64 现场实测：A（plain 暂存 + aes 策略）转换发布 1026→1409 字节，同 Root 受保护 Main 从已发布加密文件 NORMAL_BOOT_ADMITTED，配对健康 selectedChecksVerified=true 且 report 摘要等于发布摘要，正常停放；B（aes 暂存 + plain 策略）解密发布 1409→1026 字节，同链路全过；D（发布中断续接）新原号 rec-883c2e15 全链通过——中断（UNCONFIRMED）→原号补签→受保护 Main 从转换后加密快照 NORMAL_BOOT_ADMITTED→健康通过→停放 exit 0。C 的超大拒绝发现结构性边界：发布转换的 32MiB 加密上限与恢复引导自身 CM 加密备份的 32MiB BoundedOutput 一致，大到触发拒绝的工件（plain > ~24MiB）也无法通过受控恢复（backup(intended) 超限 → RECOVERY_REQUIRED），全链超大场景结构性不可达；已用真实安装 convert 工具 + 真实密钥验证拒绝（26,217,298 字节 exit 2 / stdout 空 / SNAPSHOT_CONVERSION_FAILED），同工具同密钥小工件双向转换成功，加上 Java 84/84 与 ARM64 Python 80/80 定向覆盖。用户确认资源不够后全部 226 个 docker 容器停止并删除（mariadb/redis 除外）——原三现场、原冻结 tmpfs Root（含 rec-7ca63ec5）、六组件卷容器退役，后续按需重建；VM MemAvailable 553MB→8.1GB。冻结 12 父项 0/12，外部延期仍仅原三项。冷读 `snapshot-import-conversion/cold.py`（exit 0）。台账 `d768607`。

## 2026-11-22 会话暂停汇总

本会话完成 RTC 设备热插拔及专属虚拟 RTC 的正式 Main 正向写入，同 Root 的原六组件维护和绑定网关三代回执、五笔维护封存，Core 484c4c843c 的 ARM64 全量 2161 项及实际 Equinox/发行件核对，多代凭据与原 Main 验签，历史快照及正式受控恢复到写释放的主链。本轮沿原号实测写释放提交前中断后的 UNKNOWN 和持续挡写，服务已正常停止，未决 tmpfs Root 暂停保留。Core WIP 9deadcfa93，GWT b881a3ad0e，agent e7cb1aa。原三现场、六组件卷、绑定网关和停放 7fd 已只读核对，7fd 仍 41 输入、16 回执。按轮清理确认可重建的中间产物。后续先冷读，再处理导入格式转换及剩余完整维护矩阵。父项维持 0/12，外部延期仅原三项。

[会话总结、现场续接与磁盘记录](../../../../.management-close-20261116/core-rtc-hotplug-20261120/session-handoff/PAUSED-20261122.md)

## 2026-11-22 正式写释放提交前中断及原号只读确认

复用 Core 9deadcfa93 和 agent e7cb1aa 的 ARM64 正式包。独立 Root 2097388:1、原号 rec-7ca63ec5-d252-4af7-af01-7430ceaa3319 的写释放意图落盘后，在提交前的健康复查暂停原 Main PID 4389，正常停止 agent，调用方返回 UNKNOWN。agent PID 1832→5353，同号只读取得 GUARDED_RELEASE_UNKNOWN。原 Main 恢复后实际仍拒绝写普通快照。原意图、选择记录、CM 与受保护启动回执保持，提交标记及释放回执均未产生。Main、agent 和相关 broker 正常停止，暂停容器保留未决 tmpfs Root。按轮清理测试编译副本 8 KiB，宿主实测可用空间波动 −12 KiB。本轮无生产包重建。导入格式转换及完整维护矩阵待办，冻结 0/12。冷读 guarded-release-precommit-interrupt/cold.py。

## 2026-11-22 正式写释放回执丢回复及原号续查

复用 Core 9deadcfa93 和 agent e7cb1aa 的 ARM64 正式包。在独立 Root 2097389:1、原号 rec-ceaab4fb-19c3-41b9-b8db-039e14822221，实际写释放和提交标记落盘后、读取响应前终止调用方。agent PID 1830→5380 后只读取得同一 GUARDED_RELEASE_COMMITTED，原意图、回执与提交标记指纹保持。原 Main PID 4389 已写 1795335510788，Main 和系统正常停放。按轮清理 144 个可重建展开件，宿主可用空间增加 11.66 MiB。历史挂载与正式包保留。提交前中断、格式转换及完整维护矩阵待办，冻结 0/12。冷读 guarded-release-lost-reply/cold.py。

## 2026-11-22 外来快照发布中断及原 inode 续接

Core 9deadcfa93 在独立 ARM64 正式安装沿 Root 2097388:1、原恢复号 rec-75be3129-825e-47cd-af8a-3fa89b5f8a58 发布原暂存快照 1795335077350。普通快照格式不配时拒绝且未落意图。实测原子改名和 fsync 后、回执前 SIGTERM，只读见 PUBLISHED_UNCONFIRMED，受保护启动拒绝。同号只补原回执，原 inode 与摘要保持，原有快照和凭据保持。正式 agent e7cb1aa 启动同号 Main PID 4649，实际读回原发布快照并取得 NORMAL_BOOT_ADMITTED，CM 密文、普通写门禁和所选健康核验成立，系统正常退出 0。81 项 Java、78 项 ARM64 定向测试通过，217 个 JVM 插件字节一致。格式转换、写释放中断实地验收和完整维护矩阵仍待办。冻结 0/12。冷读 ordinary-snapshot-publication/cold.py。

## 2026-11-22 原生 agent 同号写释放及正式 Main 普通冷启动

Core 07bb6336eb 和 agent e7cb1aa 在独立 ARM64 正式安装沿 Root 2097388:1、原号 rec-91e6a2b4-75ee-413f-89b9-e87ed70acfed 经显式批准和配对 Java bridge 完成一次写释放。无批准和错授权被拒绝。受保护 Main PID 4209 写出普通快照 1795334533666。活 Main 归档选择记录被拒绝，排空后保留原 inode 归档。默认普通 Main PID 5751 冷启动读回该快照和实际 Equinox CM，再写 1795334620888。初探针调用组件注册视图失败，补采同一 JVM 的 CM 证据，原启动和写释放未重跑。原回执保持，容器正常退出 0。81 项 Java、77 项 ARM64 Core、8 项 Rust 定向测试通过，217 个既有 JVM 插件字节一致。外来快照装入普通目录、释放中断实地验收及完整维护矩阵仍待办。冻结 0/12。冷读 native-guarded-release/cold.py。

## 2026-11-22 正式原生 agent 同号受保护启动与健康核验

Core 06d5735f5f 和 agent 575c997 在独立 ARM64 正式包沿 Root 2097389:1、原号 rec-eae7d9a8-80ae-402b-be42-fecb798959ab 实测授权仅生成草案，Main 保持 PID 0。无授权、错快照和错摘要拒绝。正式 agent 发布同一计划，Main PID 4204 取得 NORMAL_BOOT_ADMITTED。原 CM 回执、Equinox 密文落盘及普通写门禁保持。配对 Java bridge 的所选健康检查通过，缺失检查失败，旧阶段／错回执及停机后查询活健康均拒绝。正常停止 Main 并重启独立 agent 后只读取得同一回执，系统正常退出 0。76 项 ARM64 Core、8 项 Rust 定向测试通过，217 个 JVM 插件及离线恢复 JAR 字节一致。外来快照装入普通目录、显式写释放与普通冷启动及完整维护矩阵仍待办。冻结 0/12。冷读 native-guarded-main/cold.py。

## 2026-11-22 正式 ARM64 Main 沿原恢复号完成受保护启动

Core 2a1c3a6608 在独立 ARM64 正式安装沿 Root 2097398:1、原号 rec-1b6b1ffb-7491-4478-867f-781c941c8d3a 承接 MAIN_STOPPED，从同摘要的既有普通快照启动 Main PID 4124，取得 NORMAL_BOOT_ADMITTED。原 Main PID 3066 的 CM_APPLIED、密码密文、Equinox .cfg 指纹及选择围栏保持，普通写入仍拒绝。错原回执和旧快照在启动前拒绝。夹具正常退出 0。81 项 JDK 21、76 项 ARM64 定向测试通过，217 个 JVM 插件字节一致。原生 agent 委托本阶段、从外来快照安全发布至普通目录、同号健康授权、显式写释放及完整维护矩阵仍待办。冻结 0/12。冷读 fixed-guarded-main/cold.py。

## 2026-11-22 正式 ARM64 Main 受控恢复及原回执健康核验

Core 2625f42958 与 agent b75d7f1 在隔离 ARM64 正式 Main PID 3000 读回原号 rec-ad17f8ca-9bb0-4165-9d5f-10814a13f9b0 的 CM_APPLIED。实际 Equinox 落盘中两个历史逻辑值加密、原包裹密文保留，普通写入拒绝。配对 bridge 的管理员所选 DS 检查通过，缺失检查失败，错回执和已停 Main 拒绝。修复私有只读 reader 的 systemd 启动限流后，六次连读耗时 3.46 秒，随后同号取得 MAIN_STOPPED 并正常退出 0。初测停止 UNKNOWN，原号只有启动回执，原 Main 保留并冻结。80 项 Java、58 项 ARM64 Core 和 7 项 Rust 定向测试通过，217 个 JVM 插件及离线恢复 JAR 字节核对通过。固定链的受保护普通启动与显式写释放、完整维护矩阵仍待办，冻结 0/12。冷读 native-applied-health/cold.py。

## 2026-11-22 正式原生 agent 委托固定 Main 启停

Core c85e22fec9 与 agent e39b3d5 在独立 ARM64 正式 Root 2097349:1 实测原号固定启停委托。一次性启动授权绑定计划摘要，停止独立绑定原 CM_APPLIED 摘要。非服务同 UID、错误计划及未授权停止拒绝。正式 agent 原号 rec-8f3f45b7-8974-434e-bc01-c2a135a80b06 取得 job 1122，实际 Main PID 2847 应用原投影并保留写门禁。同号停止取得 MAIN_STOPPED，原 CM 回执和选择围栏保持。独立 Root 只读 socket 下的 kurad reader 退出，容器正常退出 0。58 项 Core ARM64 和 8 项 Rust 测试通过。业务健康、普通启动释放及完整生命周期待办，冻结 0/12。冷读 native-fixed-recovery-main/cold.py。

## 2026-11-22 正式 Main 原号固定启停

Core 56b5b2fd56 新增本机 Root 原号固定启停。独立 ARM64 Root 2097350:1 使用正式 kura.service、无 drop-in，原号 rec-e2001005-a0c3-41cb-b819-c6581da7e08a 取得 job 1003。一次性选择和实际 Main PID 2692 的原登记、CM_APPLIED 回执及普通写门禁一致。只对同一进程执行受控停止，读回 MAIN_STOPPED，选择围栏和原回执保持，系统正常退出 0。模拟启动响应丢失时读取原号 UNKNOWN，固定派发只有一次。11 项恢复、17 项 launcher、30 项维护测试通过。原生启停委托、业务健康、普通启动释放和完整编排待办，冻结 0/12。冷读 fixed-recovery-main/cold.py。

## 2026-11-22 正式原生 agent 委托 Core 暂存恢复输入

Core 7d51226c2a 与原生 agent 816a677 在独立正式 ARM64 Root 2097349:1 完成一次性恢复输入委托。Core 精确授权同一 Root、实时 agent InvocationID 和输入参数，先落盘原尝试再校验 FD。无授权编号和同 UID 的非服务进程被拒绝。原号 rec-cb06eeef-2db1-41a8-acb1-80f6fd046d72 由 Root 与 agent 读回同一 STAGED，随后正式 Main PID 2864 显式启动取得 CM_APPLIED，写门禁保持。独立原号 rec-b36cf2ac-5ac4-491d-b43b-ff2ff0f8a86f 故意丢响应后只读取得 STAGED。正式现场正常退出 0。9 项 Core 暂存、30 项生命周期及 7 项 Rust 测试通过。固定启停、完整编排和全组件发行仍内部待办，冻结 0/12。冷读 native-recovery-input/cold.py。

## 2026-11-22 正式 Main 消费原暂存恢复输入

Core b3bfc12ebf 正式 ARM64 Main 从 Root 固定投影读取原暂存输入。旧包 d590b369cc 的 PID 2543 因既有 manifest 的属主权限合同拒绝组只读请求，原认领留下，Main 正常停止后冻结原现场。新独立 Root 2097349:1 使用显式选择器和正式 Main PID 2539 沿同一暂存号取得 CM_APPLIED。实际加载的 bootstrap 属于正式包，认领匹配 PID、启动时钟及 InvocationID，两个逻辑密码加密落盘，已有密文保持，普通写继续拒绝。原快照、凭据和回执指纹保持，现场正常退出 0。79 项 Java、7 项 ARM64 暂存和投影、17 项 launcher 测试通过。原生委托、固定启停、多代安装配置和完整恢复编排待续，冻结 0/12。冷读 core-recovery-main/cold.py。

## 2026-11-22 正式 Core 暂存恢复输入及原号续接

Core 5ac056ac30 新增本机 Root 的固定恢复输入暂存区和原号查询。正式 ARM64 隔离容器 5493be5a3a70、Root 2097316:1 使用实际 AES-GCM 和随包 Java 校验器，在回执落盘后、发布前 SIGTERM。原号 rec-9a694285-ac9d-4527-8fc5-eefee7865208 读回 READY，移开测试来源后续接一次为 STAGED，原副本和回执 inode、摘要保持。非 Root agent 无法读取，快照清单、原凭据和原表保持，Main disabled 并正常退出 0。4 项暂存及 30 项生命周期 ARM64 测试通过，217 个 JVM 插件字节一致。原生委托、Core 受控消费、固定启停及完整编排继续待办。冻结 0/12。冷读 core-recovery-input/cold.py。

## 2026-11-22 正式快照清单跨 Core 升级续配

Core 从 718489e8f2 升至 c97207d95d，正式 ARM64 独立 Root 2097318:1 在解包结束、配置开始之间停顿。原生 agent f250ffb 同一进程维持 cap0、NNP1。原升级围栏 939e4404-c7d9-473d-bafb-32961aa35692 在场时两监听均关闭，清单请求被拒绝。沿原号续配一次后，实际 agent 读回原 snapshot_0.xml 的内容摘要和元数据。原回执、Root 凭据指纹和未启动的 Main 保持，现场正常退出 0。原 Main CM_APPLIED、密码密文和写门禁再经冷读取证，未重做受控恢复。原生快照写入和完整编排仍待实施，冻结 0/12。只读入口 native-snapshot-inventory-maintenance/cold.py。

## 2026-11-22 正式非 Root agent 读取原快照清单

Core c97207d95d 与 agent f250ffb 在独立 ARM64 正式包实装使用只读清单。原生 agent 保持 cap0 与 NNP1，仍无法直接读取原 0600 快照。Core 通过单独的 kurad 只读 worker 提供原目录设备号、inode、文件元数据及 SHA-256。原操作和启动表均为零，Main 未启动；相同 UID 和组的非 Main 进程、直接访问内部 socket 和链接条目已实测拒绝。39 项 Core ARM64、4 项 Rust、16 项 agent ARM64 打包测试通过。两夹具正常停放。快照写入和固定单元启停的原生授权、完整恢复编排继续待验。冻结 0/12。只读入口 native-snapshot-inventory/cold.py。

## 2026-11-22 正式第 6 层受保护 Main 写释放与普通启动

Core 718489e8f2 按已准入 launcher 的精确层级检查释放，agent b48150d 由专属健康授权固定层级，旧授权缺省仍为 5。隔离 ARM64 正式 Main PID 2967 在第 6 层验证真实测试 DS 业务和整个配置集，经显式选择一次写释放后实际写快照。同 Root 独立普通 Main PID 5831 无恢复请求，从该快照读回配置并写下一份，原释放回执指纹保持。初始测试观察器缺 OSGi 导入，在同一受保护 JVM 补齐观察器后继续，原启动保持。79 项 Java、91 项 agent 回归通过，8 项忽略。两份正式 ARM64 候选包已核对，现场正常停放。本场为直接调用已配对 Core 服务，agent 完整编排及全组件健康仍待验。冻结 0/12。只读入口 guarded-framework-completion/cold.py。

## 2026-11-22 受保护 Main 保留历史密码序列的 CM 表示

正式 ARM64 旧版的 bootstrap 已写 NORMAL_BOOT_ADMITTED，随后配置服务因历史 XML Vector 与 Equinox List 类型差异拒绝激活。Core a7a053839e 按有序列表逐项认证且保留已准入的 CM 表示。独立修复夹具通过现有管理员 JVM 参数显式保留 CM，正式 Main PID 2960 匹配原 CM_APPLIED、精确密文顺序和 .cfg 指纹。普通快照写仍被拒绝，模板的 osgi.clean=true 保持。306 项配置及 79 项离线恢复通过。修复夹具正常退出 0，旧复现场 Main disabled 并冻结。此场为直连 Core 受控核验，agent 正/逆向编排、业务健康和写释放仍待验。冻结 0/12。只读入口 guarded-cm-retention-fixed/cold.py。

## 2026-11-22 受控恢复保留历史逻辑密码

Core 8fa1c85d6a 修复旧格式逻辑密码被再次识别为已存储密文的缺陷。独立 Debian ARM64 的正式 Main PID 2190 沿一份请求写出 CM_APPLIED。实际 Equinox 中显式逻辑标量与直接解包的 Vector 元素重新加密，Base64 包裹的已存 CM 密文保持。原逻辑字面值未写进 .cfg，普通快照写仍被拒绝，原备份、意图、应用摘要对齐。首次参数目录拒绝发生在 JVM 启动之前，修正后沿原 Root 和编号只应用一次。305 项配置测试、79 项离线恢复测试通过，217 个插件路径匹配。系统正常停放。受控恢复的业务健康与写释放、自定义 CM 仍待验。冻结 0/12。只读入口 controlled-legacy-snapshot/cold.py。

## 2026-11-22 历史快照密码的正式 Main 冷启动

Core 16d53cb59d 修复了历史快照的类型化密码写入实际 Equinox CM 的明文问题。同一探针在旧正式 ARM64 包 f6b054eb17 实测 5 个合成密码有 4 个以明文落入 .cfg，一个 Base64 封装的旧 CM 密文也未被快照 API 解开。修复包的 5 个密码均加密落盘，快照 API 全部读回预期逻辑值，普通 String、历史 Vector 顺序和输入快照指纹保持。离线 rewrap 的 Java 测试同时覆盖 Base64 内旧密文切换到活跃钥及字面值兼容。305 项配置测试、78 项离线测试通过。两独立夹具均正常退出 0，Main disabled。受控恢复与自定义 CM 留待各自围栏验收。12 父项冻结 0/12。只读入口 legacy-snapshot-cm/cold.py。

## 2026-11-22 默认 Main 从加密快照重建 Equinox CM

正式 Core f6b054eb17 的 Debian ARM64 Main 在独立 Root 2097298:1 核实 Equinox CM 默认存储边界。旧 Main 将快照值、仅写 CM 的覆盖值和临时 PID 写到三份真实 .cfg，正式停机后仍在。显式切换发布代后，新 Main 清理原 .cfg，从未改动的原快照用活跃钥重建标量和密码序列；仅写 CM 的覆盖值和临时 PID 未回放。普通 String 与形似密文的逻辑密码保持。旧版受控或不同 framework 配置仍单独核验。系统正常退出 0，Main disabled，12 父项冻结 0/12。冷读入口 cm-snapshot-reseed/cold.py。

## 2026-11-22 历史快照原子重加密与冷读

Core f6b054eb17 正式 ARM64 deb 在独立 Root 2097297:1 将历史快照 1795325341669 重加密。原子替换后、回执发布前 SIGTERM，Main 和包维护准入拒绝。沿原编号 c6530d50-a716-41e5-8a87-ce5457f1f18f 只补签，后继 inode 和原密文副本保持。独立 reader 仅用活跃钥读回与原件逐字节相同的 XML，正式 Main 读回原两份历史快照 24101／24102，系统正常退出 0，Main disabled。78 项离线 Java、113 项 ARM64 定向测试通过，217 个 JVM 插件路径一致。12 父项冻结 0/12。冷读入口 snapshot-rewrap-field/cold.py。

## 2026-11-22 Provider 凭据重加密与原 Main 验签

Core 91bb7edf7f 的独立 ARM64 Root 2097308:1 在 store.save 原子发布后中断，沿重加密编号 be099020-1da3-452c-9cb1-0be6add86b8b 补签。同一新钥独立读回三条记录，并打开原 PKCS12。续接时只读核对原 Main PID 5996 的 ready-cold 和 verified-cold，证实正式 provider 使用原业务证书通过挑战验签。旧 failure 早于该次启动。18 份保护文件一致，系统正常退出 0，Main disabled。旧现场保持冻结，12 父项冻结 0/12。冷读入口 provider-store-rewrap/cold.py。

## 2026-11-22 已发布密钥代的 purge 签名与同围栏续装

Core 82b242fa33 在独立 Debian ARM64 正式实装中补齐已发布密钥代的 purge 后合法重装。应用数据已删除、完成签名未写入时 SIGTERM，正式 incoming reader 拒绝；随后沿原维护号 5c743dde-a024-496d-a266-a8a7f0cedc74 续 purge、解包和配置。六份小型原凭据 cohort 文件共 11148 字节，19 份配置签名与五个 vendor 单元配对；HTTPS 原恢复与归档保持。显式 Main 从工厂应用状态写入并读回原发布代加密的新快照，27 份保护文件指纹保持，系统正常停机。91 项 ARM64 测试、217 个 JVM 插件路径字节核对通过。旧半配置和 purge 后拒绝两现场继续冻结，12 父项冻结 0/12。冷读入口 generation-recovery-purge-cohort/cold.py。

## 2026-11-22 原 READY 签名续配、原归档与双代 Main

Core 78623395ce 的 ARM64 原 Root 2097298:1 已核实 READY 后的进程中断。沿原维护号 46749956-5e81-4ae5-a1e4-6110f01957a9 续配一次，18 份签名保持并新增第 19 份完成回执，五份配对单元核验通过。HTTPS 只读查回原恢复 SUCCEEDED 和原归档 ARCHIVE_RECORDED。随后显式启动正式 Main 读回原两代快照 24101／24102，确认原启动并正常停机，27 份保留文件完整指纹保持。旧版半配置与 purge 后拒绝的两处原现场保持冻结。冻结 0/12。 冷读入口 generation-recovery-retained-current/cold.py。

## 2026-11-22 正式浏览器多代密钥恢复与原号续查

Core 08da5e88d4 的正式 ARM64 恢复页显示双摘要并在原生确认框核对。Chromium 实际发送一次恢复。观察器丢失结果后，核对同一 Root 的原回执，再在新浏览器会话沿原号续查。模拟错误 Root 标识时原号查询为零。显式启动后 Main 读回两代 OSGi 值 24101／24102，清结原启动交接并正常停放。88 项 ARM64 测试、64 项浏览器回归及 217 个正式 JVM 插件路径核对通过。冻结 0/12。 冷读入口 generation-recovery-browser/cold.py。

## 2026-11-22 独立 HTTPS 双凭据恢复及显式启动

Core 2cc010cfd6 的独立非 Root HTTPS 服务在 Debian ARM64 正式实装中核验原多代加密备份，恢复两份缺失凭据。HTTPS 服务重启后原恢复号读回 SUCCEEDED，Main 仍停机。另经显式 HTTPS 启动使正式 Main 读回两代 OSGi 配置 24101／24102，完成原启动交接并正常停放。归档预览验证两份摘要配对。188 项 ARM64 回归通过，其中三项以普通账号补验，217 个插件路径与既有全量验证包一致。浏览器页面及其端到端验收继续待办。冻结 0/12。 冷读入口 generation-recovery-https/cold.py。

## 2026-11-22 双凭据恢复中断后沿原检查点续办

Core f31e4b965c 在隔离 Debian ARM64 正式 deb 实测双凭据恢复。两份凭据缺失，keyring 落盘后测试进程退出。正式 Root worker 重启后沿原号 cf2da0b0-eace-4c58-9667-a5613357d3c4 和签名检查点仅补齐活跃钥。正式 Main 显式启动后经 OSGi 读回两代配置，非 Root agent 验证同两份密文。128 项 ARM64 回归和 217 个插件路径核对通过，系统正常停放。历史无证明 UNKNOWN 保持冻结。冻结 0/12，恢复界面和完整 provider 密钥生命周期待验。 冷读入口 generation-restore-continuation/cold.py。

## 2026-11-22 缺失 keyring 的 ARM64 正式恢复与两代读回

ARM64 Core dc479d3266 通过 22 项发布测试，正式 deb 的 217 个插件与 484c4c843c 字节一致。隔离 Root 2097259:1 保留原活跃钥，只按原生成备份恢复缺失 keyring。正规启动的 Main 经 OSGi 读回两代配置 24101／24102，非 Root agent a998ebe 验证同两份密文，原活跃钥、两份回执和旧 keyring 原件保留。该系统正常停放。另一个 Root 2097235:1 的发布 UNKNOWN 因缺原停机证明沿原号冻结，Main 正常停止，未重发。冷读入口 generation-publication-stop-diagnostic/cold.py。冻结 0/12。

## 2026-11-22 正式 ARM64 非 Root agent 的快照 FD 正向验收

正式 ARM64 agent a998ebe 经本地 Root 证实可向 Core 2ad663286a 交付只读 FD。独立 Root 从 266adf5 沿原初始化与维护号解包、续配并读回 APPLIED。正式命令通过明文、AES-GCM、超过 1 MiB 和恰好 32 MiB 四份快照；截断、尾随、错摘要、额外 unit 参数和 broker 停用均拒绝。四份 Core 保护文件保持，无恢复事务或启动记录，Main disabled，系统正常停放。冷读入口 native-snapshot-validation-request/cold.py。冻结 0/12。

## 2026-11-22 ARM64 独立快照校验 socket 与 Core 维护

Core 2ad663286a 与 agent 266adf5 接入独立只读快照 socket。ARM64 83 项定向 Python 测试和宿主 3 项 Rust 测试通过。两个正式 deb 在隔离 Root 实装，原 Core 217 个插件路径字节一致。实际非 Root agent 发布同一 Root 的启动凭据，同 UID 同组的独立 peer 被拒绝。Core remove、purge、同版重装沿原维护号完成，agent 调用标识保持，新 socket 恢复。Main 全程无 PID，重装后显式恢复 disabled，系统正常停放。正式非 Root 业务调用与只读 FD 正向验收仍待完成。冷读入口 native-snapshot-validation-broker/cold.py。冻结 0/12。

## 2026-11-22 正式 ARM64 非 Root agent 的快照校验准入

正式 ARM64 Core 484c4c843c 与 native-nonroot-v1 agent 6910532 在隔离 Root 实装。固定 loader、bridge 和 18 个 agent 载荷、4 个钩子及 19 个 Core 资产核对通过。正式 agent 在 Core socket 停用时以非 Root、cap0 启动。恢复 socket 后，同身份探针收到 EACCES，现有权限保持；kurad 交付合成只读 FD，由正式 worker 校验通过。四份受保护文件保持，Root 操作及启动表为空，系统正常停放。非 Root 正向校验仍待专门授权入口。冷读入口 native-agent-validation-admission/cold.py。冻结 0/12。

## 2026-11-22 ARM64 systemd 下的只读快照 FD 验证

Core 快照只读 FD 的 ARM64 systemd 专项通过。Core 484c4c843c 源码和正式 deb 提取件共 19 个执行资产逐字节匹配，复用与 agent 6910532 相同 Rust 源码的 ARM64 测试二进制。实测测试客户端在无 Root socket 时可初始化，Root worker 起后验证明文、新代及旧代密文三份快照。直接读取凭据与备份请求均拒绝，密钥指纹一致，Root 操作及启动表均为空。Core bb2e8b24a0 仅修复 systemd 测试夹具。系统正常停放，入口 core-snapshot-fd-systemd/cold.py。冻结 0/12。

## 2026-11-22 密钥准备取消跨 Core purge 与同版重装

隔离 Debian ARM64 Root 2097235:1 以 Core 484c4c843c 正式安装。local-admin 各派发一次准备、校验和取消，原取消回执跨实际 Root worker 重启读回。真实 remove、purge、unpack、configure 各执行一次。13 份历史与凭据文件指纹一致，重装后按原编号读回三笔 SUCCEEDED 和 CANCELLED 历史。正式 Main 的 CryptoService 成功解开移除前生成的同一份合成密文，系统正常停放。冷读入口 cancelled-generation-package-lifecycle/cold.py。冻结 0/12。

## 2026-11-22 Core ARM64 原生发行合同与 broker 配对

Core 484c4c843c 的 Debian ARM64 原生合同测试完成汇总。79 个测试模块中 1220 项在 Linux ARM64 通过，7 项 polkit JavaScript 在 macOS ARM64 补验通过，另通过真实 Unix peer 归档入口。Core 50c02de8bc 只更新归档测试夹具，覆盖 writer 持锁拒绝及正常释放后同一历史续接。正式 deb 的 9 份 broker 清单共 103 项文件及 21 份 systemd 单元副本，摘要与配对全部通过。独立 systemd 和宿主编排的 11 个场景入口单独登记。构建容器已回收。冷读入口 core-native-contracts-484c4c8/cold.py。冻结 0/12。

## 2026-11-22 Container 正向 OCI 验证的 OrbStack 环境边界

Container 9a7cda7 的 OCI 正向验证定位了 OrbStack 的内核限制。Docker 内的独立系统在运行时选用无会话 keyring 模式后收到 pivot_root 拒绝。另在 OrbStack 隔离 Debian ARM64 系统重建独立 systemd 运行环境，正式 Core 484c4c843c 的 Main 成功通过凭据准入，但 runc 无法附加 BPF_CGROUP_DEVICE，进程仍为 PID 0。两笔明确失败均已封存，provider 已 purge，两套系统均停放。实际 OCI 启动、跨 Main 重启和 TERM 停止仍待验。冷读入口 container-oci-lifecycle/cold.py。冻结 0/12。

## 2026-11-22 正式 Main 传递 Container 命令失败状态

Container 9a7cda7 保留 OS_COMMAND_ERROR，补齐操作、对象及可用的 Docker HTTP 状态，并保留异常原因。JDK 21 共 133 项测试通过。ARM64 独立系统使用 Core 484c4c843c，同一 Root 从 d060603 解包并续配至 9a7cda7。正式 Main 按原快照从独立 Docker 26.1.5 引擎收到启动 HTTP 404 和移除镜像 HTTP 409，两个错误均准确返回。原夹具容器与镜像保持，provider 已 remove、purge，系统正常停放。冷读入口 container-command-errors/cold.py。冻结 0/12。

## 2026-11-22 ARM64 原构建容器续跑完整 Core/OSGi 验证

Core 484c4c843c 在原 ARM64 构建容器解冻后完成离线验证。82 个模块成功，259 份 XML 与日志均为 2161 项通过，其中真实 Equinox 68 项，失败、错误、跳过均为零。Equinox 实际打开的配置与 keystore bundle 均与本轮模块输出逐字节一致。正式 deb 的 41 个 Core 插件共 1208 个 class 完全一致，全部条目差异仅为 Bundle-Version 时间限定符；其余 176 个依赖路径均匹配只读 Maven 输入。证据入口 core-reactor-484c4c8/cold.py。只读复核入口 core-reactor-484c4c8-readback/check.py，已按原 ID 核对构建器回收，重新读取正式 deb 全部插件路径并复算 Equinox 文件记录。冻结 0/12。后续按用户指定的暂停入口再次只读复算，结果与原证据逐字节一致。绑定网关及六组件仍停放，本次无包操作。见 core-reactor-484c4c8-resume-audit/HANDOFF.md。

## 2026-11-22 OPC UA 网关验证服务端证书撤销

OPC UA 网关客户端可通过 server.crl.path 验证服务端证书撤销。独立 ARM64 正式 Main 用 d8dcc4f、原固定叶证书和快照 1795300935890 成功加密读节点。原位 remove、unpack、configure 后仅更新服务端 CRL，同一快照的新 Main 拒绝原证书并记录 Bad_CertificateRevoked。当前 cf0677e 的 14 项测试通过，六个包内 JAR 的 3171 个 class 条目逐项等同于实装版。OPC UA 已 purge，系统正常停放。只读入口 opcua-server-crl/cold.py。冻结 0/12。

## 2026-11-22 六组件原卷 Core 升级与独立 Main 异常退出接管

六组件 ARM64 原 Root 39:6611544 已将 Core fc17697eba 升至 484c4c843c。正式 Main 读回原业务包、九个快照，FD 8 与升级后 data 目录一致，FD 9 与原生 writer lease 一致。停机冷读 50 笔维护、911 条签名阶段。另在独立内存系统确认 JVM 被 SIGKILL 后原锁释放，systemd 自动启动后继 Main 并接管同一目录。六组件入口 six-native-launch-upgrade/cold.py final；独立进程证据 six-native-launch-upgrade/cold-process.py。冻结 0/12。

## 2026-11-22 原生启动器并发与正常接管

Core 484c4c843c 修复原生启动器的并发窗口。ARM64 正式 deb 的四种启动方式遇到持锁者均返回 1；正式 Main 两次从自身读到数据目录的同一 FD 8 inode，独立进程在运行时取锁失败、正常停机后成功。运行中三个直接入口均被拒，原 config.ini 与 PID 文件指纹一致。两个临时系统正常停机，现场入口 native-launch-exclusion/cold.py。六组件原卷仍使用 fc17697eba。冻结 0/12。

## 2026-11-22 Docker 启动器同卷争用、接管和进程中断恢复

ARM64 正式 Docker 启动器在同一持久卷上只允许一个 Main 持锁。后继 5be1a75 在卷占用时明确说明原因并返回 1。正常交接和 JVM 被 SIGKILL 后均沿同一卷、同一锁 inode 恢复，HTTPS 证书及 11 份文件完整指纹一致。三个实例最终均正常停放。当前入口 docker-instance-lock-handoff/successor.py cold。冻结 0/12。

## 2026-11-22 本地卸载先进入 Felix 时，云端安装等待原注册表

独立 ARM64 正式 Main 实测本地卸载先进入 Felix，云端安装 74002 的虚拟线程等待同一注册表的 dispatch。释放后通知与原号 GET 均为 COMPLETED，业务包资源可读。另一笔云端卸载 74001 也按原号读回 COMPLETED，其等待位置未采到。停机冷读两份完成回执、四个出厂包及一个业务包。当前入口 deployment-local-first-dispatch/cold.py。冻结 0/12。

## 2026-11-22 未决安装回执跨 Deployment 后继升级、直接 purge 与重装

ARM64 原 Root 39:7997146 上，Deployment 由 1b043a4 升至 6c0da58。解包停机后沿原围栏续配，随后直接 purge、停机并沿原 FileMove 围栏重装。升级和重装后的正式 Main 均只读查回 47001 COMPLETED、47002 UNKNOWN。12 份原文件、19 份 Core 配置历史和业务目录身份保持，最终正常停放。冷读入口 pending-install-deployment-upgrade/cold.py restored。冻结 0/12。

## 2026-11-22 六组件原卷 Deployment 后继升级与解包停机恢复

六组件 ARM64 原 Root 39:6611544 已由 Deployment 1b043a4 升至 6c0da58。解包后正常停机，沿原 Main 和 FileMove 围栏仅续配一次。正式 Main 读回原业务 DP 资源，七个实装类摘要与发行件一致。观察时云端 handler 未注册。停机核对 49 笔维护、892 条签名阶段及 319 项可变文件。当前冷读入口 six-deployment-delay-upgrade/cold.py final。冻结 0/12。

## 2026-11-22 Deployment 执行前校验显式重启延迟

Deployment 6c0da58 在下载、安装、卸载的 EXEC 入口拒绝显式重启的负延迟。262 项 Maven 测试通过。原 ARM64 Root 原位升级后，正式 Main 对三个新请求均返回 BAD_REQUEST，两笔原部署任务经 GET 仍为 COMPLETED。原重启 UNKNOWN 保留，正常停机。当前冷读入口 deployment-reboot-delay-admission/cold.py final。冻结 0/12。

## 2026-11-22 原部署完成回执跨 Cloud 与 Deployment 联合 purge、停机和重装

同一 ARM64 Root 的 Cloud 与 Deployment 经 purge、重新解包和停机后，沿原围栏续配。正式 Main 只读查询 71001 安装与 71002 卸载，两者均为 COMPLETED；业务包保持已卸载，原重启 UNKNOWN 保留。两份部署回执与原注册表身份、元数据、摘要一致。当前停机入口 cloud-deployment-receipt-reinstall/cold.py final。冻结 0/12。

## 2026-11-22 Deployment 的安装、卸载及后续重启判定

独立 ARM64 正式 Main 的 Deployment 安装任务 71001 与卸载任务 71002 均为 COMPLETED。两次部署后重启调用均只读原 UNKNOWN，原 Root 39:8337304 的 actor 始终只有同一编号。正常停机后核对两份部署回执、原九份请求相关文件、三份凭据和 11 个发行文件。当前冷读入口 deployment-original-reboot-receipt/cold.py final。冻结 0/12。 实测通过 JVM 内已注册的请求处理器。真实传输和内核重启后的业务恢复仍待验。

## 2026-11-22 watchdog 超时读取原 UNKNOWN 与配置恢复

ARM64 正式 Main 的 watchdog 在设备缺席宽限期后沿原编号读取 UNKNOWN。启用期间和恢复原禁用配置后分别观察 65.1 秒、65.1 秒，均未再读原回执，日志无软件重试。原 Root 39:8337304 正常停机，九份请求相关文件、三份凭据均与基线一致。停机入口 watchdog-original-retry-window/cold.py final。冻结 0/12。 打开设备后的关键组件超时、实际后继包接管原 pending 仍待验。

## 2026-11-22 公开 OSGi 系统管理服务核对原 UNKNOWN

独立 ARM64 正式 Main 通过 OSGi SystemAdminService.reboot() 核对原重启请求。原 actor 回执在调用期间被读取，SystemAdminServiceImpl 记录 UNKNOWN 告警，void 方法返回。原 Root 39:8337304 正常停机，九份请求相关文件和三份凭据完整指纹相符。当前冷读入口 reboot-system-admin-unknown/cold.py final。绑定网关 6910532 停机核对五笔维护、三代来源、原任务 SUCCEEDED 和远程 OFF。冻结 0/12。 watchdog 超时入口和后继实现接管原 pending 待实测。

## 2026-11-22 正式 Main 的重启配对修复与 UNKNOWN 跨 purge 恢复

Core 2cecea4bad 修复 /etc/kura 为 0700 时正式 Main 无法读取重启配对的问题。独立 ARM64 原 Root 39:8337304 中，真实 actor 在屏蔽重启目标时记录 UNKNOWN。经历 remove、purge、解包停机与续配后，第二个 Main 仅查询原号 63ec28ee-ad3b-4302-92ac-33b7be6a5083，pending 保留，九份原文件和三份凭据指纹一致。冻结 0/12。 当前停机入口 reboot-original-unknown-cohort/cold.py final。

## 2026-11-22 OPC UA 多级客户端证书跨重装与撤销

ARM64 正式 Main 以三证书链建立加密 OPC UA 会话，服务端仅信任根 CA。保留重装后从原快照 1795295949685 再次读节点；撤销原客户端叶证书后第三个 Main 被拒绝，成功会话仍为二。旧 Milo 0.6.16 的多级链会话未通，Milo 1.1.2 已实测。最终 purge、正常停放。冻结 0/12。 见 opcua-ca-maintenance/HANDOFF.md。

## 2026-11-22 六组件原卷升级后用原业务 PKCS12 验签

六组件原 Root 39:6611544 从 89dfd6a 升至 fc17697eba，维护号 199ef4aa-04e9-48ff-aec1-336f088d38d4。正式 Main 从原快照 1795223609366 取到业务口令，打开原 PKCS12 并用原证书验签。最终停机冷读 49 笔维护、892 条签名阶段，六包 264 个 JAR 匹配，319 项可变文件按原记录核对一致。冻结 0/12。 当前停机入口为 six-keystore-cohort-upgrade/cold.py final。

## 2026-11-22 已发布两代密钥的原卷在移除停机后沿原号完成 purge

Core fc17697eba 在原 Root 39:8285453 完成最终 purge。正式 remove 后正常停机并冷读，重启后沿 990fac5c-9991-4e8b-b46e-d013e45366ae 清除，dpkg 审计为空。最终停机冷读 33 份受保护文件及三笔历史的 57 条签名记录，卷内 root 私有归档保留原测试快照、证书库和启动脚本。冻结 0/12。 原卷当前只读入口 published-generation-final-purge/cold.py final。

## 2026-11-22 自设 SSL 信任库口令跨密钥换代及已发布代的清除

Core fc17697eba 的两个正式 ARM64 Main 从换代前后两份加密快照读回站点自设 SSL 口令，均能打开同一 JKS，两张信任证书及 HTTPS 签名证书匹配。该临时安装沿同一维护号完成 remove 和 purge，17 份凭据与密钥服务记录在停机前核对一致，容器正常退出。原两代卷仍停放，冻结 0/12。 原两代停放卷的最终 purge 仍待验。见 ssl-trust-generation-purge/HANDOFF.md。

## 2026-11-22 两代快照与站点自设 HTTPS 口令跨 Core 升级

Core 075ea8b733 至 fc17697eba 的原位升级经两个 ARM64 安装实测。原两代卷解包停机后沿 d15469c5-fae4-4bcc-9cd1-809cdbf06522 续配，正式 Main 读回两代值、原 TLS 身份与两张信任证书。独立安装通过配置服务设置测试 HTTPS 口令；升级后从原加密快照用该口令打开 PKCS12、验签并核对 TLS。两卷均正常停机，本轮新增发行包与持久卷均为零。冻结 0/12。 原两代卷当前停机入口为 published-generation-keystore-upgrade/cold-read.py final。

## 2026-11-22 HTTPS 身份库与 SSL 信任库的出厂快照口令

Core fc17697eba 移除两份工厂模板中绑定旧 AES 钥的密文。旧 Root 39:8285453 的两代快照均保留相同的出厂字段，两份库实际依靠 CryptoService 的默认口令打开。修正版独立 ARM64 安装的两个正式 Main 从同一加密快照直接打开 HTTPS PKCS12 与 SSL JKS，验过原签名、回环 TLS 和两张信任证书。两个现场正常停机，旧快照迁移仍待验。冻结 0/12。 当前原两代卷冷读入口 published-generation-keystore-providers/run.py cold。

## 2026-11-22 已发布密钥代在五种直接启动方式下的实读

Core 075ea8b733 在原 ARM64 安装 39:8285453 通过五种直接启动方式读回两代原加密快照。四种 start_kura.sh 参数组合及专用调试脚本各有独立 JVM，账号均为 kurad，有效能力均为 CAP_NET_BIND_SERVICE，writer 登记与原发布 cohort 匹配。正常停机后 42 份文件、19 份原签名记录及三个启动脚本核对一致。复用原卷和已装包。冻结 0/12。 当前停机入口为 published-generation-direct-launchers/remaining.py cold。

## 2026-11-22 已发布密钥代的保留重装与两代快照读回

Core 075ea8b733 的 ARM64 保留重装在独立 Root 39:8285453 通过。解包后正常停机，dpkg 创建的空目录由包自行恢复为链接。沿原移除编号 448acb95-e358-4c69-af41-f1ff27c25a9d 验过 19 条签名记录，三个启动脚本与发布时一致。正式 Main 读回两代加密快照 24101 和 24102，随后正常停放。原半配置卷仍在原编号下停放。冻结 0/12。 见 published-generation-current-reinstall/HANDOFF.md。

## 2026-11-22 Chrony 调用方的原 pending 跨 Core purge 和重装

单独 ARM64 安装在 Chrony STOP 的 actor 回执已为 APPLIED、调用方仍有 pending 和 issued 时实际 remove、purge、unpack、configure。944 字节私有档跨 purge 保持原 inode 和摘要，重装按原 Core 维护号恢复三份调用方文件。正式 Main 沿原时钟编号完成结算，actor 仍只有一笔操作，系统正常停机。冻结 0/12。 详见 clock-pending-purge-reinstall/HANDOFF.md。

## 2026-11-22 正式 Main 持久化 Chrony STOP 原回执

Core 075ea8b733 已由三个正式 ARM64 Main 续办一次 Chrony STOP。Root actor 在 d3cf526a-d20c-4e09-97a0-e4197aa54676 写入 APPLIED/CHRONY_STOPPED。第一进程遇到本地完成目录权限拒绝，第二进程已落盘完成回执、pending 文件仍为挂载点，第三进程核对原回执后清除 pending。本地完成 inode 4974 和四份 actor 文件指纹相同，Chrony 从未启动。冻结 0/12。 详见 chrony-main-sender-recovery/HANDOFF.md。

## 2026-11-22 重启与时钟回执同步失败后的原号恢复

Core 075ea8b733 修复重启与时钟调用方遇到回执同步失败后过早清除 pending。独立 ARM64 正式安装核对 39 个包内副本。两种调用方各在两个进程的同步点先后退出，第三个进程沿原号只读查询后清除 pending，回执 inode 和内容保持，夹具动作各一次。148 个不同定向用例通过，原六组件仍装 89dfd6a，冻结 0/12。 实测采用进程退出与测试动作端，详见 typed-sender-receipt-sync/HANDOFF.md。

## 2026-11-22 六组件原卷升级后沿解包围栏恢复

六组件原 Root 39:6611544 已由 e99caab 升至 89dfd6a。解包后正常停机，冷读 47 笔历史、854 条签名阶段，沿 8adedbad-895a-4f04-9743-4d4f75bd0796 续配成功。正式 Main 同时读到 generic-device、九份原快照及原部署包资源。最终停机读回 48 笔、873 条签名阶段，六包 264 个 JAR 相符，319 项可变文件与原记录完全一致。冻结 0/12。 六组件停机入口改用 six-core-board-resume/cold.py final。

## 2026-11-22 六组件原卷文件权限与后继包差异

六组件原 Root 39:6611544 停机核对 755 个包文件和链接。以原 kurad 账号的 UID、GID 和附加组在只读挂载上打开 263 个 /opt 下的 JAR，摘要全部匹配。Core e99caab 至候选 89dfd6a 的文件与钩子共九处内容变化，233 个 Core JAR 相同。绑定网关 6910532 的五笔维护已结束，原任务 SUCCEEDED、OFF 保持，冻结 0/12。 详见 six-package-permissions/HANDOFF.md。

## 2026-11-22 OPC UA 加密会话与原证书保留重装

OPC UA c963584 修复 Milo 客户端证书链缺失，支持显式选择 SignAndEncrypt。正式 ARM64 Main PID 2944 与保留重装后的 PID 3795 从同一快照 1795292258810 成功读节点。服务端两次均报告 Basic256Sha256 / SignAndEncrypt，双方证书摘要一致。11 项测试通过，最终 purge、正常停放。示例服务端有终端证书 KeyUsage 检查被抑制的告警，严格用途与撤销验证仍待验。冻结 0/12。 详见 opcua-secure-maintenance/HANDOFF.md。

## 2026-11-22 正式 Main 的 OPC UA 订阅恢复与保留重装

正式 ARM64 Main PID 1882 通过既有 OPC UA db7cedb 订阅服务器时间。Milo 端点退出并重启后，原监听收到新的时间，未再次注册。移除、解包和续配后，新 Main PID 3184 从原快照 1795291901848 再次收到订阅回调，两次取消注册后均观察到计数稳定。最终 purge，Main 正常停放。未新增持久卷。签名加密及其他 provider/launcher 仍待验，冻结 0/12。 见 opcua-subscription-maintenance/HANDOFF.md。

## 2026-11-22 Core purge 删除部分文件后的原编号恢复

Core 89dfd6a53d 的正式 purge 在删除 4096 个测试文件中的 3 个后被 SIGTERM 中断。ARM64 Root 39:8230388 正常停机，冷读 HMAC 和原目录 inode 后沿移除编号 71230014-dfd7-4eb8-b195-dcfeb014645d 续办。最终包已清除、审计为空、四份凭据与维护文件指纹一致。原发布密钥代的半配置 Root 39:8195025 继续停放。冻结 0/12。 见 core-purge-partial-tree/HANDOFF.md。

## 2026-11-22 Core purge 保留目录挂载拒绝与原编号续办

Core e7b690954a 完成保留 user/ 内有挂载时的正式 purge 验证。ARM64 Root 39:8221140 在 purge 删除前拒绝，正常停机检查八份原文件；重启后沿 022bd80f-97eb-4319-b0ed-b37f2df7604f 续办成功，包已清除，四份凭据和维护文件指纹相同。原半配置 Root 39:8195025 继续停放，空目录尚待用户确认移存。递归删除中途退出仍待验，冻结 0/12。 见 retention-purge-mounts/HANDOFF.md。

## 2026-11-22 Core 保留重装的解包与配置停点

Core 3b3fc8df46 在 ARM64 原 Root 39:8195025 沿移除编号 69b222b6-002f-46d5-aaa7-03a99b67e906 完成实际重装解包。configure 意图已签名，layout 尚未派发。dpkg 创建了归 kura-core 独占的空目录 39:8216097，原 postinst 拒绝继续。现场已正常停机，冷读 42 份文件、原 38 份阶段记录及本次意图。后继 3654dc4f8b 已构建，40 项 ARM64 测试通过，已在原卷只读识别该目录。原编号续配、Main 冷读和 purge 待验，冻结 0/12。 详见 retained-generation-reconfigure/HANDOFF.md。

## 2026-11-22 已发布密钥代的 Core 原生移除

Core 1590e368c1 复用 Root 39:8195025 完成实际 dpkg remove。包状态为 config-files，移除编号 69b222b6-002f-46d5-aaa7-03a99b67e906。保留的三份启动脚本与签名回执共 9533 字节，停机核对原发布记录、两代快照和 42 份文件。现行 preinst 仍要求已移除的 /opt/eclipse/kura，保留重装与 purge 待验。最新冷读入口为 retained-generation-launchers/cold.py。冻结 0/12。 详见 retained-generation-launchers/HANDOFF.md。

## 2026-11-22 已发布密钥代跨包升级后的正式 Main 冷读

Core b57e5bccfe 在 ARM64 Root 39:8195025 从 09851262d5 升级。两包密钥读取器清单相同。解包停机后沿 20ea89bb-deb1-4809-bb3a-f285cf967417 续配，三份启动脚本按发布回执恢复，19 份维护记录 HMAC 均通过。正式 Main 冷启动读回两代快照 1795290300532、1795290311731，值为 24101 和 24102。现场 disabled、正常停机。旧版已派发布局且缺成功见证的原围栏，以及不同 cohort 的原围栏，各按原入口保留。冻结 0/12。 证据见 published-launcher-reinstall/HANDOFF.md。

## 2026-11-22 已发布密钥代的包维护通过解包，在续配时发现启动脚本差异

Core 09851262d5 以原发布回执、已装 cohort 和入包清单校验维护准入。ARM64 定向测试 89 项通过。在新安装 Root 39:8183920，同版本 deb 解包成功，正常停机，再沿原编号 4a4f366b-cedb-45df-8edf-d4a871ef3312 续配。布局阶段发现三份启动脚本的初始堆由发布时 256m 回到包内 1024m，配对拒绝。现场 half-configured、Main disabled、正常停机，42 个原文件冷读指纹一致。旧 Root 39:8169098 只读核验，仍须跨 cohort 迁移。冻结闭环 0/12。 证据见 generation-package-admission/HANDOFF.md。

## 2026-11-22 已发布密钥代的 Core 配置快照和包维护

ARM64 独立 Root 39:8169098 的正式 Main 在密钥代切换后读回旧快照 1795289323248 与新快照 1795289334086。随后同版本重装的 prerm、preinst 均拒绝 Root 生成的 systemd 凭据配置。dpkg 仍为 installed，原维护围栏 f791ff07-6fa2-4a19-97bf-cd2b39dc1757 处于 MAINTENANCE。现场 disabled、正常停机，42 个原文件的冷读指纹一致。包维护恢复待实现，冻结 0/12。 证据见 snapshot-generation-field/HANDOFF.md。

## 2026-11-22 Container 编排依赖去重与正式 Main 升级

Container d060603 取消 16 份 lib/ 重复 JAR，deb 从 16,454,006 降为 8,262,616 字节。JDK 21 的 133 项测试通过，PDE 目录布局与 ARM64 实装均加载 15 个类。原 Root 升级后保留快照，正式 Main 查询到原镜像及新增镜像，remove、purge、正常停机完成。进程正向运行仍为内部待验。冻结 0/12。 证据见 container-bundle-layout/HANDOFF.md。

## 2026-11-22 Core 旧安装的用户设备名与容器启动拒绝后的恢复

同一 ARM64 Root 上 e99caab 升级 a16b65c 后，包内 device_name 已修复为 generic-device，前后两次正式 Main 均读到原用户设备名；用户属性和原快照的内容及元数据通过核对。独立 Container 3ea6634 现场的 OCI 引擎在会话 keyring 阶段拒绝进程启动，随后 remove、解包、续配、冷启动 Main 查回原 ID、purge 均已核实。正向运行仍为内部待验，原六组件和绑定网关只读。详见 core-board-upgrade/HANDOFF.md 与 container-process-maintenance/HANDOFF.md。冻结 0/12。

## 2026-11-22 无以太网时的 Core 板型修复

Core a16b65c 已完成两种 ARM64 新安装的正式 Main 验证。仅 lo 时 SystemService 返回 generic-device、aarch64、eth0；有两个 dummy 有线接口时返回 enxboard0。原六组件仍装 e99caab，旧安装升级后的属性与用户覆盖仍待验。绑定网关 6910532 原五笔维护均已结束，停机冷读与上轮一致。见 core-board-install/HANDOFF.md。冻结 0/12。

## 2026-11-22 六组件原卷完成当前 Core 升级与合法 Main 实读

原 Root 39:6611544 已装 e99caab，六包运行源码与当前 WIP 对齐，Deployment 仅差说明文档。正式 Main 读回原九份快照及原业务包资源。47 笔 Core 维护的 854 条签名阶段和 319 个可变文件均核实。六包 264 个 JAR 全部配对。无以太网时安装器漏掉板型替换，kura.device.name 留下 device_name，须继续修正。当前六组件冷读为 `six-core-cohort/cold.py final`，见 `six-core-cohort/HANDOFF.md`。冻结 0/12。

## 2026-11-22 原六组件沿本现场 bridge 升级 agent

原 Root 39:6611544 的 agent 已由 5be64b7 升至 6910532，沿用原 bridge 532c124e 和 loader。解包后正常停机，原 Root 续配一次后再次正常停机。已核对原业务、18 个实际发行文件、4 个包钩子、46 笔 Core 历史及 835 条签名记录。新的六组件冷读入口为 `six-agent-cohort/cold.py final`。当前六组件与 WIP 的剩余产品源码差异集中在 Core d97260d → e99caab，Deployment 的后继仅改文档。详见 `six-agent-cohort/HANDOFF.md`。冻结 0/12。

## 2026-11-22 正式 Main 的容器编排与引擎离线停用

Container 3ea6634 修复专属 Unix socket 连接和离线客户端清理。ARM64 实装从原快照读回真实引擎内的停放容器，引擎离线时停用编排，恢复后原服务及冷启动 Main 均维持停用。133 项测试通过，remove、purge、正常停机已核对。容器进程执行与其他业务维护组合仍待验。详见 `container-engine-maintenance/HANDOFF.md`，冻结 0/12。

## 2026-11-22 Triton 远程模式解除多余本机服务依赖

ARM64 实装前版在无匹配执行器和解密服务时无法满足远程实例引用。7de1cc0 移除这两项，容器模式也移除未使用的执行器引用。正式 Main 沿同一快照完成真实回环 gRPC 健康和模型状态查询、端点停启、冷启动、remove 和 purge。119 项模块测试通过。macOS 独立 SCR 验收通过；按同一 Git 重建两个过期 YOFC 缓存输入后，两个下游 bundle 均为 ACTIVE，43 项下游测试通过。实际模型推理及容器/原生模式的正向执行仍待验。详见 `triton-remote-maintenance/HANDOFF.md`，冻结 0/12。

## 2026-11-22 同名 OPC UA 部署包热升级

旧包 52001 因缺旧 crypto 导出无法启用驱动，52002 安装完成后仍有三个 Milo fragment 未接入，实读失败。db7cedb 将重定位依赖直接声明在四个新版宿主上。52004 同名热升级和 Main 冷启动均通过原工厂读到 Milo 产品名，三个原安装号查询均为 COMPLETED。52003 卸载后保留两份历史 DP 归档。随后原配置跨 Debian 包升级再次实读，purge 与正常停放完成。PDE 依赖入口已统一到 9f914b4。详见 `opcua-deployment-upgrade/HANDOFF.md`。其余 provider/launcher 及六组件矩阵继续待验，冻结 0/12。

## 2026-11-22 OPC UA 部署包正式投递与卸载

在隔离 ARM64 上安装正式 Core、Deployment 和 Cloud。实装处理器安装 51001 后，Felix 登记 11 个 bundle，7 个 ACTIVE、4 个 fragment RESOLVED。Main 停启后沿原编号读回 COMPLETED，存档、提交标记、bundle ID 和驱动工厂均已核对。卸载 51002 完成，Felix 和 Kura 注册表均已移除该包，系统正常停放。详见 `opcua-deployment-main/HANDOFF.md`。同名部署包跨版及其他 provider/launcher 的维护组合继续待验，冻结 0/12。

## 2026-11-22 OPC UA 正式 Main 的节点读取与恢复

ARM64 实装修复 Milo 1.1.2 重定位依赖缺少 OSGi 声明，以及通道省略 attribute 时默认值未生效。WIP `107da42` 通过 10 项模块测试。原 Main 的同一 PreparedRead 在服务器停止时返回 ConnectionException，服务重启后读到新的时间。remove、解包和续配后，新 Main 用原工厂和同一份快照再次读取产品名与时间，随后 purge、正常停放。匿名回环读已验，签名加密、订阅、实际部署包投递及其他 provider/launcher 仍待验。见 `opcua-provider-main/HANDOFF.md`，冻结 0/12。

## 2026-11-22 正式 Camel 路由跨包维护和 provider 缺席时的快照

真实 dpkg 配置后继包时等待注册表锁超时，状态为 half-configured；原 Root 续配后，正式 Main 从同一编号恢复原路由并再次送达。另一 Root 在 Camel 已 purge、配置工厂缺席时由 Main 保存新快照，重装后从该新编号恢复既有路由并送达。每个 Root 的路由只提交一次。两版六个 JAR 相同，详见 `camel-provider-upgrade/HANDOFF.md`。其他 provider/launcher 和跨代换钥继续待验，冻结 0/12。

## 2026-11-22 Core 快照转换中断续办

Core `e99caab526` 修复了历史中已有密文时跳过最新明文的问题。ARM64 JVM 在编号 1 发布后被 SIGTERM 终止；旧发行 JAR 在同一目录返回 null，修复版保留编号 1 的完整指纹并恢复编号 2。新的 ARM64 deb 在独立内存系统通过正式 Main 读回运行与快照值 12002。模块及跨模块合计 389 项通过。详见 `snapshot-conversion-resume/HANDOFF.md`。50001 本轮仅冷读；跨代换钥及其他安装、恢复组合仍待验，冻结 0/12。

## 2026-11-22 Artemis XML 用户表快照与冷启动

原包关闭整份快照加密，0600 XML 中可直接匹配测试口令。临时开启整份快照加密后，新快照为密文。两种设置下均经正常关机、按原编号读回和 MQTT QoS 1 收发验证。开启加密时 Core 自动转换了原夹具 snapshot_0；已从同 Root、同摘要副本恢复字节、权限和 mtime，inode 与 ctime 已改变。当前停机读回为 `artemis-xml-snapshot/encrypted/cold.py`，证据见 `artemis-xml-snapshot/HANDOFF.md`。跨代换钥与历史转换的中断恢复仍待验，冻结 0/12。

## 2026-11-22 Artemis XML 配置热更新

在 50001 的 ARM64 卷复用既有发行包，正式 Main PID 1381 经 XML provider 在回环端口 22883 收发认证 MQTT，更新 brokerXml 后原端口关闭、22884 收发第二条消息；两次均在订阅端核验 QoS 1 和载荷。恢复原配置，两端口关闭，remove、purge 后正常停机。该卷的当前停机入口为 `artemis-xml-main/cold.py`，记录见同目录 HANDOFF.md。XML 用户表的持久化与跨代密钥处理仍列入 provider 盘点，冻结 0/12。

## 2026-11-22 正式 Main 上的 Artemis Simple MQTT

复用 50001 的 ARM64 卷和已有发行包。Artemis 七个 JAR 与包配对，正式 Main PID 6448 通过两个客户端完成两轮认证 MQTT 3.1.1 QoS 1 收发，中间停启 Simple MQTT bundle，端口随之关闭、重开。恢复原配置后端口关闭，实际 remove、purge 后正常停机。原业务目录、快照、凭据、维护回执已冷读。详见工作空间 `artemis-provider-main/HANDOFF.md`，该目录的 `cold.py` 是 50001 的当前冷读入口。XML provider 的自定义配置及其业务行为仍待实装验证，12 父项冻结 0/12。

## 2026-11-22 Core 移除见证已写入、保留目录尚未发布时的原位续办

Core `fb9b6760a4` 修复 prerm 在写完移除见证后重新分配暂存目录的问题。新钩子从原移除围栏定位见证，逐项核对 Root、原安装目录、暂存目录和移除记录；有部署历史时还校验签名及私有保管目录。发布采用禁止替换目标的改名，随后核对正式路径并同步父目录。ARM64 定向测试通过 79 项，涵盖内容相同但 inode 不同的替代目录，以及维护编号变更时的拒绝。

在独立 Debian ARM64 系统的正式 Main 上，业务包安装任务 `50001` 只提交一次。第一次故障注入因夹具命令位于 noexec 的 /run 而未命中，dpkg 使用系统 mv 并正常移除。这笔对照维护 `32e3fa84-b3f5-440e-9e3e-f906d1a0681b` 已按原围栏完成保留重装，单独归档。

随后同一 Root `39:8063827` 发起独立移除，编号 `000bc1d0-d35f-4572-94de-0d85f0e25a30`。在已写完见证、即将改名时，夹具对该笔 prerm 发送 SIGTERM。dpkg 记录子进程因信号终止，执行 abort-remove，Core 状态为 `deinstall ok installed`。正常关机后冷读确认：正式保留路径尚未出现，原暂存目录为 `39:8071960`，业务目录为 `39:8068535`，见证、暂存副本、原业务文件和两份凭据均可按原指纹核对。

原 Root 重启后，沿此编号续办，原暂存目录直接成为正式保留目录，设备号和 inode、移除记录及暂存业务副本均一致。沿同一笔移除围栏重新安装 Core，再装回同版本 Deployment。只读观察组件经正式 Main 得到 `GET install/result 50001 COMPLETED`，Felix 查到 `fixture.history.staged`。最终 Core、Deployment 均 installed，Main disabled/inactive，系统退出 0；停机读回四个原业务文件和两份凭据的身份、摘要与时间戳。

本项验证了移除见证已落盘至正式目录发布之间的进程中断。全套 provider、launcher、typed broker 与六组件联合生命周期仍有内部缺项。12 父项冻结闭环 0/12，外部延期仍限真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 Core 原生 purge 遇到业务包挂载时拒绝，停机后沿原维护编号续办

独立 Debian ARM64 系统复用 Core `8894de2ca2` 和 Deployment `1b043a4` 的发行包。正式 Main 受理新任务 `49001` 一次，原 handler 返回 `GET install/result 49001 COMPLETED`。Root 为 `39:8041092`。停止 Main，依次移除 Deployment、Core。Core 进入 `deinstall ok config-files`，原业务目录由维护编号 `4e937f6d-923f-479c-bfb8-40c0631035ff` 保管。

在单次 dpkg 进程的私有挂载命名空间内，把已保管的业务 DP 自绑定为只读挂载。已安装的 postrm 识别到该挂载并返回 1，dpkg 状态为 `purge ok config-files`，审计输出为空。正常关闭系统后，独立只读挂载核对原目录及其四个文件、常规备份、移除记录、两份凭据和三份密钥服务文件，身份与内容均符合移除时基线。

再次启动同一容器和原系统卷，核实挂载已解除、维护编号及全部指纹仍匹配，再执行一次原 purge 请求。dpkg 返回 0，Core 状态为 `unknown ok not-installed`，Deployment 为 `config-files`。原保管目录、保留副本和 Core 的 postrm 已清除。密钥服务仍保存同一笔 remove 围栏、日志密钥和前代包历史；两份凭据亦保持原 inode、摘要和时间戳。系统第二次正常退出 0，最终状态已冷查。

本次覆盖从 config-files 发起 purge、postrm 拒绝、正常停机和原 Root 续办。业务任务的完成回执在 purge 前核对；成功 purge 按包语义清除该业务目录。此项不覆盖删除目录进行到一半时的进程中断。原 48001 现场仍按其保留重装交接冷查。冻结 12 父项、闭环 0/12，外部延期仍限真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 Core 移除后保留重装，48001 沿原目录读回 COMPLETED

沿上一轮的 Debian ARM64 原卷和容器续办，Root 为 `39:8007036`。先装入 Core `8894de2ca2`，用发行包核对四个实装 dpkg 钩子。因 Debian 包依赖先移除 Deployment，然后移除 Core。dpkg 返回成功，Core 进入 `config-files`。移除维护编号为 `753e06e8-3932-4a1d-ba7b-39ec7f7f5f95`。原 packages 目录在 Core 安装文件系统的私有目录里保持 `39:8011751`，常规保留副本为 `39:8037268`。业务 DP、注册表、锁和完成回执的文件身份、内容与时间戳逐一匹配。

沿这一笔移除围栏执行原生 unpack 和 configure，Core 依次为 unpacked、installed。配置恢复了原 packages 目录，随后重新安装原 Deployment `1b043a4`。显式启动正式 Main 后，只读观察组件从已注册的 handler 得到 `GET install/result 48001 COMPLETED`，并从 Felix 查到原业务包 `fixture.history.sealed`。48001 仍只有首次安装的一次派发。

Main 最后为 disabled/inactive，系统正常退出 0。冷查确认两包均为 installed、原维护编号已进入历史、围栏和私有保管目录已清除。四个业务文件及两份凭据的摘要、inode、属主、权限、链接数及时间戳均与上一轮升级前的基线吻合。

ARM64 上 78 项定向测试通过，涵盖交换目录后注入中断、按原维护号续办，以及 purge 时拒绝替换目录。本现场执行了正常移除和保留重装。原生 dpkg 在上述交接点中断后的恢复、带完成业务回执的原生 purge 和非标准注册表布局仍待验证。停放的 48001 保留供原编号只读查询。原 7fd 维持正常停机和 41 输入／16 回执。12 父项冻结闭环 0/12。外部延期仍限真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 Core 原位升级后，正式 Main 沿原目录读回已完成的部署任务

在 Debian ARM64 的正式 Main 上，安装任务 `48001` 只提交一次。原生 dpkg 将 Core 从 `ac9b8bb` 升到 `76f0c6b`，Deployment 为 `1b043a4`。解包时，Root 为 `39:8007036`，原 packages 目录为 `39:8011751`，暂存副本为 `39:8016294`。配置完成后，正式 packages 路径仍指向原目录。显式启动新 Main 后，原 handler 返回 `GET install/result 48001 COMPLETED`，Felix 查到原业务包 `fixture.history.sealed`。

云端部署回执绑定注册表目录的路径、设备号和 inode。此前的升级代码复制目录内容后清退原目录。新版本用已有签名维护记录绑定原目录，在同一 Core home 内原子交换目录；历史中的同名文件优先，新增的发行文件先校验再补入。ARM64 上 52 个定向测试通过，其中一项在实际目录交换后注入异常，验证沿原维护记录续办和目录被替换时拒绝继续。本次原生 dpkg 实装走正常升级路径，云端回调由本机夹具接收。

Main 已正常停止，保持 disabled/inactive，容器退出 0。只读挂载冷查确认业务 DP、完成回执、注册表、锁及两份凭据的内容和文件身份与升级前一致。下一处缺口是有完成回执时 Core 移除后保留重装能否沿原目录查回同一任务。非标准目录布局也尚待实装验证。冻结 12 父项、闭环 0/12，外部延期仍限真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 未决安装回执下的 Core 移除、直接 purge 与 dpkg 选择状态

独立 Debian ARM64 系统的 Root 为 `39:7997146`，实装 Core `796e0ba` 与 Deployment `1b043a4`。正式 Main 接受一次 47001 并完成业务包安装。独立的 47002 也只提交一次。在 Felix 同步发出其目标 bundle 的 INSTALLED 事件时，测试探针核对原 job 回执并中断 JVM。重启后原安装服务读回 47001 COMPLETED、47002 UNKNOWN，后者的私有暂存 DP 和原未决回执保留。

正常停止 Main，移除 Deployment，消除了 Debian 对 Core 的包依赖。分别执行原生 `dpkg --remove kura-core` 和 `dpkg --purge kura-core`，二者都进入已安装 Core 的 prerm，因原部署发布未决返回 1，并调用 postinst abort-remove。Core 实装状态仍为 installed，没有生成 /var/lib/kura-retained，dpkg 审计为空。两次失败后的完整选择状态分别为 `deinstall ok installed` 和 `purge ok installed`。

沿原 Root 重装同一 Deployment，正式 Main 按原编号再次读回 47001 COMPLETED、47002 UNKNOWN。重装 addon 后 Core 的期望状态仍是 purge。取消本夹具的测试移除请求，将 Core 的选择恢复为 install。19 个 Core 配置历史文件的 inode、mtime、摘要逐一相同。Main 随后保持 disabled/inactive，容器正常退出 0。冷读验证 dpkg 选择及安装状态均为 install installed，已完成业务归档、未决输入副本、两份回执、注册表、凭据等 12 个文件的身份、时间戳和内容均与维护前相同。

本轮证明的是已安装 Core 在安装类业务回执未决时的拒绝路径；两次调用都在 prerm 返回，未执行成功删除。下一步应检查只有已完成业务回执时，Core 维护成功后能否保留回执绑定的注册表目录身份并读回原结果。该问题应独立核对；本现场保持停放。原六组件、绑定网关及历史未决分别从各自原入口只读核对，7fd 保持停机、41 输入／16 回执。冻结 12 父项、闭环 0/12。外部延期仅原三项。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 原生 dpkg 在云端卸载未决时升级、移除、purge 和恢复 Deployment

在独立的 Debian ARM64 systemd 安装上，Core `796e0ba` 和 Deployment `c77e34a` 的正式 Main 接受业务包安装 46001，随后只接收一次卸载 46002。Felix 同步发出该业务 bundle 的 UNINSTALLED 事件时，探针记录原回执摘要并终止 JVM。旧 handler 在同一 Root 读回 46002 UNKNOWN。失去完成回执的卸载保持未决。Root 为 `39:7987236`。

在 Main 停止后，dpkg 实际尝试重新解包同版本 Core，旧 prerm 和新 preinst 均报告必须先处理原发布回执，dpkg 返回 1，Core 仍为 installed。Deployment 的后继包 `1b043a4` 解包成功。保持 unpacked 状态正常关闭网关，冷读确认原业务回执和原 replace 围栏。原 Root 重启后，生成器仍将 Main 置于 masked-runtime，沿原围栏配置一次，随后 dpkg 审计为空。真实 remove 进入 config-files，purge 进入 not-installed，启动顺序中的 deployment 行已撤去。沿同一 Root 重新安装后继包，恢复一行注册和四个发行 JAR。

再次显式启动正式 Main，后继 handler 按原来源和编号读回 `GET uninstall 46002 UNKNOWN`，新旧 handler 的类摘要分别匹配各自 deb。Felix 中已查不到目标，磁盘业务归档和注册项均保留。各阶段核验原卸载回执、DP、注册表、锁、两个凭据文件和三份派发／中断标记，共 9 个文件的摘要、inode、权限、链接数及时间戳。最后 Main 为 disabled/inactive，容器正常退出 0；最终包状态及上述文件已只读核对。

本轮覆盖业务卸载回执未决时的同版本 Core 拒绝和 Deployment 生命周期。未执行 Core 移除或 purge，也未在原生 dpkg 上验证安装类未决回执。46002 保留原编号，后续仅停机读回。六组件、原绑定网关、42002、44002 和 45001 各自在原现场核对。原 7fd 保持 disabled、停机、41 输入／16 回执。冻结 12 父项、闭环 0/12。外部延期仍限真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 云端安装 45001 在归档发布后中断，原 Main 安装现场重启恢复

隔离 ARM64 网关的正式 Main 通过已注册的云端 RequestHandler 接受一次安装，编号为 `45001`。回执已持久化为 `phase=returned` 后，测试夹具在同一工作线程发布归档、同步目录、即将替换注册表时暂停 JVM。归档摘要与提交的 DP 相同，当前注册表与受理时的 inode 和摘要相符，待发布注册表已包含新包。用该 JVM 的 UID 中断进程，退出码为 137。中断后原容器保持运行；JVM 已退出。实装 Core 的 `--check-stopped-writers` 在这时返回 1，指出必须先处理原发布回执。执行前后的磁盘指纹相同。

沿原容器、文件系统 Root 和数据卷 `39:7983752` 重启正式 Main，按原编号读取 `GET install/result`，结果为 `COMPLETED`。原 pending 回执的 inode、摘要和 mtime 与最终完成回执相同，原暂存注册表也原样成为正式注册表。发布过的归档和四个出厂归档指纹一致。启动日志记录本地 DeploymentAgent 按新注册表装载业务 DP，Felix 读回 `fixture.returned.pair 1.0.0`。云端 EXEC 只提交一次。Main 收到 TERM 后停止，容器正常退出 0，原卷已只读复核。

本次验证了已落盘的成对发布回执及 Core 停机写入检查。带未决业务回执运行原生 dpkg 的升级、移除、purge 及相应维护恢复仍待实测。六组件停机入口继续使用 six-deployment-receipt-upgrade/cold.py，绑定网关继续使用 bound-agent-packaged-receipt-field/cold-business.py。先前的 42002 和 44002 分属各自原 Root，本轮仅停机核对。原三现场、原运行进程及 7fd 的 41 输入／16 回执已核对。冻结闭环 0/12。external deferred 仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 原六组件 ARM64 网关完成 Deployment 升级，正式 Main 读回原业务包

原 Root `39:6611544` 从 Deployment `de17bd5` 升至 `1b043a4`。本次直接使用上轮已核对源码的 deb。正式 dpkg 解包后，Main 处于 masked-runtime、inactive，Deployment 的 replace 围栏和生成器硬链接对应 inode 7978837。沿该围栏配置一次后，dpkg 审计为空，Main 和 agent 恢复 disabled、inactive。其余五个组件版本和 Core 的 46 笔原维护编号均与升级前一致。

显式启动一次正式 Main，探针通过 OSGi 服务读回 Felix 中的原业务包、活动 bundle 及其资源 `retained application resource`。本地和云端两个发行 bundle 各有三份类字节与 deb 相符。原业务 DP、注册表及启动顺序均已核对。随后正常停止 Main 并关闭原容器，退出码为 0。冷读核对 15 个实装文件、原 82 个保护文件、两个凭据文件指纹及 319 项可变文件。319 项的内容、身份和修改时间均与升级前相符，原 46 笔 Core 历史的 835 个阶段文件通过签名校验。

后续从本目录的 cold.py 复核六组件。原容器将 /usr 从自身可写层绑定到系统 Root，停机卷单独读取不到其中的四个文件。冷读器已按原容器完整 ID 读这四项，其余 11 项取自原卷；修正后在容器停机状态完成核对。

本轮六组件现场没有待处理的云端安装或卸载。仍待验证真实待处理回执存在时 dpkg 的维护准入与原回执保留，以及成对发布回执已落盘时的中断恢复。42002 和 44002 分属两处已停放的 Root，继续按各自原编号只读续查。绑定网关此次只读核对，6910532 的五笔维护、三代来源、原任务 SUCCEEDED 和原 OFF 均已确认。原 7fd 停放，41 输入、16 回执。冻结闭环 0/12。外部延期仍限真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 云端安装在 Felix 接单后退出，按原 Root 和编号读回结果

隔离 ARM64 正式 Main（UID 122，CapEff=0，NNP=1）通过本机探针调用实际注册的 RequestHandler。测试卷 `39:7974636` 上，44001 正常安装并取得完成通知及完成回执。独立的 44002 只发一次。同步收到目标业务 bundle 的 INSTALLED 事件后，夹具锁住注册表锁文件。待 Felix 已能查询到目标包，磁盘尚无对应注册项，Linux /proc/locks 又显示同一个 Main PID 正在该 inode 上等待写锁时，夹具令原 JVM 退出 77。在同一挂载中启动另一个 JVM，只读查回 44001 COMPLETED 和 44002 UNKNOWN。Felix 此时查不到后者，四个出厂包和 44001 均可用。停机后原完成回执、原未决回执、待发布的 DP 副本、注册表及五个归档的身份和摘要与中断时相符。读回 JVM 收到 TERM 后退出 143，容器退出 0。正式发行包四个 JAR 与实装逐字节核对，JDK 21 全仓 259 项测试通过，零失败、零跳过。

本次退出点在 Felix 已返回、原工作线程尚未取得发布锁。原编号对应的成对发布回执已经写入后再中断的恢复路径，当前由定向测试验证。本轮使用本机通知接收器，并在同一个容器挂载上重启 Main。原六组件仍装 Deployment de17bd5。下一步沿原维护围栏核对后继 Deployment 包能否在六组件现场升级并保留业务 DP，以及持有安装回执时各维护入口的行为。42002 和 44002 均保留 UNKNOWN，只能沿各自原 Root 和编号读回。绑定网关 6910532 维持停放，五笔维护、三代来源、原任务 SUCCEEDED 和 OFF 已核对。原三现场与原 7fd 已保全，7fd 保持 disabled、正常停机、41 输入和 16 回执。冻结 12 父项、闭环 0/12。external deferred 仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 同一 Main 内的云端安装和本地卸载等待注册表发布

Deployment 本地提交 `ea8da2c` 将同一 Main、同一注册表的本地及云端 Felix 变更串行到注册项和归档处理结束。读回和云端通知仍在各自原路径。异步队列中的出厂归档在取得执行权后重新核对注册 URL。本地卸载入队遭拒会释放本次包名，避免后续请求一直显示已在卸载。

在独立 ARM64 发行镜像的正式 Main 中（PID 1、UID 122、有效能力为零、NNP=1），本机探针通过已注册的云端 RequestHandler 提交安装 `43001`。夹具持有注册表的 POSIX 文件锁，等到 Felix 已能查询新包、磁盘注册表仍只有四个原包时，通过独立的 DeploymentAgentService 请求卸载同一个包。线程栈捕获到本地 DeploymentAgent 在 DeploymentPackageRegistry.dispatch 上处于 BLOCKED，此时安装尚未发出完成通知。释放文件锁后，43001 返回 COMPLETED，本地卸载也完成；Felix 包、注册项和归档均消失。原卷 `39:7966465` 正常 TERM 停放，退出码 143，四份出厂归档与发行输入摘要逐份匹配，注册表没有 pending。正式 deb 的四个 JAR 与安装文件逐字节一致，JDK 21 全仓 257 项通过，零失败、零跳过。

此次实测顺序为云端安装先进入 Felix、本地卸载随后到达。反向次序、本地与云端跨进程，以及云端安装在 Felix 接单后进程退出的持久判定均不能从此结果推出。后续先接云端安装的同编号只读判定和对应的实装中断点。原 42002 保持 UNKNOWN，沿 felix-uninstall-receipt/cold.py 只读续接。原绑定 agent 6910532 的五笔维护、三代来源、原任务 SUCCEEDED 和 OFF 已停机冷读。原六组件及原三现场已核对，7fd 维持 disabled、正常停机、41 输入及 16 回执。12 个父项冻结 0/12；external deferred 仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装证据](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 Felix 已执行云端卸载后，Main 重启按原编号返回 UNKNOWN

隔离 ARM64 正式 Main 在原测试卷 `39:7959247` 安装了测试 DP（42001）。42002 仅派发一次卸载。在同步收到目标业务 bundle 的 UNINSTALLED 事件时，夹具令 JVM 以 76 退出。沿同一容器挂载、原卷和来源启动另一 JVM，通过实际注册的 RequestHandler 只发 GET，读回 `42002 UNKNOWN`。此时 Felix 查不到原包，磁盘上原归档和注册项仍在；注册项、五份 DP 及未决回执的 inode、权限、mtime 和摘要均与中断时一致。四个出厂 DP 可从 Felix 查询到，日志显示未决包的自动安装被拒绝。两次 Main 均以 UID 122、零有效能力、NNP=1 运行。正式 deb 的四个 JAR 与实装逐字节核对，运行 handler 类匹配。JDK 21 全仓 254 项测试通过，零失败、零跳过。

本项覆盖云端卸载在实际 Felix 事件与应用层完成回执之间中断，以及同一挂载上的 Main 重启。云端安装在 Felix 已接单、应用尚未登记完成时的持久判定，以及跨本地/云端入口的并发派发，仍需单独验证。42002 封存为 UNKNOWN，仅沿原 Root、原编号读取。冷读检查保留卷的原始文件，不在其他 Root 执行业务查询。绑定网关 6910532 的五笔维护、三代来源、原任务 SUCCEEDED 和 OFF 已在停机状态复核。原六组件沿原围栏停放，原 7fd 继续 disabled、正常停机、41 输入及 16 回执。保留 12 父项，冻结闭环 0/12。external deferred 仍仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装证据](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 Deployment 云端安装和卸载在原任务结束前保持占用

Deployment `d8ce761` 修正了两个排队问题。旧版云端卸载在提交给执行器后就清除了占用标志；安装入口也会先覆盖共享参数，再检查能否受理。当前 handler 在检查包和调用 hook 前取得本次维护的占用，排队和执行使用本次请求的参数与卸载对象，直到执行和通知返回才释放。下载完成后的自动安装也检查占用。组件停用时取消尚未执行的任务。GET install 在卸载期间保持 IDLE。

在独立 ARM64 发行镜像中，正式 Main 以 UID 122、有效能力为零、NNP=1 运行。通过 /load 提供来自 Cloud 正式 deb 的 base provider，满足 Deployment 对 MQTT DataTransport 的引用。探针在本机调用实际注册的 RequestHandler.doExec，以本地通知接收器在回调返回前保持工作线程。41001 安装真实 Felix 业务 DP，读回包内资源并看到原包名的 IN_PROGRESS；41002 卸载与 41003 安装被拒绝。41004 卸载原 DP，等待通知时 41005 卸载被拒绝。仅 41001、41004 返回 COMPLETED。四个出厂 DP 及注册项恢复，业务 bundle 和已安装归档均已移除。进程正常 TERM 停放，原卷冷读核对四个 DP 的发行摘要。发行包四个 JAR 与容器内的文件逐字节一致，运行中的 handler 类与 deb 内容匹配。JDK 21 全仓 251 项测试通过，零失败、零跳过。

本轮验收的是单个已注册 handler 的并发受理、状态和生命周期。实装中的 41003 使用未暂存的包名，另有定向测试在输入文件已准备好时验证排队中的安装拒绝竞争请求。云传输通知由本地夹具接收；进程重启后对已派发 Felix 操作的持久判定仍待实施，先前的 UNKNOWN 均按原编号封存。六组件原卷的 Deployment 继续为 de17bd5。绑定网关继续停放，五笔维护、三代来源、原任务 SUCCEEDED 与 OFF 已冷读。7fd 保持 disabled、正常停机及 41 输入／16 回执。12 父项冻结 0/12，external deferred 仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [正式 Main 检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-22 当前 Core 全量验证与 HTTPS keystore provider 的同卷回退、升级

Core `796e0bacf5` 在 Debian ARM64、UID 1000、JDK 21 和 Maven 3.10.1 上离线执行 `-Posgi-it verify`。82 个模块构建成功，2158 项测试通过，其中真实 Equinox 68 项，失败、错误、跳过均为零。包含本版新增的旧式双硬链接恢复用例。与本版正式 deb 对照，41 个 Core 插件的 1,208 个 class 内容相同；Equinox 用到的配置和 keystore JAR 均与该次模块输出逐字节相同。

在同一正式容器 Main 中，瞬时停用 keystore bundle 后，HttpsKeystore 服务注销，回环 HTTPS 拒绝连接。重新启动同一 bundle，服务编号从 84 变为 248，Main 的 PID 与启动时间保持。重新取得的服务用 localhost 私钥签署随机挑战，原证书验签成功，新的 HTTPS 连接出示同一证书并返回 200。

专属卷 Root `39:7909345` 随后通过两个完整 ARM64 发行镜像从 796e0ba 回退至 ac9b8bb，再升回 796e0ba。两版均从真实服务验证签名，并通过回环 HTTPS 核对证书指纹。各版运行中的 bundle 实际返回的 PendingStorePassword.class 与本版镜像对应的正式 provider JAR 匹配，两个 class 的摘要不同。三份原快照、HTTPS 密钥库和两份身份文件的 inode、内容、权限、属主、大小和 mtime 在各阶段一致。各 Main 为 UID 122，NNP=1，有效能力为零，全部正常 TERM 停机。 原绑定网关及六组件停放，冻结 0/12。[对应运行记录](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-22 ARM64 Docker 发行输入与启动器分层

Docker 896b976 在 Maven 复用同一工作目录时按所选输入发布。旧版和当前 Core 双向切换后的 deb、provider JAR、启动器与各自来源配对；带遗留 DP、禁用 DP 和缺失指定 DP 三种边界已验证。固定包只换启动器时 395,674,305 字节的安装层命中缓存。四包 235 个 JAR 与发行输入配对。原绑定 agent 的 6910532 升级沿既有编号完成；本轮停机冷读核对五笔维护、三代来源、SUCCEEDED 和 OFF。完整父项冻结 0/12。[Docker 实装检查点](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-22 旧版 Docker 的 PKCS12 双硬链接恢复

旧版 Core d97260d035 的正式 Main 在独立 ARM64 卷 39:7855626 上写入随机口令配置时中断，留下两条同 inode、0600 的加密记录。原容器普通启动退出 1，停机核对五份原快照、业务库和密钥均保持。

维护镜像使用 Core 796e0bacf5 和 Docker 393b089。显式维护入口取得原实例锁，子进程以 kurad 身份核对配置路径、实际库的 inode 和内容指纹、业务 PID 及密文摘要。改用其他 Root、PID 或摘要均被拒绝。原输入成功拆分两个名称并同步目录，两份密文仍与原记录相同；同输入再次执行，两份记录的 inode 都保持。普通启动器原有单链接检查继续生效。

随后显式启动原容器和原 Main。原业务钥签名通过原证书验证，第六份快照记录已恢复的口令，待办记录均已退出。原业务库 inode 7856657 与中断时相同，最终正常 TERM 停机。另在独立 ARM64/JDK 21 进程用同一份已打包 provider JAR，在维护临时文件同步完、改名前以及改名后、目录同步前分别终止 JVM，沿同一组输入完成恢复。该试验为进程终止。ARM64 keystore 单元测试 97 项、容器启动器测试 28 项通过。四个包中的 235 个镜像插件 JAR 与发行输入配对。

本次覆盖旧版两条完整名称、同一私有 inode 的改密记录。单一名称、额外硬链接或其他未配对布局继续保留原门禁。原六组件 d97260d035、原绑定网关 6910532、原 7fd 均停放。12 父项冻结闭环 0/12，外部延期仍限真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [实装检查点](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 当前 Core 在 ARM64 上的完整 OSGi 验证

Core 原发行源码 ac9b8bb80c 的首次全量验证在跨模块配置测试中出现 5 项失败。测试仍期望旧式双流加密调用。Core `37613e040c` 仅修订测试夹具和原有的 6 处调用断言，沿用 XML 对照、快照编号、文件权限和非法目标拒绝检查。该测试类 82 项定向通过，随后在隔离 Debian ARM64 上以 UID 1000、Maven 3.10.1、JDK 21.0.12.1 离线完成 `-Posgi-it verify`。82 个模块构建成功，2157 项通过，含 68 项真实 Equinox 集成测试，失败、错误、跳过均为零。上轮完整构建跳过的两个 SystemService 路径用例本次使用专属 tmpfs 执行。明文和加密快照写失败、keystore 第二个记录名发布失败的断言均通过。

Equinox 测试目录中的配置和 keystore JAR 分别与本次模块产物逐字节相同。与当前 ARM64 deb 对照，两组件的 122 个 class 全部相同，各归档的成员内容差异只有清单中的 Bundle-Version 时间后缀。另将 deb 插件目录中全部 41 个 org.eclipse.kura.* JAR 与同名模块产物比较，1,207 个 .class 文件逐个匹配，归档内的其他文件内容也只在清单版本后缀上有差异。第三方插件另计。旧双硬链接恢复记录在既有容器的正式启动器上仍有准入问题，六组件及各 provider/launcher 的其余安装维护组合继续按原回执验收。

原绑定网关保持 6910532，停机冷读沿同一笔升级编号 7a1e4339-aaad-4ee0-94fc-8db58592881f 确认三代 source-pairs、五笔维护及原任务 SUCCEEDED、远程 OFF。六组件原 Root 39:6611544 仍装 d97260d035，冷读 46 笔维护和 835 条签名。7fd 保持正常停机，历史 41 输入和 16 回执。冻结闭环 0/12，外部延期仍为原三项。 [构建与逐包对照](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式容器 Main 在随机改密快照写入中断后恢复原业务钥

Core ac9b8bb80c 把同一份加密恢复记录分别同步并原子发布到前后两个指纹名称。两个名称的 inode 独立，权限 0600。原 PID、配置路径、实际路径、文件身份和内容指纹继续配对。旧版使用硬链接，在旧配置和 store.save 均打不开已换口令的 PKCS12 时，实装容器启动器的状态检查会拒绝启动。新版有 96 项 keystore 测试通过，和上一版 Core deb 对照，仅 keystore provider JAR 变化。新镜像四包的 235 个插件 JAR 与 deb 配对。

在独立 ARM64 测试卷 39:7766080，正式入口三次启动同一容器的 Java PID 1，使用同一业务 PID 和证书。首次用正式工厂创建 RSA 业务钥，注册随机改密，读回配置快照并正常停机。第二次启动，测试 OSGi 观察器在真实配置写线程同时经过 FilesystemKeystoreServiceImpl 和 ConfigurationServiceImpl.writeSnapshot、出现暂存文件时使测试 JVM 退出 76。停机卷上的五份原快照保持，暂存文件 0 字节，两份恢复记录各自只有一个链接，后继业务库 inode 为 7767200。第三次沿原卷启动，Main 生成第六份正式快照。快照口令与 store.save 一致，与此前快照口令不同；可打开原业务库，原钥签名通过原证书验签。已发布 PKCS12 的内容和 inode 保持，两份恢复记录均退出。测试卷正常 TERM 停放，退出 143；中断产生的空暂存文件仍在且未参与快照枚举。

旧双硬链接记录另经新版 provider 在独立同 Root 进程读回、恢复和验签，换 PID、同字节换 inode 均拒绝。已有双链接未决的旧容器在正式启动器这一关仍会停下，本轮未实现旧容器自动迁移。中断实测发生在文件已创建、尚未写入内容的时点。该试验使用新合成业务钥，测试卷独立于原 Docker 业务卷和原六组件卷。

当前测试卷停机读回 pkcs12-container-resume/joint.py parked。原 Docker 业务卷继续沿 docker-launcher-config-publication/runtime.py cold。原六组件仍为 d97260d035，沿 snapshot-publication/cold.py 读回 46 笔历史、835 条签名。绑定网关仍为 6910532，五笔维护封存、原任务 SUCCEEDED、开关 OFF。单包移除号仍只沿 pkcs12-retained-root-readback/check.py cold。12 个父项冻结闭环 0/12，外部延期仍限原三项。 [实装检查点](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 Alpine 启动器在 Equinox 配置不完整时停止

旧容器启动器在模板已存在但读失败时仍发布了 18,816 字节的 bundle 列表。Docker a71f3cf 改为先复制模板，再让已安装的生成器追加 bundle 列表；文件同步成功才改名，目录同步成功才继续启动。27 项容器回归通过。旧版和当期 Core 的隔离 ARM64 夹具都验证了未改名时文件同步报错保留旧配置，以及改名后目录同步报错时完整配置已可见。撤去故障后正常发布得到相同摘要。两处 EIO 由独立 Python 驱动定向注入。

四份当前发行包与镜像输入配对，235 个插件或 sibling JAR 逐一匹配。原卷 Root 39:6566861 在本轮同一容器中经历拒绝和恢复。故障只设在该容器可写层的模板，保留原模板，正式启动入口退出 1 后冷读不到运行配置。原卷复核后启动同一容器，入口夹具恢复经摘要配对的模板并执行正式入口。PID 1 为 UID 122 的 Java，有效能力为零、NNP=1，HTTPS /admin/auth 返回 200。四个原业务 bundle 为 ACTIVE，原四个部署包已登记。Java 实用的 21,004 字节配置与单独生成结果逐字节一致，属主 122:122，权限 0600。正常 TERM 停放退出 143，旧容器保持原停放状态。停机冷读原卷的三份快照、四份身份和原业务资料，并核对新容器层的模板、启动器和运行配置摘要。

最新 Docker 原卷冷读入口为 docker-launcher-config-publication/runtime.py cold。原六组件继续沿 snapshot-publication/cold.py。原绑定网关五笔维护和三代来源已冷读，原任务 SUCCEEDED、开关 OFF。单包移除围栏继续沿 pkcs12-retained-root-readback/check.py cold。正式 Main 随机改密与快照联合中断仍待验。本轮保留 12 父项，冻结闭环 0/12，外部延期仅原三项。 [实装检查点](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 Core 配置快照完整写入后原子发布

Core d97260d035 将快照写入同目录私有暂存文件。加密模式直接向 AES 流写 XML。完成认证标签和文件同步后原子发布，在 POSIX 文件系统同步父目录。ARM64、JDK 21 上分别中断明文和加密写入，覆盖已有编号和创建新编号共四种场景。中断前后独立读取进程都能用原快照口令签名，完成发布的后继快照也能签名。配置组件 304 项、离线恢复工具 74 项测试通过。

原六组件 Root 39:6611544 经维护号 9ff19a93-2f26-46c6-9039-0bcaf8f3c282 升级。正式 Main 在 9 份原快照、保留上限 10 的现场通过注册的 ConfigurationService 写入 1795273664995，读回口令打开原业务 PKCS12，并以原证书验签。Main 停机后，仅撤下本轮快照和探针，9 份原快照、原业务库和 store.save 的指纹保持。六组件正常停机，46 笔维护、835 条签名阶段通过冷读。

最新六组件停机读回使用 snapshot-publication/cold.py。单包移除仍沿 pkcs12-retained-root-readback/check.py cold，绑定网关沿 bound-agent-packaged-receipt-field/cold-business.py。独立写进程在发布前被终止时，可留下权限受限且不被快照枚举的暂存文件。正式 Main 本轮验证正常写读；业务库随机改密、其配置快照写入与 Main 进程中断连为同一笔的恢复仍待验。保留 12 父项，冻结闭环 0/12，外部延期仅原三项。 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 单包 Core 移除后的 Root 配对核验

原单包 ARM64 夹具的移除围栏与 removal-home.json 均指向 5201d2d4-df9f-4387-a82b-787e7e194c8b。启动原容器后，machine-id 摘要及 Root inode 7724412 匹配，设备号从 1048716 变为 2097163。核验在包操作前结束，容器正常关机，退出 0。停机前后的两次冷读均确认包状态为 config-files、原移除围栏仍在、保留的六个文件逐一匹配移除时的 SHA-256。

这个编号的保留重装和重装后验签仍待原 Root 配对成立。当前单包停机只读入口为 pkcs12-retained-root-readback/check.py cold。原六组件继续使用 pkcs12-package-admission/cold.py。绑定网关继续使用 bound-agent-packaged-receipt-field/cold-business.py，其 6910532 后继升级已封存，原任务 SUCCEEDED、开关 OFF。冻结闭环 0/12，外部延期维持原三项。 [检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Core 包维护在复制前保留原 PKCS12 改密文件

Core c5381c2e55 已在原六组件 ARM64 Root 39:6611544 实装。PKCS12 已经替换、store.save 尚未更新时，真实 dpkg 升级在复制前拒绝。原六包保持 installed，正常停机后核实原文件身份，重启后在原测试库恢复同一随机口令并验签。沿旧 prerm 已建立的维护号 4fede114-d501-4969-b465-f6b8c1e67749 完成后继升级。独立 Core 单包容器中，真实 dpkg 移除在建立围栏前拒绝；恢复后正常移除，config-files 与保留区 6 份文件已停机冷读。

85 项 ARM64 定向回归通过；另有两项夹具核实围栏建立后才出现恢复记录时仍拒绝复制并保留原编号。六组件最新冷读为 pkcs12-package-admission/cold.py，45 笔维护、816 条签名阶段。新单包现场沿 pkcs12-package-admission/core-only/cold.py。正式配置快照与维护并发、包装钥跨代继续内部 pending。冻结 0/12，外部延期维持原三项。[包维护和冷读检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 PKCS12 随机改密中断后沿原文件恢复

Core 9450cd883f 已修复 PKCS12 替换后、随机口令尚未写入 store.save 即退出可能导致的原钥不可读。ARM64 独立临时库验证替换前、口令写入前后、配置确认后退出，以及配置起初已过期时的连续两次进程中断。恢复沿原文件与 PID，同字节不同 inode 和其他 PID 在两份常规口令均不可用时均被拒绝。配置回调使用测试接收器，正式 Main 另行验证原注册服务、实装类和原业务私钥签名。95 项 keystore 测试通过。

原六组件已升级、正常停机，44 笔维护的 797 条签名阶段通过冷读。最新入口为 pkcs12-random-recovery/cold.py。在未决改密期间进行 Core 包维护，以及真实配置快照跨中断和包装钥跨代，继续内部 pending。冻结闭环 0/12，外部延期仍限原三项。[发行与实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 三个实装启动入口处理配置同步失败

Core 09691dad70 已在原六组件 Root 39:6611544 升级。三个实装启动器使用正式凭据，在私有临时单元的 fsync 返回 EIO 时均退出 1，保留原配置和 writer 状态。恢复正常同步后，正式 Main 以 UID 997 运行，生成的配置与独立发布器摘要一致，HTTP /admin/auth 为 200。15 项 ARM64 启动回归通过。目录同步失败后已改名的新文件和下一次启动的处理另有定向测试。

Core 升级后，原加载顺序保持，锁由正式注册表检查重新建立。最终六包 installed，Main 和 agent 均 disabled、inactive，正常停机后核对 43 笔维护、778 条签名阶段、319 份运行文件和 101 个夹具对象。最新只读入口为 launcher-writeback/cold.py。冻结闭环 0/12，外部延期维持原三项。[实装与启动检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 当前 Core 实装与 ARM64 全量 OSGi 基线核对

上次完整构建 `ba84bdcfb4` 的 ARM64/JDK 21 日志摘要与原回执一致，82 模块、2151 项通过、2 项跳过。当前实装 Core `1af242d3e8` 相对该版的 51 个 Git 路径改动全部位于 kura/distrib。两个正式 ARM64 deb 的 233 个 JAR 路径与 SHA-256 完全相同，原六组件 Root `39:6611544` 停机只读挂载后，dpkg 登记的 233 个 Core JAR 也逐一匹配当前 deb。

对 123 个发行载荷差异和六份 dpkg 控制文件逐项冷读。118 项原字节匹配。三个启动脚本只有安装时堆参数不同；八份安装暂存输入已按 postinst 的清理步骤退出，其七份对应 systemd 单元在同一停机容器的 /usr 层核对通过。安装脚本本身随暂存目录撤下。

在新的断网 ARM64 容器按模块运行本次变更的 15 个发行测试模块，共 189 项通过。cohort 测试首次通过通用发现入口运行时缺少仓库参数，22 项初始化失败；改用源码规定的 --repository 入口后 22 项全部通过，计数只取此次结果。上次全量构建跳过的两个 SystemService 方法已在原脚本要求的 /opt/eclipse/kura 专用 tmpfs 内，用当前源码、Maven 3.10.1 和 JDK 21 单独执行，2 项通过、0 跳过。历史全量与本次定向结果分别保留。

六组件一直停放，未触发包操作或 Main 启动。原绑定网关仍为 SUCCEEDED、OFF；7fd 保持正常停机、41 输入及 16 回执。12 个父项冻结闭环 0/12，外部延期仍限原三项。 [构建、发行差异与实装配对](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Cloud 配置发布中断后复用同一暂存文件

ARM64 旧发行包 `e683e71` 在应用配置文件已同步、尚未发布时退出，即使续办成功，应用用户目录仍留有一份完整副本。Cloud `d969371` 按原文件代次和本次目标内容识别暂存文件。续办验证已写入的字节，只补余下的部分。已有文件和首次创建各测发布前、发布后退出，修订版四种情况均完成，暂存副本为零。内容冲突时保留现场；确认属于本次写入的短文件可沿原 inode 续完。独立 Debian ARM64 上的八种站点设置输入也已通过。

原六组件 Root `39:6611544` 进行了两次停机续办。第一次尝试截停 dpkg 子进程时，测试程序所在 /run 挂载为 noexec，配置正常完成，只记普通安装。后续用实际目录锁使正常 dpkg 钩子分别留下 half-installed 和 half-configured。在各自中断状态下，以 kurad 单独运行取自实装 postrm 或 helper、经 SHA-256 配对的 Python 程序，并在指定行使进程退出。该工作进程的定点退出由测试驱动执行。两次重启后的续办均使用正式 dpkg 命令。

移除时 false 已发布、目录同步尚未执行。停机读回无暂存文件，续办后配置 inode 7680583、内容及完整指纹均保持。安装时 true 已写入暂存 inode 7681023，正式配置仍为 false，Cloud 尚未登记。停机重启后同一 inode 成为正式配置，八个业务 JAR 与旧版相同。最终正常 purge 并复原原配置。六包 installed，Main 与 agent disabled、inactive，dpkg 审计清洁，停机退出 0。319 份运行文件仅属性文件 mtime 改变，42 笔维护的 759 份签名、101 个夹具对象和原凭据已读回。冻结闭环 0/12，外部延期仍限原三项。 [发行包及两次停机证据](actual-passive-addon-dpkg-rollback-checkpoint.json)

## 2026-11-21 Cloud 原生卸载撤回云连接能力，原 Root 中断续办与正式菜单已验证

Cloud `e683e71` 修复了原生包卸载后正式 GWT 仍显示 Cloud Connections 的问题。原六组件 ARM64 Root `39:6611544` 从旧版 `1caad20` 升级。新 deb 的八个业务 JAR 均与旧包一致，postrm 内含与安装路径相同的配置更新脚本。维护以 kurad 写入能力值，保留独立站点属性、文件权限和扩展属性。purge 从 config-files 继续时保留卸载后新增的站点设置。

持有原注册表锁时，真实 dpkg 移除 Cloud 载荷后返回失败。正常停机并只读核对，Cloud 为 half-installed，Core 有两个待处理路径，Cloud 注册行、旧启用值和已安装 postrm 均在。重启后从该状态只续办移除，注册行退出，能力值为 false，Cloud 为 config-files。处理原 Core 触发器后审计清洁。随后 purge、重装当前版本、直接 purge，均按预期切换同一设置。正式 Main 中同一管理员可访问 Device 和 System Logs，Cloud Connections 已隐藏。包关闭标志后才进行浏览器验收，夹具原 854 字节配置在验收后复原。

正式包在隔离 ARM64 上验证八种属性文件输入，覆盖空文件、缺文件、续行、CRLF、旧版文件与站点追加配置。独立属性测试用日志输出接收器代替 systemd 日志；原六组件的 dpkg 运行使用真实 systemd。最终六包 installed，Main 和 agent 均 disabled、inactive，正常停机退出 0。原 319 份运行文件仅属性文件 mtime 变化，42 笔维护、759 份签名、101 个夹具对象及两份凭据通过停机核对。冻结闭环 0/12，外部延期仅原三项。 [修复、实装与停机冷读](actual-passive-addon-dpkg-rollback-checkpoint.json)

## 2026-11-21 确认 Cloud 包清除后残留标志会显示并打开正式 GWT 云连接菜单

原 ARM64 六组件 Root `39:6611544` 保持 Cloud 包已清除，直接复用既有卸载回执。以 kurad 在原 854 字节配置后补回此前记录的 34 字节，文件摘要与原 purge 后的摘要完全相同。显式启动正式 Main，Chromium 使用已改密的原夹具管理员登录 /admin/console。Device 正常可用，Cloud Connections 菜单可见，点击后显示云连接页面。两次观察均限制在原回环端点。

停止 Main，核对文件身份、原前缀和完整后缀后撤回这 34 字节。重启同一安装并用同一账号登录，Device 和 System Logs 可用，Cloud Connections 菜单已隐藏。GWT 的 denali.init 读取 SystemService 实际属性，EntryClassUi 同时检查云管理权限和会话中的能力标志。Core 默认值为 false。当前 Cloud deb 的 postrm 只删除注册表行，未在实际卸载时撤销安装写入的 true。修复目标是 Cloud 包的原生移除路径，须覆盖升级、卸载失败续办、保留站点配置和 purge 后重新安装。

本轮两次启动均未创建业务任务或改密。六包最终 installed，Main 和 agent disabled、inactive，正常停机退出 0。319 份运行文件逐项对照，仅原属性文件的修改时间变化。42 笔维护的 759 份签名记录、101 个夹具对象与凭据均由停机卷读回。冻结闭环 0/12，外部延期仍限原三项。 [浏览器和停机核验](actual-passive-addon-dpkg-rollback-checkpoint.json)

## 2026-11-21 八个可选包在原六组件卷联合升级，解包停机后续配并清除

原 ARM64 Root `39:6611544` 使用 16 份已核对 SHA-256 的 deb，依次安装八包前版、解包共同分支八包后继版本。八包为 Artemis、Camel、Cloud、Container、OPC UA、Position、Triton 和 YOFC Runtime。解包后正常停机，八包均为 unpacked，Core 有两个待处理路径触发器。原加载顺序、注册表锁、35 个新版 JAR 和 59 项待修正的包代码权限均已只读核对。

重启后在原 Root 配置八包，八包同时等待 Core；处理触发器后十四包均 installed，35 个 JAR 与发行件逐一匹配，权限清单无差异。随后移除八包，八包均进入 config-files，再执行 purge。最终原六包 installed，八个可选包的载荷目录、维护脚本和 dpkg 登记均已清除。原四行加载顺序恢复，原注册表锁保持，dpkg 审计清洁，Main 和 agent 全程 disabled、inactive，正常停机退出 0。

Cloud 安装在原应用配置末尾增加了 34 字节。原生 remove 和 purge 后 `kura.have.cloud.connection=true` 仍在。夹具复原以 kurad 核对原 854 字节摘要、文件身份和完整后缀后，只撤回这 34 字节。319 份运行文件的内容、权限和属主均与开始时一致，仅该配置文件的 mtime 变化。此次覆盖真实包生命周期，卸载后正式 GWT 的 Cloud 菜单仍待核验。42 笔维护的 759 份签名记录、101 个夹具对象及两份凭据停机读回通过。12 个父项冻结闭环 0/12，外部延期仍为原三项。 [包版本及两次冷读](actual-passive-addon-dpkg-rollback-checkpoint.json)

## 2026-11-21 原六组件在 firewall-only 和完整 Networking 之间切换后续办 Core 触发器

原 ARM64 Root `39:6611544` 使用 Networking 和 firewall-only 的同一构建 `83f237e`，Core 为 `1af242d3e8`。从完整 Networking 切到 firewall-only 后正常停机。停机读回确认 Core 等待处理三个路径触发器，firewall-only 等待 Core。两份 Root 回执与配置尾部逐字节对应，原配置前缀摘要一致。原卷核对了启动脚本，原停机容器的 /usr 层核对了 systemd 单元。重启后只处理本次积压的触发器，15 项包代码权限恢复；启动脚本为 root:root 0700，kurad 和 kura-key-recovery 均无法读取或执行。

清除 firewall-only 后按原版本装回完整 Networking，处理触发器后 44 项代码权限符合 Core 安装策略。两个包分别在自己生效期间独占原启动文件。原 sibling 加载顺序和锁恢复，两个能力回执均已退出，六包均 installed，dpkg 审计清洁。319 份运行文件的内容、权限和属主与开始时一致，仅 kura_custom.properties 的修改时间变化。Main、agent 和 firewall.service 均 disabled、inactive，六组件正常停机退出 0。停机复核了 42 笔维护的 759 份签名、101 个夹具对象及原凭据。六组件隔离网络的 IPv4、IPv6 规则导出始终为空。另一个已配置防火墙现场的 44 笔发布和 3 条规则已单独只读核对。

原绑定网关仍停放，6910532 对应编号 `7a1e4339-aaad-4ee0-94fc-8db58592881f`，原任务 SUCCEEDED、远程 OFF、三代来源与上次停放一致。原三现场与 7fd 停机证据已复核，7fd 为 41 输入、16 回执。12 个父项冻结闭环 0/12；外部延期仍为真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [维护与停机核验](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 原六组件完整移除后沿同一编号恢复 Core 皮肤

原 ARM64 Root `39:6611544` 已完成 Core `1af242d3e8` 的整包保留数据重装。使用与已安装版本一致的六个正式 deb。移除 GWT、Wires、Deployment、Networking、agent 和 Core 后，六包均为 config-files，原运行目录已撤下。Core 的保留副本内有原 GWT conffile 登记、定制图标与非包站点图片。四组续接夹具按原围栏临时保管，101 个对象均已逐项核对。

六包联合解包后正常停机。只读挂载确认六包均为 unpacked，四个发行图标均以 .dpkg-new 等待处理。两份测试文件的原内容位于保留副本中。移除回执和重装围栏使用同一编号 `1b8d270e-0a1d-45f7-b02a-13c5512a04a4`。该状态下核验了 740 份既有签名记录和保留副本内的 254 份运行文件。

重启后沿该编号先配置 Core，再按原顺序配置 sibling 和 agent。使用 dpkg 的 confold 保留本地配置选择。Core 恢复了定制图标和站点图片，GWT 配置后另三个原先删除的图标继续缺失。两种运行账号读取的摘要均与输入一致。已核实并移除两份测试输入，恢复原有的四个配置图标缺失状态和四组续接夹具。最终六包 installed，dpkg 审计清洁，Main 和 agent 均 disabled、inactive，正常停机退出 0。42 笔维护共 759 份签名记录，319 份运行文件的内容、属主和权限与开始时一致，只有 kura_custom.properties 的 mtime 改变。原加载顺序、两份凭据和 85 项代码条目均已冷读。

原绑定网关仍停放，五笔维护封存，原任务 SUCCEEDED、远程 OFF。原三现场和 7fd 的停机状态、41 输入与 16 回执已复核。后续继续核对 firewall-only 与完整 Networking 切换时的独立配置、Root 启动入口和待处理代码权限触发器。仅保留原三项外部延期，12 个父项冻结闭环 0/12。 [移除、解包与重装核验](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Core 升级保留 GWT 定制图标与站点皮肤

原六组件 Root `39:6611544` 已实装 Core `1af242d3e8`。升级前在原本为空的 console/skin 放入一个有别于发行默认值的有效 PNG 和一份独立站点图片。正式 dpkg 解包后，两份原件均可从同一维护编号的恢复副本中读回，GWT 的四项 conffile 登记与原包版本配对。配置后，两份文件的字节、属主、组、权限和 mtime 均与输入相同；kurad 和 kura-key-recovery 分别读出了原摘要。其余三个原先缺失的图标在升级中继续缺失。

Core 的三个维护钩子现在携带同一份皮肤保留脚本。它记录捕获时的 GWT 配置文件登记，恢复时核对当前登记，保留已到位的新包文件，并把缺失的站点文件逐项恢复。若站点的两个版本冲突且缺乏 dpkg 决定依据，原副本继续保留。ARM64 的 53 项定向测试通过。另从新 deb 提取脚本，配合具有真实 dpkg 配置状态的轻量 GWT 夹具，验证保留数据重装、联合解包后按 confold 配置、remove 至 config-files 和 purge 四种情况。联合解包保住了用户修改和删除选择；purge 后仅恢复非包站点图片。完整 Core 保留数据重装中的皮肤恢复仍待同 Root 整包验收。

已逐项核实并移除两份测试输入，夹具恢复到四个已登记 favicon 均缺失的原状。原加载顺序保持，六包 installed，Main 和 agent 均 disabled、inactive，正常关机退出 0。冷读验过 41 笔维护的 740 份签名记录、319 份运行文件、两份凭据、101 个夹具对象及 85 项代码条目。原绑定网关仍为 6910532，五笔维护封存、三代来源配对、原任务 SUCCEEDED、远程 OFF。原三现场和 7fd 均已复核。冻结闭环 0/12，外部延期仍限原三项。 [新包、原编号及停机核对](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 GWT 独立 purge、原皮肤配置与 Core 保留缺口

原六组件 Root `39:6611544` 对已装 GWT 单独执行 purge。开始时 dpkg 登记的四个 favicon 配置文件均缺失。测试在空的 console/skin 内放置了一份可单独识别的站点文件。GWT 清除后，其包脚本和 JAR 目录已删除，Wires、Deployment、Networking 三个 sibling 目录和站点文件逐项保持。Core 收到 console、siblings 和 libexec/addons 三条触发路径，一次处理完成。

同版 GWT 重新安装时恢复四个默认图标，并把 management-ui 追加到注册表末尾。Core 触发器自动修复 12 项权限。为恢复夹具，取得原锁后逐项核对四个新默认图标的指纹、测试文件和两份注册表，再恢复原注册顺序和四个配置文件缺失的原状。该复原是现场维护步骤。四个 conffile 的 dpkg 登记与维护前完全相同。最终六包 installed、pending 为空，Main 与 agent 均 disabled、inactive，正常停机退出 0。冷读核对 85 个已装代码条目、319 份运行文件、101 个夹具对象、两份凭据及 40 笔维护的 721 份签名记录。

另在一次性 ARM64 环境中，从 Core `b4ba0e06b9` 正式 deb 的 preinst、prerm、postinst 提取出相同的保留脚本。分别沿升级和保留数据重装的路径调用该脚本，维护回调在两例均恢复，console/skin 下的测试站点文件和 favicon 均未进入恢复副本。证据覆盖包内脚本，其范围不含整包 dpkg 的历史缺失归因。下一项优先修复 Core 对现有皮肤内容的保留与恢复，并核对管理员删除的配置文件、联合解包时 dpkg 新文件和已清除组件的边界。完整台账保留 12 个父项，冻结 0/12，外部延期仅原三项。 [安装回执与保留脚本覆盖](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 三个 sibling 的移除、purge 与停机后触发器续办

原六组件 Root `39:6611544` 保留 GWT，将 Wires 和 Deployment 移除到 config-files，随后 purge 两包并直接 purge 已安装的 Networking。三包卸载后，Core 的 dpkg 记录仍有 siblings、libexec/addons 和 bin/firewall 三条待处理路径。正常关机后，以只读方式确认三包已清除、GWT 原目录保持、原注册表只剩 management-ui。重启后执行一次正式 dpkg 触发器，Core 回到 installed，三个已清除的组件目录保持缺席。处理前后 Main、agent、密钥 socket 和恢复服务的 systemd 活动时间及调用标识一致。

Networking 移除时在原配置末尾追加 126 字节能力停用块。读回其 Root 私有回执，核对停用块与回执编号配对，剥离该块后的原配置字节与卸载前 SHA-256 一致。沿原顺序装回三个正式包后，配置文件恢复原摘要，停用回执已撤销。Core 触发器自动修正 77 项重装产生的代码权限，注册表恢复原字节与顺序，锁仍为 inode 7632058、root:root 0600。

最终六包 installed，pending 为空，Main 和 agent 均 disabled、inactive，正常停机退出 0。两次冷读均核对 319 份运行文件、两份凭据、101 个夹具对象与 40 笔维护的 721 份签名记录。最终还核对了 77 项重装条目和 7 项保留条目。在停机卷上分别切换到 kurad 和 kura-key-recovery 的实际 UID/GID 和补充组，两者均可打开三包的 28 个 JAR，逐包内容与正式 deb 相符，Root 专用防火墙启动入口均拒绝读取。此项验证文件读取权限，OSGi 激活沿用原有独立证据。

原绑定网关继续停放，五笔维护封存、三代来源可读。原三现场、7fd 的正常停机状态及 41 输入、16 回执均已复核。新触发器的 GWT 独立 purge、firewall-only 模式及其余 provider/launcher 组合继续留在内部台账。冻结闭环 0/12；外部延期仅原三项。 [包状态、触发路径和冷读记录](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 原六组件 ARM64 包维护自动恢复 70 项代码权限

原六组件安装的 Core 已升至 `b4ba0e06b9`，Networking 已升至 `83f237e`。Core 根据 dpkg 文件清单核对 sibling JAR、libexec、console 及防火墙入口。完成 Core 安装时记录带签名的 configured 回执，绑定安装 Root、原维护编号和包脚本。触发器失败后，dpkg 以普通 configure 续办时先核对这份回执，再单独恢复权限。

在原 Root `39:6611544`，GWT、Wires、Deployment 的包操作留下 31 项差异。持有原权限锁时 dpkg 触发器返回 1，Core 进入 half-configured。释放锁后只续配 Core 一次，31 项全部恢复。Main、agent、密钥服务 socket 和恢复服务的 systemd 调用标识及活动时间均与续办前一致。

联合维护时旧 Networking preinst 因 Core 已有待处理触发器，在解包前退出。新 Networking preinst 识别四个已登记的权限触发路径，继续核对四组 broker 的归属、脚本、socket、service 和协议。在 Core 已挂起 siblings 触发器时，原卷成功解包并配置 Networking 后继版，余下 39 项由正常触发器恢复。Networking 与 firewall-only 两个 deb 的业务载荷、权限和属主逐项等同上一版。本轮在原卷安装 Networking，firewall-only 只核对发行包。

最终六包 installed，Main 和 agent 均 disabled、inactive，正常关机退出 0。冷读核对 70 项相对于各自解包后的 inode、字节和 mtime，注册表锁在两次权限恢复中保持 inode 7632058、root:root 0600。40 笔 Core 维护的 721 份签名记录、319 份运行文件、两份凭据和 101 个夹具对象通过核验。ARM64 两组 Core 定向测试共 39 项通过，Networking 另有 7 项包内准入用例通过。

绑定网关沿原编号 7a1e4339-aaad-4ee0-94fc-8db58592881f 完成的 431dedc → 6910532 升级保持封存，五笔维护和三代来源回执已停机复核，原任务 SUCCEEDED、远程 OFF。7fd 保持正常停机，41 输入、16 回执。完整台账保留 12 个父项，冻结 0/12。后续仍需核对新触发器在移除、purge 和其余组件组合中的实际行为。外部延期仍限真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。 [发行包与原卷冷读](actual-native-wires-retained-reinstall-checkpoint.json)


## 2026-11-21 排队的 sibling 注册表请求在 Core 切换目录后退出

12 个 sibling 仓的注册表脚本现在以原 framework 目录为工作目录。取得 flock 后同时核对公开目录和锁文件与原目录、打开的锁描述符是否配对。13 个正式 deb 的载荷变化均限于注册表脚本，每个 postrm 的内嵌副本已逐包核对，原业务 JAR 字节均保持。

ARM64 上的 install、remove、check 在原目录替换和同目录锁替换两种情况下均拒绝旧请求。使用已发行 Core `8f2952d302` 的 preinst 目录切换代码和新 Networking 包的脚本，在隔离 Root 确认旧请求进入内核等待队列。旧目录切换后，旧 remove 返回 1，两代注册表均保持，新请求在新锁释放后返回 0。这个对照在夹具中同步了进程调度。

原六组件 Root `39:6611544` 实际联合升级 GWT、Wires、Deployment 和 Networking。四包解包后核对了 Deployment 的原 Root 过渡凭据和 Main 的临时 mask。正式配置返回 0，注册表和锁 inode `7613316` 保持。配置期间的观察未取得等待进程记录；随后在同一 Root 单独确认四个已安装脚本的 check 同时排在该 inode，释放后全数成功。

停机发现四包覆盖了 70 项 Core 代码权限，涉及 30 个 sibling JAR、38 个 libexec 条目及两个 console 目录。已单独按已安装 Core 的权限规则修复这些条目，保住原 inode、文件内容、时间戳中的 mtime 和原注册表锁。包操作自动恢复这些权限仍为内部待办。最终六包 installed，Main 和 agent 均 disabled、inactive，冷读核对 319 份运行文件、两份凭据、101 个夹具对象及 39 笔维护的 702 份签名记录。新入口为 `sibling-registry-waiter/cold.py`。冻结 0/12。 [发行包、内核等待与原卷冷读](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Core 升级遇到持有 sibling 注册表锁的进程时保留原安装

Core `8f2952d302` 在分配暂存目录、发布恢复副本和切换原 Core 目录时取得现有注册表的独占锁，并在发布和切换前核对登记文件的内容、权限、属主、组和修改时间。ARM64 两代正式包对照中，旧版在独立进程持锁时仍通过这三步，新版均拒绝；登记顺序在复制后改变时也拒绝发布。41 项定向测试通过。

原六组件 Root `39:6611544` 的正式 dpkg 在锁 inode `7599906` 被独立进程持有时拒绝解包。原 Core `46e5c9543a` 仍为 installed，原目录和注册表保持，新增暂存副本为零。释放锁后正常停机，冷读原 38 笔维护的 684 份签名记录。重启沿原维护号 `8608465c-37ba-4776-864b-51f0edf6e993` 解包并配置成功；原锁随旧目录进入恢复区，正式 Networking 检查在新目录创建锁。最终锁 inode 为 `7613316`，四行注册表及权限保持。

最终六包 installed，Main 和 agent 为 disabled、inactive。停机核对 319 份运行文件、两份凭据、101 个夹具对象以及 39 笔维护的 702 份签名记录。最新停机入口为 `sibling-registry-core-lock/cold.py final`。本次覆盖已持锁的写入者和复制后的登记变化；已打开旧锁并排队的进程跨目录换代尚未验收。冻结 0/12，external deferred 仅原三项。 [正式包对照与原卷冷读](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 原六组件在 sibling 写回失败后沿原维护号恢复

Core `46e5c9543a` 在复制 sibling 前打开暂存文件系统，四个目录发布前用 `syncfs` 检查写回结果。原六组件卷 `39:6611544` 升级 Core 时，现场只对该维护号暂存目录的 syncfs 注入一次 EIO。dpkg 返回失败，冷读 Core 为 half-configured，其余五包 installed。GWT、Wires、Deployment 和 Networking 四个目录均未发布，原恢复副本完整，当前编号已有 17 份签名记录。重启沿 `232e8e77-373d-4bb9-b826-5203f862dc3a` 续配一次后，四个目录的 30 个文件恢复，原 37 笔历史的 666 份记录逐文件一致。

Core 单包升级后，sibling 注册表保留四行和原权限，原锁文件缺失。正式 Networking 脚本执行一次 check 后按设计新建 root:root 0600 空锁，注册表文件的 inode、时间和内容均保持。锁 inode 已变化。旧锁被持有时跨 Core 换版的互斥连续性仍待验证。

最终六包 installed，Main 与 agent 均 disabled、inactive。停机读回 319 份运行文件、两份凭据、101 个夹具对象及 38 笔维护的 684 份签名记录。当前只读入口为 `sibling-restore-syncfs/cold.py final`。此次为定点注入写回错误；磁盘满与硬断电沿用原外部延期。 [实装包、原编号及冷读](actual-native-wires-retained-reinstall-checkpoint.json)
## 2026-11-21 原绑定网关在完成回执已有两个硬链接时恢复后继包

原绑定网关由 `431dedc` 升至 `6910532`。沿经授权的维护编号 `7a1e4339-aaad-4ee0-94fc-8db58592881f`，正式 dpkg 在完成回执建链后，只对删除暂存名的 unlink 返回了一次 EBUSY。停机读回 half-configured、原 pending 和同一份 0600 回执的两个硬链接，启动检查拒绝。重启后沿原 Root、原编号只续配一次。包恢复 installed，状态为 REINSTALLED，pending 和暂存名均已清除。完成回执保留 inode 7585379、mtime 和原摘要，链接数由 2 回到 1。

第三代来源回执指回第二代，第二代指回第一代。100 个原对象中，94 个完整指纹保持，5 份授权或指针文件按计划更新，另一个变动是 source-pairs 父目录。四个已安装 dpkg 钩子的摘要均匹配新包。两次停机冷读的五笔维护 JSON 摘要全部一致；原任务 SUCCEEDED，原 OFF 版本保持。网关正常停放，数据库和中心全程停放。此轮验证后继包维护，Main、agent 保持停用。建链前中断及目录 fsync 失败仍只有隔离测试证据。最新只读入口 `bound-agent-packaged-receipt-field/cold.py final`。冻结 0/12。[实装检查点](actual-native-agent-bound-business-removal-checkpoint.json)

网关停机后，原 SQLite（69,632 字节）和 WAL（12,392 字节）的 SHA-256 均与该笔维护意图一致。在 ARM64 隔离内存盘以只读连接查询两份副本，SQLite 快速完整性检查为 ok，执行表只有原任务一行，状态为 SUCCEEDED。三代来源回执逐代匹配各自的意图、后继包、身份和前代指针，四个目录均为 root:root 0700，三份回执均为 root:root 0600。复核入口为 `bound-agent-packaged-receipt-field/cold-business.py`。

## 2026-11-21 已绑定 agent 恢复重装回执的硬链接与目录同步中断

旧版在回执写完但尚未建立最终硬链接时续配遇到 FileExistsError；链接已建但暂存名仍在时，由于文件有两个链接而拒绝。另一个缺陷是首次目录 fsync 失败后，第二次配置会跳过该同步并清除 pending。agent `6910532` 只在原安装、原意图和 install-admitted 阶段匹配时继续：核实 Root 持有的 0600 完整回执，确认暂存和最终名称的 inode 及链接数，将原文件发布并同步目录，再清除 pending。内容不完整或两个名称对应不同文件时保留现场。

ARM64 原生包回归 144 项通过。从新 deb 提取实际 postinst 内嵌类，分别在同版本和后继版本夹具的建链前、建链后退出子进程。四个现场均沿各自原 Root、原编号恢复为 REINSTALLED，保留原回执 inode 和字节；systemd 和业务检查使用发行测试夹具。原绑定网关仍装 `431dedc`，保持正常停放，四笔已闭环维护冷读一致。该网关的只读入口仍为 `bound-agent-package-interruption/cold.py final`。冻结 0/12。[包与恢复检查点](actual-native-agent-bound-business-removal-checkpoint.json)

## 2026-11-21 已绑定 agent 在重装回执落盘后中断，沿原编号续配

原绑定网关的三笔维护均已 REINSTALLED。本次经授权为同版本维护单独登记 `ae9f4d4e-dad1-4be4-80ca-e6634b86748c`，复用实装包 `431dedc` 和原初始化。真实 dpkg 在私有挂载命名空间内写成重装回执，随后 unlink 原 pending 文件遇到 EBUSY。停机冷读为 half-configured，回执和 pending 同时存在，状态查询为 INSTALL_ADMITTED，启动检查拒绝。

原 OverlayFS 重挂后设备号从 1048716 变为 2097163，原 backing 摘要匹配。沿该编号续配一次，dpkg 回到 installed，pending 清除，查询为 REINSTALLED。完成回执的 inode、mtime、ctime 和摘要保持；跨两次停机读回，四笔维护的全部 JSON 文件摘要一致。100 个原对象指纹、两代来源回执、原任务 SUCCEEDED 和原 OFF 版本均通过。网关正常停机，Main 与 agent 停用；中心与 PostgreSQL 全程保持原停放状态。已有 ARM64 发行包无须重建，定向回归 5 项通过。最新只读入口为 `bound-agent-package-interruption/cold.py final`。冻结 0/12。[实装检查点](actual-native-agent-bound-business-removal-checkpoint.json)

## 2026-11-21 已绑定网关第二代来源回执与正常停放

原网关在保留第一代来源回执的情况下安装了 agent `431dedc`。沿用原初始化和本次维护编号 `65ed1487-76c1-499c-8eac-4c9995c15c55`，暂停后从 installed 状态只读续验。当前指针指向第二代，第二代按编号和摘要指回第一代，第一代无前项。98 个原对象中，92 个完整指纹保持，5 份代码授权或指针文件按计划更新。`source-pairs` 父目录增加第二代子目录，原 inode、属组、权限和链接数保留。两代各有一份完整回执。

正式 Main、agent 显式启动，各自重启计数为零。回环 HTTPS 返回 200，agent UID 991、有效能力零、NNP=1，运行二进制匹配发行包。原任务 `523ec79a-731b-4bb6-b274-9008a750b34d` 在网关与 PostgreSQL 均为 SUCCEEDED，中心仍只有原来一笔任务，原输入与结果密文指纹一致。原 OFF 决策及版本保持。网关和数据库正常停机，中心全程停放；停机后按原容器冷读两代回执、当前指针和 OFF 版本。ARM64 release 定向测试 26 通过、0 失败、3 忽略，另有 820 项未在此筛选范围运行。最新只读入口为 `bound-agent-second-successor/cold.py`。冻结闭环 0/12。[两代来源与停机证据](actual-native-agent-bound-successor-checkpoint.json)

## 2026-11-21 原防火墙启动事务阻止包维护

在原临时安装 Root `39:7320076` 上执行当前 Core、Networking 与 firewall-only 发行包共同包含的只读维护检查。四种钩子共 12 种参数，九项拒绝继续，三种 postinst abort 返回保留。Networking 的打包提交与现分支仅差一份测试文件。这里实际运行的是包内检查，未启动 dpkg。第一次探测位于外层容器，结果已剔除；最终检查在 chroot 内先断言 Root 身份。前后均核实原 IPv4 回执 APPLIED、IPv6 未派发、原 44 对发布记录及三条规则保持。开机恢复和完整 Main 冷读仍待办，冻结 0/12。[原请求及包维护检查](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 当前四个网关包在原 Docker 业务卷启动

ARM64 镜像使用共同分支的 Core `71eb1087ae`、GWT `9de7a7b`、Deployment `8f5927e`、Wires `4f13cf1` 及原四份 DP。镜像内四包的版本、架构与 SHA-256 全部匹配，随四包进入插件目录的 235 个 JAR 逐一对上原 deb。原卷 `39:6566861` 启动后，正式 Java Main 为 UID 122、有效能力零、NNP=1，HTTPS 返回 200。DeploymentAdmin 查到四个原版本，四个业务 bundle 均为 ACTIVE。正常停机后冷读，四份 DP、注册表、四份身份文件和三个快照均与启动前一致。最新 Docker 卷读回入口为 `docker-current-gateway-release/runtime.py cold`。六组件、原防火墙 Root、完整安装维护矩阵沿各自检查点续接。冻结 0/12。[镜像与原卷实测](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 Alpine 启动器热更正式 Cloud 工厂，并在停机换版后重新注册服务

原 Docker 业务卷 `39:6566861`、现有 ARM64 镜像及只读 `/load` 目录验证了三个正式 Cloud deb 中的工厂 JAR。单独投放首版时，FileInstall 已安装 bundle；OSGi 缺少 `org.eclipse.kura.core.data.util`，没有注册工厂。补入同包的 Cloud 基础 bundle 后，第一版真实服务可调用。在同一 Main、同一 OSGi bundle ID 上替换第二版，先收到旧服务 244 注销，再收到新服务 245 注册。停机发布第三版，重开同一容器后如期注册；撤下后收到注销，并连续两次查到零个服务。三版的工厂实现类字节相同，限定版本不同，分别从原发行包逐字节提取。每次调用均由预期 bundle 返回原工厂 PID。

测试给基础 bundle 配置了第 4 级，发行包本身位于第 1 级；两者均无显式 start 标记。实测基础 bundle 仍为 ACTIVE，注册了三个服务，已有 MQTT 组件因配置无效报错。容器只有回环网络，未提交业务配置。原四个 DP、注册表和四份身份文件的指纹核对通过，三个原快照时间均早于本轮。原卷上仅三个目录的时间发生变化。正式 Main 为 UID 122、有效能力为零、NNP=1，HTTPS 为 200；夹具已正常停机，测试挂载目录已清空。最新读回 `docker-load-service-update/cold.py`。六组件继续沿 `site-provider-retained-remove/cold.py final`。G021 的 27 个 OSGi 过滤查询沿用原检查点，冻结 0/12，外部延期仍仅原三项。[启动、服务变更和原卷实证](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 站点自装的 OSGi provider 随 Core 保留式重装恢复

旧 Core 的 prerm 只保存 sibling 维护脚本，站点没有自带维护脚本时，即使保住顺序表也会失去 JAR。Core `71eb1087ae` 把受保护的 sibling 代码目录保存到同一卸载暂存区，沿用原有配对和 postinst 恢复。ARM64 旧版回归实际缺少目录，修复后 48 项定向测试通过。

在原六组件 Root `39:6611544` 将 SQLCipher JDBC 驱动与 SQLite provider 分别登记为两个站点目录。共同移除后，保留目录中有这两份原 JAR 和两行登记。六包重新解包即正常停机，冷读六包均为 unpacked、两份源 JAR 仍在，另有 253 份保留文件、两份凭据、101 个夹具对象和 126 条签名记录。重启后直接 configure 六包，沿原卸载维护号恢复，两个站点 provider 的相对顺序保留。正式 Main 按两个还原路径加载，明文和加密库原行以及加密页完整性均通过。

测试登记和额外副本已退役，原四行顺序恢复。原夹具文件归位后正常停机，六包均 installed，Main 和 agent 均 disabled。停机冷读通过 319 份运行文件、两份凭据、101 个夹具对象、八代 144 条签名记录。最新入口 `site-provider-retained-remove/cold.py final`。其他 provider/launcher、完整 Core/OSGi、已绑定 agent 维护和其余父项照原范围继续；冻结 0/12。[包、维护号与两个实际 OSGi 路径](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 原六组件共同移除、停机、原编号重装及三种数据库读回

Core 升级能保存 provider 加载顺序，保留式卸载曾漏掉 `framework/sibling-install-order`，现场自定义顺序会在重装时丢失。Core `8414993dc9` 将普通注册文件放入原恢复目录。ARM64 回归覆盖站点末行无换行、属组、权限、mtime、扩展属性、没有注册文件的旧布局及链接拒绝；相关 42 项测试通过。

原网关 Root `39:6611544` 实装修正版后，Core、agent、GWT、Wires、Deployment 和 Networking 一起移除，全部进入 `config-files`。正常停机后冷读 252 份保留文件、两份凭据、101 个暂存夹具对象及五代 90 条签名记录。重启后六包一次重装成功，沿原卸载维护号完成 reinstall。252 份文件内容全部恢复；Networking 维护改写的 `kura_custom.properties` 字节和权限恢复，mtime 有变化。两份本地 provider JAR 和两处旧测试目录按原 inode 归位。agent 此前尚未初始化。

正式 Main 同时核对原活动业务部署、H2、SQLite、SQLCipher 三条原始业务记录和加密页完整性。再次停机后六包均 installed，Main 和 agent 均 disabled。82 份重点文件中，仅 H2 数据库经实际打开后字节有变化。冷读 318 份运行文件、两份凭据、101 个夹具对象和六代 108 条签名记录通过。六组件入口改为 `core-remove-sibling-order/cold.py final`。本轮为保留式移除；已初始化 agent 的受控归档及其余 provider/launcher 组合按原台账续接。冻结 0/12。[原编号、包指纹与实际 Main](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 四个 sibling 在原业务卷共同 purge，停机后按原顺序重装

原六组件 ARM64 Root `39:6611544` 共同移除 GWT、Wires、Deployment 和 Networking。四包均进入 `config-files`，随后共同 purge。正常停机后的只读挂载确认 Core、agent 和原 SQLCipher 库仍在，注册表为空，原锁、82 份业务文件、两份凭据、四代 72 条签名记录及 101 个夹具对象均通过核对。

原系统重启后，从四份原始 deb 按站点顺序重装，恢复了四行注册表、0640 和属组 990。正式 Main 中两个 Deployment bundle 均读到原业务归档，原业务 bundle 为 ACTIVE。再次正常停机，Main 与 agent 均 disabled，82 份文件连同 inode、时间和内容均与本轮开始时一致。最新冷读入口是 `four-addon-business-purge/cold.py final`。Core 与 agent 的联合保留式移除、其余 provider/launcher 组合继续，冻结 0/12。[四包维护回执](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Core 与 Deployment 联合解包，正常停机后直接配置成功

Core `e8d57815e0` 在 systemd 报告 Main 已屏蔽时检查实际 FragmentPath。对 Deployment 的 early generator，核对同一 Root 的 schema 2 替换记录、生成器与原锚点的 inode 和内容、指向 /dev/null 的屏蔽、MainPID、ControlPID 及队列任务。时钟服务和 socket 继续沿各自原围栏核对。ARM64 用原 Deployment 生成器验证配对；时钟回归 97 项通过，4 项跳过。

原六组件卷 `39:6611544` 先解包 Core，再解包 Deployment，正常停机并重新启动同一容器。Main 仍被原生成器屏蔽。85 份维护期文件和编号 `1eecebe3-aabe-4833-8dc8-09e92e9a722f` 保持。一条 `dpkg --configure kura-core kura-deployment` 返回 0，生成器由 Deployment 正常退役。此前需要移除再安装 Deployment 的直接配置故障在该顺序已修复。正式 Main 以 UID 997 启动，两个真实 bundle 读回原业务注册。最终正常停机，Main 和 agent 均 disabled。四代 72 条 HMAC、82 份保护文件及两份凭据已冷读；两个历史测试目录和两份本地 JAR 仍按同卷暂存归位，101 个对象保留原身份。Deployment 用相同 Git 源码重新组包，版本推进，四个 JAR 摘要与前任相同。

六组件只读入口 `deployment-generator-joint/cold-maintenance.py`，独立防火墙仍沿 `firewall-ipv4-loopback-port/retained.py` 保持原启动命名空间。其余联合维护顺序、provider/launcher 及内部父项按原台账继续，冻结 **0/12**，外部延期仍仅原三项。[联合配置和冷读检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 部署回执阻止 Core 复制原文件，六组件按原维护号恢复

Core `ef207249bf` 在维护准入和 Main 停止后的写入者检查中识别标准包注册表的未结发布。Deployment `8f5927e` 提供停机续办入口，原存储属主持原回执 SHA-256，在注册表锁内完成剩余重命名。ARM64 的发行 JAR 实测同一安装、原始两份暂存文件；错摘要与 Root 调用均拒绝，原输入只提交一次。该隔离中断使用测试 DeploymentAdmin；原六组件实装后的正式 Main 另行核对两个真实 bundle 的注册表读入和原活动业务包。

Core 与 Deployment 同时解包时，Deployment 建立了配对的 systemd early generator 屏蔽。原 Core 配置在 `setup-layout` 结束后因时钟脚本 `UNSAFE_UNIT` 拒绝，Deployment 又依赖已配置的 Core。通过正式 dpkg 移除 Deployment、沿原编号 `c21c3730-171a-42b6-9f49-0a21d545f746` 完成 Core 配置，再装回同一个 Deployment deb。原四条阶段记录保持，原六组件 Root `39:6611544` 现已正常停机，冷读 54 条 HMAC、82 份保护文件及两份凭据。两份本地测试 JAR 和两个依赖 inode 的历史目录按同卷暂存后归还。最新六组件入口 `deployment-core-maintenance/cold-maintenance.py`，独立防火墙继续沿 `firewall-ipv4-loopback-port/retained.py`。Core deb 使用本地时间版本 `6.0.0~git20261121170344.ef20724-1`，后续安装先用 dpkg 比较版本。直接联合 configure 的生成器配对仍待修复。冻结 **0/12**，外部延期仍为原三项。[发行件、原阶段及停机续办证据](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 原六组件卷联合升级 Core 和 Networking，正式 Main 读回原业务

Root `39:6611544` 通过 dpkg 从 Core `5bd7710`、Networking `783a594` 升至 `00c3f8fe08`、`671a90f`。其余四包版本相同。正式 Main 以 UID 997、有效能力 `0x400` 启动，读取已注册的 `fixture.retained.business` 1.0.0 包、活动 bundle 的原资源和 H2 原业务行。随后正常停机，Main、agent 均 disabled。只读续接入口为 `six-nat-worker-upgrade/cold-maintenance.py`。

正式升级脚本保全了业务包、数据库、快照。启动前核对 82 份保护文件的原内容及权限。两个历史部署测试目录和两份本地 SQLCipher 测试 JAR 在同卷暂存归还，冷读核对 101 个对象的身份与内容，包括旧版遗留的 pending 文件。旧、新两次升级各有 18 条已核实的 HMAC。独立防火墙安装仍沿 `firewall-ipv4-loopback-port/retained.py` 保持原启动命名空间和 IPv4 回执。其余 provider、launcher 和包维护矩阵继续，冻结 **0/12**，外部延期仍为原三项。[联合升级与两代回执](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式 Main 发布 IPv4 回环端口转发，旧版在开机读回 NAT 表时停止

防火墙 Root `39:7320076` 的旧站点文件有四条入站规则。历史记录显示，Main 应用 TCP 22、443 后，IPv4 保存模型和当时的内核均为六条。此次从原管理员测试输入重建六条规则并核对历史摘要，只在隔离安装首次启动的 firewall.service 中临时只读挂载。原站点文件及上一笔封存的 NAT 快照均保留。正式 Main 经 ConfigurationService 提交独立的 IPv4 端口转发一次，读回新快照与三条内核规则。UDP 49170 转到 127.0.0.2:49171，原生 NAT 查询可见。

正常关机后在原 Root 无站点配置启动，IPv4 原生恢复回执 APPLIED，转发开关为 1。旧 worker 写出的 DNAT 形式使 iptables-save 无法列出它负责核对的 NAT 表，启动器停在已派发 IPv4 的读回阶段。IPv6 尚未派发，Main disabled、未启动。**临时安装当前开机保留原命名空间**。以 `firewall-ipv4-loopback-port/retained.py` 只读核对，不使用上轮停机入口。原六组件仍沿 `deployment-paired-archive-commit/access/cold-maintenance.py`。

worker `c09b059` 为原 iptables 模型写出对应的 xtables NAT 动作。Core `00c3f8fe08` 已构建 ARM64 deb。隔离内核分别验证两族五种规则的发布、开机恢复和撤销；最终 deb 的 worker 能替换并移除旧版已确认的 DNAT 且保留旧回执。13 项 crate 测试通过。原临时安装没有升级或重发；其启动回执及完整 Main 冷读仍待续办。冻结 **0/12**，外部延期仍为原三项。[原编号、包摘要及验收范围](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式 Main 的 IPv4 配置因现场规则不同而被拒绝

临时防火墙安装 `39:7320076` 的正式 Main 通过 ConfigurationService 提交了一次回环 IPv4 NAT。快照保存成功，worker 在 PREPARED 前拒绝发布。原保存模型的 filter/input-kura 链有六条，内核有四条，缺 TCP 22、443。未新增内核业务规则。原发送端无 pending，本次操作前后的 36 对发布记录相同。配置服务保存与内核生效需分别验收。该请求保留原件，未重发。

停 Main 后将本次独有快照在原目录改名留存，inode 和内容一致，原三份启动快照保持。夹具正常停机、Main disabled。新版 worker 在冲突日志中提供地址族、表、链和模型中的规则序号；ARM64 原生测试 12 项通过，另用发行 crate 对照六条与四条，定位到第 4 条。Core 正式 worker 构建已校验源归档，现场仍装上版。本轮未用拒绝代替 IPv4 正向验收，正式 Main 正向仍待有配对的 IPv4 站点模型。六组件沿原入口冷读，防火墙改用 `firewall-ipv4-configured-main/cold.py`。冻结 **0/12**，外部延期仅原三项。[快照、现场差异和源码版本](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 真实 Felix 安装中断后的包索引与业务 bundle

用 Deployment `ba4bc90` 发行包中的本地、云端安装方法，在 ARM64 Equinox 3.24.100 中调用实际注册的 Felix 0.9.10。三份独立业务 DP 分别只提交一次。安装命令执行后、索引替换前中断时，原 Felix 临时目录保留，冷启动查询不到包。索引替换后、方法返回前中断，以及 Felix 返回给本地代码、Kura 尚未登记时中断，冷启动均查到包版本 1.0.0。三次 Equinox 枚举均缺少业务 bundle，磁盘上的 bundleFile 仍与原输入内 JAR 逐字节一致。原 Kura 注册表其他行保留，未发布新的业务归档。三次结果维持 UNKNOWN。现有云端 GET PACKAGES 读取 Felix 声明，GET BUNDLES 枚举运行时，两者可分别核验。

这组测试使用真实发行类和最小 Equinox，在同一容器、各自原存储目录中恢复。完整 Main 的已配对归档恢复见下一节。尚需解决在调用 Felix 前保存原请求身份、按原件查询和阻止重复派发的问题。原六组件与防火墙停机冷读入口沿用上次。冻结 **0/12**，外部延期仍为原三项。[三处中断、存储身份与结果](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Deployment 两次重命名之间停机后，正式 Main 补回原注册表

原六组件 Root `39:6611544` 的新版 Deployment 在 DeploymentAdmin 成功返回后，把归档和注册表两份暂存文件与原安装配对。实装对照在归档已发布、注册表尚未改名处终止 ARM64 测试 JVM。旧版无配对凭据。新版两条入口保住原暂存；停机并沿原卷重启后，正式 Main 内的本地和云端读取代码分别补完登记。注册表 inode 与各自暂存一致，归档、输入和一次调用记录均保持。故障注入使用单独的试验文件和受控 DeploymentAdmin；原业务 DP 另由真实 Felix 读回 ACTIVE bundle 资源。首次观察把目录别名和规范路径当成不同归档，后续按文件身份核实已完成的本地结果，只续办云端待办。

最终安装 `ba4bc90` 另验两种状态：凭据可被组写时拒绝发布，恢复权限后沿原文件提交；两份文件均已发布时只退役凭据。JDK 21 构建 247 项通过，最终 deb 240,140 字节。六组件已正常停机，Main、agent 均 disabled。最新六组件冷读入口 `deployment-paired-archive-commit/access/cold-maintenance.py` 同时核对 82 份文件、两份凭据、原 Core 18 份 HMAC 和本次四组结果。防火墙沿 `firewall-configuration-snapshot/cold.py`。Felix 内部结果不明及原配对凭据形成前的中断仍待验。12 父项冻结 **0/12**，外部延期仅原三项。[检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Deployment 在注册表锁竞争时保住原业务归档

原六组件 Root `39:6611544` 上，旧版本地和云端安装入口都在取得注册表锁前替换同名业务归档。等待锁时终止测试 JVM，注册表和候选源仍是原值，目标归档已变化。Deployment `eaec433` 让两处归档替换与注册表写入共用锁。实装后，两入口在等待处遭 SIGKILL 均保住原归档和 inode；在另一次验收中释放锁，原进程完成发布，其他注册行保留。竞争试验用可控的 DeploymentAdmin 返回值。正式 Main 另行核对两份已加载的类、原业务 DP 的 ACTIVE bundle 及资源。

后继 `d53e20b` 保留首次使用时创建共同目录的行为。最终 deb 为 228,322 字节，JDK 21 完整构建 242 项测试通过。最终版本在原卷上通过本地和云端入口首次创建目录、归档及注册行。冷读核对六包、82 份文件、两份凭据和原 Core 维护的 18 份 HMAC；Main 和 agent 均 disabled、正常停机。最新六组件入口 `deployment-registry-publication-lock/first-use/cold-maintenance.py`，防火墙入口 `firewall-configuration-snapshot/cold.py`。Felix 返回后，归档与注册表两次重命名之间的中断仍待验。冻结 **0/12**，外部延期仅原三项。[两版对照与实装证据](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 ConfigurationService 保存的 IPv6 规则跨完整 Main 重启保留

临时防火墙安装 `39:7320076` 的正式 Main 通过注册的 ConfigurationService 保存一条回环 IPv6 转发配置。正常停机后沿原 Root 启动，在没有站点规则文件的新网络命名空间中，firewall.service 先恢复规则；完整 Main 启动后，注册 provider 仍返回原规则，原快照 `1795248549312` 的文件指纹保持，两条内核规则均逐条通过。随后同一配置 API 撤销规则，新快照 `1795248649849` 中 NAT 为空，内核规则和开机授权均已移除；当时 IPv6 转发开关仍为 1。观察器修正了末尾分号的比较，两次配置写入各提交一次。

复用既有 Core 和 Networking deb。临时安装正常停机，最终冷读 159 份文件、34 对发布记录、11 份启动记录。防火墙续接入口 `firewall-configuration-snapshot/cold.py`，原六组件仍用 `six-local-sqlcipher-upgrade/cold-maintenance.py`。其余 provider/launcher 及六组件维护矩阵继续。冻结 **0/12**，外部延期仅原三项。[快照、正式 Main 与内核证据](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式 Main 授权的 IPv6 转发经正常停机后恢复

防火墙临时安装 `39:7320076` 升级至 Core `7f04a990f3` 和 Networking `671a90f`。正式 Main 经注册的 IPv6 provider 加入两条回环规则。正常停机再启动，标准 firewall.service 看到两个地址族均无站点文件，依原 Root 的 Main 回执执行 85 条内核命令，两族转发从 `[0,0]` 变为 `[0,1]`。逐条核对两条内核规则通过。正式 Main 随后按原 OSGi 配置自动移除临时规则和启动授权，当时 IPv6 转发仍为 1。再次正常停机启动后两族均为 0、两条规则均已消失。隔离 ARM64 内核另验双族授权、旧请求、撤销和中断续办。IPv4 正向尚限隔离 worker；业务配置经 ConfigurationService 保存并跨完整 Main 重启仍待验。

临时安装最终正常停机，Main disabled，冷读 136 份文件、25 对发布记录及 9 份启动记录。防火墙续接入口 `durable-firewall-forwarding/cold.py`，原六组件沿 `six-local-sqlcipher-upgrade/cold-maintenance.py`。12 项父任务全部保留，冻结 **0/12**。外部延期仍仅真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电。[安装、内核规则与冷读证据](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 暂存防火墙回执在内核和原历史均核对后发布

worker `6b26fdd` 在开机续办中先核对原编号、完整历史、内核规则与世代，再发布已暂存的回执。正式 ARM64 worker 在隔离内核中实测三种边界。内核世代改变时，七个原条目指纹保持，下一族没有派发。普通查询遇到启动器的暂存回执会要求沿原启动编号续办；另一个普通发送方仍能核对并完成自己的暂存回执。条件吻合时两个地址族沿原启动记录完成，双族转发均为 0。当前明确转发的 Main 请求只绑定当次操作与命名空间，无站点时的持久转发授权继续待验。

防火墙临时安装 `39:7320076` 已升级 Core `76986fa98f`，原 18 次发布保留。其间首包 `4ec4b02ed4` 暴露了 Maven 过滤 postinst 时把 Networking 版本写死为 Core 项目版本的问题。修正后从最终 deb 提取脚本，验证混合 dpkg 状态、独立 Core 两种情况；原安装实际输出 Networking `3.0.0~git202611210733.783a594-1 installed`。Main 为 disabled，正常停机冷读 99 份文件。最新防火墙入口 `firewall-boot-receipt-admission/cold-model.py`，六组件入口仍为 `six-local-sqlcipher-upgrade/cold-maintenance.py`。冻结 **0/12**，外部延期仍为原三项。[安装与内核证据](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 原六组件联合升级自动保留本地 SQLCipher provider

在原六组件 Root `39:6611544` 上，将夹具的 SQLCipher driver 与 provider 放入启动器支持的本地 `siblings/` 目录。Core `5bd7710ed8` 与 Networking `783a594` 均解包后正常停机，重启沿原维护编号恢复。两个 JAR 由安装脚本自动放回，正式 Main 从恢复目录加载它们，读回原明文及加密 SQLite 业务行，SQLCipher 页完整性通过。首版观察程序未识别 Equinox 相对地址，只更换了观察程序。验收后两只原文件按原 inode 放回夹具。另由正式 Main 通过原 H2 服务只读核验唯一业务行。相较升级前，82 份受保护文件中，仅 H2 数据文件内容指纹有变化。

冷读核对全部六包、SQLCipher、82 份最终文件、两份原凭据、注册表与锁，以及同一维护编号的 18 个 HMAC。Main、agent 均 disabled 并已正常停机。六组件最新入口 `six-local-sqlcipher-upgrade/cold-maintenance.py`。防火墙安装沿用 `firewall-boot-package-recovery/cold-model.py`。Core `bb1aa463cc` 修正联合升级期间的错误提示，已通过生成脚本及独立 dpkg 状态测试，现场安装仍为 `5bd7710ed8`。其余 provider、launcher、组件中断矩阵与无站点转发授权仍未结。冻结 **0/12**，外部延期仍为原三项。[联合升级和业务读回](actual-native-wires-retained-reinstall-checkpoint.json)

补验两个 sibling 目录先后发布时的进程中断。在隔离 ARM64 测试进程发布第一个目录后发送 SIGKILL，恢复沿原围栏，只补第二个目录并保留首个 JAR 的 inode，同组 14 项通过。六个包各自的实装和中断证据已列入[设计与磁盘报告](../../reviews/management-design-and-storage-20261120.md)。

## 2026-11-21 防火墙暂存回执的启动配对与 Networking 包恢复

Networking `783a594` 把暂存回执的发布移到完整启动配对之后。ARM64 实际启动器在包模式改变、另一个地址族出现站点策略、出现站点扩展三种情况下均保留原暂存回执、意图与操作编号。恢复原条件后，两族按原编号续办。Networking 2268 项测试及启动归属 17 项通过。

临时防火墙安装 `39:7320076` 已实测 Networking 移除、purge、解包后停机、重启原地配置。原 IPv6 启动操作在各阶段一直按同一编号取得 APPLIED。两次冷读均核对 63 份文件，含 6 份启动记录，18 次发布的意图与结果完整。最终 Main disabled、停止，最新入口 `firewall-boot-package-recovery/cold-model.py`；六组件仍从 `firewall-cold-model/six/parked-readback.py` 续接。此前 BIND 关机等待另在同一 Root 查清：仅提供 IPv6 站点时，IPv4 回环受缺省入站策略限制，正式 rndc 连接 127.0.0.1:953 超时；named 随后自行退出，系统退出码 0，从发出关机信号到停止为 60.25 秒。启动时无站点的转发授权、其余 provider/launcher 与六组件维护仍待验。冻结 **0/12**，外部延期仍为原三项。[检查点](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式防火墙启动器按原安装回执恢复 IPv6

临时安装 `39:7320076` 已升级 Core `5bd7710ed8`、Networking `03917ad`，worker 源码为 `6a80919`。正式 systemd 启动时，运行时挂载使服务看到空的站点目录，两个原文件的内容及元数据保留。启动器以该 Root 已确认的规则恢复 IPv6，83 条内核命令取得 APPLIED，IPv4 的 22、443 未放行。双族转发均为 0。此次 Main 保持 disabled、停止。恢复通用服务定义后停机；BIND 的 rndc 停止客户端等待约 50 秒，经单独发送 TERM 后系统退出码为 0。无干预停机仍缺本次现场证据。

隔离 ARM64 内核验证已落盘和待发布的回执均可沿原编号续办；缺回执、转发开关或内核状态漂移、保存摘要变化均得到拒绝。站点 IPv4 与回执 IPv6 并存时各自生效。停机后冷读 57 份文件，核验 18 笔原编号的终态历史与本次启动回执。现场入口 `firewall-confirmed-boot-service/cold-model.py`，六组件仍用 `firewall-cold-model/six/parked-readback.py`。无站点时的主动转发授权、其余 provider/launcher 和组件维护仍待验。冻结 **0/12**，外部延期仍为原三项。[发行、启动与中断结果](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 原 Root 回执确认开机规则，隔离内核恢复 IPv6

Core `ad2a586c31` 实装 worker 0.1.10（源码 `5781b22`）。成功或无需变更的发布在既有回执中记录该族候选规则摘要，并绑定同一 Root 下的完整终态历史。旧 worker 后续发布会使此前的证明失效，拒绝的变更保留此前确认值；缺少回执仍为 UNKNOWN。新旧 worker 已在 ARM64 隔离内核共同读回原编号，降版、重新升级和未完成回执的边界均有实测。

原防火墙临时安装 `39:7320076` 已升级至该 Core 与 Networking `a7dfc51`。启动前的 15 次旧发布没有可用规则摘要。正式 Main 启动后新增两份 IPv6 UNCHANGED 回执；停机冷读独立重算全部 17 次发布，确认的 IPv6 摘要与保存文件完全一致。IPv4 保存值仍是上轮最后使用的配置，含 SSH 22 和 HTTPS 443；站点启动输入不含这两条规则，内核逐条核对均未命中，原 IPv4 文件保留。正式 Main 的 128 个线程能力上限为 0x0400。现场已正常停机，55 份文件指纹通过，最新读取入口 `boot-firewall-policy-proof/cold-model.py`。原六组件续接入口 `firewall-cold-model/six/parked-readback.py`。

另在仅有回环的 ARM64 内核中，由包内 worker 确认 IPv6 规则后清空该测试族规则，运行正式启动脚本建立基础链。按同一 Root 确认的摘要、以新的恢复编号提交 83 条内核命令，回执 APPLIED。随后逐链匹配完整目标，额外配置的独立链保留；转发维持关闭。本次由测试程序连接启动脚本与 worker，正式无站点策略的自动启动接入、转发授权和中断续办仍待实施。其余 broker 及组件维护继续，冻结 **0/12**，外部延期仍为原三项。[发行、原安装及内核恢复记录](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式六组件绑定共同防洪规则，双族保存模型冷读恢复

Networking `a7dfc51` 修复了保存文件没有标记防洪规则来源时的 Java 冷读。读取器用发行件定义和已解析的业务规则重建模型，仅在整份输出与原始字节一致时恢复防洪设置及 ICMP 状态。IPv6 的 38 条共享规则现在只有一处定义。IPv4、IPv6 的防洪及 ICMP 开关八种组合、残缺规则和额外内容已纳入回归。完整 Networking 构建 2268 项通过。标准和 firewall-only 两个 deb 的发行类分别在无网络、零能力的 ARM64 JDK 21 进程冷读上轮原样输入，两族均逐字节匹配。

原六组件 Root `39:6611544` 已实际升级标准 Networking 包。正式 Main 的两个 OSGi 消费者都通过包连线取得同一规则类，实测有效能力 0x0400。正常停机后六包、SQLCipher、82 份文件、两份凭据、注册表与锁通过冷读。最新入口 `firewall-cold-model/six/parked-readback.py`。防火墙临时安装继续用 `main-process-network-capability/cold.py`。

无站点策略时的内核冷恢复仍待实施。原临时安装上只读核对已配对发布意图与回执，其中保存的是当次变更的内核批次与请求摘要。原号没有重发。其余 broker 和维护矩阵继续，冻结 **0/12**，外部延期仍为原三项。[两种发行件、OSGi 绑定和原卷证据](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式 Main 整进程撤去 NET_ADMIN 与 Networking 启动器恢复

Core `e660ca6d67`、Networking `d0a80e0`。原防火墙临时 Root `39:7320076` 先拒绝不兼容的旧 Networking。升级后定位到 systemd 203/EXEC：Core 替换了 bin 目录，dpkg 登记的 Networking 启动器随之消失。保留及恢复逻辑现核对已登记提供包、校验和及代码权限，联合解包时保留新版本，移除的提供包不恢复。正式 Core 单包升级后，dpkg 校验通过，启动器为 root:root 0700。ARM64 维护与权限测试 59 项通过。

在同一临时安装，用当前 Networking 发行件的默认配置生成 IPv4 和 IPv6 站点规则，两份摘要分别与该安装原保存值相同。正式防火墙服务启动后，非 Root Main 发布一条仅接受回环 TCP 19743 的规则。原编号 738a021b-a7a3-4857-b709-7b746dd22df8 回执 APPLIED；应用前、发布后和逆操作后分别检查 151、134、133 个线程，能力上限均为 0x0400。内核逐条核对成功；撤回后两族 filter 表和保存值均恢复。先前转发业务的原号仍可在原 Root 查询 APPLIED。正常停机后冷读 51 份文件。临时安装保留两份测试站点策略，续接用 `main-process-network-capability/cold.py`。

原六组件 Root `39:6611544` 单独升级同一 Core 后，系统启动器权限正确。正式 Main 的 132 个线程均已撤去 NET_ADMIN，SCR 绑定 Networking 的 NM 扫描 provider。按原夹具流程，两个可选 SQLCipher bundle 在升级时暂存并放回，未计作无人值守保留验收。停机后六包、SQLCipher、82 份业务文件、两份凭据和注册表冷读通过，续接用 `main-process-network-capability/six/parked-readback.py`。

**仍待实施**：没有站点策略的默认启动现场，保存模型有 17 条防洪 mangle 规则，重启后的 Java 模型缺少这些规则。匹配检查拒绝发布，未产生新操作。该路径继续作为内部恢复任务；其余 broker、组件和 provider/launcher 维护矩阵继续。冻结闭环 **0/12**，外部延期仍为原三项。[整进程权限、回执、升级和停机证据](actual-installed-firewall-action-receipt-checkpoint.json)

用 JDK 21 对当前发行类做离线冷读，IPv4 和 IPv6 的附加规则均还原为零。用防洪 provider 的默认配置独立补回 IPv4 的 17 条 mangle 规则，以及 IPv6 的 38 条 filter 和 26 条 mangle 规则后，两个模型均逐字节匹配各自输入。启动器在没有站点策略时仅建基础链，内核和 Java 模型的冷恢复均需验收。原卷的两个 SQLCipher 测试 JAR 由夹具注入，正式部署包的登记恢复已有独立验收。[双族读数](../../../../.management-close-20261116/core-rtc-hotplug-20261120/main-process-network-capability/parser-readback/result.log)

## 2026-11-21 正式 NetworkService 的 Wi-Fi 扫描与原六组件升级

Networking `d0a80e0` 将旧 OSGi API 的扫描请求交给 NetworkManager，nl80211 和 WEXT 读取驱动缓存，保留旧接口的每个 BSSID、支持速率和能力标志。完整 Networking 构建 2266 项通过。ARM64 无网络、零有效能力的 JVM 使用私有 D-Bus 无线服务和受控驱动输出，生产调用链发出一次 RequestScan，仅执行接口查询和缓存读取。原六组件 Root `39:6611544` 经 dpkg 升级后，正式 Main 的 SCR 确认 NetworkService 为 ACTIVE，绑定的服务来自新版 NM bundle。该进程实测 0x1400。停止后，六包、SQLCipher、82 份业务文件、两份凭据及注册表和锁冷读通过。原六组件续接入口为 `main-network-service-scan/six/parked-readback.py`。防火墙 Root `39:7320076` 仍用 `main-firewall-reduced-caller/cold.py assert-final`。

整进程撤去 NET_ADMIN、其余网络直接写入消费者与维护矩阵继续。真实无线与 AP 模式的设备行为尚待实证。冻结闭环 **0/12**，原三项外部延期照旧。[发行件、ARM64 调用与正式绑定](actual-nm-typed-wifi-scan-checkpoint.json)

## 2026-11-21 正式 Main 的低权限调用及共同 purge 后的 Core 配置恢复

在仅有回环的 ARM64 安装 `39:7320076`，Core `b1c664aaeb` 的正式 Main 调用线程从 0x1400 降到 0x0400，经 0.1.9 worker 写入两条 UDP 规则。iptables-save 导出了状态规则，两条均由 iptables -C 核对。IPv4 转发从 0 变为 1，IPv6 保持 0，移除临时规则后两族 filter 表和保存文件恢复。主线程仍为 0x1400。原号 `9726c608-97e8-4f85-9930-8d87593af441` 的结果为 APPLIED。

共同 remove、purge Core 和 Networking 后，原 14 份防火墙记录及两份凭据保持。重装在 Core 的 PREPARED 阶段实际中断，冷盘为 half-configured 和 unpacked。旧版首次续配被开机自动重试的 Main 挡住。停止经过配对核对的该项 systemd 任务后，沿原维护号完成续配。修正版 Core `bba8b1d1c8` 用 AssertPathExists 在服务进程创建前拒绝开机任务。随后在同一 Root 对修正包的升级配置实施中断；冷启动看到 Main 仍 enabled、inactive，MainPID、ControlPID、重试数均为 0。直接完成原配置，17 份阶段记录完整，原业务回执仍是 APPLIED。正式 Main 随后成功启动并正常停止。停机入口为 `main-firewall-reduced-caller/cold.py assert-final`。原六组件继续从 `main-firewall-xt-state/six/parked-readback.py` 续接。ARM64 定向 50 项通过。整进程撤去 NET_ADMIN 及其余 provider/launcher 矩阵继续，冻结 0/12。[普通 Main、两个维护号及停机冷读](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 连接状态规则经新旧发行包交接，原六组件升级到 Core b1c664aaeb

防火墙 worker 0.1.9 保留 Java 规则中 state、conntrack 及取反的原意。ARM64 发行件在 IPv4 和 IPv6 上写入后，iptables-save 与 ip6tables-save 均输出完整 filter 表，六条源规则逐条通过 -C。另在同一隔离 Root 用 0.1.8 写入两族规则，换 0.1.9 后按各自原编号取回 APPLIED，再各用一条内核命令改为新状态条件。新规则可导出和匹配，原四份意图和结果文件的摘要一致。ARM64 Rust 工作区 807 项通过，50 项忽略。

六组件原 Root `39:6611544` 已安装新 Core。正式 dpkg 升级返回 0，审计为空。冷读确认六包、SQLCipher、82 份受保护文件、两份凭据和注册表。旧锁随 framework 重建移除，原 inode 无持锁者。续接入口为 `main-firewall-xt-state/six/parked-readback.py`。前版正式 Main 已有转发正向记录；复用该临时安装时 Root 由 `2097164:7248502` 变为 `2097166:7248502`，升级前即拒绝，未查原编号，已正常停机。新版正式 Main 的正向调用仍待验。冻结 0/12。[双版本、原回执及冷读](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 普通 Main 的受限转发和原回执跨 Networking 包维护

ARM64 实装 Core `668c7c596e`、Networking `71f30b6`、worker 源 `1200e75`。只含回环接口的独立 Root `2097164:7248502` 上，正式 Main 以 kurad 经 systemd socket 发布两条 UDP 转发规则。内核先接受规则，再从固定控制文件读回 IPv4 为 1，IPv6 保持 0。原号为 `af4cfded-7405-49a3-b558-8d9ff1389bbc`。临时规则移除后，原保存文件摘要恢复。Networking 实际 remove、purge、重装均成功，每次都用原号查回 APPLIED；14 份历史文件及两份凭据核对一致。Main 的有效能力掩码仍为 0x1400，NNP 为 1。原六组件已升级两包，冷读入口为 `main-firewall-forwarding/six/parked-readback.py`。

测试还发现 iptables 1.8.11 无法显示这条原生 conntrack 状态表达式；实际规则由 libnftables 读回，旧工具的可读性继续处理。协议同时验证了错误命名空间、无对应转发规则、错误批准和批准前开关漂移。Rust ARM64 工作区 806 项通过、50 项忽略；Networking reactor 2260 项通过，启动归属 15 项通过。其余 provider/launcher 和完整维护矩阵继续，冻结 0/12。[原 Main、内核回执和维护](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 原六组件已升级公共目录修正，Parallels 保留一次失败的升级

原六组件 Root `39:6611544` 已升级到 Core `e14d06eae1` 和 Networking `e5422d2`。dpkg 为公共安装目录登记了 Core、Networking、Deployment、Wires 和 GWT 五个所有者。六包、SQLCipher、84 份保护文件以及注册表和锁已停机冷读。最新六组件入口是 `six-registered-directory-upgrade/parked-readback.py`。[正式包和原卷核对](actual-passive-addon-dpkg-rollback-checkpoint.json)

在原防火墙临时安装 `2050:2271189`，上一版 Core `92ea89ba15` 的 deb 先声明了公共目录。preinst 暂存原物理目录后，dpkg 遇到了由 Networking 登记、此时目标暂缺的链接，拒绝解包。随后 Networking 解包将逻辑路径变成了目录，原捕获的链接 inode 已不匹配。Core 留在 `5884bf5a6a`，Networking 为 `half-configured`。该 Root 已正常停机；原物理目录、原升级凭据、18 份防火墙记录和两份密钥文件均保留。冷读入口为 `firewall-exact-forwarding-chains/park-failed.py cold`。修正版将公共目录条目排到物理安装文件之后，另一个安装同版前任的 ARM64 Root 及原六组件升级均通过。前述失败现场仍按原围栏保留。

旧 Networking 会把站点自建的 `forward-kura-site` 链当作开启转发的请求。正式启动器对照中，旧包将 IPv4 和 IPv6 都设为 1，修正包保留 IPv4 为 0，并为实际使用 Kura 链的 IPv6 开启转发。两条规则均在内核读回。普通 Main 的受限转发授权和其余维护矩阵继续，冻结 0/12，external deferred 仅原三项。[双族内核值和原回执](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式 Core 保住最后一个 sibling 的安装链接，并从实际卸载中断续办

Core `92ea89ba15` 在 deb 中登记 `/opt/eclipse/kura`。独立 ARM64 安装 `2097163:7204836` 上，八个可选包全部移除并 purge 后，原链接和物理目录的 inode 保持一致，注册表准确保留站点末行。随后正常移除 Core 保留了应用数据及原凭据，显式 purge 清除普通保留目录，两份凭据仍一致。

同一 Root 按正式入口重装后，在原物理目录已改名时终止 postrm 清理进程。dpkg 返回 1，状态为 `half-installed`。沿原维护编号续办后进入 `config-files`，三份保留文件和两份凭据保持一致，dpkg 审计为空，现场正常停机。另有四项 Linux 路径替换及中断回归通过，测试提交为 `db963f956e`。原六组件仍实装 Core `5884bf5a6a`，六包及 84 份保护文件冷读一致。其余正式 Main、typed broker 和六组件维护继续，冻结 0/12。[发行件、正常卸载与中断回执](actual-passive-addon-dpkg-rollback-checkpoint.json)

## 2026-11-21 六组件升级保留站点注册表权限及八个 provider 续配

原 ARM64 六组件 Root `39:6611544` 已升级至 Core `5884bf5a6a`、Networking `448909b`、GWT `9de7a7b`、Deployment `ef50b67`、Wires `4f13cf1`，agent 保持 `5be64b7`。Core 复制保留了注册表的四行、0640 及属组 990，重建 framework 后旧锁不在，原 inode 无内核锁。随后四个 sibling 联合升级，注册表的 inode、权限、属组、时间和内容全部相同。六包、SQLCipher 和 84 份保护文件均已停机冷读。最新入口为 `sibling-registry-maintenance/parked-readback.py`。

12 仓的 13 个 deb 统一保留站点注册表的属组、访问 ACL 和末行。修复前，已登记或没有登记的组件在维护时都能把 0640 改成 0644。另以真实 dpkg 和仅提供依赖的 Core 验证八个可选包升级：锁争用使 Artemis 半配置，放锁后在原 Root 续配，全部八包通过 dpkg 校验，原 ACL 和 inode 保持。移除八包返回 0，但最后一个包的移除使逻辑安装链接消失，物理表残留 yofc-runtime；该现场已停止，未发起 purge。另冷读正式 Parallels Root 2050:2271189 的 dpkg 数据库，逻辑安装链接仅由 kura-networking 登记，已安装的 Core 没有登记它。对照实测表明，Core 声明共同目录可保住最后一个 sibling 移除时的链接，但 Core 自身的 postrm 此时也要能识别原物理目录。正式 Core 修复和最后一个 sibling 的完整卸载仍待验。冻结 0/12。[发行件、原六组件与八包中断记录](actual-passive-addon-dpkg-rollback-checkpoint.json)

## 2026-11-21 防火墙启动时从实际规则识别转发需求

正式启动器曾把注释里的 `-A forward-kura` 当作开启网关转发的请求。在只有回环接口的两个 ARM64 网络中，分别运行旧版和修正版的标准发行包启动器。两边均成功装入 IPv4 注释规则和 IPv6 转发链规则，站点文件内容一致。旧版把两族转发都由 0 设为 1；Networking `bd8ccdd` 保留 IPv4 为 0，仅将 IPv6 设为 1。两种 deb 共用相同修正，15 项测试通过，沿用 Core `5884bf5a6a`。此修正尚未装入两个停机保留现场；转发 broker 及其余维护矩阵继续，冻结 0/12。[发行件和实际内核结果](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 实装防火墙启动恢复和原编号双族续接

防火墙专用 Parallels Root `2050:2271189` 已升级至 Core `5884bf5a6a`、Networking `51c157c`。在其私有网络内建立一条会被 iptables-save 静默省略表达式的原生规则，再由正式 firewall.service 按标准配置启动。独立进程从内核重算双族规则和转发状态，匹配原回执，外部规则和原有 17 份文件内容均保留。Main 保持 disabled，现场正常停机，冷读入口为 `firewall-family-readback/installed-boot.py cold`。

发行包中的 worker（源码 `5e4be5d`）还验了两类中断。IPv4 回执落盘后，外部集合或同句柄规则的表达式改变，续办均在写 IPv6 前拒绝。现场恢复原值后，仅补做 IPv6，沿用各自原编号。两个 Networking 变体的恢复脚本一致。ARM64 离线工作区 806 项通过、50 项忽略，启动归属及恢复测试 14 项通过。

原六组件卷 `39:6611544` 实装 Core `88cc7f2ad0` 和 Networking `2a58770`，六包、SQLCipher 和 84 份保护文件已冷读。当前入口为 `firewall-native-boot-readback/parked-readback.py`。同表整体替换时保全被旧工具静默省略的原生表达式、普通 Main 的转发授权、其余 provider/launcher 安装维护继续。冻结 0/12，external deferred 仍为原三项。[发行件、启动回执和冷读](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 防火墙临时安装的正式 Main 正向回执

获准的独立 ARM64 Root `2050:2271189` 安装了 Core `857015576f` 和标准 Networking `2a2deca`。正式 Main 以 kurad 通过 OSGi 加入且随后移除仅限 `lo`、来源 `127.0.0.1/32` 的 TCP 19897 规则。每笔操作单独获得内核 ACK 和 APPLIED 回执。六张表的规则内容和原保存文件恢复，独立进程按原编号查回两份结果。Main disabled，临时安装正常停机并冷读。该结果补齐上一条记录中的正式 Main 防火墙正向写入。旧六组件卷和此前中断的新装 Root 仍各按原围栏续接。

安装现场的 iptables-save 和 ip6tables-save 对 mangle 返回 0，却没有输出这张表。另用隔离 ARM64 内核测得两份不同原生规则产生同一旧摘要。Networking `ce26379` 的两个构建包均在创建恢复意图前拒绝不完整输出，内核规则保持原样，13 项归属及恢复测试通过。此修正已打包，两个已停机的安装保留各自实装版本。原生规则的完整启动恢复、转发和 Main 剩余网络权限继续。冻结 0/12。[原操作、回执与冷读](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式 Main 的防火墙调用与安装中断

原六组件卷上的正式 Main 已完成配对并调用独立 worker。原文件含洪泛防护规则，内核没有原 Kura 链，防火墙服务为 disabled。批准前拒绝，发送端和 Root 均无发布意图。修正后的 Core `a87db8ac33` 与 Networking `180ea17` 已装回原卷，六包和 84 份文件内容经停机冷读。隔离 ARM64 另验了原 Java 生成的 43 条洪泛防护规则、双族变更和原编号回执。正式 Main 的防火墙正向写入仍待验。

独立 Parallels 新装 Root `2050:2265822` 在配置 brokers 时丢失 D-Bus，保留原编号和五份记录，已正常停机。当前候选 Core `857015576f` 在登记步骤前检查系统总线。Networking `2a2deca` 与 worker 源 `5ebb3c9` 还修复了待办仍在、回执目录缺失时的包维护放行。三个候选 deb 共 18 个维护调用通过，另验了旧版原回执的冷查询。候选包尚未装入原六组件卷。正式 RTC 写入和夹具账号已登录下载沿用原通过记录。冻结 0/12，external deferred 仍为原三项。[实装、候选与续接证据](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 原防火墙命令和内核回执

Agent `5be64b7` 与独立调用程序共用 Netfilter 发送和回执校验。ARM64 上四份真实拒绝回执只匹配各自的原命令和发送格式。独立程序以一笔事务将两个协议族的端口范围从 18000–18010 改为 18100–18110，保留另外 138 条规则。生成号在派发前变化时仅发送一次，内核拒绝，140 条规则保持原值。ARM64 工作区测试 806 项通过、50 项忽略。原六组件卷只升级 agent 后正常停机，84 份保护文件冷读一致。最新冷读入口为 `firewall-original-command-receipt/parked-readback.py`。正式 Main 到独立写服务的配对及原操作编号恢复继续，冻结 0/12。

## 2026-11-21 防火墙增量规则发布

Networking `8025d56` 修复了暂存失败后 Java 提前记入规则、下一次调用却跳过写入的问题。ARM64 上用前后两版发行包分别核对 IPv4 和 IPv6，修复后拒绝时内核写入为零，原模型仍可读。恢复暂存目录后同一条合法规则实际进入内核和保存文件，重复添加无额外写入，其他软件的规则链保留。标准包和 firewall-only 均构建通过，2245 项测试通过。原六组件卷只升级标准 Networking，Root、84 份保护文件的内容和元数据冷读一致。最新停机卷冷读入口为 `firewall-java-original-model/parked-readback.py`。正式 Main 对独立写服务的调用、原操作编号持久回执和恢复继续，冻结 0/12。

## 2026-11-21 独立防火墙规则归属核对

Agent `86bfc22` 与独立调用方共用内核规则匹配。ARM64 现场 140 条中准确定位原 134 个句柄，另外 6 条保留。等价条目有两个位置时拒绝，即使只匹配到一条，带有原 Java 模型未声明的现场标注也拒绝。两份历史语料的规则分类、原操作绑定、批次内容和发送字节摘要均与已实装版本一致。原六组件卷已从 `a1f1ebe` 升级至 `86bfc22`，Main 和 agent 均为 disabled，84 份保护文件内容和元数据一致。ARM64 离线工作区测试 806 项通过、50 项忽略。最新冷读入口为 `firewall-rule-binding/parked-readback.py`。正式 Main 的受限写服务及原编号结算继续。冻结 0/12。[原句柄、源码发行件与兼容性核对](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 双族六表原子提交和启动操作锁

Agent 共用原规则编译库。在 ARM64 隔离网络中，134 条 Java 规则一次提交成功，六表同批的最后一条被拒时完整规则集保持。原六组件 Root 先升级共享库版 2096a04，再升级启动锁修正版 a1f1ebe。写者已结束但子进程仍保有描述符时，下一阶段现在可接回原操作。两次停机均冷读六包、SQLCipher 及 84 份保护文件。最终 ARM64 离线测试通过 802 项，显式忽略 50 项。最新入口为 `startup-execution-release/parked-readback.py`。正式 Main 的受限写服务、同编号结果恢复及其余组件维护继续，冻结 0/12。[发行件和验证记录](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式 Main 在清链前核验候选规则

Networking `cecf20f` 用发行系统自带的 IPv4、IPv6 解析器检查暂存文件。无效的附加规则原先会改写已运行的链，新包在隔离 ARM64 上拒绝后保留规则、磁盘文件和可读模型。原六组件卷标准版升级后，正式 Main 调用两次解析器均返回 2，六张表一致。原 Root 正常停机，最新冷读入口是 `firewall-native-policy-compiler/parked-readback.py`。跨表原子写入、已配对独立写服务和原操作结果恢复继续，冻结 0/12。[发行件、解析器和停机记录](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 原配置服务按地址族一次发布开放端口、转发及 NAT

Networking bd5fb9b 将同一次 ConfigAdmin 更新的三类规则一起准备，保留独立维护的自动 NAT。ARM64 上真实旧包面对只读且关闭的转发开关，IPv4/IPv6 各发布四次，改写规则文件并发送一次变更事件。新包两族均在第一条内核命令前拒绝，原模型、表、规则文件保持，事件数为零。转发已开时，两族均一次发布、一次通知，原有其他软件的规则链保留。2240 项 Networking 测试通过。

原六组件卷原位升级标准 Networking。正式 Main 的 OSGi 实际解析到 iptables 包版本 1.6.0，双族配置回调在只读夹具上均无部分提交。六包、SQLCipher 和 84 个原内容摘要已冷读。最新停机入口 firewall-configuration-publication/parked-readback.py。另在隔离网络命名空间量得 iptables-restore 的分表提交可留下先前的修改；nft 单批两张测试表在拒绝时均保留。受限写入 broker、原编号结算和 Main 整体撤权继续，冻结 0/12。[内核对照、发行件与原卷](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式 Main 在调用线程撤去 NET_ADMIN 后读取双族防火墙表

原 ARM64 六组件 Root 联合升级 Core 002b0b545e 与 Networking 6fa4232。正式 Main 通过独立 socket 对每一族检查 filter、nat、mangle。读取服务配对已加载的 Main 并验证调用进程，只接受族别、返回状态。测试线程及其普通子进程的有效能力由 0x1400 降为 0x0400 后，两族查询均成功。仅读取服务使用 0x1000，Main 主线程仍为 0x1400。六张表前后摘要相同，六包、SQLCipher 和 84 份文件冷读通过，84 份文件的内容与升级前一致。Core 后续 f956cc3314 只修订组装测试，最新停机入口 main-firewall-table-reader/parked-readback.py。规则写入、其他 provider/launcher 与整体撤权继续，冻结 0/12。[实装进程、发行件和测试范围](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 firewall-only 在 dpkg 撤销时保留启用链接

原 ARM64 六组件卷上，旧版 7a57c4f 碰到替换包 preinst 拒绝后仍显示 installed，但 firewall.service 由 enabled 变为 disabled。Networking 40a6a79 将注销移到成功移除之后。三次真实的 abort-upgrade、abort-deconfigure、abort-remove 均保留原启用链接、注册文件的 inode 与顺序，dpkg audit 为空。随后成功 remove、purge 并装回标准 Networking。原卷正常停机，六包、SQLCipher 和 84 份保护文件已冷读；最新停机入口 firewall-only-dpkg-unwind/parked-readback.py。Main 的内核防火墙权限与其他 provider/launcher 组合继续，冻结 0/12。[回调及发行件记录](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 Networking 的 dpkg 事务撤销与真实移除

在原六组件 Root 上，一个故意返回 42 的测试包触发了真实 dpkg 升级撤销。旧标准版 96cc512 的 postinst 也报错，原包从 installed 降为 unpacked。Networking 7a57c4f 原位升级后分别触发 abort-upgrade、abort-deconfigure 和 abort-remove。三次测试均由 dpkg 拒绝候选，原标准包已配置，dpkg audit 为空；原属性和 systemd drop-in 内容一致，组件注册顺序文件内容、inode 和时间戳精确，84 份受保护文件相符。

真实移除成功后，postrm 删除了 Networking 的注册行，其他行保持原序；再次安装同版并结算原移除记录后六包、SQLCipher 和 84 份文件已冷读。firewall-only 新包的 abort-upgrade 和 abort-deconfigure 两个脚本分支另在 ARM64 直接核实。最新停机入口 networking-dpkg-unwind/parked-readback.py。Main 与 agent 在本次包回滚中均停用。冻结 0/12，旧内核防火墙权限及其余 provider/launcher 矩阵继续。[dpkg 回调、发行件与冷读](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 标准 Networking 切换 firewall-only 后中断续配，再恢复标准版

原六组件 Root 有 9 份快照：最新配置已有防火墙服务，原始 snapshot_0.xml 未配置。此前 firewall-only 会把跨包换型当作首次安装，给原始快照补写默认值。Networking 96cc512 使用既有 Root 能力记录区分首次引导与保留式安装；preinst 和 postinst 使用同一判定。20 项包测试通过，真实 deb 内读取器在 ARM64 验证了初装、两种保留记录和记录损坏的拒绝。

移除标准版，解包 firewall-only 后正常关机。冷卷上 firewall-only 仍为 unpacked，84 份文件精确，Main 包配对检查拒绝这个中间状态。原地配置后，正式 Main 从 firewall-only 的 OSGi provider 读回 IPv4 和 IPv6 配置，归属读取器在空能力集下服务。对活跃 provider 执行 remove 正常停 Main，随后 purge 并装回标准版。原属性内容、9 份快照完整指纹保持，六包与 SQLCipher 冷读相符。最新续接入口 firewall-variant-reader/parked-readback.py。独立防火墙内核路径仍需 NET_ADMIN，冻结 0/12。[发行件、包状态和 Main 观测](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 正式 Main 读取系统防火墙及网络归属

原六组件 Root 一次 dpkg 调用联合升级 Core 67c6a50045 与 Networking 6d4cc37，按原指纹暂存和归还两个可选 SQLite 测试 JAR。agent 停用，/etc/kura 仍为 root:root 0700。新的 systemd 读取服务以 UID 0、空能力集运行，按包的单元摘要和内核 pidfd 核对正式 Main，仅对两个固定标记返回一次最新存在性。正式 Main 及 NM 读取路径实际得到缺失，三次查询共 33 ms。IPv4/IPv6 继续进入转发预检，各自在执行任何内核命令前拒绝不可写的关闭开关。

同一套 Networking 发行测试 2238 项通过。ARM64 读取器实测悬空标记出现及移除、非文件标记和父目录缺失。正常停机后读取服务退出、socket 消失。六包、SQLCipher 及 84 份文件冷读相符。续接入口 main-ownership-markers/parked-readback.py。旧内核读表和规则发布仍需 NET_ADMIN；正式 Main 撤权及其余包维护矩阵继续，冻结 0/12。[实装读数及发行件](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 独立 Kura 防火墙转发与归属检查

Networking 3494a9e 的标准包及 firewall-only 包通过 2238 项测试。在隔离 ARM64 内核中，当 IPv4 或 IPv6 转发处于关闭且开关只读时，该族在发出第一条内核命令前拒绝，已有三张表和保存文件保持原样。转发已开启时，两族均可在开关只读的条件下发布及撤销 NAT。清空全部规则由五次发布减为一次，并保留其他软件的规则链。

原六组件原位升级一次标准包。正式 Main 在更早的所有权检查收到 FIREWALL_OWNERSHIP_UNREADABLE。root 观察到标记缺失，kurad 遍历 root 所有的 0700 目录 /etc/kura 时收到 EACCES。网络和防火墙两处均需能在保留原目录权限的条件下判断归属。原卷已正常停机，六包、SQLCipher 及 84 份文件冷读相符。续接入口 firewall-forwarding-admission/parked-readback.py。冻结 0/12。[实装及内核对照](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 独立运行时的防火墙读表权限

在原六组件 Root、agent 停用的正式 Main 中，Networking 已安装的 IPv4 和 IPv6 实现分别通过其真实注册的 PrivilegedExecutorService 执行读表前置检查。测试线程持有 0x1400 时，两族均通过。只撤去该线程的 NET_ADMIN 后，直接子进程和执行服务创建的子进程均为 0x0400，两个前置检查均返回 IO_ERROR。Main 主线程保持 0x1400。测量前后两族的 filter、nat、mangle 六张表逐项摘要相同。

独立运行 Kura 的旧防火墙路径仍依赖 NET_ADMIN。迁移需覆盖读表、规则发布及已有所有权交接。原六组件正常停机；续接入口 main-net-admin-preflight/parked-readback.py，冷读六包、SQLCipher 和 84 份文件。冻结 0/12。[调用链与现场读数](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 防火墙确认及回滚回包丢失后的原编号查询

原六组件安装共同升级 GWT 8870575 与 Networking 9a5007a。正式 Main 装载两个发行包的类，用内存传输端分别模拟确认和回滚的畸形回包。两个场景均只派发一次操作，适配器报告该次派发的原始关联编号。服务端按准备编号查询三次，前两次旧状态保持 UNKNOWN 和禁止操作，第三次分别取得 COMMITTED 和 ROLLED_BACK。真实 agent 未启动，内核防火墙未改动。GWT 两个模块合计 535 项、Networking 构建 2235 项通过。

六组件在原 Root 正常停机，冷读核对六个包、SQLCipher 和 84 份文件。续接入口为 firewall-action-receipt/parked-readback.py。真实防火墙 actor 与完整权限及包维护矩阵继续按原台账验收，冻结 0/12。[发行与实装记录](actual-installed-firewall-action-receipt-checkpoint.json)

## 2026-11-21 已登记 SQLCipher 部署包跨 Deployment、原生库共同维护

原六组件安装通过公开 Deployment 服务登记 SQLCipher 部署包一次。包内 provider 读到原明文和加密业务行后停机。共同 remove、purge Deployment 和 libsqlcipher1，只解包 Deployment。其安装器在原 Root 留下配对生成器和 Main 运行时 mask。正常关机后的只读挂载证实 Deployment 待配置，libsqlcipher1 未安装，90 个卷内路径指纹吻合。

在原 Root 恢复后解包原生库并配置两包。新启动的正式 Main 自动恢复原登记，两个数据库由部署包内的 provider 读回，SQLCipher 版本及加密页完整性均通过。注册表、归档和首次派发凭据的完整指纹跨停机保持。退役测试 DP 后，原业务 DP 注册行和历史旧归档保留，两个原数据库内容摘要不变，六包和 84 份文件已冷读。最新版停机入口为 registered-sqlcipher-joint-maintenance/parked-readback.py。冻结 0/12。[实装与恢复记录](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 独立启动器旧 PID 与正式 Main 接管

同一六组件 Root 上，用已退出子进程的编号构造 root 所有的常规旧 PID 文件。旧包首次 systemctl start 返回 1，随后服务自动起来。Core 8b275f0ece 在发行清单中配对新的 PID 准备程序，只向这个短时进程授予 CHOWN。实际 dpkg 原位升级后，正式服务首调返回 0，旧 PID 文件保持 inode 并由 kurad 接管，文件中的新编号和 systemd 相同。JVM 取得 writer lease，能力掩码 0x1400，管理页返回 200，重启计数为 0。正常停机后 PID 文件消失。原维护回执相邻，原八份快照和获准改密后的第九份均保留，最新冷读入口 main-pid-handover/parked-readback.py。

六包、SQLCipher 和 84 份文件已冷读。升级期间暂存的两个测试用可选 SQLCipher JAR 已按原摘要归位。其余 provider、启动模式、包维护中断与 12 父项仍按原台账续接，冻结 0/12。[实装与原版本对照](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 原六组件管理页登录与日志下载

正式 Main 的 GWT 页面在已获准的原夹具账号上完成首次改密，使用新密码再次登录后，经 Device → System Logs → Download 取回 Kura_Logs.zip。隔离安装的 80 端口提供该页面，宿主只监听回环；443 未监听。响应为 200、application/zip，Content-Length 与 3,666,808 字节实际下载一致，完成 cookie 已收到。99 个 ZIP 条目 CRC 全过，新旧目录三份样本逐项匹配 SHA-256，另有两份非空 journal 和三份 Kura 活动日志。

原八份快照保持精确。新增快照中仍只有原管理员，其首次改密标志已清除，另外 15 个配置条目只更新了 service.pid。冷读共 84 份文件，六组件已正常停机。续接入口 http-download-session/parked-readback.py。旧 PID 导致首次服务启动失败、其他 provider/launcher 维护模式继续。冻结 0/12。[浏览器、快照与冷读记录](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式 Main 在配置生成途中停机后恢复

原六组件卷沿用 Core b1b8060be2。正式启动器生成 Equinox 配置时执行 systemd 停机。当时 PID 文件为空，JVM 尚未启动；424 字节临时配置在停机前后 inode 和摘要相同。单元正常退出，PID 文件消失，写入登记未变。原地启动一次后临时文件消失，完整配置为 22,494 字节。JVM 进程号与 PID 文件相符，其写入登记匹配进程启动时刻和锁文件，独占取锁探测证实内核锁已被持有。再次正常停机后冷读核对六个包、SQLCipher 和 83 份文件，续接入口为 main-launch-cancel/parked-readback.py。

这次覆盖配置生成中的正常服务中断。独立启动器遗留 PID、其余包维护和已登录日志下载仍待验。原卷最新快照只有出厂管理员，首次登录要求改密。冻结 0/12。[实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式 Main 撤去 DAC_OVERRIDE

Core b1b8060be2 在原六组件 Root 原位升级。新包先核对旧单元与原包配对，升级后冷读的维护链把两份实际发行清单直接相连。正式单元在每次 fork 前准备原 /run/kura.pid；固定 tmpfiles 规则只为新文件设置 kurad:kurad 和 0600。setpriv 将准备进程的 capability bounding set 限定为 CHOWN 和 FOWNER。原 Java 调用方及 systemd 继续读取同一普通 PID 文件。

两次独立启动的正式 JVM 均为 kurad，CapInh、CapPrm、CapEff、CapBnd、CapAmb 均为 0x1400，NoNewPrivs=1。每次均核对 Java 读取的 PID、systemd MainPID、写者 lease、原业务 DP 内容和 agent bridge；每次正常停止后 PID 文件消失。六包、SQLCipher 和 83 份文件已冷读，续接入口 main-without-dac-override/parked-readback.py。独立启动器的遗留 PID 状态、启动准备中断、已登录 HTTP 下载及其余维护矩阵仍待验。冻结 0/12。[发行包、进程和维护回执](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 发行包日志轮换、JVM 诊断及 GWT 下载

Core 5aa5aad4f1 与 GWT 6fd074c 已在原六组件 Root 实际升级。安装器创建 kurad 私有归档目录，Linux 默认 Log4j 在其中保存应用和审计归档。已安装的前台 JVM 以 0x1400 运行，使用发行包原 XML 和私有日志挂载，两个活动文件均保持 inode，旧标记各出现在一份 gzip，新标记继续写入。正式 Main 读回包中的堆转储和错误日志参数。隔离 ARM64 JDK 21 用三个启动器的实际参数分别产生堆转储、错误报告，两个调试入口也写出 GC 日志。

GWT 服务端随 /var/log 收集固定格式的 Kura 轮换文件，逐级使用已打开的目录且拒绝跟随链接。正式 Main 从已激活的 web2 bundle 加载 LogServlet，组装来自旧目录及新目录的三条 ZIP 记录，逐项 SHA-256 核对。此项覆盖服务端 ZIP 生成。当前安装的已登录 HTTP 下载、PID 生命周期及正式单元撤去 DAC_OVERRIDE 继续待验。六组件已正常停机，83 份文件已冷读；续接入口 packaged-main-diagnostics/download/parked-readback.py。冻结 0/12。[实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式 Main 的首份日志与后台 PID

Core 910cb9bd9a 在发行包配置阶段为 kurad 创建缺少的应用、审计和控制台日志。实际 ARM64 安装脚本首建三份 0600 文件，零能力账号均可续写；已有站点文件、别名和目标暂时缺失的别名均保留。原六组件卷完成真实 dpkg 升级，正式 Main 启动前，三份旧日志的完整指纹与升级前一致。

后台启动器改为先打开控制台日志，再打开 PID 文件及派生 Java。旧脚本在控制台被拒时覆盖了原 PID。新包在原卷遇到只读日志时以 EROFS 退出，未留下 PID、JVM 或新增 writer；正常启动时，两条控制台输出流、真实 PID、writer lease、原业务 DP 和 agent bridge 已核对。六组件已停机，83 份文件及 SQLCipher 已复核。停机入口为 packaged-main-log-layout/parked-readback.py。归档目录的发行接入、JVM 诊断文件及正式单元撤权仍待验。冻结 0/12。[实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式 Main 向隔离虚拟 RTC 写入、六组件卷日志归档

在现有 Parallels 内获准另建 ARM64 安装。发行包安装的 Main 以 kurad 启动，通过注册的 ClockService 将系统时间同步到专属虚拟 DS1307。初始设备读数为 EINVAL；唯一一次回调后，设备秒值与 actor 写入时刻相符，发送端和 Root 的同一编号均为 APPLIED，errno 为 0。新安装已正常停机并保留围栏。续接入口为 parallels-registered-main-rtc/parked-readback.py。原 Parallels 组件的 21 份文件、3 个操作和原围栏已复核。物理硬件仍在原延期项内。[时钟实装检查点](actual-registered-main-clock-and-purge-checkpoint.json)

六组件原卷还实测了第三种日志布局。仅将归档写到专属目录，应用和审计两个活动文件均保持原路径和 inode，各自压缩旧内容并继续写入。六组件停机入口更新为 direct-log-archive-only/parked-readback.py。正式包首次建日志、诊断输出、历史归档下载和正式单元撤权仍待验。冻结 0/12。[六组件实装记录](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 整个前台 JVM 撤去 DAC_OVERRIDE 后的日志轮换

六组件原 Root 上，两次使用已安装的前台脚本、原凭据和 writer lease，整个 JVM 的有效能力为 0x1400，原业务 DP 均为 ACTIVE。两种私有挂载分别模拟 Debian 默认目录及 Docker 已用的 Kura 专属目录。前者的应用和审计日志都可续写，但强制轮换后 inode 保持，压缩归档为零；后者两条日志均完成压缩并换新 inode，旧路径可读到轮换后的新行。原宿主三个日志完整指纹相同。六包已正常停机，83 份文件完成只读复核。当前入口为 direct-main-log-permissions/parked-readback.py。正式单元整体撤权、历史日志升级迁移和完整维护仍待验。冻结 0/12。[实装对照](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式 Main 的文件权限与启动 PID

原六组件 Root 上，正式 Main 的独立线程撤去 DAC_OVERRIDE 后，原业务 DP 可读，typed journal 导出 23,647 字节。ICMP actor 返回不可达，本机 root 直接 ping 也丢包。Main 主线程继续持有原权限。原启动器无法写 PID 时仍会派生 JVM；Core 7f91ef9024 调整了后台及分离启动顺序。新包原位升级后，两个入口在 PID 被拒绝时均无 Java 进程、无新 writer，正常 Main 的实际 PID、writer lease、业务 DP 和 agent bridge 已核对。启动所需的 PID 与日志所有权仍待收敛。当前停机核对入口为 launcher-pid-admission/parked-readback.py。冻结 0/12。[实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Deployment 同版本归档替换

原六组件卷上，旧版两条安装路径遇到跨文件系统复制失败时均丢失原归档，云端通过目录别名安装还会在返回成功后删除归档。Deployment 15c50ca 通过 240 项测试，同样条件下三次均保留原注册行、文件内容和 inode。故障对照使用实装 bundle、独立普通用户 JVM 和替代的 DeploymentAdmin；随后正式 Main 通过实际 Felix 读回原业务资源。六包正常停机，83 份文件已核对。当前只读入口为 deployment-archive-publication/parked-readback.py。冻结 0/12。[实装记录](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 中断普通命令实例及工作目录实测

六组件原 Root 的正式 Main 通过 OSGi 启动普通命令。确认 worker 实例、子进程及其 cgroup 后，仅停止这个实例。调用收到退出码 1、空 stdout 和 EXECUTOR_RESULT_UNAVAILABLE。原子进程及 cgroup 退出，Main 和监听 socket 的 InvocationID 保持。下一条独立请求以 UID 1000 成功执行。

对于 Main 的私有数据目录，普通命令能相对读取已知文件，Python 的 getcwd() 实际返回 EACCES。另建的站点测试目录和子目录归 kurad:kura，模式 0710，样本归同一用户组、模式 0440。正式 Main 经同一 worker 得到完整工作路径，按相对和绝对路径均读到同一内容，父目录和子目录都拒绝列举。两阶段都已正常停机。私有目录的透明绝对路径兼容及其他命令账号继续待验。最新冷读入口为 command-site-directory/parked-readback.py，核对六包、SQLCipher 和 83 份文件。冻结 0/12。[实例、目录及停机证据](actual-core-command-worker-lifecycle-checkpoint.json)

## 2026-11-21 Linux ARM64 全量 Core/OSGi 与原卷升级

以 ba84bdcfb4 在隔离 Debian ARM64、非 root、JDK 21 下运行完整 osgi-it 构建。同一六组件卷先安装 cbaadd1984，随后原地升级到与全量构建相同的 ba84bdcfb4。共 82 模块，2151 项通过、2 项跳过。修正独立解压进程的类文件及目录权限，并修正 TLS 显式本地地址被远端地址覆盖。正式 Main 上实际 TLS 客户端与服务端均见 127.0.0.2 源地址，普通命令用户 UID 1000 解压出正确内容。

Equinox 异步注册期间曾在生产代码复现 ConcurrentModificationException。修正版在同一个注册锁下复制 PID 集合，再查询 provider。新版正式 Main 上实测注册并注销 64 次，另一线程完成 32 次枚举，早先取得的 PID 集合在注销后仍保持原值且不可修改。已正常停机，续接从 config-pid-snapshot-arm64/parked-readback.py 核对六包和 83 份文件。OrbStack 只有共享 rtc0，Parallels 原组件围栏和 21 份文件仍匹配。正式 Main 的正向 RTC 写继续待验。停机时另按实装 deb 的八份 broker 清单核对卷上 102 个文件及容器 /usr 中 105 个文件，其中包括 26 个 systemd 单元。摘要、root 所有权和组及其他用户无写权限均通过。

该版本的系统 SQLCipher 包声明 activate-noawait ldconfig，控制归档中没有包自身的维护脚本。原卷实测暂缓触发器后，库为 installed，libc-bin 为 triggers-pending。停机冷读原缓存及 83 份文件，重新启动后仅处理该触发器，动态链接器再次解析到原版库。链接器缓存换了 inode，内容摘要相同，dpkg 审计为空。本次 Debian trixie ARM64 软件源索引只列出 4.6.1-2，跨版本升级仍待验。冻结 0/12。[完整构建与实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 系统 SQLCipher 库 purge 与解包后续配

六组件原 Root 停服后实际 purge libsqlcipher1，链接器缓存和已安装库文件均已核对。重新解包原 4.6.1-2 后，在 configure 之前正常停机；卷上冷读确认该包为 unpacked，六组件为 installed，原 83 份文件精确匹配。同 Root 续配并执行 libc-bin 触发器，dpkg 审计为空。正式 Main 经原夹具 provider 读回两个数据库和加密页。首次观察在取服务前等待 lazy bundle 进入 ACTIVE 超时；复测证实 STARTING 时已有服务引用，经正常入口即可读回，全程无需显式启动 bundle。停机只读入口更新为 sqlcipher-native-maintenance/parked-readback.py。不同系统库版本升级随后在隔离 Root 230:257 实测。维护脚本内部中断仍待验。冻结 0/12。[dpkg、冷卷与正式 Main 记录](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 加密 SQLite provider 的发行包与维护

Core 0ffa1325cd 生成可选 Linux ARM64 部署包，在一个 DP 内交付 provider 和按原 Xerial 源码编译的 SQLCipher JNI。两次相同构建的 DP 逐字节一致。六组件原 Root 上，正式 Main 通过部署服务安装、升级，随后冷启动恢复。三个阶段均由 DP 所属 provider 读回原明文库与加密库业务行，加密页完整性检查通过。首次升级观察时框架已发布 DeploymentAdmin，原 DP 仍在异步恢复，等到指定版本后才派发一次升级。移除后两个 bundle 消失，只剩原业务 DP 登记。停机只读追溯到未登记的旧版本归档 294,611 字节，保留待核查历史用途。当前只读入口为 sqlite-provider-distribution/parked-readback.py。系统 SQLCipher 包的移除、purge 与中断恢复仍待验。冻结 0/12。[发行、实装与归档记录](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式 Main 和直接启动 JVM 跨包维护

六组件原 Root 上，直接启动的 JVM 持有写者锁时，已安装 prerm 和传入 preinst 均拒绝重装，原进程、密钥及历史保留。首版依赖读取另一 UID 的 FD，在实装中被拒。最终 Core 3e1bc49711 使用现有 Root 租约登记识别正式 Main；停服后仍须取得内核独占锁。正式 Main 运行中用 dpkg 重装成功，手动再启动后，原业务 DP 和 agent bridge 均 ACTIVE。六组件已正常停机，续接入口为 package-writer-quiescence/parked-readback.py，复核六包和 83 份文件。[实装与续接证据](actual-native-wires-retained-reinstall-checkpoint.json)

Parallels 原组件 Root 上，专属虚拟 modem 拔出和重接后，发行包两次拒绝旧 NM 对象。同一 USB 端口重新出现时，内核 inode、NM 和 MM 对象全部变更，新对象可以只读解析。设备、路由和服务调用实例已复核恢复。原发送端 UNKNOWN 继续保留，正式 Main 已派发的 modem 操作跨双包 purge 仍待验。冻结 0/12。[两次设备试验及原始结果](actual-modem-sender-restart-and-upgrade-checkpoint.json)

## 2026-11-21 Equinox 启动配置中断恢复

旧版前台、后台、调试启动器会在模板缺失时截断上次的 config.ini 并继续。原六包 Root 第一次升级后，三个入口实测均保留旧文件并在申请 writer 前退出。正式 Main 和两个直接入口均读到 ACTIVE 业务 DP 与配对 agent bridge，但进程组中断可留下 17 字节暂存文件。最终 Core 12518cff92 把暂存限制为一个文件，用同目录的非阻塞锁协调三个入口。实装中，后台生成到 1 MiB 时，前台启动被拒绝，原 config.ini 和 writer 登记保持。随后中断后台，实际 --detached --debug 启动回收暂存，发布与原来逐字节相同的 22,579 字节配置，取得原 Root 的 writer lease 并恢复两个 ACTIVE bundle。六包与 83 份保留文件已停机只读复核。新入口为 launcher-config-recovery/parked-readback.py。冻结 0/12。[发行与现场记录](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 Watchdog 的设备交接与原六包升级

旧包对 Linux softdog 的两种 nowayout 设置均允许进入维护。新版在系统明确报告不可停用时拒绝维护。Parallels 上用同一 ARM64 deb 的 Java provider 和 JNA，以 kurad 运行，读到 300 秒超时并观察到两次保活。Java 服务停用并关 FD 后，内核仍在计时。发行包的维护程序接手续喂，再用 Magic Close 使设备回到 inactive。原六组件卷另以 dpkg 升级 Core，正式 Main 读到 watchdog 为 DISABLED，原业务 DP 再次 ACTIVE，正常停机后六包及 83 份文件只读核对。原卷下一次从 watchdog-softdog-maintenance/parked-readback.py 续接。正式 Main 持有真实设备跨包中断的场景仍待验。冻结 0/12。[ARM64 设备与实装证据](actual-arm64-watchdog-maintenance-admission-checkpoint.json)

## 2026-11-21 原 Parallels RTC 独占打开竞争

原组件 Root 2050:2 的独立进程持续只读占用虚拟 DS1307。实际 ClockService、时钟 actor 与 systemd relay 对一次请求完成 prepare，交付 FD 时遇到 EBUSY。Root 与 Java 都保存了同编号 FAILED / OS_ERROR / errno 16。解除占用后可以只读打开，观察窗口内维持原三笔操作，设备日期仍未设置。停用后原 15 份及新增六份文件已核对，八个时钟单元 inactive。此处取代先前两笔操作和旧停机围栏作为本 VM 的续接基线。正式包的 Main 布局检查已在原 Root 只读执行，拒绝无配套清单的静态 Main。冻结 0/12。[当前围栏、证据及只读入口](actual-registered-main-clock-and-purge-checkpoint.json)

## 2026-11-21 Deployment 注册表部分写入

同一 ARM64 六包 Root 先后安装的两个版本在相同 1024 字节进程文件上限下各处理一份合成注册表。旧版返回成功并把 5963 字节截成 1024 字节。新版返回 I/O 失败，原摘要、长度及 inode 完整。两个 JVM 分别加载已安装的本地和云端 bundle，并发新增 60 条后，原有 180 条无关记录仍在。正式 Main 从原登记读出原业务 DP 的 ACTIVE 资源，两份实际 bundle 的注册表类摘要均匹配发行包。六包正常停机，83 份文件只读复核。冻结 0/12。[实装记录及下次只读入口](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 原业务 DP 跨 Deployment 移除、purge 和中断重装

六组件正式 Main 通过 DeploymentAgentService 一次安装合成业务 DP，收到成功事件，从 ACTIVE bundle 读出资源。Deployment 包普通移除后进入 config-files，purge 后包缺席。以余下五包启动正式 Main，部署服务缺席，Felix 未列出该 DP，磁盘上的原注册表和归档仍在。重装同版 deb 时在 postinst 等待注册锁处中断，dpkg 进入 half-configured。正常停机、以新的 systemd PID 1 启动后，原 Root、Main 围栏、FileMove 维护文件、注册表及归档均匹配。直接续配，第三次正式 Main 从原登记自动恢复同版本 ACTIVE bundle，资源读回成功。注册表和 DP 的内容、inode 与元数据在各阶段一致。六包、83 份文件已停机只读复核。冻结 0/12。[三次 Main 与续接入口](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 PKCS12 文件发布中断、原业务钥和数字 UID

Core `6621e1fa64` 将文件密钥库的保存改为同文件系统暂存并原子发布。ARM64 上在旧库替换前、首次建库发布后分别终止独立写进程，冷读者均能用原口令签名，下一写者收回暂存。另对真实 PKCS12 序列化施加单文件大小限制，原文件、元数据及签名钥保持。原六组件正式 Main 拒绝已锁文件，释放后保存一个新的受信任证书。冷启动以及再次原地升级到 `8a70d2e518` 后，均能读回该证书并用原业务钥验签。发行包支持只有数字 UID 的写者。JDK 21 密钥库模块 94 项通过，完整 82 模块 2148 项通过、2 项跳过。夹具正常停机，按最新回执只读核对六包与 72 份文件。跨口令记录与库文件的随机改密中断、网关包装钥跨代、其他 provider/launcher 与维护矩阵继续待验。冻结 0/12。[实装和续接入口](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 虚拟 GSM 设备通过 modem broker 的目标配对

在原 Parallels 组件 Root 上用只匹配测试序列号的临时 udev 规则声明主 AT 端口。ModemManager 的 generic 插件枚举出虚拟 modem，NetworkManager 报告 ttyACM0 为 disconnected GSM。首次运行发行包的只读目标核验时，两个守护进程的 systemd 定义均待重载，核验拒绝。核对磁盘单元和二进制归属及校验和后正常重载管理器定义，原进程及 InvocationID 保持。再次接入时，同一发行包的 target() 两次核对真实系统总线、原包、设备路径及 sysfs inode 通过。临时规则和设备已撤，原时钟围栏、模块、RTC、网络和默认路由均复核。此次没有派发 reset，正式 Main 的已派发 modem 跨双包 purge 恢复继续待验。冻结 0/12。[目标核验与复原记录](actual-modem-sender-restart-and-upgrade-checkpoint.json)

## 2026-11-21 PKCS12 业务私钥跨 Core 升级和冷启动

Core `55ce9dfec7` 修复通用配置服务更新只读属性映射时的异常。旧 Main 通过正式工厂在 PKCS12 生成一对 RSA 业务钥并验证签名，随后在口令属性加密阶段拒绝更新。旧源码的定向用例在同一方法报错。六组件原地升级后，正式 Main 用原口令和原证书验证签名，以只读映射更新同一工厂的口令，再次验证签名并确认旧口令被拒绝。第三次 Main 启动仍用原证书验签。正常停机后 59 份文件及六包完成只读核对。配置模块 301 项、完整 Core/OSGi 82 模块 2142 项通过、2 项跳过。文件库发布中断及包装钥跨代维护仍待验证。冻结 0/12。[实装与测试回执](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 SQLite 加密配置与正式 Main 冷启动

Core `f6c57008b7` 在打开持久库前核对原生 SQLite 引擎支持的加密和换钥指令。Git 指定的 Xerial 驱动在 ARM64 请求加密时拒绝操作，业务文件和凭据记录均未创建。SQLite 模块 83 项通过。同一六组件 Root 的正式 Main 加载测试用 SQLCipher 4.6.1 驱动后，实际通过配置工厂创建加密库、写入一行业务数据并换钥。第二次 Main 冷启动读回同一行，通过加密页完整性检查，两次均读回此前普通 SQLite 库的原行。正常停机后只读核对六包、SQLCipher 库包与 40 份文件。加密版 JDBC 的正式交付及网关包装钥轮换仍待验。冻结 0/12。[构建输入、两次 Main 与停机回执](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 SQLite 可选 provider 安装、升级、卸载与原文件重开

Core 源码 `2bc1de1a76` 的 SQLite provider 保留打开成功后的数据文件。保存凭据和换钥失败时直接返回错误。缺省配置保留不可读文件，主动启用重建的旧配置仍可在没有候选加密钥且 SQLite 明确报告文件格式错误时重建。82 项模块测试通过，包括真实 SQLite 文件打开成功、随后保存凭据失败，恢复后读回原行。在同一 ARM64 六组件 Main 上实际安装 JDBC 和旧 provider、创建一次工厂配置、写入一行。原地更新 provider、卸载并从相同 bundle location 重装后，原服务重新注册并分别读回同一行。该验证采用可选 OSGi 安装方式，持久库使用普通 SQLite。冻结 0/12。[维护阶段与停机状态](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 六组件正式 Main 保留 H2 文件库及原凭据

Core `5e80d67bd6` 修复 H2 provider 首次打开文件库失败时删除原库的问题，并正确取消重新配置前的 checkpoint 与 defrag 定时任务。原六组件 Main 创建独立 H2 文件库，通过 Kura 配置工厂提交一次凭据，写入一条记录。Core 原地升级期间关闭的数据库 SHA-256 保持。新 Main 先读回原记录，临时重开凭据被拒绝后恢复原配置，再次读到相同业务行。仅校验当前 H2 文件 provider。该 Root 的六包、13 份文件已在正常停机状态只读核对。JDK 21 本模块 42 项、Core/OSGi 完整 82 模块 2139 项通过、2 项跳过。冻结 0/12。[业务读回与最新停机现场](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 正式 Main 的 NTP 确认时间与 Wires 包跨容器停机续配

Core `abefdec533` 修复公开 ClockService 在调时尚未确认时就报告同步时间的问题。回环 UDP 回归复现旧行为，新实现只在当前 provider 的系统时钟得到确认后推进时间。ARM64 正式 Main 收到一包有效 NTP 回复，时钟 actor 返回 FAILED / OS_ERROR / EPERM。公开读数仍为空，2.4 秒内无第二个请求，原停用配置恢复。JDK 21 时钟模块 35 项，完整 Core/OSGi 82 模块共 2138 项通过、2 项跳过。Parallels 原静态 Main、15 份历史文件及八个停用单元的围栏已核对。完整 Main 对虚拟 DS1307 的正向写入仍待验。[时钟实装和原 Root 核对](actual-registered-main-clock-and-purge-checkpoint.json)

随后 Core `d0f5bed692` 将确认时间写入提前到 OSGi 事件发布之前。复用同一六组件安装升级后，正式 Main 收到一次无需改动系统时钟的回环样本。事件回调和随后公开 API 读到同一毫秒，actor 操作数为零。该提交的时钟模块 35 项、Equinox 集成 67 项通过。原图、凭据、快照和六包已在正常停机卷上只读核对。[事件、安装与停机证据](actual-registered-main-clock-and-purge-checkpoint.json)

Core `6bfda3c94c` 更新构建脚本。相同安装版本在复用目录重建八个 broker 配对清单后，整个 ARM64 deb 与实装原包逐字节等价。冻结 0/12。[构建回执](actual-rtc-hotplug-and-addon-upgrade.json)

六组件独立安装从 Wires 89d5f57 解包升级到 5605b6b，在真实 postinst 等待注册锁时中断。带着 half-configured 状态正常停机，再启动后外层设备号变化，PID 1、dpkg 和 Main 的原 Root 均精确匹配。仅续配原 Wires 后，dpkg audit 为空，正式 Main 读回已提交一次的原 Timer→Logger 图并再次收到消息。两个启动共用同一内核 boot ID。原凭据、图回执与快照保持，六包已在停机卷上只读复核。冻结 0/12。[Wires 升级和停机恢复](actual-native-wires-retained-reinstall-checkpoint.json)

## 2026-11-21 六组件中 GWT 与 Wires 联合移除在 postrm 中断

实际 dpkg 在 GWT 的文件已移除、postrm 正等待原注册锁时收到定向中断。GWT 留在 half-installed，原注册行仍在。该次 dpkg 继续完成 Wires 移除，Wires 进入 config-files，注册行已移除。仅续办 GWT 的普通移除后，两包均到 config-files，四个 GWT 图标保留。共同 purge 移除四个图标，再从相同的两个 deb 安装，六包恢复原版本，dpkg audit 为空。正式 Main 中七个目标 bundle 均为 ACTIVE，HTTPS 登录入口返回 200。两份凭据、原快照和另外四个包经过全部阶段复核。Main disabled，夹具正常停机。

原 GPSD 夹具重新启动的挂载设备号变动，在业务读取前正常停机。联合维护在独立六组件 Root 上完成。冻结 0/12。[dpkg 阶段、实装 Main 与原现场核对](actual-passive-addon-dpkg-rollback-checkpoint.json)

## 2026-11-21 Docker 挂载目录中的 bundle 热加载和移除

旧镜像中的 FileInstall 已解析但未启动，普通 Main 可以读到 /load 的 JAR，观察包始终没有激活。Docker `9f9aad6` 将原 FileInstall 放入镜像的 6s 启动目录，原四个 deb 及四个 DP 的输入均保持。相同只读挂载、同一数据卷上的新镜像自动激活原观察包。另一次正式 Main 从空目录运行，在宿主发布观察包后取得 ACTIVE 及其 OSGi 回调，撤下该文件后两次查询均已无该 bundle，HTTPS 返回 200。两次都复核了原四个 DP、注册表、回执与密钥。冻结 0/12。[正式镜像和 OSGi 状态](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 正式日志 provider 跨应用及审计日志轮换

在同一 ARM64 数据卷、原快照与 HTTPS 身份上，实际让 Log4j 的应用和审计 appender 各轮换一次。旧版两个监听器能收到轮换前的标记，新文件已经写入标记，两路仍收不到。Core `f4b364bdf5` 识别文件替换、排空旧文件并重开原路径，支持已观察到的截短，等待未写完的 UTF-8 行。正式修复包实测两个新 inode 上的标记各送达一次。两版 Main 均以 UID 122、零有效能力运行，原四个 DP、注册表和凭据精确复核。四项模块回归通过；JDK 21 完整 Core/OSGi 共 82 个模块、2137 项通过、2 项跳过。冻结 0/12。[新旧包、日志 inode 和监听回执](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 Parallels 上的 USB 串口 modem 识别实测

在原 ARM64 虚拟机上，发行内核通过仅回环可达的 USB/IP 接入 Linux CDC ACM gadget。AT 应答器在接入前就绪。内核创建 ttyACM0，udev 标为候选，40 秒内无 AT 探测。ModemManager 记录没有插件支持该设备，NetworkManager 没有建立 GSM 或 CDMA 对象。卸载夹具后，原 USB 设备、内核模块、RTC、网络连接、默认路由及两个 daemon 的运行身份均匹配，原时钟围栏保留。此次未派发 modem 业务，原操作跨双包 purge 仍待验。冻结 0/12。[设备和服务端记录](actual-modem-sender-restart-and-upgrade-checkpoint.json)

## 2026-11-21 ARM64 Docker 四个 YOFC 部署包与保留快照的日志服务

JDK 21 从源码构建 Runtime DP、组件 API、业务组件和 OPC UA Server，应用模块 43 项测试通过。正式镜像首次启动收到四项安装成功事件。保留同一数据卷，回滚到不内置这四包的基础镜像，再切回新版，DeploymentAdmin 两次均列出四个原版本，四个 bundle 连续采样均为 ACTIVE。四个 DP、注册表、两份回执、加密密钥与 TLS 文件的内容、inode、权限、属主及 mtime 保持。

旧镜像启动时两个日志 provider 均报告找不到文件。Docker `448cdd0` 在镜像内提供两个 Root 所有的兼容链接。原快照继续使用原路径，应用日志和审计日志的 OSGi 监听器各实收一条指定测试消息。实际文件模式 0600、目录 0700，Main 以普通账号运行。首次放在 /load 的观察器没有产生样本；后续回滚和恢复使用只读挂载到正常 6s 启动目录的观察器。夹具经正常 SIGTERM 停机，保留数据卷。日志滚动后的连续读取、非空 /load 的自动加载及其他生命周期组合继续内部待验。冻结 0/12。[镜像与实装记录](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 正式 GWT 的 agent 条件菜单和 Cloud 移除后页面

在隔离 Debian ARM64 的正式 Main 上，未装 agent 时进入设置，旧 GWT 的隐藏面板仍读取续期状态。修复后只查询包是否存在。实装 agent 后选择远程标签，离线状态在面板内显示，Core 的 CSR 控件可用；手动读取状态仍会提示连接失败。普通 dpkg 移除并 purge 未初始化的 agent 后，同一个 Main 上的远程标签立即隐藏，快照标签可用。GWT 包 `6b7442f` 以 JDK 21 构建，532 项测试通过。

同一 Root 的六组件另装 Cloud 后，网页列出一个断开的 CloudService。移除并 purge Cloud 后，八份 JAR 消失，客户属性中的 true、文件内容和元数据保留。正式 Main 再启动，菜单仍可进入，显示无可用连接；列举连接与工厂的 RPC 均成功。未提交远程控制、登记或云连接写操作。原两个快照和两份凭据保持，夹具 disabled、正常停机。冻结 0/12。[正式包、页面和维护回执](actual-native-cohort-gwt-ready-and-purge-checkpoint.json)

## 2026-11-21 GPSD 正式定位跨 daemon、socket 与 Position 包升级

Debian ARM64 六组件现场通过真实 gpsd 和伪终端输入取得定位。旧包能在 gpsd 服务重启后恢复坐标，但两次都把报文中的 .375 秒截成整秒。Position `eafa1d3` 保留 UTC 小数，在还没有时间时返回空值；74 项 Position 和 8 项 REST 测试通过。同一 Root 升级后直接沿用原配置，gpsd 服务和 socket 在包升级期间保持运行。随后停止并重建两者，同一个正式 Main 再次从新的坐标和 UTC 取得锁定，输入停止后按配置失锁。两快照、两份凭据与其他六包均保持，夹具 disabled、正常停机。物理接收机仍在原硬件边界，冻结 0/12。[GPSD 实装检查点](actual-standalone-position-six-conversion-checkpoint.json)

Parallels 另实测了一种 modem 输入：发行内核的 `wwan_hwsim` 产生两个 AT 端口，udev 都标为 ModemManager 候选；35 秒观察中 MM 无 modem、NM 无 GSM 设备。原两个服务持续运行，测试后模块、端口、连接和默认路由已核对复原。此次没有派发 reset，已派发 modem 双包 purge 继续待验。[平台实测](actual-modem-sender-restart-and-upgrade-checkpoint.json)

## 2026-11-21 串口 Position 从升级、重装和配置中断中恢复定位

旧包在串口空闲时退出接收线程。六个网关包联合安装后，正式 Main 仅提交一次 Position 配置。将 Position 从 `fd742d9` 升至 `b908c47`、单独移除并 purge 重装、在 postinst 等待注册锁时中断并直接续配，三次均在同一 Root 从伪终端读到各自的 NMEA 定位和 UTC 毫秒。其他六包、两个快照和两份凭据均保持可核对。夹具正常停机，物理 GPS 仍在原硬件边界内。随后用同一 Core 串口实现、两版正式 Position 包和 ARM64 伪终端定量复核。`3af724e` 在无字节时等待 25 毫秒，实测空闲读取从每秒约 110 万次降至 34 次，仍能收到有效定位。该版本 Position 与 REST 共 80 项测试通过。[六组件串口与 dpkg 记录](actual-standalone-position-six-conversion-checkpoint.json)

## 2026-11-21 NTP 单次任务在 provider 停用后退出重试

Core `3fe46eeefb` 将失败重试绑定到发起它的那次启动。ARM64 实际发行包使用 JDK 21 调度器和回环 UDP，第一次回复后的测试回调报错。旧包在停用后再发 1 次，修复后为 0；重新启用时从 2 次降至当次启动的 1 次。一直保持启用的任务失败后仍重试 1 次并成功。当前 Core 的 82 模块完整构建用时 11 分 43 秒，2,133 项通过、2 项跳过，含 67 项真实 Equinox 集成测试。冻结父项 0/12。[正式包和 UDP 计数](actual-registered-main-clock-and-purge-checkpoint.json)

## 2026-11-21 正式 Main 丢弃已退役 NTP provider 的迟到回复

Core `4c43461ff3` 修复 RTC 配置切换时的旧采样竞争。旧实现将每个 provider 的回调交给同一个监听器，一次真实回环 UDP 回归在切换后触发了模拟时钟写入。修复后，时钟服务在发布新配置前等待已受理的回调结束，后续只接收当前 provider 的采样。JDK 21 时钟模块 31 项通过。独立 Debian ARM64 正式 deb 装入完整 Main，Configuration Admin 将 RTC 选择从 /dev/rtc1 改到 /dev/rtc2 后，旧 Java NTP provider 收到并成功解析切换前请求的 UDP 回复。原 actor 目录只保有安装锁，发送端目录没有创建。出厂禁用配置已恢复，Main disabled，容器正常停机。上一 RTC 现场因挂载设备号变化在查业务记录前停机。虚拟 DS1307 上完整 Main 的正向写入仍待验，冻结 0/12。[源码、包配对与正式 Main 实测](actual-registered-main-clock-and-purge-checkpoint.json)

## 2026-11-21 Alpine 启动器用原卷升级四个发行包并回滚

以当前 Core、GWT、Deployment、Wires 四个 deb 构建 ARM64 镜像。原停放容器保留，候选镜像和旧镜像先后挂载原数据卷和空的 /load 卷启动。两个实例均提供原 HTTPS 证书，登录入口返回 200，PID 1 为 UID/GID 122 的 Java，五组能力集均为零。每次正常停止和移除临时容器后，两卷根 inode 与四份受保护文件的内容、属主、权限、inode 和时间戳均一致。候选 JVM 实际打开的 109 个发行 JAR 中，有 16 个与旧镜像同路径文件摘要不同，覆盖全部四个包。此项覆盖基础镜像的升级、回滚及保留卷式移除。冻结 0/12。[启动与回滚检查点](actual-arm64-docker-nonroot-launcher-checkpoint.json)

## 2026-11-21 正式 Main 的 BIND 配置回执跨 Core 与 Networking 共同 purge

原 DHCP 夹具重启后挂载设备号改变，未查询业务操作，正常停机。独立 BIND 原现场另按自己的机器、Root 与 actor 目录配对成功，同 Root 升级至 Core `fcf1206435` 与 Networking `4741b5e`。正式 Main 先为隔离 IPv6 LAN 发布 DNS 配置，再从原出厂快照停用 DNS。服务端提交后，等待回复的客户端被中断，Main 记录 UNKNOWN，named 已停机。两个正式包共同 remove、purge、重装，发送端读回同一编号和原字节。重装后正式 Main 直接使用出厂快照，15 份既有服务端记录和两份凭据逐项一致，只新增原编号的送达回执，无新增 DNS 操作。保留测试前的运行数据及旧证据，删除两份已核实宿主原件的 deb 副本，213,607,914 字节。现场 disabled、正常停机，冻结 0/12。[完整实装检查点](actual-core-network-sender-purge-checkpoint.json)

## 2026-11-21 正式 Main 的 DHCP 已生效回执跨 Core 与 Networking 共同 purge

复用上一次完整 Core 首装现场，重新核实原挂载身份后安装 Networking，使用隔离虚拟 LAN。正式 Main 启用专用 dnsmasq。随后的停用已由 actor 提交，终止等待回复的客户端后 Main 记录 UNKNOWN。普通 dpkg 共同移除、purge、重装 Core 和 Networking；原六份服务端记录与两份凭据逐项一致。发送端恢复原编号、字节、权限、属主、链接数和长度。明确 purge 后仅从夹具备份重新提供原停用测试快照。新 Main 取得原结果，服务端只新增该编号的送达回执，本地 pending 消失，服务保持 inactive。收尾撤除虚拟接口与运行目录中的测试快照，保留恢复证据，Main disabled、正常停机。BIND、modem 的已派发组合仍各自待验，冻结 0/12。[正式包与原操作证据](actual-core-network-sender-purge-checkpoint.json)

## 2026-11-21 正式 Core 首装在 PREPARED 中断后沿原围栏完成

在独立 Debian ARM64 首装现场，完整 `fcf1206435` deb 完成五个安装步骤并发布 PREPARED 后，夹具终止了仅承载本次 dpkg 配置的 systemd 单元。包停在 half-configured。再次解包同一份正式 deb 被维护围栏拒绝，原 postinst 的 abort-upgrade 回调让 dpkg 保持 unpacked。直接执行 `dpkg --configure kura-core` 完成首装，原 17 份意图及回执保持内容、inode 和其他元数据；只新增 ready.json 和同围栏编号的包历史。两份凭据保持、dpkg audit 为空。该现场始终未启动 Main，停放时 disabled、exit 0。五份 deb 用只读挂载复用。冻结 0/12。[原围栏、回执与包状态](actual-core-network-sender-purge-checkpoint.json)

## 2026-11-21 纠正 Core 旧配置尚未完成时 dpkg 误报 installed

Core `fcf1206435` 在 abort 回调中核对活跃围栏与对应原 configure 目录。两个隔离 ARM64 dpkg 事务直接调用正式 deb 内的完整 postinst。替换解包被拒后，原 configure 未完成的一组由 half-configured 转为 unpacked，普通已安装的一组保持 installed，两个原围栏内容均一致。另有 29 项 configure 与普通启动回归通过。两个测试的 configure 入口由载体构造。完整 Core 现场重新启动后，挂载设备号由 1048815 变为 1048582，根目录与三处 actor 的 inode 保持。配对拒绝后已正常停机，未启动 Main、查询原编号或发起包替换。完整原 Root 上的同类中断续接仍待验。冻结 0/12。[包维护检查点](actual-core-network-sender-purge-checkpoint.json)

## 2026-11-21 三类网络发送端的原编号经过 Core purge

Core 原先在 purge 时删除运行数据保留副本，DHCP、BIND 和 modem 的 Java 待确认文件也会随之消失。Core `4857c3128c` 在移除时按各自的机器标识、actor 目录设备号和 inode 核对记录，重装时在 Main 停止的条件下以原 kurad 身份发布。Debian ARM64 的正式 Core 包原地升级、移除、purge、重装通过。发行版 Java 发送端读回三条原记录，编号、字节、属主、权限、链接数和长度匹配，三个 actor 目录均保留且没有写入作业。凭据一致，dpkg audit 为空。该现场验证派发前的持久化。正式 Main 已生效、未确认的 DHCP 经 Networking purge 的证据见下一条。

首个候选降权后无法穿越版本安装目录。它保住原归档并停在 half-configured。一次替换升级被围栏拒绝，旧 abort 回调成功返回导致 dpkg 报 installed，实际原配置阶段仍为 PREPARED。该次故障用修正版 deb 的保留工具及原包已核对的 postinst 在同一围栏内局部修复。后续独立的修正版正常维护路径通过；旧 abort 回调的状态误报继续跟踪。61 项 ARM64 定向回归通过。新隔离现场 Main disabled、正常停机。冻结 0/12。[实装检查点](actual-core-network-sender-purge-checkpoint.json)

## 2026-11-21 正式 Main 的 DHCP 停用回执跨 Networking purge 和配置中断恢复

六组件 Debian ARM64 现场用原 Root 启动正式 Main。第一次启用请求启动了专用 dnsmasq。观察器误读结果格式，启用已正常确认。随后独立的停用请求使服务停止，观察器核对意图摘要及 APPLIED 后中断等待回复的客户端，Main 记录 UNKNOWN。该笔 pending 和六份服务端记录完整经过 Networking 移除、purge、解包、真实 postinst 中断及原包配置续接。重启正式 Main 后，仅新增原停用编号的送达回执，pending 清除，服务维持 inactive。两个凭据一致，现场正常停机。Core 自身 purge 时三类 Java 发送端的未确认记录仍待处理。冻结 0/12。[检查点](actual-registered-main-dhcp-maintenance-checkpoint.json)

## 2026-11-21 启用中 DNS 跨 Main 重启和包维护，修复普通启动漏读快照

六组件 ARM64 现场复现了普通快照解析按字面 `esf:` 查找配置的问题。同一命名空间换用另一前缀后，旧 Main 加载快照却漏掉 LAN 配置，DNS 监视器执行停用。用发行前缀表达同一棵 XML 树，旧 Main 即发布 IPv6 LAN 模型。Core `c3a6b4f549` 按命名空间和父子关系读取普通快照；受控恢复继续执行原有严格格式校验。实际原地升级后，正式 Main 用原混合前缀文件恢复已启用的模型，原 BIND 操作与密钥保留。

Networking 单独 remove、purge、重装后，五个其他包保持 installed，dpkg audit 为空。已启用的 named 全程保持 PID 16251 和原启动时间。正式 Main 运行时，独立 IPv6 客户端经仅允许一个来源、接口和端口的规则访问 named；合成 IPv4 上游实际收到一次请求，客户端读回 198.51.100.27。测试链路由夹具准备，NetworkManager 上报 unmanaged。收尾用正常配置撤销测试规则和 DNS 模型，保留历史，恢复原解析器文件内容，仅保留原启动快照，容器退出 0。JDK 21 完整 Core/OSGi 82 模块 2129 项通过、2 项跳过。冻结 0/12。[实装检查点](actual-enabled-dns-snapshot-upgrade-checkpoint.json)

## 2026-11-21 正式 Main 的 RTC 缺失回执跨 Core purge 恢复

六组件原 Root 的正式 Main 通过 ConfigAdmin 选择不存在的 `/dev/rtc1`，触发一次生产 ClockService 回调。该现场的 PID 1 缺少 CAP_SYS_TIME，时钟进程五次启动均记录 UNSAFE_ACTOR；发送端只创建了锁。再次启动 Main 读回默认配置，原 BIND 四份记录及两份凭据逐项一致。

独立 Debian 13 ARM64 安装使用同一 Core 包，隔离网络和设备，并在容器层禁止修改系统时钟和 RTC 写入。正式 Main 选择相同的缺失设备，生产 actor 准备阶段记录 errno 2，最终结果为 FAILED / OS_ERROR / ENOENT，发送端保存同一编号。真实 dpkg remove、purge 和重装均成功。五份 Root 文件及两份凭据的完整指纹一致，三份 sender 文件恢复内容、属主、权限、链接数、长度和 mtime。重装后的 Main 再次取得已注册的 ClockService，原操作仍为唯一一笔。两夹具均正常停机，删除了已核对宿主原件的五份临时 deb，共 204,519,238 字节。Parallels 保留原围栏与两笔操作，完整 Main 正向写入虚拟 DS1307 仍待验。冻结 0/12。[检查点](actual-registered-main-clock-and-purge-checkpoint.json)

## 2026-11-21 正式 Main 的 BIND 丢回执恢复及六组件 Networking 维护

真实 BIND 服务在正式 Main 调用 stop 后停机。测试在 actor 提交结果后终止了等待回复的客户端，第一 JVM 返回 UNKNOWN。第二个正式 Main 核对原 Root、原编号及动作后完成确认，原意图和结果文件保持，named 没有再启动。该次启动另出现一笔记录，未采集它的动作。

Core `5a47412895` 增加只读核对，Networking `4741b5e` 在普通启动时先读取已发布的 DNS 模型。独立 Debian 13 ARM64 实装六个网关 deb，同一 Root 先后启动三个正规 Main。第一次保存 disabled 模型；Networking 升级、单独 remove、purge 和重装后，后两次启动均恢复原模型。三次都只看到原编号、同一套 BIND 意图、结果和回执；文件内容和元数据、named 状态及密钥一致。其余五包保持 installed，dpkg audit 为空。Networking 重装后按启动器规则移至注册顺序末尾。JDK 21 全 Networking 2249 项、ARM64 actor 48 项通过。两个现场正常停机，核实宿主原包后共移除 17 份夹具临时 deb，598,030,778 字节。启用中 DNS、完整 Main/RTC、其余组件和 provider/launcher 的完整维护与中断矩阵仍待验。冻结 0/12。[检查点](actual-bind-main-recovery-and-six-component-networking-checkpoint.json)

## 2026-11-21 DHCP 调用方跨 JVM 续接原确认

Core `61aac0f8ce` 支持 BIND 和 DHCP 按原动作及配置查回执。Networking `e06eb2b` 的 DHCP 调用方派发前持久化原请求，与 modem 复用文件锁和原子发布。Debian 13 ARM64 上三个普通用户 JVM 先后运行。第一个让真实 dnsmasq 停机一次，确认只写入 32 字节。第二个遇到不同 Root，只查询 scope。第三个回到原 Root，用同一编号和配置将原 inode 补完到 201 字节。测试使用真实 deb 的 Java 与 socket actor，systemd 调用身份及服务调度使用适配器。

两个临时 ARM64 安装分别对同一 Networking deb 执行实际 dpkg 解包，旧 Core 拒绝，新 Core 准入。首次打 Core deb 时跳过 assembly 也跳过了资源刷新，四份脚本仍旧；包在安装前被检查拒绝。按发行 POM 重新准备资源并单独打 deb，核对包内代码及成套摘要后验收。Networking 全 17 模块 2245 项、ARM64 actor 46 项通过。BIND 的 Java 跨进程续接、DHCP 完整 Main 及维护矩阵仍在进行。冻结 0/12。[检查点](actual-modem-sender-restart-and-upgrade-checkpoint.json)

## 2026-11-21 正式 Main 在重启及升包后保留未决调制解调器操作

旧 Networking 的 JVM 在确认中断后丢失原操作。Core `54cc64dfe2` 和 Networking `30f67a722f` 现在核对原 Root、编号、动作、设备路径及设备标识。ARM64 的三个独立 JVM 场景覆盖 32 字节部分确认、确认已写完但回复丢失，以及虚拟调制解调器已收到 Reset 而结果不明。每个场景仅收到一次 Reset。Networking 全 17 模块 2245 项、Core actor 62 项通过。

实际 dpkg 在旧 Core 上拒绝新版 Networking。同一隔离安装升级 Core 后接纳相同的 deb。前一版正式 Main 用探针在派发前写入 GPS 记录，新版正式 Main 请求 reset 时返回原 GPS 编号的 UNKNOWN，actor 无新记录。Core 升级重建了发送记录、站点属性和快照的 inode，三者内容保持，密钥和发放记录的元数据也一致。另一个已验证跨 JVM 重启的现场因再次启动时挂载设备号改变，在 dpkg 和操作查询前停止。两现场均正常停机。物理调制解调器及其余内部验收仍开放，冻结闭环 0/12。[检查点](actual-modem-sender-restart-and-upgrade-checkpoint.json)

## 2026-11-21 独立 Core 的 Position 升级、六组件转换中断与拆回

在新的 Debian 13 ARM64 测试安装上，Core `bdf7690c8e` 用发行版 systemd 单元独立启动。旧 Position 的串口 provider 缺少连接工厂，原地升级至 `fd742d9` 后，正式 Main 内的串口 provider 与 Core 工厂都为 active，绑定指向 `org.eclipse.kura.core.comm`。remove 后再次启动 Main，定位 provider 消失；purge 完成。gpsd socket 的 invocation 保持。此次观察了真实服务绑定，未打开物理串口。

同一 Root 将独立 Core 转为六个网关包。五个新增包同时解包，Networking 先完成配置，随后在四包联合配置中，向等待注册表锁的 Wires 子进程发出 SIGTERM。发送前已核对其进程祖先及锁的设备号和 inode。dpkg 返回 1，Wires 留在 half-configured，GWT、Deployment、agent 均完成配置。只续配原 Wires 后六包 installed，dpkg audit 为空。正式 Main 加载 Core、Networking、GWT、Deployment、FileMove、Wires 和 agent bridge 七个指定 bundle。此时 agent 从未初始化，仍 disabled/inactive。

五包联合 remove 全部进入 config-files，联合 purge 后全部退出安装。正式 Main 随后独立启动，两次观察各 216 个 bundle，Core active，六个附加 bundle 均已消失，Networking drop-in 已撤下。Core 密钥、发放记录、原快照的内容及元数据一致。Networking 安装时在原 799 字节属性后追加两个 true，卸载后最终值均为 false。现场以 exit 0 停机，核实宿主原件后移除 12 份夹具内重复 deb（375,009,702 字节）。原六组件现场此前的 Root 配对拒绝继续保留；沿原 Root 的绑定业务与剩余 provider、launcher、typed brokers 和完整 Main/RTC 仍待验。冻结 0/12。[实装检查点](actual-standalone-position-six-conversion-checkpoint.json)

## 2026-11-21 十个附加包的 dpkg 回滚与 GWT 配置中断恢复

在同一隔离 Debian 13 ARM64 Root，旧 GWT 与 Wires 遇到后继包 preinst 拒绝后，dpkg 将原本 installed 的包留在 unpacked。两包原地装入修订版恢复。十个缺少 prerm 的附加包现已能完成 abort-upgrade、abort-remove、abort-deconfigure，实测 30 次回调。后继包仍被拒绝，原包均保持 installed。八包联合验证中，81 份文件指纹在每类回滚前后吻合。构建复用现有 Java 产物，只重新组装发行包。

GWT 的 remove 保留四份图标配置；配置中断后，注册表未变，dpkg 进入 half-configured。原包继续 configure 后恢复唯一注册行和用户图标，显式 purge 移除四份配置。相邻 Wires 的 14 份 JAR 及独立业务数据保持。Cloud 在合成现场因上级目录属主不符而首次配置失败，调整夹具后仅续配原包；已为 true 的属性文件字节相同，inode 和时间戳有变动。该现场仅用最小 Core 依赖包，正式 Main、原六组件与 provider/launcher 全维护矩阵继续待验。冻结 0/12。[实测检查点](actual-passive-addon-dpkg-rollback-checkpoint.json)

## 2026-11-21 BIND Java 已观察成功后的确认中断恢复

Networking `e01f6ec` 保留原 BIND 请求和 JVM 已实际收到的成功令牌。送达确认失败时，下一次调用或原 DNS 监视器先核对作用域，再只送原编号的确认。actor 用原 Root、意图、结果及令牌核验。相同动作在恢复后直接返回，IPv4 及双栈模型在确认后发布。原回复未知、令牌无效和 Root 改变仍维持围栏；监视器遇到有未决请求的旧 provider 时继续保留原配对。

JDK 21 Networking 全 17 模块、2242 项测试通过。旧 deb 的 Java 合同复现确认后无法前进，新包通过了 Root 变化、无有效原回复和模型发布检查。隔离 Debian ARM64 用实际 BIND provider、固定 socket 客户端及 Core `bdf7690c8e` 包内 actor，在普通用户 JVM 发出单笔 stop。真实 named 仅停一次，首次确认内核只写了 32 字节，再核对 scope 并以原编号补完到原 inode 的 201 字节，原 Root、意图、结果保持。peer 的正式 systemd Main 身份、目标 unit 观察及 stop 调度由测试适配器提供。本证据覆盖同一 JVM 的已观察成功路径。完整 Main 实装、跨 JVM 未决交接及完整维护矩阵继续内部待验。原三现场、六组件、BIND/DHCP 原续接现场与 7fd 停放复核，冻结 0/12。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-21 DHCP 正式 Java 调用方沿原编号确认送达

Networking `22a47d6` 修复后台调和一旦遇到未决回执便永久停在 JVM 内的问题。下一次调和先用原编号读取作用域，仅在原 Root 核对原结果；取得原 APPLIED 的有效令牌才确认并释放编号。Root 改变、NOT_FOUND、UNKNOWN、坏令牌及确认失败均保留原操作。相同目标在本次恢复中不再执行 apply；目标已变则确认成功后才重新比较。上述覆盖同一客户端存活期间的恢复。跨 JVM 的原编号恢复和全部安装维护继续待验。

JDK 21 的 Networking 17 模块构建及 2242 项测试通过。用新 deb 内实际调用类、Core `bdf7690c8e` 包内固定 Unix socket 客户端及 actor 进行了隔离 Debian ARM64 联调。普通账号 Java 发出一次 apply，独立 dnsmasq 只停止一次。内核将首次送达文件截于 32 字节，Java 下一次调和以原编号 scope、outcome、acknowledge，经原 inode 补完为 201 字节，原意图、结果、Root 元数据及内容保持。peer 的 systemd Main 归属、unit 观察和 stop 调度使用夹具适配器；此项没有在正式 Main 实装。已 purge 的 DHCP 原夹具 `206dcf6f` 停机状态与回执吻合，但重启后设备号由 1048825 变为 1048582，inode 5031285 保持；未查询历史、未派发包或启动 Main，已正常停机。三原现场、六组件和 7fd 复核通过，冻结 0/12。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-21 当前 Core 单次完整 reactor 验证

在 Core `bdf7690c8e` 使用 JDK 21.0.13、Maven 3.10.1，从根 POM 执行无模块筛选的 `-Posgi-it verify`，82 个模块一次完成，11 分 42 秒。Maven 各测试阶段共报告 2130 项，2128 项通过，SystemServiceTest 跳过 2 项，失败和错误均为零。其中跨模块单测 127 项、真实 Equinox 集成测试 67 项全部通过。13 项 CRL 集成测试用时 424 秒。预先调用 build-all 使用的测试模块选择器只选中 23 个模块，已停止该次调用并以本次完整构建计数。原三现场在完整构建后核对一致。修复版在原六组件或完整 Main 的设备、安装维护和中断矩阵继续内部待验，冻结闭环 0/12。[测试汇总](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 同一编号续完 BIND、DHCP、modem 的送达确认

Core `bdf7690c8e` 修复结果已经 APPLIED、送达确认文件只写了一部分时无法确认的问题。原 Root、编号、意图、结果及确认令牌配对后，只在原 inode 上补完与应有记录完全相符的前缀，并同步文件及父目录。只读查询不改送达记录，错误令牌或无关字节继续拒绝。实际操作不重发。此路径要求已有完整的 APPLIED 结果，缺损的操作意图或结果继续 UNKNOWN。

原实现在 32 字节截断的 BIND 确认回归上失败。修复后 ARM64 回归 61 项通过。JDK 21 单独组装 Core deb 用时 9.186 秒；从包取出的 DHCP、modem actor 分别在第 32、64 字节被内核中断，两次均能只读查到原结果；最后沿原 inode 补完 201 字节并确认。意图、结果和 Root 记录保持。此处使用合成的已提交记录和测试用授权入口。修复版正式 Main 实装及全组合维护仍待验，冻结 0/12。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 原 BIND Root 上的联合包升级与正式 Main 锁竞争

在独立 ARM64 夹具 `20b36ea5`，原 Root 的设备号、inode、机器及作用域吻合。实际 dpkg 联合升级 Core 至 `db514f2a57`、Networking 至 `0789499`；原 BIND 五份文件、凭据、密钥及既有包回执逐项吻合，新增一份本次包回执。13 份原配置及测试数据在 Core 恢复复制后 inode、ctime 改变，内容、所有权、模式、大小及 mtime 保持。升级期间 Main 保持 disabled、inactive，named 的 PID 及 invocation 连续。

随后启动该安装的正式 Main，经 OSGi DNS 服务发出一次独立的原目录锁竞争请求。原锁由独立进程实际持有，原调用返回 REFUSED，同 Root 查询该新编号返回 NOT_FOUND。未写入新意图；named 的 invocation 和原五份记录保持。停机后探针已归档。另一次启动准备验证修复版 Position 时，原目录 inode 仍为 4928376，设备号由 1048815 变为 1048582。配对校验拒绝，未查询操作编号、未启动 Main、未发出 dpkg，夹具正常停机。Position 修复版完整安装验收继续待办。原三现场 7 个进程、38 份受保护文件和 6 份运行数据复核通过，冻结闭环 0/12。[实装检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 BIND、DHCP 原意图写入途中保留操作编号

Core `db514f2a57` 修复写入失败后的回执分类。旧实现将同 Root 下无法解析的部分意图报告为 REFUSED，BIND Java 调用者会据此清除原编号。BIND、DHCP 和 modem 现在共用同一处理逻辑。只有在确认原 Root、固定原目录并查明该编号的意图文件缺席后，才报告写入被拒绝。原 Root 的只读查询遇到可安全读取但无法解码的意图或结果，返回 UNKNOWN。Root、文件所有权、权限以及可解析记录的配对校验继续生效。

旧代码上的新增回归复现了误判。Debian ARM64 定向回归 59 项通过，三个 broker 的成套文件与当前 Core deb 逐项配对。用包内脚本分别派发一次合成 BIND 和 DHCP 请求，内核实际在意图的第 128 字节截停写入。两次原请求和同编号只读查询均得到 UNKNOWN，原文件保持，无服务作业、结果或送达记录。DHCP 使用发行版 dnsmasq 实际检查了配置。此项使用隔离进程、真实本机 socket 和测试用 peer／unit 条件；未在六组件正式 Main 安装本版本，未执行 modem 复位。冻结 0/12，原三项外部延期保持。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 正式 Main 的 OSGi 引用和串口定位服务修复

在六组件原现场 `60df`，正式 Main 相隔 5 秒的两次 SCR 采样完全一致。IPv4、IPv6 本地防火墙组件均 active，对应的 agent 实现等待另一配置。Cloud Deployment 缺 MQTT 传输，ModemManager 定位缺 Position 条件。另有 20 条 require 声明没有实例，1 条 optional 声明 WebsecurityFilter 在包中默认禁用。此次没有切换防火墙配置。

在同一原现场装入 Position `e014454` 后，ModemManager 实际绑定 Position 包提供的条件，GPSD、PositionService 和 Position REST 均 active。串口定位组件独自缺少旧 OSGi ConnectionFactory。Position `cf7e292` 将 DS 引用改为 Java 方法和 Core 服务共同使用的 `org.eclipse.kura.comm.CommConnectionFactory`。新增回归在旧声明上失败，修复后 76 项测试通过。ARM64 独立 Equinox 使用两份 deb 的实际 bundle，在线更新后串口提供者绑定原 Core 工厂的同一对象，卸载后串口服务消失，Core 注册继续有效。此项未打开串口。

原现场实装的旧 Position 已 purge，原四行注册表、业务配置、密钥与历史保持，gpsd 服务及 socket 状态连续。随后准备安装修复版时，原 Root 的挂载设备号及四份包历史文件的设备号改变；文件 inode、内容和其他元数据保持。配对检查在发出 dpkg 和启动 Main 前拒绝。六组件已正常停机，后续沿该 Root 使用最新停放回执。修复版在该现场的 dpkg／完整 Main 验收仍待完成。12 项冻结闭环 0/12。[实装检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 Core deb 单独构建与时钟暂存锁

Core `8947d37475` 在暂存文件被其他进程锁住时立即返回 BUSY。3 项 ARM64 Root 回归通过，含解除锁后沿原文件补完。该版已构建，原 Parallels 上实装到 `4739a24da1`。在依赖已就绪时，单独组装 deb 用时 8.585 秒，完整发行用时 30.215 秒，两个 deb 整包 SHA-256 一致。单包验收可少生成约 408 MB 附带产物。冻结 0/12。[实装检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 六组件原 Root 的 Cloud 安装、升级、移除和 purge

真实 dpkg 将 Cloud `8bb2418` 装入原六组件夹具，再升级至 `b7d280f`，随后 remove、purge。每次只在 dpkg 的私有挂载命名空间覆盖应用 user 目录，使用合成站点配置；包数据库、systemd 日志和 sibling 注册表都来自原 Root。升级时末行带续行符，维护脚本正确独立追加 Cloud 开关。注册顺序从四行到五行再回到原四行，原八包及其他受保留文件均吻合，中心 PID 连续且 Main 保持停用。

原客户配置从本轮开始到正常停机的内容、inode 和时间戳完全一致。与更早的可选包检查点比，本轮开始前其 inode、ctime 和挂载设备号已有变化，内容及 mtime 一致。实测原生 remove 和 purge 保留了测试配置中的 `kura.have.cloud.connection=true`；本轮未验证卸载后的 GWT 菜单。六组件已正常停机，原三现场和 7fd 保持，冻结 0/12。[实装检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 原时钟 actor 暂存文件写入中断

Core `4739a24da1` 支持逐文件续装。只有原维护下尚未发布的候选可补写，先校验文件类型、所有者、模式、链接数和已有字节，再从同一候选补全。旧 actor 已归档时，暂存树依然必须完整通过配对验证。Debian ARM64 以普通账号验证 96 项，另以 Root 验证 2 项暂存回归。

在原 Parallels 时钟 Root，将实际安装器单进程的文件大小上限设为 4,096 字节。安装返回 1，7,761 字节的文件实际只写入 4,096 字节，旧 actor 仍在原路径。普通安装入口随后沿原围栏在同一 inode 上补完，完整摘要与 deb 相同，原 actor 和暂存目录在发布前后均可核对。15 份原状态文件、两笔操作及静态 Main 保持；新停机围栏下八单元均 inactive。此项覆盖暂存途中中断。磁盘满及硬断电仍属原外部延期。冻结 0/12。[实装检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 正式 Main 日志字段实测和原时钟 actor 发布中断恢复

六组件原 Root 启动正式 kura.service。OSGi 客户端通过已安装的 typed journal broker 分别导出 Kura 和系统日志，指定 _SYSTEMD_UNIT、SYSLOG_IDENTIFIER、PRIORITY。结果为 5,595 和 873,189 字节，分别与独立 journalctl 同范围输出前缀逐字节吻合。独立标记仅出现在系统范围。采样到 245 个 bundle、110 条 SCR 配置或描述记录；唯一处于 INSTALLED 的独立 Jackson JAXB 扩展属于已记录的发行兼容边界。记录保留了 4 条未满足引用及 21 条没有配置实例的描述。此次通过实际 Main 调用 broker，未增加浏览器验收。原六组件已正常停机。

Core `3aa64568bc` 修复时钟 actor 在代码归档和发布两次 rename 之间中断的续接。原 Parallels 组件沿原 namespace 和维护 purpose，用 JDK 21 构建的 ARM64 deb 更新两份发生变化的时钟文件。实际安装器在第二次 rename 前退出 75，活动目录缺席，旧归档和新暂存两边均可核验。经正常维护入口继续，保留了两个目录各自的 inode，原 15 份状态文件及两笔操作保持。原围栏恢复后再正常停用，八单元均 inactive。96 项 ARM64 时钟测试通过。VM 根只有一个时钟插件和静态测试单元；完整正式 Main 正向写入虚拟 RTC 仍待联调。冻结 0/12。[实装检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 Deployment 在管理员临时屏蔽 FileMove 时升级、移除和恢复

Deployment `3772936` 将管理员创建的临时 mask 与原 Root、boot、符号链接设备号、inode 和 ctime 配对。六组件原夹具实际从 `c93c39e` 升级。持有 sibling 注册表锁后，真实 dpkg configure 返回 1，包进入 half-configured。释放锁后，沿原 Main 与 FileMove 两份围栏完成 configure。四项注册顺序、临时 mask、中心进程以及原密钥、Agent 和中心回执均保持。JDK 21 验证通过 240 项。

在原 Deployment 单 provider 夹具 `d533a299`，装入同一包后执行 remove、purge、重新解包和配置。实测包状态依次为 config-files、not-installed、installed，原 mask 与移除围栏贯穿 purge，配置完成后原 socket 仍受管理员屏蔽。原三组发布记录和三份 Core 文件逐项吻合，Main 启动次数为零。两夹具均已撤销本次测试创建的 mask 并正常停机。历史 MOVE 夹具 `e5f3de3d` 的挂载设备号与原回执不同，仅核对 Root 后正常停机，未发包维护或业务请求。本轮冻结仍为 0/12。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 六组件原 Root 的时钟服务和 socket 联合停机

Parallels 组件停机时，systemd 提示 RTC 服务停止后其 socket 仍可激活服务。Core `5f6be61f46` 将八个时钟服务及 socket 纳入同一个 PID 1 停止事务，并逐项核对终态。95 项时钟合同在 Debian 13 ARM64 以非 Root 身份通过；首次以 Root 运行时，模拟普通调用者的用例被准入检查拒绝。

JDK 21 构建当前 ARM64 deb，六组件原 Root 从 `66cce5e` 实际原位升级。中心进程连续，Main 维持 disabled，Agent 没有启动，原两份中心回执和 Agent 源包记录完整。实际 relay 在 accept 等待时执行新维护入口，八单元均 inactive，原 relay 进程结束。systemd 保留 socket 文件，Linux 内核连接结果为 ECONNREFUSED。沿同一围栏恢复后 socket 重新监听，relay 按需启动，新增时钟请求数为零。原六组件夹具正常停机；原 VM 已关机、三现场、13 个原运行容器及原 7fd 保持。冻结仍 0/12。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 正式 RTC socket 与 actor 在虚拟 DS1307 上写入成功

原 Parallels ARM64 时钟组件沿原 namespace 和停机维护围栏，将 Core 包 `168681f6aa` 的时钟文件及正式 systemd 单元配对升级。沿用原测试单元、账号和 JDK 21，测试入口 `30b7af79e4` 增加仅针对内存 I²C 总线上 DS1307 的显式触发。真实 ClockServiceImpl 以零有效 capabilities 运行，时钟 actor 仅有 CAP_SYS_TIME。JVM 时钟模块 30 项通过。

虚拟 `/dev/rtc1` 首次读日期为 EINVAL。零系统时钟偏移触发一次 RTC 同步，relay 由 systemd 启动两次并均成功退出，分别处理 prepare 和只读 FD 交付。actor 实际 ioctl 返回，原 namespace 内新增一笔 APPLIED、RTC_SET_RETURNED、errno 0；设备读数与同期 guest UTC 差 0.837 秒。原校时和新 RTC 共两组 issued/completed，原校时未重发。停机前核对新操作的六个文件、原历史文件、同 namespace 的新停机围栏；移除虚拟设备后 VM 正常关机。此次启动的是历史 ClockService 组件夹具，完整 Core/OSGi Main 的 RTC 联调仍待验。物理 RTC 归原硬件边界，OrbStack 共享 rtc0 保留。冻结闭环 0/12，外部延期仍为原三项。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 Agent 原编号升级与 Cloud 客户属性保留

Agent `e28abfa` 将源包、Kura peer、材料、远程开关和传输五种完成入口的原编号核对移入 dpkg 锁。原操作已结算时只读查询。原六组件 Root `60df52cf998b` 上，首次准入因新 deb 携带宿主属主而拒绝，原运行状态、该编号目录及 pending 均已核实。仅将暂存 deb 的属主修正为 root:root，保持摘要和操作编号，解包和配置各执行一次。原准备进入 UNKNOWN 后没有重发。实际 postinst 返回 APPLIED，Agent 和 Main 均保持停止，中心进程连续，原十份输入和两份中心回执相同，夹具正常停机。

工作树后续 `ab1cf33` 保留各入口原有的编号拒绝文案。Debian 13 和 Alpine 的 ARM64 包装回归各通过 323 项、套件跳过 2 项，另有 2 项依赖能力配置的用例未计入通过。六组件实装版本仍为 `e28abfa`。中心包装在 Debian 13 ARM64 另行复核，142 项通过。

Cloud `b7d280f` 修正安装与卸载脚本向未换行或末行续写的 Java 属性文件追加开关时串改客户值的问题。JDK 21 构建 deb，在独立 Debian 13 ARM64 解包并核对两份脚本字节，Java Properties 验证安装和卸载各 7 个输入，旧实现的两个末行缺换行样本均读错。该项覆盖包内脚本，不计为 Cloud 在原六组件上的完整安装、移除或 purge。原三现场七个进程、38 份私有文件及六份运行数据再次一致，25 份个人文件与原 13 个运行容器保持。冻结闭环 0/12，外部延期仍为原三项。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 中心安装完成回执及同 Root 的释放中断

console `930cab3` 把安装器任务编号与中心 postinst 的 COMPLETE 回执放在同一次原子写入。历史两次写入留下的缺编号回执，只在原活动围栏、原 RUNNING 安装意图、原归档和载荷均配对时补齐。其他任务编号拒绝，已完整回执重复核验后保留原 inode。37 项定向测试和 Debian ARM64 包装套件 142 项通过。按当前 Git 构建中心与安装器，207 项编译输入与已验 ELF/Web 一致后复用相同二进制及三份静态文件。

原六组件 Root `60df52cf998b` 上先升级安装器，运行中心进程连续；正式维护停止中心，安装器使用独立的维护及安装 UUID 并仅派发一次。观察到第一份 COMPLETE 已带原安装 UUID，当时 worker 仍为 RUNNING。独立管理进程实际持有 host.lock，dpkg 成功回执与 APPLIED 已持久化，worker 退出 1，原围栏仍在、启动准入为 MAINTENANCE。系统单元日志没有 Python 堆栈。释放锁后沿同一安装 UUID 单次 native-finalize，原两份终态文件的内容及元数据均保持，围栏清除。经显式启动恢复 READY，再正常停机。原六个网关包版本、原 Core/Agent 文件与十份保留输入核对通过，原安装编号没有重发。最新停放证据在 `.management-close-20261116/core-rtc-hotplug-20261120/center-held-completion/parked.json`。上述不扩大为所有中断及已绑定业务通过；冻结仍 0/12，外部延期仍为原三项。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

## 2026-11-20 RTC 热插拔、原 Root 的 Core 及三组件升级

Core `66cce5ec64` 将时钟 actor 与按请求打开 RTC 的无能力 relay 分开。Ubuntu ARM64 虚拟 I²C 总线上，真实 DS1307 内核驱动创建、拔出、同编号重新注册，别名改指和两种打开竞争均完成观察。原绑定拒绝，重新准备可收到只读 FD。设备检查使用实际 SEQPACKET socketpair，未调用写时间 ioctl。ARM64 时钟合同 93 项通过。

已在六组件原 Debian 13 ARM64 Root 上由 `735ebf0c64` 升级新 Core。正式 socket、actor 副本、vendor 单元与 cohort 配对；同 UID 的其他进程被实际 relay 拒绝。正式 Main 的 OSGi ClockService 已注册，两份原快照均为 disabled，getLastSync 返回 SERVICE_UNAVAILABLE。保持原配置、原图和所有历史操作编号。合法 actor 经正式 socket 的正向 FD 及 RTC 写入仍待实证。

GWT `b62f67a`、Wires `89d5f57`、Deployment `c93c39e` 移除无人生产的跨包失败标记，继续传播各自安装器的真实退出码。三个新包在同一 Root 一次联合解包后均为 unpacked，Deployment 的维护 mask 生效；单次联合 configure 后八包 installed、Main 回到原 disabled。中心进程、十份保留文件和 Core 包历史在两阶段一致，现场正常停机。上述为阶段间续接；故障中断和其他 provider/launcher 场景继续内部 pending。冻结闭环仍 0/12，外部延期仍为原三项。[检查点](actual-rtc-hotplug-and-addon-upgrade.json)

随后对同一 Root 的 Wires 核对包内无 conffiles，已装文件仅含受管理的 JAR 与脚本，原图存在 Core 快照。单包 purge 后为 not-installed，原十份文件保持。原包解包后，一次真实注册表锁竞争使 configure 明确返回 1，包处于 half-configured，Wires 注册行仍缺席。释放锁后同一 Root 续配成功，八包 installed、原四行顺序和维护历史精确。原图没有再次提交。联合整机中断和其余包的故障恢复继续内部 pending。

Core 后续提交 `a356b28138` 将旧 RTC 投影退场限定为同一维护围栏、同一旧 actor 清单和原 service 的配对。Linux ARM64 设备目录试验验证保留 inode 的原子移动和重复进入；时钟合同 95 项通过。Core `168681f6aa` 修正配置测试，覆盖未标记快照的密码解密和失败回退，保留新旧 XML 两份预期，并显式选择单参数快照保存方法。JDK 21 的 Core 82 模块分初跑和续跑完成；跨模块单测 127 项、真实 Equinox 集成测试 67 项通过。初跑 SystemServiceTest 有两项跳过。此记录覆盖该 Maven profile；客户安装下的全部 provider、launcher 和故障矩阵仍在台账中。

同一 Core 工作树单独重建 ARM64 发行包，14 份时钟配对文件逐项核定。原 Ubuntu 时钟 Root 从 `29c92f0` 升级时，缺少 kmod、python3-dbus 和 iputils-ping，dpkg 明确退出 1，状态 unpacked。五份原 actor 记录及两份已移入保留目录的 sender 记录均核对。由相同基础镜像从 Ubuntu 签名仓库取得三项依赖，原围栏摘要保持，单次 configure 成功；原 FAILED 回执和七份文件精确，操作数、issued、completed 各一。新 RTC socket 已启用，Main 保持 disabled，原 Root 正常停机。旧投影在本次冷启动时不存在，实际带设备的旧投影迁移仍未覆盖。

随后排查其余 sibling，Artemis、Camel、Cloud、Container、OPC UA、Position、Triton、YOFC Runtime 各自只读取共享临时失败标记。八仓在本地 WIP 修正，JDK 21 构建八个 deb，59 份有效载荷和维护脚本已核对。Linux ARM64 的 8 个安装器均在正常注册时成功，在真实注册目录权限不符时拒绝，旁置临时文件的元数据和内容保持。该脚本回归使用日志接收替身。

六组件原 Root 上，Artemis、Camel、Container、OPC UA、Triton、YOFC Runtime 六个可选包联合实装、remove、purge；原八包、四行注册顺序、十份保留文件及客户配置原样。Position 另经真实 postrm 锁等待失败，返回 1，half-installed，载荷目录已移除、注册行保留。锁释放后在同一 Root 完成 remove 和 purge，gpsd 服务状态保持。Cloud 此版的 deb 和维护脚本已验，六组件现场的客户配置未进入它的改写流程。上述是包级验收；各 provider 的运行中业务及重加密仍待验。六组件原现场正常停机。现行原始回执目录为 `.management-close-20261116/core-rtc-hotplug-20261120/sibling-maintenance/`。

## 2026-11-20 继续实施 — 六组件内 Wires 保留式移除和分阶段重装

继续上一轮保留实际 Timer→Logger 的同一 Debian 13 ARM64 测试 Root。正常停启后核对原容器、OverlayFS 底层路径、根 inode 和 machine-id 摘要，十份被保护文件的元数据及内容在新挂载中核定。维护期间 Main disabled、未自启，Agent 保持停止且原初始化读取通过，中心原进程保持。

使用已核归档 SHA 与已装版本的正式 Wires `93f318b`。一次实际 remove 后包为 config-files，provider JAR 与注册行消失，其他三个注册行保留。以原归档一次解包，实际状态 unpacked、原 JAR 摘要配对，Wires 注册行尚未发布。随后一次正式 configure，八包恢复 installed、dpkg audit 为空，Wires 注册行准确恢复一次。三阶段内两份原快照、两份原图提交记录、两份 Core 维护历史和四份原始授权文件完整指纹保持。

显式启动后的正式 Main 从实际 Wires provider 读回两个工厂组件、两秒周期、QUIET 设定及原 0→0 连线，Logger 再次收到真实消息。探针只读配置，原图仍仅提交一次。三服务最终停止，Main disabled，容器退出 0。停机读回八包、原注册行及十份文件。

此次覆盖有实际业务的 Wires 独立保留移除和同 Root 的解包／配置续接。全套已绑定业务、其他 provider／launcher、完整 Core/OSGi、余下 typed brokers 及六组件组合生命周期/中断矩阵继续内部待办。原三现场与停机 7fd 的 41 输入／16 回执保留。冻结 12 父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-wires-retained-reinstall-checkpoint.json)。

## 2026-11-20 继续实施 — Main 撤下 DAC_READ_SEARCH 与六组件内 Wires 保留升级

Core `735ebf0c64` 从正式 Main 的 AmbientCapabilities 和 CapabilityBoundingSet 撤下 CAP_DAC_READ_SEARCH。独立测试提交 `67d2dbe926` 让 key cohort 回归夹具带齐正式 Main 声明的辅助程序。JDK 21／Maven 3.10.1 从该生产 Git 提交构建 ARM64 deb。首次发行构建缺 Git 元数据，在同一源码树补齐后完成。定向合同与 Linux writer lease 合计 107 项通过。

沿当前六组件首装测试 Root，保留八包和原初始化/安装回执。Docker 正常停启后 root inode、machine-id 摘要和容器 ID 保持，设备号变化；在该次挂载中为本次新维护建立基线。实际正式 Main 通过 WireGraphService 的成对修订入口仅一次提交 Timer→Logger 图，确认两个工厂组件及实际消息送达后正常停止。单次真实 dpkg 原位升级 Core，八包均 installed，其他七包版本保持。新维护只增加一份原编号回执，原回执、Core AES 和 provision、Agent 初始化、中心安装记录保持。升级期间中心原进程连续，Agent 初始化的正式只读检查通过。

候选 Main 保持 disabled 和 NNP。三项剩余能力声明与五组进程掩码已核，夹具 PID 1 原本缺 CAP_DAC_READ_SEARCH，因此此次差异证明来自单元声明。新 Main 读回两个工厂配置和原拓扑，三份编辑令牌按重启语义刷新，原 Logger 再次收到实际 Timer 消息。两份快照及两份图提交记录的内容与业务属性保持，保留回拷仅改变 inode/ctime。首轮观察误用了 Logger 的 PID 格式和跨进程修订相等条件，均沿同一进程补采。dpkg 返回成功后的元数据断言同样只读补验。未重新提交图或升级。三服务正常停止，Main disabled，停机后读回八包和十份输入/记录。

本次覆盖已有 Wires 图的六组件内 Core 原位升级。已绑定业务、其他 provider／launcher、联合升级/移除/purge/中断的其余组合、完整 Core/OSGi、剩余 typed brokers 与全部 12 父项继续内部待办。原三现场、个人配置和停机 7fd 的 41 输入／16 回执保留。冻结 12 父项仍 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-main-dac-read-search-wires-upgrade-checkpoint.json)。

## 2026-11-20 继续实施 — 凭据隔离 Main 与当前六组件联合实装

使用 Core `bcf8c24f5c`，从当前 Git 构建 Networking `0789499`、GWT `08712fb`、Deployment `5a6025b`、Wires `93f318b`、Agent `b9b2d3b` 与中心 `9691fe9` 的正式包，并构建中心安装器。JDK 21／Maven 3.10.1 和 Rust 1.95.0 的构建通过。Rust 首次在隔离构建中尝试同步工具链组件，在构建前退出；明确选用镜像中已安装的同版本后完成离线构建。协议 crate 从当前 Git 当次打包，进入 Agent 源码配对。

在无网络和宿主挂载的 Debian 13 ARM64 Root，六个网关包和正式安装器一次 dpkg 安装完成。中心以独立新 UUID 在正式安装器完成上传、校验、安装与 APPLIED 回执，安装阶段未自动启动中心。Agent 一次初始化，保持远程关闭。正式 Main 与 Agent、中心显式启动。Core、Networking、GWT、Deployment、FileMove、Wires 和 Agent Java bridge 七个指定 bundle 均为 ACTIVE。实际 Main 经 systemd 注入凭据完成 OSGi Crypto 加解密并持有原 Root writer lease，直接打开原始凭据记录、provision 回执与锁均拒绝。

GWT 登录入口实际返回 200，未认证控制台返回 302，两个请求用同一 TLS 证书。中心的正式安装器按原证书指纹验证本机设置页就绪。Agent 和中心的五组 capability 皆为 0，NNP 为 1。三服务正常停止，Main disabled，夹具退出 0。停机后读回八包的真实 dpkg 状态、中心安装和 Agent 初始化的原回执、Core 凭据配对以及两份程序指纹。

本次覆盖当前包的联合首装、Main 凭据隔离、指定 provider 就绪和中心设置入口。已绑定业务、其他 provider／launcher、联合生命周期与中断恢复的其余矩阵仍内部待办。原三现场和 7fd 的 41 输入／16 回执保持。冻结 12 父项仍 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-masked-core-six-components-checkpoint.json)。

## 2026-11-20 继续实施 — 正式 Main 隔离原始凭据并保留加密连续性

Core `bcf8c24f5c` 将 `/etc/kura/credentials` 加入正式 systemd Main 的 InaccessiblePaths。systemd 继续加载配对凭据，Root broker 继续核对原始凭据及发放 writer lease。原配对检查保持。JDK 21／Maven 3.10.1 由 Git 构建正式 ARM64 deb，包合同和普通 launcher 相关回归 75 通过、3 跳过。

在同一 Debian 13 ARM64 隔离 Root，基准 Main 用真实 OSGi CryptoService 写入一份合成密文，正常停止后原位升级一次。升级完成的候选 Main 仍具有 CAP_DAC_OVERRIDE 和 NNP=1。进程内打开原始 AES 记录、provision 回执和锁均被拒绝，注入的凭据与原 AES 摘要相同，继承的 Root writer lease 有效。新进程用真实 OSGi 服务解密升级前的原密文，新加密往返通过。前后 HTTPS 回环请求均返回 404，服务端证书摘要相同。

首次观测因隔离系统缺 curl 超时，沿原已运行 Main 以 Python HTTPS 补采。原启动和密文写入保持一次。升级保留原凭据完整指纹、密文字节与指定属性、原包历史，仅新增一份配对维护回执。正式 Main 保持 disabled、正常停止，夹具退出 0，停机后读回 6 份文件。

本次覆盖 systemd 正式 Main 单代凭据的原位升级。多代、其他 launcher、剩余 Core 权限收敛、typed brokers、全部 provider 和六组件生命周期仍为内部待办。原三现场和 7fd 的 41 输入／16 回执保留。冻结 12 父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-core-main-credential-isolation-checkpoint.json)。

## 2026-11-20 继续实施 — PKCS#11 共享令牌的 PIN 校验与既有会话

Core `9d490f6195` 使用独立 JVM 验证显式 PIN，PIN 通过匿名管道传递。错误 PIN 或已启动后结果未明的校验阻止后续读取，直到认证配置改变。认证前确认不可用可以重试。JDK 21／Maven 3.10.1 的 88 项 keystore 测试通过，正式 ARM64 deb 由该 Git 树顺序构建。

独立 Debian 13 ARM64 Root 一次安装正式 Core 和已校验的 SoftHSM2。正式 Main 内两个不同 OSGi provider 分别按槽号和实际槽索引访问同一令牌。先同一配置计划创建两者并将 Jetty 绑定到 B。再以一份新计划配置 A 的错误 PIN，两次读取均拒绝，只观察到一次原生 PIN 拒绝。B 的原不可导出私钥句柄继续签名。第三份合法计划恢复 A；两个 OSGi service ID、Main PID、出生时间、InvocationID、B 与 Jetty 的配置修订均保持。三个阶段均用原证书完成 TLS 1.2 和 TLS 1.3 并得到 HTTP 响应。

首次读取令牌指纹把 token.object 与证书和私钥对象等同，因元数据变化退出。核定原创建计划已提交后仅补采原观察，原创建未重派。证书与私钥对象文件精确保持，token.object 的变化单独留证。三个计划各有原四文件回执，前序快照与回执逐项保持。Main 保持 disabled 且正常停止，夹具退出 0；停机后读回 21 份文件，合成 PIN 和探针留在该 Root 私有目录。

本次覆盖显式 PIN 的共享软件令牌。受保护认证路径、令牌拔出或替换、全部 provider 重加密、完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 与生命周期矩阵继续内部待办。原三现场及 7fd 的 41 输入／16 回执保持。冻结 12 父项最终 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-core-pkcs11-shared-slot-checkpoint.json)。

## 2026-11-20 继续实施 — PKCS#11 签名 CRL 的离线冷启动

复用实装 Core `4535c821c6` 的原隔离 Debian 13 ARM64 Root。原容器重新启动后先核对设备号、Root inode、machine-id 摘要、原已装包及 14 份受保护文件的完整指纹，再显式启动禁用状态下的正式 Main。回环 CRL 源端口全程拒绝连接，配置探针和临时 PIN 文件继续移出运行目录。没有配置派发、令牌重建或 CRL 发布。

新 Main 的日志记录一次原 CRL 载入。首次观察到两种协议均接受未吊销客户端时，TLS 1.2 与 TLS 1.3 都拒绝被吊销客户端、缺证书及不受信客户端。未吊销客户端验证原服务器证书并得到 HTTP 响应，普通 HTTPS 可用。沿用原计划四份持久记录、快照、令牌对象和缓存指纹。正式 Main 保持 disabled，正常停止后再次停放原容器，退出 0，停机后读回 14 份文件。

共享槽位、令牌拔出或替换、全部 provider 重加密、完整 Core/OSGi、其余 typed brokers 和完整六组件生命周期继续内部待办。冻结父项仍 0/12，external deferred 仍仅原三项。原三现场及 7fd 的 41 输入／16 回执保留。见 [离线冷启动检查点](actual-native-core-pkcs11-crl-offline-restart-checkpoint.json)。

## 2026-11-20 继续实施 — 正式 Main 的 PKCS#11 签名吊销与 Jetty 双向 TLS

隔离 Debian 13 ARM64 Root 用 JDK 21 实装 Core `4535c821c6` 与 SoftHSM2 2.6.1-3。首个 Core 安装在解包时因 ENOSPC 明确退出 1。确认未安装、Main 未启动、原凭据齐全后，磁盘有空间时将同一已核摘要的包在同 Root 续接一次，退出 0。dpkg audit 清空，已装 keystore bundle 与原 Git 配对制品摘要一致。此为本次实装故障恢复，磁盘满／硬断电完整矩阵仍按原台账处理。

从新建的合成令牌生成服务端私钥。安全官登记客户端 CA，JDK 实际读为受信条目。三个探针启动因夹具输入将换行写成字面字符而在提交前退出，记录保留。确认 journal 只有锁文件后，修正输入并沿原计划 UUID 在正式 ConfigurationRevisionService 提交一次。结果 CORE_COMMITTED，四份持久记录。真实 PKCS#11 OSGi 服务在 CRL 更新前后分别以不可导出私钥签名并验证，确认同一受信 CA 和同一服务。

实际 Jetty 使用签名校验和 CRL_ONLY。在空 CRL 生效时，两名受信客户端在 TLS 1.2 和 TLS 1.3 下均成功，缺证书和不受信证书拒绝。回环源一次发布同 CA 签名的吊销列表。两种 TLS 均拒绝被吊销客户端，另一受信客户端及普通 HTTPS 继续完成 HTTP 请求。PID、出生时间、InvocationID、OSGi 服务、原快照及四份配置记录保持。即时磁盘观察早于缓存落盘，稍后只读核对确认磁盘 DER 摘要与 OSGi 所读吊销列表一致。令牌证书和私钥对象文件指纹保持。Main 禁用并正常退出，新夹具停放后读回 14 份文件，所核对日志、快照和回执无明文 PIN。

本次覆盖单枚软件令牌的运行期 CRL 分发。PKCS#11 缓存冷启动、共享槽位、令牌拔出和替换、全部 provider 重加密、完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 和全部生命周期矩阵继续内部待办。原三现场及 7fd 的 41 输入／16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-core-pkcs11-crl-checkpoint.json)。

## 2026-11-20 继续实施 — PKCS#11 同槽位 PIN 变更必须重新认证

旧 Core `96cd580d8a` 在隔离 Debian 13 ARM64 中一次提交同槽位错误 PIN，OSGi provider 仍可打开原令牌。Jetty 实际刷新后，TLS 1.2 和 TLS 1.3 仍返回原证书。OpenJDK SunPKCS11 对已登录令牌会跳过再次登录。首次观察探针因未声明 KuraException OSGi 导入失败，未派发配置，原探针归档后修正。

Core `4535c821c6` 在库、槽位或 PIN 改变时退出现有 provider 的令牌会话，退出失败时阻止加载。SunPKCS11 明确拒绝 PIN 后，保留该凭据配置的失败状态，后续消费者读取不重试原生登录。Keystore Maven 86 项通过。JDK 21/Maven 3.10.1 从 Git 构建正式 ARM64 deb，已装 keystore bundle 与构建摘要一致。

第二个独立 Root 正式实装修正版。一次原错误 PIN 配置提交后，实际 provider 返回 SECURITY_EXCEPTION。Jetty 刷新后两种 TLS 新连接均拒绝。后续消费者读取及 Jetty 刷新共只观察到一次原生 PIN 拒绝。随后一份新的合法配置通过原修订号检查，沿同一 Main、同一 OSGi 服务恢复原证书的 TLS 1.2/1.3。原错误请求未重发。两个 Root 均正常停止并保持 Main disabled。停机后读回 25 份回执和快照，配置内容只有加密 PIN 改变，Jetty 配置条目字节一致。令牌原证书和私钥对象保留。

这次实装覆盖每 Root 一个 SoftHSM 令牌与一个 provider。共享槽位、令牌拔出或替换、物理令牌状态和 CRL 分发仍待验证。完整 Core/OSGi、其余 typed brokers、六组件矩阵和所有 12 父项继续内部待办。原三现场及 7fd 的 41 输入／16 回执保持，闭环 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-core-pkcs11-pin-revalidation-checkpoint.json)。

## 2026-11-20 继续实施 — 正式 Main 的 PKCS#11 令牌运行期切换

独立 Debian 13 ARM64 Root 实装 Core `96cd580d8a` 与已验签 SoftHSM2 2.6.1-3，用两个不同槽位、不同 PIN 和不同证书的独立软件令牌。真实 Main 一次创建 PKCS#11 配置并绑定实际 Jetty。TLS 1.2 和 TLS 1.3 均在 18443 完成证书校验和 HTTP 请求，首枚证书与原令牌一致。

同一 Main 内第二份正式配置计划只更新该 provider 的 slot 和 AES 包装 PIN。原配置计划保持，收到实际 keystore 变更事件。Main PID、出生时间、systemd InvocationID、OSGi service.id 和 Jetty 配置 revision 一致。两个协议新连接均验证到第二枚令牌证书并获得 HTTP 响应。两份计划各仅派发一次、各有四份持久文件，先前快照和回执完整指纹保持。两套证书与私钥对象及 Core 凭据保持，所核对快照、回执及日志无两份明文 PIN。探针在最后误用 Java 对象实例等价核对回执，随后只读比对原回执完整指纹并核对实际 TLS，未重新提交。正式 Main 与隔离现场正常停止，Main 保持 disabled。停机后读回八份回执和两份快照，只有 provider 的 slot 和加密 PIN 改变，Jetty 配置条目字节一致。

本轮使用此前完整 Git 配对构建的同一正式包。此次验证覆盖运行中进程及绑定消费者切换，TLS 读回在探针修正后采样，尚无完整切换期间的可用性测量。令牌拔出、无效 PIN、PKCS#11 CRL 分发、全部 provider 重加密、完整 Core/OSGi、余下 typed brokers 及完整六组件矩阵继续内部待办。原三现场及 7fd 的 41 输入／16 回执保持。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-core-pkcs11-live-tls-switch-checkpoint.json)。

## 2026-11-20 继续实施 — 正式 Core Main 的 PKCS#11 令牌与配置连续性

隔离 Debian 13 ARM64 Root 从 Debian 签名索引校验 SoftHSM2 2.6.1-3 正式包。旧 Core `96ffee3741` 的一次正式配置计划成功提交，但实际 SCR 激活未获得 provider。原日志显示默认 CRL 路径读取了尚未创建的 PKCS#11 选项。首次 SoftHSM 令牌准备因 `kurad` 无法读取配置而停止。只读确认令牌目录为空后，测试夹具将该配置的读取组配给 Main，沿原 PIN 输入完成首次令牌初始化。

Core `96cd580d8a` 先加载 PKCS#11 选项再初始化或更新 CRL manager。令牌配置变化时使旧 manager 退休并发出既有 keystore 变更事件。metatype 只保留一份 CRL 路径属性。从 Git 用 JDK 21/Maven 3.10.1 生成正式 ARM64 deb，在原 Root 实际升级。已装 JAR、正式包和本次 Git 构建摘要相同。

旧 Main 正常停机后把合成 PIN 输入移到 Root 私有目录。修正版两次正式 systemd 启动都通过原配置及 JDK SunPKCS11 读取同一令牌证书和不可导出的私钥，各一次签名由对应公钥验证。KeyManager 可用。升级回拷使四份配置记录、快照和三份令牌对象的 inode 及 ctime 变化，八份字节、属主、模式、长度和 mtime 保持，Core 凭据完整指纹保持。两次启动之间快照、回执及证书和私钥对象完整指纹保持，SoftHSM 的 token.object 元数据内容在使用期间更新。原 PIN 未出现在快照、回执及所核对日志。两次 Main 正常停止并保持 disabled，隔离现场正常停放。keystore Maven 84 项通过。

活跃消费者下的令牌更新、拔出和 CRL 分发，以及全部 provider 加密归档与重加密、完整 Core/OSGi、其余 typed brokers、六组件矩阵和全部 12 父项继续内部待办。原三现场及 7fd 的 41 输入／16 回执保留，闭环 0/12，external deferred 仍仅原三项。见 [实装检查点](actual-native-core-pkcs11-keystore-checkpoint.json)。

## 2026-11-20 继续实施 — 标准防火墙启动器配置与原回执续接

标准版旧 Networking `3e15d6a` 在隔离 Debian 13 ARM64 Root 的一次正式 systemd 启动中，已经写入两族站点规则并归档了站点回执，随后创建 IPv4 `input-kura`，把父链推导为无效的 `INPUT KURA` 而退出 1。实际 IPv4 链存在但未链接，其他配置尚未执行，原现场正常停放且未再次派发。

Networking `0789499` 修正父链解析，允许将站点已经定义而尚未链接的链挂接，保留链内规则。标准配置将两族站点恢复、filter/nat/mangle 配置、转发与站点扩展纳入同一持久原编号和包数据库锁。标准阶段绑定实际 launcher、shell、工具与站点扩展，派发前写入意图，成功后记录两族规则及转发的最终证据。最终证据持久后可用同一编号补归档。

新隔离 Debian 13 ARM64 Root 从 Git 实装 Core `96ffee3741` 与正式标准 Networking。只在隔离网络命名空间开放实际两份转发 sysctl 写入，其他 proc/sys 保持只读。一次正常启动验证两族 filter/nat/mangle、站点原规则保留及实际转发改为 IPv4 0、IPv6 1，站点扩展执行一次。另一原操作在标准阶段完成证据的目录 fsync 返回后被实际中断。经正式 systemd 原 Root、原 boot、原命名空间续接，原回执摘要一致，两族规则和转发一致，站点扩展没有再次执行。

第三个独立操作在实际标准配置子进程返回 0 后、持久标准完成回执落盘前中断。正式 launcher 与真实 `dpkg --remove` 均拒绝，原编号、未决、之前回执、内核规则、转发和扩展计数保持。旧夹具正常停放。候选夹具停止超时，Docker 随后发 SIGKILL，终态 137。停机后只读核对了原 pending、两份已归档回执和扩展计数，字节一致，未重启。两个夹具的 Core Main 全程 disabled 且未启动。JDK 21/Maven 3.10.1 构建两种正式 deb，Networking Maven 2239 项，宿主和 ARM64 包装各 12 项通过。

未决记录的原证据结算、跨 boot、其余 provider／launcher 和维护范围、完整 Core/OSGi、其余 typed brokers 及完整六组件矩阵继续内部待办。原三现场和 7fd 的 41 输入／16 回执保持，冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-standard-firewall-config-recovery-checkpoint.json)。

## 2026-11-20 继续实施 — 防火墙启动恢复与 Debian 包维护互斥

Networking `3e15d6a` 为两种正式防火墙启动器增加实际 dpkg 数据库锁，并在两种 deb 的四个维护脚本中内嵌同一准入检查。检查读取原 Root 的记录目录，有未决记录时拒绝包维护。保留未决记录的 postinst abort 以无副作用返回，避免自动回退操作再次修改现场。从 Git 使用 JDK 21、Maven 3.10.1 构建两种正式 deb，Networking Maven 2239 项、宿主和 ARM64 包装各 10 项通过。

独立 Debian 13 ARM64 Root 实装 Core `96ffee3741` 和新 firewall-only。在已装启动器持有数据库 POSIX 读锁且未写入 pending 时，真实 `dpkg --remove` 退出 2。继续同一启动器，两族规则正常生效，只归档一份完成回执。

对该新 Root 的另一个独立操作，在真实 IPv6 子进程返回 0 后、持久完成回执写入前中断。用同代码较新版本的正式 deb 真实升级，旧、新 prerm 均拒绝。真实 remove、purge 也在准入阶段退出 1。原包仍为 installed，dpkg 期望状态仍可记录请求的 deinstall 或 purge。已装维护脚本、启动器及 helper、原未决和先前完成回执共八份指纹精确，站点输入、两族内核规则和 Core 保护文件精确。同期标准 deb 的原始 preinst 在同一 Root 单独执行准入检查时同样拒绝，尚待标准版完整实装正向和中断验证。Main 全程 disabled 且未启动，dpkg audit 无输出，新夹具正常停放。

未决结果的原证据结算仍待完成，无重派。完整 Core/OSGi、其余 typed brokers、provider／launcher、六组件及剩余维护矩阵继续内部待办。原三现场、个人文件和 7fd 的 41 输入／16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-firewall-boot-package-guard-checkpoint.json)。

## 2026-11-20 继续实施 — 防火墙启动器保留已完成地址族并拒绝重派未决步骤

Networking `6a98ed1` 在两种正式启动器共用的站点规则恢复路径中记录原意图。私有记录绑定 Root、boot、网络命名空间、原文件指纹、实际工具和 helper。每族派发前同步意图，成功退出和内核读回后同步完成。恢复时已完成族须匹配内核读回，只派发尚无意图的族。已有派发意图而缺完成证明时保留原编号并拒绝写入。JDK 21 和 Maven 3.10.1 从 Git 构建两种正式 deb，Networking Maven 2239 项、宿主和 ARM64 包装各 8 项通过。

Debian 13 ARM64 独立 Root 实装 Core `96ffee3741` 和新 firewall-only。跟踪已装启动器，在 IPv4 完成回执所在目录的实际 fsync 成功返回后终止进程，此时 IPv6 尚未派发。由正式 systemd `firewall.service` 沿同一 Root、boot 和网络命名空间续接，两个地址族读回正确，原编号归档一份完成回执。IPv4 原规则的测试计数保持，未重派 IPv4。观测脚本起初直接比较了会随流量变化的内建计数，随后对原规则、结算文件和真实计数只读补验，未重派启动。

同一新 Root 上的另一个独立规则对，在真实 IPv6 执行进程返回 0 后、启动器写入完成回执前中断。已审阅的合成规则实际进入两族内核，产品记录保留原 IPv6 issued 状态。实际 vendor unit 拒绝续写，原 pending、之前的完成回执、两族规则和站点文件完整指纹保持。现场正常停放，Main 全程 disabled 且未启动，dpkg audit 无输出。

已派发步骤的显式原证据结算、带未决记录的包维护准入、真实重启、标准 launcher 完整正向实装和其余中断点仍待验证。完整 Core/OSGi、其余 typed brokers、provider 和六组件矩阵继续内部待办。原三现场、个人文件和 7fd 的 41 输入／16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-firewall-boot-write-recovery-checkpoint.json)。

## 2026-11-20 继续实施 — 两种防火墙启动器在写入前核对双族站点规则

独立 Debian 13 ARM64 Root 安装 Core `96ffee3741` 和旧 firewall-only 正式包。用单次实际 `firewall.service` 调用复现：合法 IPv4 已写入内核，随后无效 IPv6 使单元失败，IPv6 保持原规则，两份站点文件指纹精确。该旧结果完整保留。

Networking `76825d6` 让标准和独立两种正式包共用站点规则前置检查。只从固定 Root 所有目录读取普通、非链接且无非 Root 写权限的文件。先将两族规则送入各自真实 `--test`，重核文件及防火墙归属，然后使用校验过的原字节。标准版根据同一份数据计算转发选择。JDK 21/Maven 3.10.1 从 Git 构建两种正式 deb，Networking Maven 2239 项、ARM64 包装 6 项通过。

同 Root 只升级 firewall-only，Core 凭据、能力记录、快照和站点文件保持。单独实测两次拒绝：IPv6 规则损坏，以及 IPv6 路径为符号链接。两族均未发生写入，现有文件及链接目标保持。随后合法规则对经实际 launcher 生效，两个表与站点文件匹配，独立哨兵链保留。

沿同一 Root 实际移除隔离 firewall-only 并安装同期标准 Networking。两族规则和站点文件保持，NetworkManager 进程身份及 Core 凭据保持。标准版实际 `firewall.service` 拒绝错误 IPv6 时，两族规则和转发开关精确。整个隔离现场 Main 保持 disabled 且未启动，dpkg audit 无输出，夹具正常停放。

本轮覆盖写入前拒绝。实际写入途中故障的结果核定、标准 launcher 正常完整启用、其余 provider／launcher、Core/OSGi、typed brokers 和六组件矩阵继续内部待办。原三现场、个人文件和 7fd 41 输入／16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-firewall-dual-family-boot-preflight-checkpoint.json)。

## 2026-11-20 继续实施 — Core 与旧 firewall-only 原位联合升级及 launcher

Core `96ffee3741` 增加独立 `KURA_FIREWALL_ONLY_COHORT_SHA256`。同一 Root 及挂载命名空间内的实际 dpkg 仍需传入有序批准归档。单独核对已装变体、新归档包名及版本、独立 modem 证明和 JAR 指纹。混入标准 Networking、BIND 或 NetworkManager 资产会拒绝。实际两种归档分别通过自身检查，反向交叉均拒绝。69 项 ARM64 回归通过，JDK 21、Maven 3.10.1 从 Git 构建 Core ARM64 正式包。

在独立 Debian 13 ARM64 Root 实装旧 Core `2a3b588`、旧 firewall-only `4ee16c9`、GWT、Deployment、Wires。旧防火墙辅助脚本只创建私有规则目录，站点规则保持原路径。首次观测误预期会复制站点文件，按实装行为核对空私有目录和两份原站点文件后继续。两族隔离内核已各有独立哨兵链。

一次真实 dpkg 联合换版后，Core 和 firewall-only 各一次 upgrade，零 remove，dpkg audit 无输出。标准 Networking 未安装。两份站点规则、能力记录、两族 filter 表、两份 Core 凭据及旧包历史精确。快照与合成用户数据的内容和保留元数据一致，原编号新增一份回执。私有规则目录仍空，Main 未启动。实际已装 modem 证明以 kurad 核对通过。

显式启动一次实际 `firewall.service`，按两份站点文件独立加载 IPv4／IPv6 规则，原站点哨兵链保持，Main 未被连带启动。之后实际 Main 保持 NNP，Core、GWT、Linux 网络及 firewall 管理四个 bundle ACTIVE。两个 OSGi 防火墙配置 API 分别返回 IPv4 和 IPv6 配置，均由 firewall-only 的正式 bundle 提供。固定已装叶证书验证 GWT 200／302。站点规则文件和哨兵链保持，Main 正常停机并维持 disabled，夹具正常停放。

其他 provider／launcher、换版后更多中断点、实际内核重启或 Root 重挂、已绑定业务、完整 Core/OSGi、余下 typed brokers 及完整六组件矩阵继续内部待办。原三现场、个人文件和 7fd 的 41 输入／16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-firewall-only-direct-upgrade-checkpoint.json)。

## 2026-11-20 继续实施 — Core 与 Networking 联合升级中断及 soft-reboot 续接

独立 Debian 13 ARM64 Root 实装旧组合。对正式 Core `910493756d` 与 Networking `6ab7101` 发起联合升级，在新版 Networking preinst 的内核 exec 停点中断。Core 已 unpacked，Networking 仍为旧版 half-installed。新版 preinst 正文未进入，原 dpkg 和该子进程均确认退出。九份新版证明尚未写入，三份 Core 原围栏、恢复副本、凭据和旧包历史保持。实际 Main 配对检查拒绝该中间状态。

在同一 Root 和同一 boot 仅解包尚未执行的原批准 Networking 归档。两包实际 unpacked，原围栏与恢复副本完整指纹保持。随后用 dpkg configure 配置两包，Core 未重新解包，原编号只新增一份回执。九份 provider 证明、两份凭据、旧包历史及用户文件和快照通过核对。两包 installed，dpkg audit 无输出。Networking 日志有两条开始记录，首条停在新 preinst 正文前。

恢复后显式启动实际 Main。Core、GWT、NM、Linux 网络及 systemd provider 五个 bundle ACTIVE，固定已装叶证书验证 GWT 200／302。合法 Main 的 OSGi 探针通过真实客户端完成 BIND status、DHCP scope、Modem ready-gps 三项只读请求。三处 broker 台账无新增文件，named 的 PID 与 InvocationID 保持。Main 正常停止且禁用，探针移出加载路径，隔离 Root 正常停放。

第二处在两包载荷已解包、新 Core postinst 正文尚未执行时中断。一次真实 systemd soft-reboot 后，Root、原围栏和十三份证明精确，Core 配置实际返回 UNIT_RUNNING。持久启用的旧 clock／reboot 监听已恢复，broker 安装阶段有原意图而缺成功证明。保留原号、原围栏和这份未结算状态，正常停放原试验 Root。

Core `58942a2843` 在发布 broker 配置意图前，用已核对的新版 helper 检查原时钟及重启维护记录，仅静默已配对的监听器。已派发的阶段仍按原成功证据处理。67 项 ARM64 回归通过，JDK 21 和 Maven 3.10.1 从 Git 构建新正式 ARM64 deb。独立 Root 实测相同 postinst exec 中断及一次 soft-reboot，D-Bus InvocationID 更新，内核 boot ID、容器启动记录、Root 设备及 inode 保持。十三份围栏和 provider 证明精确，原编号仅以 dpkg configure 完成，两份归档均未重解包。四个实际监听器在维护收尾重新监听。原凭据、快照、旧历史及九份 provider 证明核对通过，dpkg audit 无输出，Main 全程未启动，现场正常停放。

真正的内核重启或 Root 重挂、其他 provider／launcher、补充中断点、已绑定业务、完整 Core/OSGi 和其余 typed brokers 继续内部待办。原三现场、个人文件和 7fd 的 41 输入／16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-direct-core-networking-interruption-checkpoint.json)。

## 2026-11-20 继续实施 — 旧 Networking 与 Core 单次 dpkg 原位联合换版

Core `910493756d` 增加显式的联合换版准入。旧 Networking 缺少未由旧包声明的证明时，仅从实际调用新 Core preinst 的同 Root、同挂载命名空间 dpkg 进程识别有序归档。核对 Core 目标版本、显式审批的 Networking SHA-256、九个 typed provider 合同及只读 ModemManager 策略。已装包声明但缺失的文件、错误证明、游离 provider 仍拒绝。Main 继续按实际已配置包及文件配对。

独立 Debian 13 ARM64 Root 实装旧 Core、Networking、GWT、Deployment 与 Wires。JDK 21、Maven 3.10.1 从当前 Core Git 建成正式 ARM64 deb。新版 Networking 归档实际只读校验通过，错误摘要实测拒绝。单次真实 `dpkg --install` 以 Core 后接 Networking 的顺序成功。日志中各有一次 upgrade、零 remove，dpkg audit 无输出。GWT、Deployment 和 Wires 保持原已装版本。

升级期间 Main 保持 disabled 且未启动。两份 Core 凭据及原包历史精确，合成用户数据和实际快照的内容、模式、属主、组、链接数、大小、mtime 保留。新增一份原维护编号的完成回执。以 kurad 身份核对已装 typed provider 成功。

实际 systemd Main 显式启动后保持 NNP，JDK 21 探针核对 Core、GWT、NM、Linux 网络和 systemd provider 五个 ACTIVE bundle。固定已装叶证书验证 GWT 认证入口 200 和未认证入口 302。原 systemd stop 成功，Main PID 退出且保持 disabled。观测器误期望 inactive 后仍保留启动计时，按同一 stop 的退出码、systemd 结果及 PID 补验，未重派启动或停止。探针移出自动加载，隔离 Root 正常停放。Debian ARM64 75 项针对回归通过。

直接联合升级的中断和跨 boot、其他已授权／已绑定业务、provider／launcher、完整 Core/OSGi、剩余 typed brokers 和完整六组件矩阵继续内部待办。原三现场、个人文件及 7fd 的 41 输入／16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-direct-core-networking-upgrade-checkpoint.json)。

## 2026-11-20 继续实施 — 未绑定 Agent 的 Java bridge 换版及原生组合有序升级

历史六组件隔离现场挂载后设备号改变，原 Agent 初始化证明没有 OverlayFS 底层来源信息。已装代码拒绝续接，旧证明字节精确、三服务零启动，现场正常停放。使用独立 Debian 13 ARM64 Root 安装同版八个旧正式包，并在该 Root 同一次 boot 内合法初始化和验证。

Agent `e5cb79d` 增加显式的 `prepare-unbound-java-bridge-update`。只接受远程关闭、未绑定且停机的已初始化 Agent。原初始化编号、审批归档、bridge 身份和协议、原 Core loader、Core 单元及版本、同一停机 Main、物理目录、Root 和 boot 在准入及发布时核对。旧普通入口实测拒绝 bridge 变化，显式入口后实际 dpkg 以原编号结算为 APPLIED。两份 Core 凭据、六份 Agent 文件和三份中心文件精确。正式包源自 Agent `e5cb79d`，218 项 Rust 编译输入一致后复用已核对 ELF。针对性回归 24 项通过。独立测试提交 `b9b2d3b` 修正旧故障注入参数，Debian ARM64 包装套件 326 项中 324 项通过、2 项跳过。

直接联合 dpkg 时，新 Core 要求 typed Networking 证明，新 Networking 依赖新 Core broker。Core 保持旧版已装，旧 Networking 留在 unpacked，GWT 和 Deployment 已升级。沿同一 Root 核对原三份围栏、旧数据和历史后，实际配置并移除旧 Networking，再用原围栏完成批准的 Core 升级并安装新 Networking。原 Core 编号只增加一份关联回执，Core 凭据、旧历史及原 Agent 证明精确。合成用户文件的内容、模式、UID/GID 与原修改时间保持。

中心工具与中心沿正式维护入口升级，原中心编号 COMPLETE。八包均已安装，七包变更版本，Wires 已是匹配版本，dpkg audit 无输出，三服务均未自启。显式启动后，JDK 21 探针在实际 Main 核对六个 ACTIVE OSGi bundle，包括已审阅的 Agent bridge。GWT HTTPS 按已装叶证书固定核对 200／302，中心 READY。三个进程均启用 NNP，全部正常停止并维持 disabled，隔离 Root 正常停放。

直接原位联合换版、已绑定和认证业务、其余 provider／launcher 与中断点、完整 Core/OSGi、余下 typed brokers 和完整六组件矩阵继续内部待办。原三现场、个人文件及 7fd 的 41 输入／16 回执保留，未重派 UNKNOWN。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-unbound-java-bridge-cohort-upgrade-checkpoint.json)。

## 2026-11-20 继续实施 — 全 purge 后联合复装与解包态重启续接

Core `015e6dce60` 移除 dpkg 首装时对 `/opt/eclipse/kura*` 的清理，独立 provider 状态由各自软件包维护。自解包入口只按原 Core 链接和历史目录名检查旧安装。同一 purge 现场先用旧安装器头部复现旧路径拒绝。JDK 21、Maven 3.10.1 从当前 Git 构建新正式 ARM64 deb 和自解包。实际新自解包保留六个 Deployment 目录和三份文件完整指纹，Core 写入原移除编号的正常包回执，保留的 AES 不变。Linux ARM64 25 项通过，macOS 24 项通过、1 项平台跳过。

随后实际安装四个 Core 依赖包及中心工具。Agent 和中心沿原移除意图同时实际进入 unpacked。单次正常停启后，系统管理器及 D-Bus 实例更新，内核 boot ID、容器和根 inode 均保持，OverlayFS 设备号改变。使用已装 Agent 的原挂载配对验证底层 OverlayFS 摘要，22 份原围栏和文件只变更设备号，其余指纹精确。三服务启动计时均为 0。现有产品配对通过后，实际 dpkg configure 完成，同一 Agent 编号为 REINSTALLED，同一中心编号为 COMPLETE。八包均为 installed，dpkg audit 无输出。

显式启动三服务后，GWT 按本次已装叶证书指纹核对 HTTPS，认证入口 200，未认证控制台 302，中心 READY。Journal socket 实际 active，FileMove socket 已装并维持 disabled。观测器初次误等 FileMove 自动启动，沿已运行进程补采，三项启动均未重派。三服务正常停机、禁用，隔离现场正常停放。合成 Core 用户数据在上一轮 purge 已清除，本轮保留的是原凭据与维护历史。

该次实装覆盖同一 OverlayFS 上完整 purge 后复装和双组件 unpacked 的正常停启续接。联合换版、已绑定和认证业务、其他中断点及 provider／launcher、完整 Core/OSGi、其余 typed brokers 与全部 12 父项仍内部待办。原三现场、个人文件和 7fd 的 41 输入/16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-post-purge-reinstall-reboot-checkpoint.json)。

## 2026-11-20 继续实施 — 联合重装后的 GWT 就绪与八包完整 purge

续接前一原生组合的同一隔离 Debian 13 ARM64 Root。真实 Docker 停启后，容器 ID、底层挂载信息、根目录设备和 inode、machine-id 摘要及原四份 Agent 回执精确。原 Agent 和中心回执仍为 REINSTALLED 和 COMPLETE。按正常 systemd 入口显式启动 Agent、Main 与中心。真实 HTTPS 按已装 Core keystore 的叶证书 SHA-256 固定核对，GWT 认证入口响应 200，未认证的控制台入口响应 302。正式中心安装器返回 READY，三个进程均为 NNP。

中心仍安装时，实际 dpkg 拒绝提前 purge 主机安装器，原三个进程、安装器文件和原记录保持。沿独立的本轮合法审核目的建立中心及 Agent 围栏，沿原已初始化资料停机。真实 dpkg 按 Agent、中心、Deployment、Wires、GWT、Networking、Core、安装器的顺序完成 purge。八包均为 not-installed，dpkg audit 无输出。三服务单元、七个核对的发行文件及已装工具入口不再存在。隔离测试用例的合成 Core 用户数据按 purge 语义清除。

Core、Agent 和中心共十份保留输入、前轮五份 Agent 与中心记录、原 Core 包历史的指纹精确。三个新 Core 移除围栏、四份新 Agent 记录及原编号中心 STOPPED 回执保留。同一隔离 Root 正常停放。生产源码无变化。

本轮覆盖同一组合重装后的 GWT 未认证入口、已初始化未绑定 Agent、无 PostgreSQL 任务中心及完整八包 purge。全 purge 后联合重装、联合换版、已绑定业务和其余中断、provider、launcher、Core/OSGi、typed brokers 继续内部待办。原三现场、个人文件和 7fd 41 输入/16 回执保留。冻结 12 父项最终 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-cohort-gwt-ready-and-purge-checkpoint.json)。

## 2026-11-20 继续实施 — 原生联合发行保留式移除与同 Root 重装

Debian 13 systemd 257 在未安装中心且没有命名实例时，`list-unit-files` 实际返回 1，stdout 和 stderr 均为空。原正式安装器因此拒绝进入包概览。console `6798af7` 识别这一种空清单，继续核对持久和运行期链接、已加载实例和保留实例目录，真实系统错误仍上报。Debian ARM64 包装回归 139 项通过。由当前 Git 构建正式中心及安装器，207 项编译输入精确后复用现有正式 ARM64 ELF 和 Web 文件。

沿原隔离 Root 只更换安装器，原网关包和受保护输入保持。真实入口返回唯一批准的中心归档及未安装的默认单元，上传和安装各派发一次。当前 Core、Networking、GWT、Deployment、Wires、Agent、中心安装器和中心八包齐备。实际独立 Agent、合法 Main 与默认中心同时运行。直接移除 Core 时，dpkg 因四个依赖包拒绝，三个原进程、八份输入及包状态精确，未创建 Core 围栏。

通过正式中心维护及 Agent 保留移除入口完成原围栏。Agent 第一次审核归档因位于可写的 `/var/tmp` 父目录拒绝，未创建意图。将同 SHA 归档放入隔离 Root 的私有路径后沿原编号完成审核。之后 Agent 和中心实际 remove、purge，Core 和四个依赖包实际联合 remove。Core 三个围栏、保留数据、Agent 和中心原编号、受保护文件精确。中心安装器维持安装。

沿同一 Root 从相同正式归档重装。原 Agent 回执 REINSTALLED，原中心回执 COMPLETE，原 Agent 四份回执精确。Core 保留的合成业务文件及两份密钥，另有五份 Agent 和三份中心文件核对。三类服务在重装配置后都未自启，经显式启动观察到在运行的进程，随后正常停止，隔离 Root 正常停放。

本轮覆盖无 PostgreSQL 任务和未绑定 Agent 的联合发行路径。网关组与安装器的完整 purge、联合换版、已注册生产式业务、重装后的 GWT 业务就绪和跨阶段中断、完整 Core/OSGi、其余 typed brokers、六组件矩阵和全部 12 父项仍内部待办。原三现场、个人文件及 7fd 41 输入/16 回执精确。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-combined-package-retained-reinstall-checkpoint.json)。

## 2026-11-20 继续实施 — Debian 正式 Core 的双向 TLS、动态吊销与离线缓存续接

新 Debian 13 ARM64 无外网隔离 Root 安装当前正式 Core `f6beac005c` 的 Debian 包，当前 Core `b0ac48556b` 仅有测试变更。四份已装 Equinox、配置、HTTP 和 keystore JAR 与归档 SHA-256 精确。实际 systemd Main 由 kurad 在 NNP 下运行。正式 OSGi 配置计划仅派发一次，创建文件 keystore，切换 Jetty 到独立测试端口和严格 CRL_ONLY。配置回执为 CORE_COMMITTED。真实 TLS 使用隔离测试 CA，客户端核对服务端证书链、主机名和叶证书摘要。

初始 CRL 下，两位受信客户端均收到实际 HTTP 404。双向 TLS 拒绝无证书及非受信客户端，普通 TLS 仍可用。回环 CRL 源一次原子发布新版签名 CRL，实际 provider 加载，Jetty 在同一 Main PID、出生时间和 InvocationID 内刷新。被吊销客户端在 TLS 1.2 与 TLS 1.3 均拒绝，另一位受信客户端仍可访问。原四份配置记录与四份受保护文件精确。

新版 CRL 索引和 DER 文件落盘。正常停 Main、移出探针并关闭回环 CRL 源后，沿同一 Root 显式启动。新的 Main 从原快照配置和原 CRL 文件加载，源端口仍拒绝连接，原吊销策略继续生效。两份缓存、原回执和受保护文件精确，最终 Main 禁用、正常停机，夹具正常停放。验证期间仅调整隔离客户端对缺少 AKI 的合成证书检查方式，保留信任链、主机名与精确摘要校验。测试误建在缓存文件位置的空目录已移出保留，两次停源辅助命令在宿主参数检查处拒绝，实际只停止一次源。

本轮覆盖正式文件 keystore 与 Jetty 的 TCP、TLS 和 CRL 生命周期。其他 provider、证书到期、业务路由授权、完整 Core/OSGi、其余 typed brokers、六组件发行矩阵和全部 12 父项仍内部待办。原三现场、个人文件与 7fd 41 输入/16 回执保留。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-core-jetty-mtls-crl-checkpoint.json)。

## 2026-11-20 继续实施 — Core Linux 自解包安装器

Core `f6beac005c` 让 Linux 自解包安装器封装同次 Maven 生成的正式 `kura-core.deb`。先在私有目录核对完整载荷 SHA-256，再走正常 `dpkg --install`。旧入口的全局 Java 终止、目录删除和原始 watchdog 路径写入已移除。现有 dpkg 围栏和配对检查照常执行。未受 dpkg 管理的历史目录，以及已解包或半配置状态，在解包前拒绝。

JDK 21／Maven 3.10.1 从 Git 构建。三处 Debian 13 ARM64 隔离 Root 用同一自解包产物验证。直接首装及标准 purge 通过，原密钥、历史及三个移除围栏保留，Main 与对应 socket 已移除。由旧正式包升级保留原数据、密钥、历史和 Main 禁用选择，标准 remove 后用同一安装器保留重装通过。三处独立 JVM 的 PID 和出生时间均精确。

缺少 `iputils-ping` 的首装实际返回 1，留在 unpacked。补齐依赖后，configure 先正确拒绝验证脚本误建的 0777 父目录。只修正该测试目录为 0755，原 Root、围栏、密钥和已装控制脚本精确，再沿原 dpkg configure 完成并增加一份正常回执。正式 Main 由 kurad 运行，NNP 生效，OSGi ConfigurationService 实际激活并加载初始快照，Main 正常停机。三个隔离 Root 均正常停放。

独立测试提交 `b0ac48556b` 补齐先前已加入 Main 的 modem cohort 断言，Linux ARM64 24 项通过，macOS 23 项通过、1 项平台跳过。本轮覆盖 Debian 自解包发行入口。既有未登记 TAR 安装的迁移、非 Debian 原生入口、实际 watchdog 硬件，以及完整 Core/OSGi、剩余 typed brokers 和六组件全矩阵继续内部待办。冻结父项 0/12，external deferred 仅原三项。原三现场、个人文件与 7fd 41 输入/16 回执保留。见 [实装检查点](actual-core-linux-deb-self-extractor-checkpoint.json)。

## 2026-11-20 继续实施 — 受保护 FileMove 跨系统管理器重启续接

在新的 Debian 13 ARM64 无外网隔离 Root 实际安装当前 Core 27a64d73f3 和 Deployment 5a6025b。按 Git 和既有正式归档 SHA 复用已构建包，从实际已装 JAR 以 JDK 21 构建单次验证 bundle。首个编译前探针同时匹配了运行库和独立恢复库，校正为正式 Main 的运行库后继续，未重新安装。

实际 Main 的 OSGi FileMove 发出一个新 MOVE。已装 actor 按正式流程发布原目标和证明后由隔离故障钩子退出 79，客户端未收到结果，原状态为 DESTINATION_APPLIED_SOURCE_PENDING。标准停机后移出探针和故障覆盖，Main 不再启动。实际 systemd soft-reboot 计数增加一次，D-Bus InvocationID 变化，内核 boot ID 与 Root 的设备、inode、machine-id 保持。同一 Root 读回原作业仍待清理，七份目标、源意图及回执字节、inode 和元数据精确。

使用正式已装 Java 入口以 kurad 清理同一原源，再由本机 Root 确认原回执。同一作业达到 ALREADY_APPLIED，原已发目标及证明未变化，一次发布请求。实际 remove、purge、同包重装后原作业仍为 ALREADY_APPLIED，原目标、原记录及三份 Core 保护输入精确，原隔离 Root 禁用停放。历史 UNKNOWN 未查询或重派。

此次范围为系统管理器软重启下同一内核、文件系统和 Root。跨设备号或内核重启、实际云通知和完整 Core/OSGi、余下 typed brokers、六组件及 12 父项仍内部待办。原三现场、个人文件和 7fd 41 输入/16 回执保持。父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-deployment-filemove-manager-reboot-checkpoint.json)。

## 2026-11-20 继续实施 — Native 中心命名实例与启用状态的维护

console 3cf887b 在原 STOPPED 围栏下停用默认与命名发行单元。292412c 补齐持久和运行期 target 链接清点，避免 systemd 只列模板时漏掉未启动实例。无目录的原实例在停用前将精确单元名记入原维护记录。配置时原参与者仍须停机，原休眠实例不得新增状态。启用的管理员单元替换会拒绝变更，管理员 mask 保留。 [systemctl 单元文件文档](https://freedesktop.org/software/systemd/man/latest/systemctl.html)

原 Debian 13 ARM64 远程配置现场用正式安装器在独立 28443 首次启动 rollout-check，TLS 与原默认中心不同。观测器最初预想 named 仍 disabled，实际首次启动入口也启用；沿两条原进程观测明晰现状，测试夹具切换 named 为 runtime enabled，默认保留持久 enabled。两实例实际经同一 UUID 停机、dpkg 解包及配置，显式启动后保留原启用选择、原 TLS 与默认原任务。

另一个维护目的包含默认、rollout-check、运行期启用但未启动的 nextboot 和管理员 mask 单元。实际 list-unit-files 缺休眠实例，发行清点从 target 链接取得原名。实际 remove、purge 移除三处原启用链接，管理员 mask 的 inode、内容和元数据精确。沿原四参与者回执同一归档重装，配置后两个业务实例均 disabled，只有随后显式选择者启动。休眠实例未建立状态。

原 PostgreSQL 14 表、6 条任务、两条原会话只读结果、默认 24 项及命名 12 项私有输入保持。网关未启、没有新业务派发，中心和数据库正常停放。137 项 Debian ARM64 包装测试通过。从当前 Git 生成正式包，核对 207 项编译输入后沿用原正式包 ELF 和 Web 文件。完整 Core/OSGi、typed brokers、其他提供方／启动方式和全六组件矩阵继续内部待办。原三现场、个人文件和 7fd 41 输入/16 回执保持。冻结 12 父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-console-named-maintenance-checkpoint.json)。

## 2026-11-20 继续实施 — Native 中心带原 PostgreSQL 任务的换版与保留态重装

在原 Debian ARM64 远程配置实验现场复用独立 PostgreSQL 与已初始化中心。原网关保持停放。中心初次显式启动时收敛一条已过期的网关在线状态，实际只多一条 offline 事件，原事件前缀、其他表与任务精确。随后把启动后已结算的 14 张表、6 个原任务和 24 项中心私有输入作为维护基线。

从当前 Git 核对发行源码，使用前轮已实装的 768b0fa-2 正式中心和安装器包。只更新安装器时中心进程不变。正式中心维护沿同一 UUID 停机、解包。原 PostgreSQL 正常停止后实际 configure 拒绝，dpkg 保留 half-configured，原 STOPPED 围栏和回执精确且没有完成记录。恢复同一 PostgreSQL 容器和数据卷，沿原 UUID configure 成功。显式启动后原 TLS 指纹及安装回执一致，两笔成功配置任务经原认证会话只读得到同一结果，原数据库标识和 14 表指纹保持。

独立维护目的在同一 Root 用真实 dpkg 完成 remove、purge 和同归档解包配置。原 PostgreSQL 全程在线，原移除围栏保持至配置结束，包负载、单元和控制文件在 purge 后实际缺席。中心仍禁用，显式启动返回 READY；14 表、6 条任务、原安装回执、24 项私有输入及两项 API 原结果再核精确。未重新初始化、登录或派发任务，原网关一直未启动。中心与原 PostgreSQL 均正常停放。135 项 Debian 包装回归通过。

更早的中断断点、跨 boot 续接、命名实例和其他 launcher/provider 继续内部待办。完整 Core/OSGi、typed brokers、六组件矩阵和 12 父项维持。原三现场、个人文件及 7fd 的 41 输入/16 回执保持。最终闭环 0/12，external deferred 仍仅原三项。见 [实装检查点](actual-native-console-postgres-maintenance-checkpoint.json)。

## 2026-11-20 继续实施 — Native 中心 postinst 完成后原编号恢复

console 768b0fa 在直接 dpkg 配置中于释放围栏前记录原维护编号、Debian 前后版本、实际已装 postinst inode 和摘要、Root 和 boot。没有活动围栏时，只有 dpkg 的同一半配置包、精确配对记录和原终态才能续接，原 stopped 回执、参与单元和已装程序来源仍核对。启动检查在 dpkg 报 installed 前拒绝。独立安装器 worker 仍需要自己的 dpkg 完成回执。

从当前 Git 生成 Debian ARM64 中心及安装器包，复核已发布包和 207 项编译输入，沿用已核实 ELF 和三个 Web 文件。首轮追踪器观察了错误的同步目录，原配置实际成功，原编号和回执保留。修正追踪器后以规格相同的下一正式 Debian 修订为独立维护目的，未重做已完成目的。

Debian 13 ARM64 原六组件隔离 Root 上，实际 postinst 第一次在原完成回执的 operations 目录 fsync 成功后、释放活动围栏前被杀停。第二次沿原编号配置，在原活动围栏移除且其父目录同步后被杀停。两次真实 dpkg 均 exit 1 并保留 half-configured。两份终态文件在第二次和随后成功配置中均未重写。半配置期间实际 launch-check 拒绝；第三次 configure exit 0，达到 installed，原护栏检查允许启动。中心未启动，原 TLS 指纹、安装回执和 13 项受保护输入精确。三个服务禁用，隔离现场正常停放。135 项 Debian 包装回归通过。

更早的持久断点、跨 boot、含 PostgreSQL 任务的中心、命名实例和其他 launcher/provider，连同完整 Core/OSGi、其余 typed brokers、六组件矩阵和全部 12 父项继续内部待办。原三现场、个人文件和 7fd 的 41 输入/16 回执保持，原 UNKNOWN 未重派。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-console-postinst-recovery-checkpoint.json)。

## 2026-11-20 继续实施 — Native 中心运行态换版和保留态重装

console c42b025 让主机维护准入和取消共用中心就绪的受保护程序摘要。宿主直接读取被拒时，固定服务账号仍须核对运行程序与已装包的同一摘要。摘要变化时不创建围栏，原停机和 UNKNOWN 约束继续生效。Debian ARM64 包装回归 133 项通过。

原六组件 Debian 13 ARM64 现场在旧工具上只读复现维护程序摘要拒绝。新版安装器独立升级后，原中心的 PID、InvocationID 和启动时钟精确。正式入口冻结并沿同一维护 UUID 只停机一次。真实 dpkg 解包后 Main 仍 inactive，停机回执和原围栏保持。配置核对实际负载后完成同一维护。显式启动新版中心返回 READY，原 TLS 叶证书、原安装回执与 13 项受保护目录及文件精确。Core 和 Agent 保持停机。

同一 isolated Root 另用一个新维护目的完成实际 remove、purge、同版本及同归档重装。purge 回执为 exit 0，dpkg 显示 unknown ok not-installed，包控制文件与 unit 缺席；首轮观察器只接受无 dpkg 条目，沿原派发修正只读判定，未重做 purge。保留文件和原回执精确。解包期间仍有原围栏，配置完成后中心保持 disabled；显式启动后的 READY 与原 TLS 指纹一致。三个服务停机且禁用，隔离现场正常停放。

新发行包按当前 Git 生成，核对原正式中心包的 207 项 Rust、迁移和 Web 编译输入后，重用与原包摘要匹配的 ELF 及三个 Web 文件。现场中心仍为未初始化数据库的本机设置态；含真实 PostgreSQL 任务的换版、进一步配置中断、命名实例、其他 launcher/provider 与全六组件矩阵继续内部待办。原三现场、个人文件和 7fd 禁用停机及 41 输入/16 回执保持。冻结父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-console-online-maintenance-checkpoint.json)。

## 2026-11-20 继续实施 — Native 中心安装器在受限宿主核验运行程序

console 45a973e 在管理员读取内核程序链接被拒时，以固定中心账号、空附加组、空 capabilities 和 NNP 1 核对同一数字 PID 的程序摘要。已安装包的来源证明和精确 TLS 叶证书检验仍必需，成功探测后再次核对 systemd 原 MainPID 和 InvocationID。读不出原摘要、摘要不匹配或运行代次变化均不会返回 READY。

沿已有六组件 Debian 13 ARM64 原隔离现场继续。中心因原 enablement 在启动时自动恢复，未显式再次启动。旧安装器实际返回 UNVERIFIED，管理员进程没有 CAP_SYS_PTRACE，直接读 /proc/PID/exe 确实被拒。只以真实 dpkg 升级新默认图形入口工具包一次。同一中心 PID、启动时钟和 InvocationID 上，安装器经原证书和存活端点返回 READY。直接读取仍拒绝，受控摘要命令的账号、五组能力、附加组和 NNP 已在实际系统核对。

其他七包版本和 21 项受保护输入的内容及元数据保持，原中心安装编号和 APPLIED 回执精确。Core 和 Agent 未启动，原隔离现场正常停放，中心原启用策略保持。42 项 Debian ARM64 定向包装回归通过。未触及的证书测试在 Debian 新 TLS 栈的 BrokenPipeError 由旧源码同环境复现五次；10998be 只调整测试端 TLS session tickets，保留零 HTTP 字节断言。现有整套 132 项通过。实际安装包来自 45a973e，新测试只改测试文件。

旧 HTTPS 已派发步骤仍为 UNKNOWN；沿原 Root、围栏恢复 PREPARED 回拷继续使用 67bf3c5 及 c83759e 的实装证据。原三现场、个人配置及 7fd 禁用停机、41 输入/16 回执保持。完整 Core/OSGi、其余 typed brokers、全部六组件/provider/launcher 与其余安装恢复仍内部待办。冻结 12 父项 0/12，external deferred 仅原三项。见 [实际检查点](actual-native-console-executable-proof-checkpoint.json)。

## 2026-11-20 继续实施 — Core 与 Networking 联合升级保留原只读材料授权

Agent 7d58d7b 为联合维护增加显式原材料授权编号。沿原 peer、初始化和同一 Root/boot，准备时固定公开授权、私有 relay grant、原指针和四份回执。两条原材料 socket 必须停用且连接归零。完成校验在新 Core 上重算原授权上下文，拒绝文件、权限或源目录变化，原材料授权保留。保留此前无需材料授权的流程。

从当前 Git 构建新版 Agent 正式包，从前一已核验的发行包提取 Rust 构建输入未变的 ARM64 ELF 并核对指纹。Debian 13 ARM64 实际部署旧 Core 和 Networking，分别建立原本地与材料授权。正常 dpkg 升级两个批准的正式包，沿原维护编号完成。原材料和本地授权均为 APPLIED/READY，7 份材料授权文件的字节、inode、属主与权限精确，原 SQLite、plan key、AES 等另外 12 份输入在启动前核对一致。

正式非 Root Main 和 Agent 显式启动，正常 Unix 对端身份和 OSGi 桥注册。Agent 五组 capabilities 为零，Main 为 0x1402，两者 NNP 1，远程关闭。启动后原 7 份材料文件再次核对一致。135 项 Debian Native 包装测试通过，含授权字节漂移拒绝和已有 enrollment 保留门禁。夹具正常停放。

已绑定数据、附加授权和跨 boot 仍为内部待办，完整 Core/OSGi、typed brokers、六组件和全部 12 父项保留。原三现场、个人文件及 7fd 的禁用停机与 41 输入/16 回执保持。父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-companion-material-checkpoint.json)。

## 2026-11-20 继续实施 — 原 Native Kura peer 的同 Root 联合升级

Agent 1f74d99 增加 `prepare-kura-companion-update`。正式入口沿原初始化、原本地授权和同一 Root/boot 记录显式升级意图，固定两个实际 Debian 归档、版本、维护脚本和新 Main/drop-in。仅接受原版已审查 drop-in 到无能力声明版的过渡，Core 的能力范围只能收窄。沿用原源码维护回执链与启动准入。已绑定、材料及额外授权仍走其独立维护合同。

用 Rust 1.95.0 从当前 Git 构建 ARM64 Agent，隔离 Debian 13 上实装到原旧 Core/Networking 配对。按已审查发布的 Core 与 Networking 正式包一次性固定各自 SHA-256。真实 dpkg 只配置完 Core 时，同编号完成请求拒绝，原公开授权与 pending 保持。Networking 配置后，沿同一编号完成，结果 APPLIED，原授权为 READY。原 AES、初始化、授权、SQLite 与 plan key 等 12 份保留输入精确，只有 Core unit 与 Networking drop-in 两个授权指纹变化。

实际 Main 和非 Root Native Agent 显式启动，Unix socket 对端与正式 Agent PID/UID/GID 一致，正常 Java/OSGi 桥注册。Agent 五组 capabilities 为零、NNP 1，Main 为 0x1402、NNP 1，远程 OFF。夹具正常停放。Debian 132 项 Native 包装测试通过，含新指纹权限越界、另一编号拒绝、安装不完整及写入一部分后原编号恢复。旧拒绝夹具保持原停放记录。

已有材料、已绑定及附加授权的联合迁移、跨 boot、其余实际中断边界、完整 Core/OSGi、typed brokers 和六组件矩阵继续内部待办。原三现场、个人文件及 7fd 禁用停机和 41 输入/16 回执保持。冻结 12 父项 0/12，external deferred 仅原三项。见 [实装检查点](actual-native-companion-maintenance-checkpoint.json)。

## 2026-11-20 继续实施 — 当前 Native Agent 启动与现有 Kura peer 授权边界

从 Git 用 JDK 21、Maven 3.10.1 和 Rust 1.95.0 构建 Core 27a64d73f3、Networking 6ab7101、Native Agent bd69cc1。正式 Agent 包固定当前协议、Java bridge、Core loader 以及 ARM64 ELF 指纹。首次并行构建的 Debian 时间戳排序不符合升级顺序，派发前重新生成正式归档。旧包和首次输出保留作为证据。

在新 Debian 13 ARM64 Root 安装三包，原生初始化、本地授权各派发一次。正常 systemd 单元显式启动 Agent 和 Main，Java/OSGi bridge 实际完成注册。Unix socket 的内核对端 PID、UID、GID 与正式 Agent 进程一致。Agent 为独立非 Root、五个能力掩码均为零、NNP 1，Core Main 为非 Root、0x1402、NNP 1。远程通道 OFF。首次进程采样早于启动脚本交接 Java，经原运行进程只读补采，启动未重派。

第二个隔离 Root 从旧正式组合建立本地授权。沿原初始化，经真实 dpkg 将 Agent 一次升级到同桥配对的 bd69cc1，源码维护回执 APPLIED，原授权仍为 APPLIED/READY，12 份保留输入精确。随后 Core 与 Networking 在同一 Root、boot 正式升级。原授权记录、原状态、原 AES 和两份退役指纹保持。历史仍为 APPLIED，当前准入为 REFUSED。真实 systemd ExecStartPre 返回原 Root proof 差异，ExecMain PID 和启动计时均为 0。原两个业务编号保留，未重复派发。

Linux Rust 17 项、Python 本地授权与原源码维护 22 项通过。两轮夹具正常停放，原三现场、个人文件和 7fd 的 41 输入/16 回执保持。已有授权的 Core unit／Networking 双指纹联合迁移、材料和已绑定场景、完整 Core/OSGi、typed brokers、六组件矩阵均继续内部待办。冻结 12 父项为 0/12，external deferred 仅原三项。见 [实际检查点](actual-current-native-agent-peer-checkpoint.json)。

## 2026-11-20 继续实施 — Core 与 Networking 的 Main 配对及域名探测

旧 Networking drop-in 请求 cap_net_raw，实际 systemd 进程受 Core bounding set 限制，仍为 0x1402，但 systemd 的声明值与旧 Agent 配对条件不符。Core 5ce4a95ddf 只接受两个指纹固定的 Networking 模板，并声明新包依赖。Networking 6ab7101 改用无能力声明的依赖 drop-in，仅在升级中精确识别并替换原模板。Agent bd69cc1 核对包归属、原模板、实际 vendor 文件与 Core 已加载能力声明。两个指纹均有回归覆盖，历史规则继续生效。

Debian 13 ARM64 上从 Git 用 JDK 21 和 Maven 3.10.1 构建并实际升级 Core 和 Networking。在同一 Root 和 boot 上，原 Core 兼容的旧 drop-in 保留到 Networking 正式后置配置，随后新模板与 vendor 文件精确匹配。实际新 Main 的声明和五个进程能力掩码都没有 CAP_NET_RAW；原 AES 与原维护回执保持。Agent 守卫读取真实已安装包和 systemd 状态通过。独立挂载测试确认旧模板只能按升级路径替换，修改内容和硬链接拒绝，同字节续接不更换 inode。

域名首轮实测观察到 IP_ONLY。补齐夹具 AAAA 空响应后，单独比较反向超时，普通输出在 12 秒退出，数字输出在约 4.1 秒收到 5 个回复。Core 27a64d73f3 固定使用 iputils-ping 的 -n，仍用正向解析选择目的地址。再沿同一 Root 升级并启动，实际 OSGi SystemService 报 FULL。同一 Main 的正式 ConfigurationService 发布 IPv6 LAN，BIND 返回精确同 Root 的 APPLIED/送达回执。独立 LAN 客户端经 IPv6 访问代理，得到指定上游 IPv4 答案。防火墙只在夹具中为该客户端放通目标 UDP 53。 [Debian ping(8)](https://manpages.debian.org/trixie/iputils-ping/ping.8.en.html#n)

Networking Maven 2239 项、Core Python 10 项、Linux Agent 配对 14 项通过。夹具正常停放，原三现场与 7fd 禁用停止及 41 输入/16 回执保持。Native Agent 实际启动和已有授权迁移、其他 launcher、完整 Core/OSGi、其余 typed brokers 和六组件矩阵继续内部待办，冻结 12 父项为 0/12，external deferred 仅原三项。见 [实际检查点](actual-core-icmp-networking-pair-checkpoint.json)。

## 2026-11-20 继续实施 — Core Main ICMP 专用 worker

Core 6d768e52b3 将实际 OSGi SystemService 的联网探测交给按需启动、独立账号的 ICMP worker。只接纳来自实际 systemd Main 的直接子进程，重新核对 cgroup、PID、已加载单元与包指纹。使用固定 iputils-ping 指令和有界运行时间。正式 Main 移除 CAP_NET_RAW，普通命令 worker 的能力集仍为空。发行包显式依赖 Debian iputils-ping。

用 Git、JDK 21 和 Maven 3.10.1 构建前后两代 Core。在独立 Debian 13 ARM64 Root 关闭普通 ICMP datagram 授权。旧 Main 实测 0x3402，升级后 Main 为 0x1402 且 NNP=1，其他位保持。实际 SystemService 在两代均报告 FULL。新 worker 五个能力掩码均为 0x2000，IPv4 和 IPv6 回环均返回 0；同账号但不属于 Main 的请求被 worker 拒绝。两代软件包同 Root、同 boot 升级，原 AES 凭据、测试配置字节和已配对的维护历史保持。

正式 Main 正常停止后 socket 和实例全部退出。实际 dpkg remove 保留测试用户配置，purge 清除该保留副本，两步均保持原 AES 和两个维护回执。worker 单元、socket、包内代码已移除，独立账号闭锁。隔离 Root 正常退出。35 项 Python 回归通过，42 项 JDK 21 Core System 通过、2 项跳过。

原 HTTPS 的 UNKNOWN 核定和 PREPARED 同 Root 原围栏恢复结果沿用已有证据。Networking 组合、其他 launcher、完整 Core/OSGi、其余 typed brokers 及六组件矩阵继续内部待办，冻结 12 父项为 0/12，external deferred 仅原三项。原三现场、个人配置和 7fd 禁用停止及 41 输入/16 回执保持。见 [实际检查点](actual-core-typed-icmp-checkpoint.json)。



## 2026-11-20 继续实施 — G022 Maven 模板、可选生成与 .NET 验证

PLC4X 8bfdc46416 将 C／Go／Python 三份生成器测试 POM 的 modelVersion 移入 project 元素。c3f4747719 把 C／Python 模块的 Maven 4 专用 sources 声明换成兼容原 source root 的 Maven 3 写法。112 份仓库 POM 核对为合法 XML，三份原模板的 Maven 3 解析失败均复现。以 Git 当前构建的生成器依赖复验，三个模板的实际 Maven validate、各自的 Invoker test 和 generate-driver 均通过。Maven 坐标保持 2.0.0.B-SNAPSHOT。

当前 Git 的 JDK 21／Maven 3.10.1 可选生成依序完成 OPC UA 和 KNX 的 xml 1.4.0 变换及两套 driver 生成，34 模块完整安装通过。OPC UA 源码无变化。在线 KNX 主数据变更产生 mspec 及三份 Java 生成文件差异，隔离工作树中保留 XML 指纹和生成结果，后续需联合评审。

.NET 首轮测试中，旧本地 SLMP 测试仍等待两个独立批次，当前上游实现把显式范围合为 0x0406 读取。36e8afa8da 修正既有测试帧断言，保留原列表值和请求顺序验证。JDK 21 的 Maven 入口调用私有 .NET SDK 8.0.428，Modbus/S7/SLMP 生成物检查和全套 1,165 项通过，SLMP 定向 11 项全部通过。11 个实际 NuGet 产物元数据核对为 2.0.0-B-SNAPSHOT。[上游 SLMP 变更](https://github.com/apache/plc4x/commit/ea42d3db707839f3d2030d05c929a42a867c5d2f)

Go 1.27.4 的全模块 build 通过，默认 vet exit 1，精确重现既有 31 条诊断，包括 27 条方法签名、2 条不可达代码和 2 条移位。16 个相关文件与当次远端 develop f28cefb1d0 逐字节一致，未更新工作区 refs 或审查游标。Go vet 和 KNX 生成差异继续内部待办。原三现场、25 份个人文件及 7fd 的 41 输入/16 回执保持。其余 Core/OSGi、typed brokers、完整六组件矩阵及 12 父项继续，冻结闭环 0/12，external deferred 仅原三项。见 [实际检查点](actual-g022-plc4x-validation-checkpoint.json)。

## 2026-11-20 继续实施 — G021 实际 OSGi PID 查询与 Config Admin 状态

从当前 Git 用 JDK 21、Maven 3.10.1 构建 Core d37dfbc9de 和 Cloud 9faaec1 正式包。逐项核对原 G021 的 27 个描述、历史 DS namespace、PID 默认或显式 String 类型及当前打包字节。Core 2d5c0ab992 提交了实际 registry 与 Config Admin 测试探针，生产描述保持。[上游变更](https://github.com/eclipse-kura/kura/commit/5943c897ae0353ff1360b8b808c49fb504e98195)

在独立 Debian 13 ARM64 Root 正式安装 Core 与 Cloud，实测非 Root Main 上 25 个原生 provider 的 OSGi LDAP 过滤查询，均返回来自预期 bundle 和 component 的单个 String PID，Config Admin 原本均无匹配项。JSON、XML 和 Raw MQTT 工厂分别由真实 Config Admin 建立临时匹配项、通过包含标记的过滤器读取、移除并再次核定缺配置。三个 provider 的全部九次阶段观测均为 String，Main PID 和 invocation 保持。

两份 emulator provider 在无外网的独立 Equinox JVM 实测。首轮引导缺 Aries SPI Fly/ASM，在 resolver 阶段退出。补齐本包对应运行依赖后完成两个 provider 的缺配置查找及两次真实 Config Admin 三态验证。原生和 emulator 合计 27 个缺配置注册结果及 5 个配置存在／移除周期。两个夹具均正常停放，原生 Main 禁用，探针已移出自动加载目录。

G021 的实际 PID／配置合同已有运行证据。G022、其余业务与 typed brokers、完整六组件 provider/launcher/生命周期矩阵继续内部待办，冻结 12 父项仍 0/12，external deferred 仅原三项。原三现场、个人文件及 7fd 的 41 输入/16 回执保持。见 [实际检查点](actual-g021-service-pid-runtime-checkpoint.json)。

## 2026-11-20 继续实施 — Core dpkg 回滚硬链接中断与 Equinox reactor

在独立 Debian 13 ARM64 Root 实测 dpkg 发布完整原路径后中断，续解包在 linkat 成功后再次中断。原路径和回滚路径仅有两个名字，共用原包文件 inode。旧 a95523d46a 在只读核验中拒绝该状态，夹具保持原 dpkg 状态、Root 和围栏。

Core d37dfbc9de 只在已有原 HMAC 交接且目录 inode 匹配的载荷中，按同一包清单验证原路径和回滚路径共享的 inode。两份路径和原文件的大小、元数据及摘要必须精确相符。第三个硬链接、换成同字节但不同 inode 的回滚文件、未配对路径及不完整文件上的硬链接继续拒绝。

修正在新隔离 Root 从 Git、JDK 21 构建并实际验收。实际 dpkg 经两个中断边界后，沿同一 Root、boot、包和围栏接回原旧树。旧树核验后，同一个目录、硬链接的 inode、两份名字及内容精确交还 dpkg。实际 configure 达到 installed ok，18 份配置记录通过，原 AES、四类数据、旧包历史和相邻目录保持，仅新增原维护号回执。96 项 ARM64 Linux 定向通过。两个现场均禁用 Main 且正常停放。

Core a95523d46a 用 JDK 21、Maven 3.10.1 完成标准 Equinox reactor，先前分开验证的 67 项真实 Equinox 用例首次在同一当前源码构建中通过。后续 d37dfbc9de 只变更 Python 包装代码与其测试。其余 Core/OSGi 业务、typed brokers、六组件 provider/launcher/全生命周期及跨 boot 仍内部待办。原三现场、25 份个人文件和 7fd 的 41 输入/16 回执保持，旧 UNKNOWN 未重派。12 父项仍 0/12，external deferred 仅原三项。见 [实际检查点](actual-core-dpkg-hardlink-checkpoint.json)。

## 2026-11-20 继续实施 — Core dpkg 控制替换及新版 reinstreq 恢复

原 HTTPS 步骤仍按原编号保留 UNKNOWN。可信记录只有派发证据。已实际验证的 PREPARED 文件回拷和原围栏续接继续沿用。

Core a666c7cda9 在新版版本已由 dpkg 持久发布时，按原 Root、boot、围栏、捕获记录、两边版本及四个原维护脚本的精确指纹识别同版重装。首次实装仍在新版重装时拒绝，保留现场。实际 dpkg 在上一轮解包重试为同一候选的 434 个文件生成了 `.dpkg-tmp`。Core a95523d46a 只在同一目录 inode 已有原 HMAC 交接时接纳逐一匹配入包大小和 SHA-256 的完整备份。无原交接、未列入包清单或不一致的文件均拒绝。[Debian dpkg 手册](https://dyn.manpages.debian.org/trixie/dpkg/dpkg.1.en.html)

在独立 Debian 13 ARM64 Root 从 Git 用 JDK 21 构建并实际安装。第一次中断紧随 dpkg 替换新 postinst，数据库仍为旧版 half-installed reinstreq；沿同包补续解包，第二次中断紧随新版 unpacked reinstreq 状态发布。真实重装传给 preinst 的两个版本参数均为新版，恢复期间 dpkg 显示新版 half-installed reinstreq。旧树、同一个入包目录 inode 及 434 份备份的 inode 和内容沿原维护围栏交还 dpkg。实际安装最终为 installed ok，18 份配置记录通过 HMAC 验证，原 AES、四类数据、历史回执和相邻目录保持，只新增一份原编号维护回执。

正式 Main 装载本包 Equinox，实际非 Root 且 NNP=1。观察到 HTTPS/SSL keystore、CertificatesManager 及 Felix HTTP bridge 启动，回环 HTTPS 实际返回 404。Linux 96 项通过，macOS 90 项通过、6 项跳过。两个隔离现场均正常停放，原三现场、25 份个人文件和 7fd 的 41 输入/16 回执保持。其他 dpkg 边界、跨 boot、完整 Core/OSGi、其余 typed brokers 以及六组件 provider/launcher/生命周期矩阵继续内部待办。冻结父项 0/12，external deferred 仅原三项。见 [实际检查点](actual-core-dpkg-control-checkpoint.json)。

## 2026-11-20 继续实施 — Core 包载荷写入后沿原围栏恢复

Core ebdfbd77ca 为同一次升级持久记录 dpkg 载荷交接，只有原 Root、boot、维护围栏、版本和 preinst 配对，且 dpkg 为原版本 half-installed 时才处理已出现的载荷。包内清单对照实际 deb 的 434 个文件和 40 个目录完全一致。完整文件核对大小与 SHA-256，.dpkg-new 临时文件核对路径、类型、属主和大小上限。接回原旧树之前，半成品在同一文件系统进入专用暂存，原目录及文件 inode 保持。原前置检查通过后把同一目录交回 dpkg。已开始 configure 的围栏和文件身份歧义仍拒绝。

Debian 13 ARM64 用 JDK 21 实际构建两代 Core。第一个中断点是 dpkg 对 org.eclipse.kura.api JAR 的 .dpkg-new 文件成功写入 32,768 字节之后，读回字节与候选包前缀一致。第二个中断点是已接回原树、暂存半成品之后。第三次沿同一 Root 和围栏把同一 inode 与原字节交回 dpkg，完成解包和配置，两个续接均未重新捕获旧数据。原 AES、旧备份与维护历史、四类恢复文件及相邻安装目录保持。18 份 configure 记录通过核验，仅新增原编号维护回执。

正式 Main 使用与构建产物 SHA-256 一致的 Equinox launcher，回环 HTTPS 404。ARM64 定向 77 项通过、2 项跳过。新夹具正常停放。Core 9f8a090a35 只修正回归测试。后续 dpkg 控制信息替换等中断、跨 boot、其余 Core/OSGi、typed brokers 和六组件矩阵继续内部待办。原三现场、个人文件和 7fd 的 41 输入/16 回执保持。12 父项 0/12，external deferred 仅原三项。见 [实际检查点](actual-core-dpkg-payload-checkpoint.json)。

## 2026-11-20 继续实施 — Core 已发布副本及旧树移出后恢复

Core 4803d29dde 验证已发布副本的 HMAC、Root、boot、原围栏、源树与链接、preinst 指纹及两边版本。确认 Main 停止后，将旧物理运行树整体原子移入私有副本目录。解包前再次进入原 preinst 时，验证并接回同一树，再运行原 provider 和维护准入。已进入 configure 的围栏、外来源树、其他包、其他 boot 和无原记录的旧副本继续拒绝。包安装阶段按已配对脚本位置选择新物理目录，夹具同前缀的相邻目录保持原文件和元数据。

Debian 13 ARM64 用 JDK 21 从 Git 构建两代 Core。在同一实际 dpkg 升级中，先中断于副本发布后、旧树移出前，再中断于旧树移出完成后、dpkg 解包前。两次中断后 dpkg 都保留旧包 installed。正式副本的 inode、四份数据、原 HMAC 记录及围栏精确保持。旧树移出后，旧 prerm 因缺原 broker 代码拒绝，dpkg 切换到新包的 failed-upgrade 路径。配对 preinst 接回旧树，经正常前置检查后继续。全程只生成一次正式副本，最终解包配置成功，18 份 configure 记录通过核验。四类恢复数据、原 AES 和旧维护历史保持，仅新增原编号维护回执。

正式 Main 在 incoming 物理目录运行，回环 HTTPS 探针有实际响应。ARM64 Linux 定向 76 项通过、2 项跳过。新夹具正常停放。dpkg 已开始写入新载荷后的中断、跨 boot、其余 Core/OSGi、typed brokers 和完整六组件生命周期矩阵继续内部待办。父项 0/12，external deferred 仍仅原三项。原三现场、个人文件和 7fd 的 41 输入/16 回执保持。见 [实际检查点](actual-core-preinst-published-checkpoint.json)。

## 2026-11-20 继续实施 — Core preinst 旧树副本发布前中断恢复

Core 4f71bda2b3 将旧数据复制到私有目录。暂存记录绑定原维护围栏、Root 和旧目录身份、incoming preinst 指纹与两侧版本。原子发布 .kura-preserve 前须全部复制成功并同步。再次 unpack 只清理与同一 Root、源目录、包和围栏匹配的未发布暂存。已存在的正式恢复副本及历史保留副本仍拒绝覆盖。

在新隔离 Debian 13 ARM64 Root 从 Git 用 JDK 21 构建并实装两代 Core。data 源文件共 3,400,000 字节，真实 dpkg 的 preinst 只写出 1 MiB 前缀时中断。正式恢复目录未出现，dpkg 保留旧包 installed。原 user/data/packages/log 四份文件的内容、inode 和所测元数据，原 AES 凭据、旧维护历史及原围栏保持。沿同一 Root、boot、原包和原围栏继续 unpack。仅弃用有原 HMAC 记录的未发布暂存，从完整旧树生成全量副本，再原子发布。随后标准 configure 成功，四份文件的内容、属主、权限及时间戳复核一致，18 份 configure 记录通过 HMAC 核验，旧历史保持，仅新增同编号维护回执。ARM64 Linux 定向 65 项通过，夹具 Main 全程禁用且未启动，最终正常停放。

正式副本已发布后的中断、跨 boot、其余 Core/OSGi、typed brokers 和完整六组件生命周期矩阵继续内部待办。12 父项 0/12，external deferred 仍仅原三项。原三现场、25 份个人文件和 7fd 的 41 输入/16 回执保持。见 [实际检查点](actual-core-preinst-capture-checkpoint.json)。

## 2026-11-20 继续实施 — PREPARED 中途写入 sibling 与安装顺序恢复

Core 63b2091e35 将缺失 sibling 的回拷改为按原维护围栏暂存，写完并同步后在同一文件系统原子发布目录，保留已经由 dpkg 解包的目录。安装顺序记录回拷失败会保留 PREPARED 和原恢复副本。首次实装在 GWT JAR 实际写出 1 MiB 后中断。续接时 generation-reader 扫到私有区中的半截 JAR 并拒绝。该现场保持半配置，原副本和编号保留。Core 33a3cfef85 把暂存移出 reader 扫描范围，配对规则保持。

Debian 13 ARM64 用 JDK 21 从 Git 构建两代 Core 与 GWT。修正包在新隔离 Root 从实装旧包升级。第一次在实际 GWT JAR 只写出 1 MiB 时中断，正式 sibling 目录仍缺。第二次沿相同 Root、boot 和维护围栏恢复完整目录，安装顺序文件仅写出 4 字节时 dpkg 返回失败，源数据和原阶段回执保持。第三次恢复完整安装顺序文件，已发布 sibling 的 inode 保持，五个安装步骤均未重新执行。17 份原阶段证据精确保持，新增 READY 后的 18 份记录全部通过 HMAC 核验，旧维护历史与原 AES 凭据保持。原副本在 READY 后退休，新增一份同编号维护回执。

合法 Main 启动后经 HTTPS 读取已恢复的 GWT 登录入口。ARM64 Linux 定向 54 项通过，macOS 53 项通过、1 项 Linux 原子重命名用例跳过。两个隔离现场均正常停放。跨 boot、其他回拷路径、完整 Core/OSGi、其余 typed brokers 及六组件全生命周期矩阵仍为内部待办。原三现场和 7fd 的 41 输入/16 回执保持，旧 UNKNOWN 未重发。父项 0/12，external deferred 仅原三项。见 [实际检查点](actual-core-prepared-torn-copy-checkpoint.json)。

## 2026-11-20 继续实施 — 正式 Main 改密成功后立即停机

Debian 13 ARM64 从当前 Git 和 JDK 21 构建旧 Core 2a74ac1c38、修复版 99024da7fb 和 GWT 08712fb。旧包的 GWT 普通改密实际返回成功，Main 在 1.565 秒内正常停止。新密码在新 Main 被拒绝，原密码仍可登录。Felix 角色事件原先只排入默认五秒延迟的快照任务，HTTP 可以提前返回。

修复版由 OSGi 角色存储在返回成功前提交已有配置快照。延后事件跳过同一已提交配置，快照结果未决时停止后续写入，等待重新加载角色库。沿同一 Root 和 boot 实际 dpkg 升级，GWT、旧快照与 AES 密钥内容和所测元数据保持。新的一次 GWT 普通改密返回成功至 Main 正常停止为 1.584 秒。重启后新密码可登录、原密码被拒绝，只有一份新快照。

另一独立新装 Root 实际完成首次强制改密。原快照保留，新快照清除强制标记。正常停止并重启后新密码可登录，初始密码被拒绝。浏览器探针漏采首次改密模块的 RPC 回执，未测量该分支收到回执后立即停机的时间，原改密未再派发。三个改动相关模块共 257 项测试通过。两个隔离 Main 均禁用并正常停放。

此前原安装步骤核定与 PREPARED 回拷的同 Root、原围栏证据继续沿用。完整 Core/OSGi、其余 typed brokers、完整六组件/provider/launcher/安装升级移除 purge/中断恢复矩阵和全部 12 父项仍为原范围。闭环 0/12，external deferred 仅原三项。原 7fd 禁用且停止，保留 41 输入/16 回执。见 [实际检查点](actual-native-identity-persistence-checkpoint.json)。

## 2026-11-20 继续实施 — 正式包 Operation 12 丢回执与原编号核定

沿上轮 Debian ARM64 隔离 Root 重新启动已装的 Core、Networking、GWT、Agent、console 和原 PostgreSQL。保持原注册、凭据及上轮成功任务。对 stock 文件日志 provider 的新配置只派发一次。故障注入在 Agent 持久 claim 后持有 SQLite 写锁，注入器没有执行数据写入。正式 Java Main 按原编号发布回执时，Agent 的执行记录仍是 RUNNING，随后对该 Agent 进程发 SIGKILL。中心真实进入 UNKNOWN，Main 的 PID、启动时钟和调用代次保持。

故障夹具把新 Java 回执暂存在同一目录。新 Agent 启动前撤回配置写权限。原证书和代次的 mTLS 重连后，中心对原编号取得两次核定租约。回执缺位期间，中心与 Agent 均保留 UNKNOWN，SQLite 没有核定记录。将原文件移回原名后，原 inode、内容及 SHA-256 对齐。只读核定令同一任务进入 SUCCEEDED，并绑定原 PID、revision、参数哈希和 Java 回执哈希。SQLite 原加密计划保持，核定仅一条，PostgreSQL 输入和结果仍为密文封装。原编号只有一次 RUNNING，审计依次记接受、UNKNOWN、成功、配置回执核定。

新任务的异步 provider 健康及其他 provider/launcher 的跨中断覆盖仍需单独验证。隔离服务已禁用并正常停放。18 仓、原三现场、个人文件和 7fd 的 41 输入/16 回执复核保持。旧 UNKNOWN 未重发、已验场景未重放。完整 Core/OSGi、其余 typed brokers、完整六组件矩阵和 12 父项继续实施。闭环 0/12，external deferred 仅原三项。见 [实际检查点](actual-native-configuration-unknown-outcome-checkpoint.json)。

## 2026-11-20 继续实施 — 正式包的远程配置授权、真实提交及原回执

Agent 03b2b80 使用与原初始化绑定的 Root 配置授权。非 Root 进程核验原数据库、原密钥、初始化和 Kura peer，仍拒绝环境注入的写入开关。Networking 82dc2cd 从受保护文件读取 Java PID 名单，通过正式 SystemService 定位回执目录。缺少可定位的存储时，带编号的请求在调用 Core 前被拒绝。Java 同步落盘并按原编号创建回执。

从当前 Git 构建 Core、Networking、GWT、Agent、console 和安装器。Debian 13 ARM64 真实 dpkg 在首轮发现缺少平台依赖，补齐后只配置原 unpacked 包。首个 Agent 候选仅通过 Root 预检，非 Root 运行门禁拒绝写入开关，当时数据库零任务。保留失败授权原文件，沿同一 Root、boot、原注册和加密状态按正式 source-update 流程装入修正候选。前两次准备在目录与包文件权限预检中拒绝，原 UUID 未发布，经合规暂存后首次获准发布。原注册、初始化、SQLite 与凭据指纹保持。

新 Root 授权启用后，实际 mTLS 中心在 Java PID 名单缺失时返回 422，数据库零任务。加名单并启用正式 Main 后，Agent 进程、认证连接、证书及绑定代次保持，中心开始报告可写。名单外任务在 Java 拒绝为 FORBIDDEN，未产生 Java 回执。名单内对 filesystem-kura-log 的 Operation 12 只派发一次，Java 原编号回执、Agent 加密执行及 PostgreSQL 密封任务一致。Main 再次启动后，只读查回原回执与新的 provider 配置值。该回执证明 Core 接受提交，异步业务健康仍需单独核验。

新现场用实际 GWT 完成注册。换版后 GWT 登录复验拒绝原密码，远程开关的两次操作经正式本地 Root UDS 执行，原权限检查保持。三台隔离容器已正常停放，服务禁用，现场数据保留。Java bridge 165 项通过，Agent ARM64 Rust 身份合同 17 项通过，Agent Debian 包合同 315 项中 2 项跳过、0 失败。完整正向交付仍需覆盖其他 provider、字段、launcher 和中断，原 UNKNOWN 持久核定继续内部待办。

原三现场和 7fd 的 41 输入/16 回执保持。完整 Core/OSGi、其余 typed brokers、完整六组件及全部 12 父项维持原范围。闭环 0/12，external deferred 仅原三项。见 [实际检查点](actual-native-remote-configuration-write-checkpoint.json)。

## 2026-11-20 继续实施 — 认证心跳中的远程配置写入能力

Agent 25e295a 仅在本地 opt-in 且当前注册的 Java bridge 宣告 update 时报告写就绪。console 043e83d 在认证 Hello 协商后，通过有序心跳更新原连接的配置写能力。读取能力、证书与绑定代次、Java PID allowlist、实时派发门禁及 UNKNOWN 合同保持。没有协商标记的旧 agent 保留原 Hello 静态行为。

真实 mTLS 与独立 PostgreSQL 验证首心跳前隐藏、bridge 不可用时隐藏、同连接启用及撤回、重复序号拒绝、其他 capability 保留及旧 agent 合同。撤回后正式 HTTPS API 返回 422，数据库零任务，实际测试派发零次配置写入。Agent 740053d 另以真实 Unix socket 及原 peer 身份检查测试只读与写方法注册、脱离及重新注册。PostgreSQL 已正常停放。

Agent 首次 ARM64 Linux 全量遇到 1 个导入防火墙历史用例失败，原 Agent/console Git 配对独立复现。用例的临时 Root 在通用写入口先被正式围栏拒绝。4d7348d 在同一测试分别核对原围栏拒绝与孤立计划的 OUTCOME_UNKNOWN，保持零 backend 调用及精确原文件。修正仅涉及测试。协议 24 项、ARM64 Linux Agent 798 项和 console 115 项通过。macOS Agent 编译触及未改动的 Linux peer_pid 源码边界。macOS console 首次默认套件 1 个维护用例失败，前后版本单项复验和 Linux 套件该项通过。首个离线 Linux 构建在测试前因 Rustup 组件探测失败，显式采用镜像内已装 Rust 1.95.0 后运行。

从 Git 的 console 代码提交新打包协议 crate，核对归档 Git 提交及 SHA-256，再生成当前 Agent 自包含源码并逐文件验证 manifest。ARM64 Linux 容器只挂载只读发布源码和依赖缓存，离线通过实际 Agent 二进制目标的 cargo check。正式 deb 和实际正向配置写入仍待验。

正式包 Java 授权、真实业务写入及已核定结果交付仍待验。原三现场、7fd 的 41 输入/16 回执和旧 UNKNOWN 保持。完整 provider/launcher、其余 typed brokers、完整六组件矩阵及 12 父项继续内部待办。闭环 0/12，external deferred 仅原三项。见 [实际检查点](actual-configuration-write-readiness-checkpoint.json)。

## 2026-11-20 继续实施 — Debian 正式 Main 配置事务、真实 provider 及重启回执

Debian 13 ARM64 从 Git 和 JDK 21 构建实包。旧 981d71c393 的合法 Main 在 Core 配置准入拒绝第一次尝试。原编号只出现 request、rejected，原因 UNSUPPORTED；无 dispatch、intent、complete，独立密钥库未创建。文件日志 provider 已实现 ConfigurableComponent，但 SCR 未发布该接口。Core 2a74ac1c38 补齐正式注册，原准入和 Root 配对规则保持。采集区分正式插件目录和冷恢复目录的同名配置 JAR。

标准 dpkg 沿同一 Root 升级。两份旧拒绝记录的内容和可保留属性、启动时加密后形成的原快照、原 AES 凭据及 Root 身份保持。原拒绝编号保留，未重发。已装正式 Main 一次提交新计划，更新文件日志 provider 并创建一个独立空 PKCS12。实际日志监听收到新文件事件，实际 keystore provider 打开文件，配置与加密快照均读回合成 Password。原编号的四份记录及加密快照均未包含该合成明文。

显式停止再启动原 systemd Main 后，PID 出生时间与 invocation 改变。只读查回同一 CORE_COMMITTED 和原 REJECTED。新 Main 仍收到相同 provider 的新日志事件并打开原密钥库；回执四份、加密快照及密钥库文件指纹精确。Main 维持 NNP1，两个 Main 都未持有 SYS_TIME 或 SYS_BOOT。现场禁用、正常停放，专用探针退出自动加载。

远程授权和交付、其他 provider/launcher、其余 typed brokers、完整六组件发行与生命周期和全部 12 父项维持原范围。原 7fd 禁用、正常停止且保留 41 输入/16 回执。最终 0/12，external deferred 仅原三项。见 [实际检查点](actual-native-core-configuration-plan-checkpoint.json)。

## 2026-11-20 继续实施 — 实际 Equinox 标识化配置事务与回执

Core 3d84351215 加入真实 Equinox 联合回归。由正式 ConfigurationRevisionService 一次提交单例更新和一个 factory 实例创建，组件和加密快照均读回原 Password 类型及合成值。停用实际配置 bundle 后回执 DS 撤下，重启原 bundle 后只读查询原编号得到相同 CORE_COMMITTED、创建及更新范围。未重新提交，回执的 businessHealthVerified 保持 false。

JDK 21 和 Maven 3.10.1 在独立 Git 检出构建。新用例单次通过。另有 64 项真实 Equinox 用例通过，两个系统服务用例因夹具缺少 RebootBrokerClient 实际要求的 Gson 解析失败。Core 981d71c393 补齐同发行包版本的 2.11.0，并核对两个 package wire，两个已失败用例复验通过。三次合计 67 个不同 Equinox 用例均有成功证据。旧 pin 2603adefae 的标准 Maven 依赖范围结果为 BUILD FAILURE，已报告 1206 项、0 失败、2 错误、2 跳过。两个提交仅修改测试及夹具依赖，生产包和原现场保持。统计范围和回执见 [检查点](actual-core-osgi-configuration-plan-receipt-checkpoint.json)。

Debian 实际 Main 的该配置业务、其他 provider/launcher、远程授权和异步业务结果仍待验。其余 typed brokers、完整六组件安装升级移除 purge/中断和 12 父项维持原范围。原 7fd 禁用、正常停止且保留 41 输入/16 回执。父项最终 0/12，external deferred 仅原三项。

## 2026-11-20 继续实施 — Core 已派发步骤核定与 PREPARED 部分回拷恢复

在历史原容器保持 stopped 的情况下只读核对八份原阶段文件、围栏以及 dpkg 半配置状态。此前实际 HTTPS keytool 已派发，但无可信成功退出证据或完成回执，保持 UNKNOWN。原现场未启动，原号及所有原证据保留。

Core 2603adefae 在原安装子进程成功退出并同步之后，原子落盘同 Root/围栏/包版本/脚本/恢复副本绑定的 HMAC 成功证据。后续 configure 仅凭精确证据为原步骤补齐完成回执。结果未决的步骤继续拒绝再次执行。原意图、成功证据、完成回执和 PREPARED/READY 标记均原子发布；READY 发布前同步回拷数据。73 项相关包合同通过。

Debian 13 ARM64 用 JDK 21 从 Git 顺序构建旧版与候选。真实 dpkg 第一次在 layout 成功证据写入后、完成回执写入前中断。原围栏第二次 configure 补齐 layout 回执，同次实测只派发 brokers、runtime、HTTPS 和 ownership，layout 未重新执行。完成 PREPARED 后 user 树已回拷，在 data 树实际 cp 进程执行正文前中断。此时另外三棵树的观察文件未出现，原恢复副本及原 AES 凭据保持，实际状态为 half-configured。

最终沿同一 Root 和原围栏 configure，四棵树的观察文件内容、属主、组、模式和时间戳与升级前一致。原暂存副本在 READY 后按原配对退休，18 份 HMAC 阶段记录通过验证，旧包历史保持，新增唯一一份原维护回执。Main 一直禁用且未启动，新现场正常停放。

无成功证据的旧步骤、单文件内的部分写入、跨 boot 与其余发行中断点继续内部待办。完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断及全部 12 父项维持原范围。闭环 0/12，external deferred 仅原三项，原 7fd 保持禁用、正常停止和 41 输入/16 回执。见 [检查点](actual-core-postinst-issued-and-copy-recovery-checkpoint.json)。

## 2026-11-20 继续实施 — Core postinst 持久阶段中断与原围栏恢复

Core 8e60c9f901 先在围栏目录的同级私有暂存位置落盘完整 HMAC 意图，再原子发布原围栏目录并同步父目录。中断发生在发布之前时，正式目录仍缺失，可沿原围栏开始；当正式目录已存在但原意图缺失，继续拒绝并保留现场。两个新增用例和其余相关合同、保留布局和维护测试合计 72 项通过。macOS 全量发现与上版产生相同平台及夹具诊断；显式使用实际构建 JAR 的 generation 测试仍有 22 项与上版相同的夹具设置错误。

Debian 13 ARM64 从 Git/JDK 21 构建旧版与候选。同秒构建候选在 Debian 版本预检被拦下，派发为零；另行构建发行包后从已经安装的同一现场换包。真实 dpkg 沿同一 Root 三次在持久边界后的下一个处理进程进入正文前中断，分别位于原意图发布后、layout 和 brokers 完成后、ready 写入且四类数据已恢复后。每次实际 postinst 都由 SIGKILL 终止，dpkg 实测为 half-configured。中间续接仅执行尚无回执的阶段。

原围栏最终配置进入 installed。保留原 AES 凭据及旧包历史，形成当前围栏下唯一新维护回执。13 份 HMAC 配置记录和四类数据的原指纹在最终配置后相同，原暂存副本按原 inode 退休，Main 持续禁用且未启动。沿最后持久阶段的配置续接没有重复执行已完成安装步骤或重拷四份实际观测文件。

步骤已派发且缺完成回执的核定、PREPARED 数据回拷中断、其他写入和跨 boot 边界继续内部待办。完整 Core/OSGi、其余 typed brokers、完整六组件/provider/launcher/安装升级移除 purge/中断矩阵及 12 父项均保留，仍 0/12，external deferred 仅原三项。原 7fd 保持禁用、正常停止及 41 输入/16 回执。见 [检查点](actual-core-postinst-durable-recovery-checkpoint.json)。

## 2026-11-20 继续实施 — 普通命令目录授权、活动换版与 postinst 中断恢复

Core 88376a62d9 在正式 Main 启动命令客户端前解析规范工作路径，客户端核对实际 cwd。worker 在自己的挂载命名空间打开可遍历目录并核对原 inode；对私有目录，只在已配对 Core 的五类可写数据目录继承原描述符。实际 OSGi 验证普通路径和 Kura 私有数据的相对访问。站点私有目录及从 Kura 数据树指向它的链接均拒绝，两个请求零 stdout，worker 留下明确的目录拒绝事件。

Debian 13 ARM64 从 Git/JDK 21 构建两代 Core。旧 19d2926fd0 Main 及忽略 SIGTERM 的普通命令和子进程仍运行时，实际 dpkg --unpack 换版。Core 预安装脚本暂存数据后，从实际暂存位置读回停机回调，确认原 cgroup 两进程均在回调前退出，AES 凭据保留。初始候选与旧包同分钟，Debian 版本预检查拒绝，派发为零。Core 快照版本改用秒级时间戳并重建，沿原现场执行一次换版。新版本进入 unpacked，Main 和 socket 已停止。 [Debian dpkg 状态](https://manpages.debian.org/trixie/dpkg/dpkg.1.en.html)

同一 Root 执行实际 configure，隔离追踪器只在确认正式 postinst 指纹和参数后的 PTRACE_EVENT_EXEC 处中断该脚本。dpkg exit 1，实际 half-configured，脚本正文尚未执行。原 AES 凭据、维护记录与已安装 worker 单元保持。沿原软件包状态配置一次进入 installed，Main 保持停止；之后显式启动，新的合法 Main 实际完成四项工作目录验证，再正常停机、禁用并停放。 [Linux exec 追踪事件](https://man7.org/linux/man-pages/man2/ptrace.2.html)

postinst 已执行写入后的其他中断点、其他 launcher/命令账号及 provider、完整 Core/OSGi、其余 typed brokers 与六组件生命周期矩阵继续为内部待办。冻结 12 父项 0/12，external deferred 仅原三项；原 7fd 禁用且停止，保留 41 输入/16 回执。见 [检查点](actual-core-command-active-upgrade-checkpoint.json)。

## 2026-11-20 继续实施 — 普通命令 worker 的停机顺序与实际包生命周期

Core 19d2926fd0 在正式命令 worker 单元增加 After=kura.service。systemd 在停机时逆序清理，Main 的 ExecStop 和 OSGi 退出开始前，先停止已接受的命令 cgroup。工作进程仍为普通账号、零 capabilities、NNP 1，沿用原包和 Root 配对。 [systemd 顺序](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html) [cgroup 停止](https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html)

从 Git 和 JDK 21 构建 Debian 13 ARM64 Core-only 实包。实际 dpkg 解包一次，停在 unpacked 后正常停止容器。沿同一容器恢复，软件包、worker/socket 单元、AES 凭据和预配置维护记录保持，再实际 configure 一次。初次采集误以为凭据在 configure 才创建，实包确认 preinst 已建立，沿原结果只读继续。configure 完成时 Main 仍停止，命令 socket 尚未创建。

正式 Main 通过 OSGi 启动一个忽略 SIGTERM 的普通命令及子进程。活动状态下执行 dpkg remove，原 cgroup 在 OSGi 的 stop 回调前已清空，回调保留两进程均已退出的记录。采集未取得针对该实例的具体信号记录，沿原 remove 回执只读核对后继续。无关的同 UID 服务保持原 PID、启动计数及 invocation。移除正常保留数据副本和 AES 凭据，撤下 socket、unit 和 worker。实际 purge 删除保留的运行时副本，原 AES 凭据及独立服务保持，现场正常停放。两阶段间中断试验覆盖 unpacked 状态，单步中的中断仍为内部待办。

完整 Core/OSGi、活动命令换版与其他中断点、其他 provider/launcher、其余 typed brokers 及六组件矩阵仍为内部待办。冻结 12 父项 0/12，external deferred 仅原三项，原 7fd 禁用且停止，保留 41 输入/16 回执。见 [检查点](actual-core-command-worker-lifecycle-checkpoint.json)。

## 2026-11-20 继续实施 — 正式 Main 启用 NoNewPrivileges，普通命令仍由独立账号执行

Core ed6db4f0eb 让已配对的正式 Main 通过 socket worker 运行普通命令。Main 保留 kurad，worker 使用 kura、零 capabilities 与 NoNewPrivileges=1。kernel pidfd、有效 Main、原 cgroup、直属客户端及 package cohort 继续配对。worker 从经核定进程读取固定启动参数，使用 SCM_RIGHTS 接收标准流，仅接收方向正确的管道或 /dev/null，以及已打开的工作目录。可遍历路径在 worker 的挂载命名空间重新打开并核对 inode；私有路径继续使用原目录描述符处理相对路径。Main 默认启用 NoNewPrivileges，并从 bounding 集合移除 CAP_SETUID、CAP_SETGID。 [systemd socket](https://www.freedesktop.org/software/systemd/man/latest/systemd.socket.html) [Unix 描述符传输](https://man7.org/linux/man-pages/man7/unix.7.html)

Debian 13 ARM64 在同一隔离 Root 从 833fc21c35 正常停机后实际升级，并实装当前 Networking。原 AES 凭据指纹和元数据保持。PID 1 的 NNP 为 0，实际 Main 为 1，五类 capability 掩码仅减少原 bounding 的两个身份位。正式 OSGi 验证独立账号下的工作目录、环境变量与字面量 argv，六个二进制字节、独立 stderr、状态码 23、显式 shell、异步命令和 SIGTERM、超时回收。外部同 UID 客户端被拒且零 stdout。Main 正常停机，socket 撤下，夹具已禁用并停放。Linux 描述符合同 7 项、Networking Maven 2236 项通过。初始夹具因 worker 无法读取受保护的客户端副本而在派发前拒绝，已保留。最终包从同一已配对的 /usr/libexec 文件启动，不改变原目录权限。

其余 Main capability、其余 typed brokers、不同 launcher、站点命令账号和 provider、私有目录下依赖绝对 getcwd 的调用、历史及完整 Core/OSGi、六组件生命周期矩阵继续内部待办。冻结 12 父项 0/12、external deferred 仅原三项。原 7fd 禁用且停止，保留 41 输入/16 回执。见 [检查点](actual-core-main-command-executor-checkpoint.json)。

## 2026-11-20 继续实施 — Main 撤下 CAP_KILL

Core 833fc21c35 从正式 systemd Main 的 ambient、bounding 集合撤下 CAP_KILL。Kernel 保留同 UID 进程的信号能力，实际系统服务继续由各专用 broker 与 systemd 管理。既有 Main 停机使用已配对的同 UID pidfd 并等待 OSGi 退出。 [Linux 信号权限](https://man7.org/linux/man-pages/man2/kill.2.html) [systemd 停机与 cgroup](https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html)

以 JDK 21 从 Git 构建两代 Core 和当前 Networking，Debian 13 ARM64 同一隔离 Root 先实装旧 Core 3ea096ae52，核对实际 CAP_KILL 并正常停止，随后实际 dpkg 升级及安装配对 Networking。升级前后的已有 AES 凭据字节、inode、UID/GID、权限、链接数、长度及 mtime 保持。PID 1 仍持 CAP_KILL，实际 Equinox Main 的五类 capability 掩码均仅少该位，ambient 共 5 项、bounding 共 7 项。上述 5/7 是单元声明。容器 PID 1 的 bounding 不含 CAP_DAC_READ_SEARCH，JVM 实测为 4/6。四个 actor 的包内 Main unit 指纹与实际安装字节相符。

同一实际 Main 的两个已装 OSGi executor 分别启动并以 SIGTERM 回收 kurad、kura 子进程，退出码均为 143。对独立 Root 测试进程的 signal 0 返回 EPERM，原进程及 invocation 保持。最终 OSGi 停机回调和正式 ExecStop 均完成，Main 禁用，夹具正常停放。Networking Maven 2236 项通过。

首个夹具继承容器的 NoNewPrivileges=1，同 UID 终止与跨 UID 拒绝通过，跨账号普通命令仍在 su 设置附加组时被拒绝。另一隔离 Root 使用正式发行的默认 NoNewPrivileges=0，完成上述两个 executor 的验证。两处均正常停放。 [Linux NoNewPrivileges](https://docs.kernel.org/userspace-api/no_new_privs.html)

其余 Main 权限及 NNP、其他 provider/launcher 与运行模式、完整 Core/OSGi、历史边界、其余 typed brokers 和完整六组件生命周期仍内部待办。父项 0/12，external deferred 仅原三项，原 7fd 禁用且停止，保留 41 输入/16 回执。见 [检查点](actual-core-main-cap-kill-checkpoint.json)。

## 2026-11-20 继续实施 — IPv6 LAN 经 systemd-resolved 分流及中断恢复

从当前 Git 用 JDK 21 构建 Core 3ea096ae52 与 Networking 846d250，实装隔离 Debian 13 ARM64。使用 Debian 正式 systemd-resolved 257.13 包。基础镜像的 policy-rc.d 拒绝安装期自动启服，核对初始 inactive 后依原厂 systemd 单元启动一次。NetworkManager 1.52.1 将两个实际活动接口的域和服务器交给 resolved。首次配置漏列两条 WAN，现行全量清单行为停用设备并删除夹具 profile，原现场和两份回执已留存。第二个隔离 Root 显式声明两条 WAN 的 IPv4 和 IPv6 均为 Unmanaged，交由 NetworkManager 管理。合法 Main 内由正式 OSGi ConfigurationService 提交静态 IPv6 LAN，正式 DNS provider 通过同 Root typed BIND broker 只监听获准 LAN，唯一转发器为 127.0.0.53。 [NetworkManager DNS 配置](https://networkmanager.dev/docs/api/1.52.0/NetworkManager.conf.html) [systemd-resolved 路由规则](https://www.freedesktop.org/software/systemd/man/latest/systemd-resolved.service.html) [Debian ARM64 包](https://packages.debian.org/trixie/arm64/systemd-resolved/download)

独立 IPv6 LAN 客户端经 TCP 和 UDP 共完成六次真实查询。企业域走企业链路，默认域走第二条链路。企业解析器切换后，默认解析保持。单独停止 resolved 时，企业查询未到达任一上游。跨一个普通监视周期，BIND 配置、进程和 Root 台账保持。按原厂单元恢复 resolved 后，NetworkManager 自动重新发布分流配置，两个域恢复。合法 Main 与 NetworkManager 的实际 invocation 保持；原 Root 共两组意图、结果和送达记录，均已复核。首次端到端查询已收到正确答案，夹具最初误设每次只能对应一个上游数据报。两份上游报文到达同一预期链路，读取已有证明后接续其余查询。夹具禁用 Main 并正常停放。Networking Maven 2236 项通过。

自动公布 IPv6 本地 RDNSS 与安全撤回、实际 PPP、完整网络/接管、其余 typed brokers、完整 Core/OSGi 和六组件发行矩阵仍为内部待办。12 父项 0/12，external deferred 仍仅原三项，原 7fd 禁用且停止，保留 41 输入/16 回执。见 [检查点](actual-core-nm-systemd-resolved-checkpoint.json)。

## 2026-11-20 继续实施 — LAN DNS 代理排除自身作为转发器

Networking 846d250 在已配对的双栈路径排除网关上由本次 BIND LAN 策略监听的地址。网段内其他主机仍可作上游，已配对的系统 loopback stub 继续遵循原分流策略。所有代理配置仍由既有同 Root 的 BIND broker 接受和确认。

隔离 Debian 13 ARM64 实装 Core 3ea096ae52 和 Networking。合法 Main 中实际 OSGi 监视器观察 NetworkManager 加入本地及 WAN 两个解析器，BIND 配置、进程和 Root 台账取样保持。独立 SLAAC 客户端查询取得 WAN 上游答案。NetworkManager 只保留本地解析器后，委派前缀与活跃连接仍在，BIND 停用并交付同 Root 回执。共 3 组意图、结果和送达记录。夹具最初误判 WAN 只能有 DHCPv6 单地址，实际仍有 SLAAC 地址。原回执已在同 Root 只读复核，随后正常停放。Networking Maven 2236 项通过。

另一隔离网络抓到 NetworkManager 1.52.1 的实际 RA。临时指定共享接口的 DNS 后，RDNSS 从上游地址换为 LAN 本地地址，有效期 900 秒。撤销后下一份 RA 恢复上游，未携带本地地址的零时限撤回。自动公布与安全撤回、完整分流/防火墙/接管及其余 typed brokers、完整 Core/OSGi 和六组件仍为内部待办。父项 0/12，external deferred 仅原三项。原 7fd 停止且保留 41 输入/16 回执。 [NetworkManager 1.52.1 RA 发送源码](https://raw.githubusercontent.com/NetworkManager/NetworkManager/1.52.1/src/core/ndisc/nm-lndp-ndisc.c) [检查点](actual-core-nm-dns-loop-checkpoint.json)。

## 2026-11-20 继续实施 — NetworkManager 委派前缀驱动 LAN DNS

Networking f9a0c3c 支持明确选择 `netIPv6MethodShared` 的 IPv6 LAN。开启该 LAN 的 DNS 代理后，只使用实际应用的 NetworkManager shared 连接和内核中仍 preferred 的地址交集，排除临时、tentative、DAD 失败或已 deprecated 的地址。委派前缀规范化后比较，同前缀忽略续租期限变化，失败观测保留已提交状态。正式 Main 仍经只接受既定 Root 配对的 typed BIND broker 写入。 [NetworkManager 1.52.1 委派处理](https://raw.githubusercontent.com/NetworkManager/NetworkManager/1.52.1/src/core/devices/nm-device.c)

隔离 Debian 13 ARM64 实装 Core 3ea096ae52 和 Networking。正式 Main 一次提交共享 LAN 与 WAN 配置。独立上游以真实 DHCPv6 和 RA 报文提供前缀，实际 NetworkManager 将 LAN 由 fd60:10::/64 改为 fd60:20::/64。独立 LAN 客户端从实际 RA 获取地址，并在两个前缀下分别获得 BIND 转发的 AAAA 响应。捕获了同前缀续租，配置、进程和账本取样一致。随后撤回委派并确认 BIND 停用，原 WAN DNS 保留。共 4 组原 Root 配对的意图、结果和送达记录。Networking Maven 2235 项通过。

夹具默认只读 sysctl 导致首次 shared 激活失败。只在该隔离夹具及 NetworkManager 的私有挂载命名空间放通 IPv6 子树，随后由实际 NetworkManager 启用已有配置。Main 和 Root 历史沿用。客户端仅放通测试地址的 UDP 53，输入默认策略保持。自动公布本地代理地址、完整转发/防火墙/接管矩阵、其余 typed brokers 与六组件仍为内部待办。外部延后仍仅原三项，原 7fd 停止且 41 输入/16 回执。父项仍 0/12。见 [检查点](actual-core-nm-delegated-dns-checkpoint.json)。

## 2026-11-20 继续实施 — 保留 IPv6 链路本地上游的 zone

Networking 9509d5a 在有效解析器观测中保留 IPv6 链路本地地址的接口名与内核索引。Core 3ea096ae52 在已配对的 BIND broker 中增加 typed `enable-lan-scoped`。Root 在准备、准入和应用前后核对接口索引，发布精确索引的 BIND 配置；同名链路重新创建时，配置模型根据索引改变。旧类型和 Root 账本规则保持。 [RFC 4007](https://datatracker.ietf.org/doc/html/rfc4007)

Debian 13 ARM64 实装 Core 和 Networking，由正常 Main 内的 ConfigurationService 与生产监视器处理配置。两个独立 WAN 命名空间使用相同的 `fe80::53`，LAN 第三个命名空间的实包只到达 NetworkManager 选中的上游，源地址核对为相应链路本地地址。替换第二条链路后，解析器文件内容保持，新内核索引经新配对回执发布，第三个实包到达新接口的上游。随后取消上游，BIND 按原 Root 配置停用。共保留 5 组意图、结果及送达记录。Maven Networking 2231 项、Linux Root BIND 20 项通过。夹具仅为单个测试客户端放通 UDP 53，输入默认策略保持。

首个配置发布到链路本地地址就绪有短暂窗口，路由观测曾显示同一 WAN 的全局源地址。待实际链路本地源地址就绪后才发出首次验证查询。重插时前台 nmcli 报告中断，原连接随后由实际 NetworkManager 恢复，未重复重插或激活。无 zone 的 IPv6 源地址选择、动态前缀、DHCPv6/RA、systemd-resolved、实际 PPP、其余 typed brokers 及六组件矩阵仍为内部待办。外部延后仍仅原三项。原 7fd 停止，41 输入/16 回执。12 父项 0/12。见 [检查点](actual-core-nm-scoped-dns-checkpoint.json)。

## 2026-11-20 继续实施 — 静态 IPv6 LAN DNS 与双栈转发

Core 948bf00af8 为已配对的 typed BIND broker 增加双栈配置。IPv4/IPv6 各自只监听批准的 LAN 前缀，上游传输地址族独立于客户端。原 Root、旧请求及历史发布匹配规则继续生效。Networking 825d5dc 新增默认关闭的 `net.interface.<接口>.config.ip6.dnsProxy.enabled`，仅适用于显式静态 IPv6 LAN。发布使用系统有效解析器，保留已支持的本地 stub 选择；IPv6 上游需要路由可达的无 scope 地址。 [BIND 配置参考](https://bind9.readthedocs.io/en/v9.20.24/reference.html)

隔离 Debian 13 ARM64 实装 Core 与 Networking，经正常 Main 的已注册配置服务验证仅 IPv6。随后沿同一账本升级 Networking，修复可选 DNS provider 的晚绑定，并让已配对的双栈配置避开旧 IPv4 解析器。取走并恢复实际 DNS DS 组件时，网络配置服务保持同一注册 ID。provider 缺席期间完成 IPv4 网络配置，BIND 文件及账本保持，恢复 provider 后由监视器发布双栈，再撤回 IPv6 监听。独立网络命名空间共五次取得 IPv6 上游的 AAAA 答案。保留三次启动禁用及三次配置共六组同一 Root 下配对的意图、结果及送达记录。隔离夹具只为测试客户端放通 TCP/UDP 53，默认输入策略保持。Networking Maven 2229 项及 Linux Root BIND 19 项通过。

上游在首次仅 IPv6 阶段记录到网关的 LAN IPv6 源地址，最终两阶段记录到预期的 WAN IPv6 源地址。IPv6 上游切换期间的源地址选择、动态 IPv6 前缀、链路本地 DNS、DHCPv6/RA、systemd-resolved、实际 PPP、完整接管及六组件生命周期仍为内部待办。外部延后仅原三项。原 7fd 保持 41 输入/16 回执，父项 0/12。见 [检查点](actual-core-nm-dual-stack-dns-checkpoint.json)。

## 2026-11-20 继续实施 — LAN 代理遵循 NetworkManager 系统 stub 的分流

Core 800ce41270 将 LAN 监听能力与 broker 文件、systemd 单元和正常 Main 一起配对。typed `enable-lan` 仅监听获准的 IPv4 LAN，排除 loopback，并限制查询与递归。保留已有 `enable` 请求、文件渲染与账本协议。Networking 0c5cf77 在能力可用时将一个已识别 IPv4 本地 stub 作为唯一转发目标，保留系统路由策略。未知或多个 loopback 仍停用旧转发。 [NetworkManager DNS 配置合同](https://www.networkmanager.dev/docs/api/latest/NetworkManager.conf.html) [systemd-resolved stub 合同](https://www.freedesktop.org/software/systemd/man/latest/resolved.conf.html)

Debian 13 ARM64 实装 Core 与 Networking，用正常 Main 中的已装 OSGi 回调接上真实 NetworkManager 管理的 dnsmasq。BIND 的 TCP/UDP 53 仅监听 LAN，dnsmasq 使用 127.0.0.1。独立网络命名空间的四个 TCP/UDP DNS 请求分别走企业域和公共域，并核对实际收到请求的上游。企业域更换上游时，BIND 进程、配置和 Root 账本保持，公共域答案保持。验证完成后恢复直接上游，共保留三组原 Root 的 intent/result/delivered。夹具只为单个测试客户端放通 TCP/UDP 53，输入默认策略保持。Networking Maven 2227 项及 Linux Root BIND 17 项通过。

真实 PPP、systemd-resolved 现场验证、IPv6 LAN 代理、完整接管与其余 Core/OSGi/typed brokers/六组件矩阵继续为内部待办。外部延后仍仅原三项。原 7fd 保持 41 输入/16 回执，父项 0/12。见 [检查点](actual-core-nm-split-dns-checkpoint.json)。

## 2026-11-20 继续实施 — LAN DNS 转发跟随 NetworkManager 的有效解析器

Networking 60618e7 只读采集实际 `resolv.conf`，包括符号链接指向的文件。读取失败或格式损坏保留最后一次已应用配置，IPv4 解析器有效撤回时停用 LAN 代理。观测到本地 stub 时停用旧转发，避免代理回环和绕过分流。LAN 网段按规范化前缀比较，配置不变时零写入。所有变更继续使用已配对的 typed BIND broker。[NetworkManager DNS 配置合同](https://www.networkmanager.dev/docs/api/latest/NetworkManager.conf.html)

隔离 Debian 13 ARM64 实装 Core 4122fafa10 与新 Networking，以正常 Main 中已安装 OSGi 监视器回调验证。真实 NetworkManager 在两个 WAN 配置间切换，独立网络命名空间内 LAN 查询收到相应上游答案。夹具仅显式放通单个测试客户端的 UDP/53，默认输入策略保持 DROP。损坏、丢失和稳定快照保留服务、文件与账本，IPv6-only 或包含本地 stub 恢复发行版 BIND 配置并停用，回到直接上游后重新启用。Agent ownership marker 置位后有效上游继续变化，代理保留原状态。共 6 组原 Root intent/result/delivered、4 次独立 DNS 数据包查询，Networking Maven 2226 项通过，夹具正常停止。

实际 PPP 拨号、支持本地 stub 的分流转发、完整双族与接管矩阵、其余 typed brokers、完整六组件生命周期仍为内部待验。外部延后仅原三项。原 7fd 维持 41 输入/16 回执并保持停止，父项 0/12。见 [检查点](actual-core-nm-resolver-dns-checkpoint.json)。

## 2026-11-20 继续实施 — modem 自动 NAT 关联已激活的 IPv4 数据接口

Networking a929074 使用 NetworkManager 已激活且带有效 IPv4 地址的 IpInterface 作为 modem NAT 端点。旧快照 pppNum 保留在历史配置用途。NAT 监测仅在配置包含相关端点时运行，成功观测到成员变化才重算，观察失败保留原规则，写结果不明暂停该监测。Agent 防火墙门禁按配置中的逻辑 LAN/WAN 关系预检，新旧配置断线时都不能规避门禁。内核转发已经开启时避免再次写 sysctl。[NetworkManager Device D-Bus 合同](https://networkmanager.dev/docs/api/1.52.0/gdbus-org.freedesktop.NetworkManager.Device.html)

隔离 Debian 13 ARM64 实装 Core 4122fafa10 和 Networking。真实系统总线读取确认现场无 modem，用独立私有 D-Bus 提供两个替身 modem 的属性，在正式 Main 内用生产配置和防火墙代码写隔离内核 iptables-nft。固定 WAN 与第二 modem 的规则保持。首 modem 的规则随 ppp47 激活出现，观测期间接口突变时保留已提交规则，稳定后改为 ppp49，IPv6-only 时撤回该 IPv4 NAT。防火墙 ownership marker 置位后不再写，独立站点链及真实 NM 进程保持。转发 sysctl 已开启且只读，夹具正常停放。

Networking Maven 2222 项通过。实测覆盖内核规则与受控 D-Bus 观测。物理拨号和数据流量仍待验收。完整 PPP 协商、DNS/双族/NAT 业务、其余 typed brokers、历史矩阵、Core/OSGi 与六组件生命周期继续内部待办，外部延后仅原三项。原 7fd 41 输入/16 回执，父项 0/12。见 [检查点](actual-core-nm-modem-nat-checkpoint.json)。

## 2026-11-20 继续实施 — PPP LCP 配置的 D-Bus 类型与实际 profile 升级

Networking 257a1b7 保留旧快照 lpcEchoInterval、lpcEchoFailure 键，将 LCP 属性编码为 NetworkManager 规范的 uint32。负数及没有发送周期却启用失败阈值的配置在写入 profile 前拒绝。PPP profile 由现行 NetworkManager Settings 生命周期管理。[NetworkManager 1.52 PPP 设置](https://networkmanager.dev/docs/api/1.52.0/settings-ppp.html)

在隔离 Debian 13 ARM64 从 Git 构建 Core 4122fafa10 和 Networking 两个版本。基线 Main 的已安装 OSGi 转换器发送有符号正值，NetworkManager 1.52.1 接受并读回 30/5。通过实包升级 Networking 后，Main 写入 D-Bus 签名 u，先在同一 UUID、同一 Settings 对象读回 CHAP 的 30/5，再更新并读回 PAP 的 45/7。负数与缺少周期两种错误在 profile 写入前拒绝。真实 NetworkManager 重启后读回保持，Root 私有 keyfile 字节与元数据保持，profile 为非自动连接且未激活。夹具正常停放。

Networking Maven 2218 项通过。实际拨号和 PPP 协商、断线重连、实际 IpInterface 与 NAT/DNS 联动仍待验证。完整 Core/OSGi、历史迁移余项、其余 typed brokers 及六组件生命周期继续内部待办，原 7fd 41 输入/16 回执，父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-core-nm-ppp-profile-checkpoint.json)。

## 2026-11-20 继续实施 — 配对撤回 Main 的直接 ModemManager 控制权限

Core 4122fafa10 和 Networking b0c5fcd 将包授予的 ModemManager 通配权限收敛为 GetLocation 所需的精确 Location 权限。Core 在升级及 Main 启动前核对 Reset、GPS provider 与 Networking 只读规则的包归属和哈希。Networking 在拆包前核对已安装 Core 的 GPS actor，从新包移出旧授权脚本。旧 Core 和 Networking 写入的确切规则可以合法迁移，只有精确的历史 ModemManager pkla 退役。[ModemManager 1.24 授权定义](https://github.com/linux-mobile-broadband/ModemManager/blob/1.24.0/src/mm-auth-provider.h)

隔离 Debian 13 ARM64 从当前两个候选和两个基线 Git 版本构建并完成双包升级。新版 Core 对旧 Networking 规则、新版 Networking 对缺失 Core actor 证明、以及新版 Core 对带站点改动的旧 pkla 都在实包预检时拒绝。实际先升级 Networking，后升级 Core。新版 Core 就位后真实 pkcheck 对 kurad 拒绝 Control 和 Device.Control，允许 Location 与 NetworkManager；root 权限、polkit 进程、站点规则和凭据指纹保持。隔离数据标记按既有 cp -a 流程恢复，内容、权限、所有者与 mtime 保持，inode 变更。正式 Main 启动后由 OSGi 读到真实 NM 网卡，并通过 GPS broker 就绪检查，0 意图、0 回执，夹具正常停放。

Linux 65 项定向、Networking Maven 2215 项通过。Debian 13 验证了旧 pkla 字节退休和当前 polkit 的实际授权。旧后端的动态行为属于历史验证余项，物理 modem 沿用原外部边界。完整 PPP/Core/OSGi、历史矩阵余项、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断恢复继续内部待办。原 7fd 保持 41 输入/16 回执，父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-core-modem-policy-cutover-checkpoint.json)。

## 2026-11-20 继续实施 — 配对 modem 启用与 GPS 配置

Core 01c158f66c 和 Networking 6e01047 将已配置与未配置的 modem 的 GPS 策略转给已配对 broker。保留原先按需 Enable(true) 与 Setup 的顺序，支持关闭、托管 Raw/NMEA 和非托管模式。在首个实际总线写入前持久化一条意图，逐步重新核对 Main、Root 和物理目标。中途响应不明时依原编号对账，后续 Setup 被阻止。GetLocation 的独立读取权限仍用于位置 provider。[ModemManager 1.24 定位接口实现](https://github.com/linux-mobile-broadband/ModemManager/blob/1.24.0/src/mm-iface-modem-location.c)

隔离 Debian 13 ARM64 从 Git 出包并实装 Core 和 Networking。正式 Main 中的 OSGi 客户端经 GPS 入口拒绝真实 NM 回环设备。临时移出定位 provider 证明时在分配写入 ID 前拒绝，证明以原 inode 与字节恢复，Main InvocationID 保持。两次检查 Root 台账 0 意图、0 回执，夹具已停用并正常停放。Linux 定向 46 项和 Networking Maven 2215 项通过。物理 Enable/Setup 沿用原硬件边界，三种模式、顺序和响应丢失为定向证据。

实际 pkcheck 记录了收敛前 kurad 仍可使用 ModemManager 的 Control、Device.Control 与 Location。配对授予撤回与历史 pkla 迁移仍属内部待办，继续完整 PPP/Core/OSGi、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断恢复。父项 0/12，external deferred 仅原三项。原 7fd 保持 41 输入/16 回执。见 [检查点](actual-core-modem-location-checkpoint.json)。

## 2026-11-20 继续实施 — 收敛 ModemManager 定时重置

Core 97e0464cc4 和 Networking 51646e1 将原 ModemTaskScheduler 的直接 Reset 交给已配对的 systemd socket actor。它核对 Main PIDFD、Networking provider、两个原厂系统单元、NM 对象类型与 Udi、ModemManager 的配置 ID 和物理 sysfs 身份。写入 Root 私有意图后再次核对派发目标，只调用不带参数的 ModemManager Reset。收到总线肯定答复才写回执。同一 Root 有未确认的重置时先行拒绝新 ID；进程仍持有原操作时只用原 ID 查询并确认。 [ModemManager D-Bus 接口](https://www.freedesktop.org/software/ModemManager/api/latest/gdbus-org.freedesktop.ModemManager1.Modem.html)

隔离 Debian 13 ARM64 以 JDK 21 和 Maven 3.10.1 从 Git 出包，实际安装正式 Core 和 Networking。已启动的原生 Main JVM 经安装包的 OSGi provider 调用 broker，真实 NM 回环设备被拒绝，单独运行的 kurad 被身份检查拒绝，Root 台账为零意图、零回执。已从 Main 的 mountinfo 核对私有 Root 目录。夹具 disabled，正常停放。Linux 41 项定向和 Networking Maven 2215 项通过，正向 Reset 总线响应、丢失响应、旧 ID 与 Root 拒绝为定向证据。Debian 以原厂 ConditionVirtualization 跳过容器内的 ModemManager，物理业务仍在原外部边界内。

Enable、Location、MM 直接授权撤回的实际配对升级、完整 PPP 和其余 typed brokers 继续内部待办。Core/OSGi、历史权限及六组件/provider/launcher/安装升级移除 purge/中断恢复矩阵继续，父项 0/12，external deferred 仅原三项。原 7fd 保持 41 输入/16 回执。见 [检查点](actual-core-modem-reset-checkpoint.json)。

## 2026-11-20 继续实施 — 按包配对撤回 Main 的直接 WPA 授权

Core 3db2116cb4 和 Networking 3cb9bf2 将已安装 NM 扫描 JAR、Networking 授权规则与正式 dpkg 配对。包版只保留 NM、ModemManager 的原授权。历史两种确定的 Core/Networking polkit 规则可迁移，管理员规则保持。旧 WPA pkla 只在字节完全符合历史包授予时撤回。D-Bus XML 需与受保护的同路径备份以及旧安装器输出逐字配对，按原备份恢复并重新加载总线配置，支持已发布后重试加载。 [D-Bus 守护进程文档](https://dbus.freedesktop.org/doc/dbus-daemon.1.html)

在隔离 Debian 13 ARM64 从 Git 构建新版。实装旧 Core 后，其真实安装器生成已标记的 .save 与直接授权。实际系统总线旧版允许 kurad 获取测试用 WPA 服务名，三个 polkit 测试授权均通过。新版 Core 的已打包 preinst 在旧 provider 缺证明时拒绝，未向 dpkg 提交该次检查。实际先升级 Networking 后升级 Core，前一步单独撤掉 Networking 规则的 WPA 分支，Core 旧授权仍生效。后一步恢复原 XML 字节，退役确认的 pkla，系统总线拒绝 kurad 测试请求，root、NM 和 ModemManager 通过。D-Bus 进程、管理员文件、备份及凭据指纹保持。最终 Main 经正式包启动并返回真实网卡状态，夹具正常停放。

Linux 82 项定向、Networking Maven 2215 项通过。实际 .save 迁移通过，vendor .kurasave 两种精确输入、歧义拒绝及重新加载重试是 Linux 定向测试。真实射频仍按原硬件边界。完整历史权限矩阵、PPP/其余 typed brokers、完整 Core/OSGi 和六组件/provider/launcher/生命周期矩阵继续内部待办。12 父项 0/12，external deferred 仍仅原三项。原 7fd 保持 41 输入/16 回执。见 [检查点](actual-core-wifi-policy-cutover-checkpoint.json)。

## 2026-11-20 继续实施 — Wi-Fi 扫描由 NetworkManager 接管

Networking 56f9d84 在正式状态刷新路径使用既有 NetworkManager Wireless.RequestScan。调用前核定 D-Bus 唯一所有者、设备路径、接口名和 Wi-Fi 类型，仅接收同一所有者与设备的 LastScan 信号。未确认扫描留在当前实例和设备的等待记录中，后续刷新只读取同作用域的完成观察，已确认拒绝可释放本次等待。NetworkManager 1.52 的 supplicant 实现保持 AllowRoam=false。 [NetworkManager Wireless API](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.Device.Wireless.html) [NetworkManager 1.52 源码](https://raw.githubusercontent.com/NetworkManager/NetworkManager/nm-1-52/src/core/supplicant/nm-supplicant-interface.c)

JDK 21 从 Git 构建，实际安装 Core d652342e41 和 Networking 6a85b70 的 Debian 13 ARM64 包。合法 Main 的真实 NetworkManager 1.52.1 返回本机 veth 状态，扫描入口拒绝真实非无线设备。另在只用于验收的独立 D-Bus 上，由实际安装的 NM bundle 发送两次结构化 RequestScan。其他设备路径的信号未完成等待，目标路径更新后正常返回。第二次无完成信号，后续刷新没有再次派发。私有总线与真实系统总线的 ID 分离，真实 NetworkManager invocation 保持。本机无无线设备，这一部分为真实 IPC 契约验证。实际射频路径仍在原硬件边界。夹具正常停放，Main 禁用。

Networking Maven 2215 项通过。旧直接 WPA 规则撤权及历史 XML/polkit 迁移、PPP 及其余 typed brokers、完整 Core/OSGi 与六组件/provider/launcher/生命周期矩阵继续内部待办。12 父项闭环 0/12，external deferred 仍仅原三项。原 7fd 保持 41 输入和 16 回执。见 [检查点](actual-nm-typed-wifi-scan-checkpoint.json)。

## 2026-11-20 继续实施 — DHCP 多链路、就地升版、移除与 purge

Core d652342e41 校验 dnsmasq 多接口的实际通配 UDP 67 socket。多接口的 socket 跨同一网络命名空间的接口范围，已有外部 IPv4 DHCP 监听时在意图前拒绝。broker 在原沙箱内复核配置文件身份、精确 systemd invocation 和 socket cgroup。运行时凭据目录的指纹由隔离现场的只读观察获得。 [dnsmasq 维护者对多接口 socket 的说明](https://lists.thekelleys.org.uk/pipermail/dnsmasq-discuss/2023q4/017349.html)

JDK 21 从 Git 构建，实装 Debian 13 ARM64。第二个 Root 从 Core 324aec118f，经 dfef47f5d3 到 d652342e41，两次真实版本单调上升且 Main 在升版前运行。两次包替换后旧 dnsmasq PID、进程启动时间、invocation、UDP socket inode、租约、DHCP 原回执和原 AES 凭据一致。中间版本的 worker 读不到其他服务的私有凭据目录，比较返回拒绝，零新增意图。最终版本业务 Main 只读比较通过，随后实际加第二条链路发租约，原租约按原条目保留，同 Root 两笔写入均有结果和确认。

独立隔离现场通过正式 dpkg 移除和 purge Networking，再移除和 purge Core。移除 Networking 时 Main 与 DHCP 原本均在运行，退出后无原 socket。四步沿原 Root 保存 DHCP 配置、租约、回执和 AES 凭据的字节与元数据。Core remove 的保留快照原字节与数字 UID/GID 权限一致，Core purge 按既有合同删除运行时恢复副本。原系统 dnsmasq 状态保持。两处夹具均正常停放。

第一处夹具遇到同一分钟构建导致 Debian 版本倒序，真实包替换和随后严格升版单独记账。旧监听门禁在增加第二链路后留下 UNKNOWN，原意图和现场保留，无重发、换编号或跨 Root 查询。Linux 定向 65 项、Networking Maven 2211 项通过。历史 DHCP 纳管与重装、竞争中断后的原编号核定、完整 Core/OSGi、其余 brokers 和完整六组件矩阵继续内部待办。冻结 12 父项 0/12，external deferred 仍仅原三项，原 7fd 41 输入/16 回执保持。见 [检查点](actual-core-dhcp-multilink-lifecycle-checkpoint.json)。

## 2026-11-20 继续实施 — DHCP 外部监听冲突与专用进程归属

Core 8e60accd21 用 Linux socket diagnostics 核对 IPv4 与能接收 IPv4 的双栈 UDP 67 监听。用正式 unit 的 systemd cgroup 判断 Kura 专用实例的 socket 归属，结合接口、主设备、地址及广播范围拒绝服务冲突。发布前重复核对，启动或重配后确认所需监听确实由专用 cgroup 持有。保留原包、已加载 Main、Root 配对和 UNKNOWN 围栏。 [Linux inet_diag 源码](https://raw.githubusercontent.com/torvalds/linux/master/net/ipv4/inet_diag.c)

从 Git 以 JDK 21 构建并在独立 Debian 13 ARM64 实装 Core 和 Networking 47a7dfb。独立运营方 dnsmasq 已绑定 kdlegacy0。实际 OSGi/NM 配置请求在同接口返回 DHCP_PORT_IN_USE，专用配置与元数据原样，专用实例未启动，未生成写入意图。另一条链路 kdfree0 成功启动专用实例，随后更改该链路租期只重启专用实例。两个实例同一 UID、不同 cgroup。运营方 PID、invocation、配置和 unit 指纹保持，Main 无重启，独立两笔 APPLIED 和确认保留。测试容器正常停放，原两处 DHCP 夹具未启动。

Linux 63 项定向、Networking Maven 2211 项通过。历史 DHCP 文件和存量租约合法纳管、实际就地升级与 remove/purge、竞争中断后原编号核定仍为内部待办。原 7fd 保持 41 输入/16 回执。完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断矩阵及冻结 12 父项范围保持，最终闭环 0/12。external deferred 仍仅原三项。见 [检查点](actual-core-dhcp-listener-authority-checkpoint.json)。

## 2026-11-20 继续实施 — 类型化 DHCP 与实际 NM 发租约

Core 324aec118f、Networking 47a7dfb 从 Git 构建，安装实际 Debian 13 ARM64 包。新 Core 为应答器配对正式 Networking 的两个 JAR 和已加载 Main。同 Root 记录意图、结果及结果确认。专用 dnsmasq 从 systemd 凭据目录读取结构化模型生成的固定配置，仅绑定所需接口，保留系统 dnsmasq 的配置和状态。

在独立容器由 OSGi ConfigurationService 更新正式 NM 配置，默认防火墙丢弃首个客户端请求。仅对隔离 veth 的 UDP 68 到 67 临时放行，实际 DHCP 请求、应答与 ACK 成功，租约 198.51.100.157 落盘，临时规则撤回。随后同入口禁用 DHCP，专用进程退出，Main PID 和 invocation 未变化，原系统 dnsmasq 状态与所查配置指纹精确，保留两笔原 Root 结果和确认。第一份 Core 的专用服务无法读取私有父目录，原 Root 保留单笔 UNKNOWN。修复通过 systemd 凭据目录交付配置，第二个 Root 使用独立链路和地址池，未查询或重发第一笔。两处新夹具均正常停放。

Linux 定向 60 项、Networking Maven 2211 项通过。另做 Python 全量 discovery，两版本在同一个缺少所需夹具的镜像中失败及报错的测试名称完全一致，此运行不作完整验收。DHCP 历史接管、并存服务、多链路及未决写核定，完整 Core/OSGi、其余 brokers、六组件/provider/launcher 和安装升级移除 purge/中断恢复继续内部待办。原 7fd 41 输入/16 回执、全部冻结 12 父项和三项 external deferred 保持。见 [检查点](actual-core-typed-dhcp-checkpoint.json)。

## 2026-11-20 BIND 文件已发布且无回执的原编号核定

Core 1ae9a34b3e 在原意图记录真实已 fsync 且通过 named-checkconf 的暂存文件身份。文件发布采用同一原 inode。受控核定先核 Root 和原 ID，只采信同一次 Linux 启动、原 named invocation、原暂存 inode 和发布摘要均匹配的文件操作。核定同步父目录并单独生成受保护的回执，确认仍需原 ID。启停和激活如果缺少完成证据，继续保留原 UNKNOWN 围栏。

Debian 13 ARM64 从 Git 构建并实装。在专用隔离容器以只用于验收的 Linux ptrace 证实实际 actor 的 rename 成功返回，用 PIDFD 中断该进程。真实 Main 的 Java 调用报告 UNKNOWN，此时配置已换成原意图指向的 inode，原结果文件缺失。继任 Main 在同次 Linux 启动、同 Root 上先只读查询 UNKNOWN，再核定并明确确认原编号。仅增加回执和确认文件，未重新发布配置，named PID 和 invocation 保持，原三份保护文件和发布配置的 inode、字节及元数据精确保持。现场禁用 Main 并正常停放。[Linux ptrace syscall-info 接口](https://github.com/torvalds/linux/blob/master/include/uapi/linux/ptrace.h)

Linux Core 121 项、Networking b3af558 Maven 2211 项通过。实际现场抑制 NM 后台重配，生产包权限未加入 tracer。其他 BIND 未决服务阶段、Root 重挂、旧配置合法纳管、NM 实际后台触发仍内部待办。其余 brokers、完整 Core/OSGi 和六组件/provider/launcher/安装升级移除 purge 与全部中断恢复矩阵保持。原 7fd 保持 41 输入/16 回执，冻结父项最终闭环 0/12，external deferred 仅原三项。见[检查点](actual-core-bind-publication-settlement-checkpoint.json)。



## 2026-11-20 BIND 已提交丢回复与同 Root 继任 Main 核定

Core c41514a055 让写请求提交前绑定当前 Root scope。提交后原结果一旦缺确认即保留后续写围栏。只读查询沿原 ID，先核 Root，再核对意图与回执。Networking b3af558 在原 JVM 确认收到结果后使用同一 ID 确认。Root 记录验证后单独持久化确认。兼容以前已闭环的旧回执，原写请求走独立派发入口。

Debian 13 ARM64 从当前 Git 以 JDK 21 实装。以 PIDFD 在专用现场暂停 named，真实 systemd 已受理原重启任务后终止一次实际 Main 客户端，随后释放 named。原 Java 调用报告 UNKNOWN，系统完成已受理的单次操作并保留一个 APPLIED 回执。继任 Main 同 Linux 启动和同 Root，只读核定原编号。随后以不同动作的独立 stop 验证围栏，未派发 job、未创建该动作意图。明确确认原编号时只新增一份确认文件，原四份文件的字节和元数据、named PID 和 invocation 均精确保持。现场禁用 Main 并正常停放。Linux Core 118 项，Networking Maven 2211 项通过。

实际验收抑制 NM 后台重配。未落终态的系统中断、Root 重挂后合法转换、已装历史配置纳管及完整 NM 触发仍内部待办。其余 brokers、完整 Core/OSGi、六组件/provider/launcher/全部发行与中断恢复矩阵保持原范围。原 7fd 保持 41 输入/16 回执，冻结父项最终闭环 0/12，external deferred 仅原三项。见[检查点](actual-core-bind-outcome-recovery-checkpoint.json)。



## 2026-11-20 BIND 类型化配置发布与实际 DNS 验证

Core 0b4f42576f 在 Main 将 /etc/bind 挂为只读，通过配对 actor 接受 IPv4 转发器、CIDR 与启用状态。先核对发行包原配置或同 Root 上次已提交字节，再由实际 named-checkconf 验证固定模板。在写意图后原子发布并核对启用状态，任一不确定的变更保留原编号。站点自改主配置或 options 在变更前拒绝。禁用时恢复原发行包字节。保留站点 zones 等 include。Networking 8c522a2 的 NM 监视器调用同一 OSGi 配置入口，由发行证明约束对应 JAR。[ISC BIND 配置参考](https://bind9.readthedocs.io/en/v9.20.15/reference.html)

Debian 13 ARM64 实装当前 Git 以 JDK 21 构建。合法 Main 内的已装 OSGi provider 实际发布并激活，新的 named invocation 转发允许源 127.0.0.1 的查询并返回测试地址 192.0.2.42，拒绝另一源 127.0.0.3。随后实际禁用，原 named.conf 字节恢复，四份 include 或启动输入保持，两个原 ID 均留同 Root 回执。现场抑制 NM 后台重配以单独验证 provider，正常停放并移出专用探针。Linux Core 116 项与 Networking Maven 2211 项通过。

历史 Java 生成及站点自改 BIND 配置的显式纳管、丢回复与跨 Main 核定、Root 重挂恢复及实际 NM 后台触发仍为内部待办。其余 brokers、完整 Core/OSGi 和六组件/provider/launcher 生命周期矩阵保持原范围。原 7fd 保持 41 输入/16 回执，12 父项最终闭环 0/12，external deferred 仅原三项。见[检查点](actual-core-bind-configuration-checkpoint.json)。



## 2026-11-20 BIND 直接 polkit 授权配对撤回

Networking b54b360 在发行包发布已构建的 DNS provider 指纹。Core d0e9774b13 在 Debian 换版和 Main 启动前、在原 modem 配对基础上核对 BIND provider 的包所有权和 JAR 指纹，撤下 kurad 对 named/bind9 的直接 systemd 操作授权。Main 将 polkit 配置挂为只读。原 polkit 文件按指纹归档，Chrony 专用账号与 unit 的权限合同保持。

原 BIND 验收夹具重挂时文件系统设备号与记录不同，原受保护文件和三份回执字节匹配，按原 Root 校验边界停放，未向它派发包操作或 BIND 操作。随后从 Git 构建前后版本，在新的隔离 Debian 13 ARM64 Root 实装。实际 dpkg 先拒绝缺少 BIND 发行证明的旧 Networking，依序升级 Networking 与 Core 后，真实 polkit 对同一 kurad 身份、两个 unit 名、三种操作的六项授权由允许变为拒绝。合法 Main 内实际 OSGi 只读状态仍通过 broker。系统 named 保持同一个 PID 和 invocation，未派发 BIND 变更，两份原凭据和空台账保持，夹具正常停放。

Linux Core 110 项、polkit 合同 14 项、Networking Maven 2211 项通过。Core 1dedc117f0 单独补齐先前 Chrony 配置激活已有的 restart 规则测试。测试现场抑制了 NM 后台重配。BIND 配置发布、真实丢回复、跨 Main 核定及 Root 设备改号后安全恢复仍内部待办。其余 typed brokers、完整 Core/OSGi 和六组件/provider/launcher/生命周期矩阵继续实施。原 7fd 保持 41 输入/16 回执，父项 0/12，external deferred 仍仅原三项。见[检查点](actual-core-bind-policy-cutover-checkpoint.json)。



## 2026-11-19 实际 OSGi BIND 进程委派

Core 05ad0dbf35 安装 BIND socket actor，核验固定 Main、Networking drop-in、直接子进程及 peer pidfd。actor 本身无 Linux capabilities，仅接受固定 named.service 的状态与启停请求，校验已装 Debian BIND unit 和二进制。变更前同步同 Root 意图，结果不明确时保留原编号并阻断后续写。Main 将系统代码、unit 目录和 dpkg 元数据挂为只读，独立 BIND 台账挂为不可访问。Networking 1809304 从正式 OSGi DnsServerService 接到此路径，运行中结果不明确时保留原 ID。

Debian 13 ARM64 正式实装后，同一合法 Main 内的业务完成停止、启动和重启，各有一份配对回执。启动和重启后的本地 UDP version.bind 查询成功。停止时的 MainPID=0、新启动及重启的不同 invocation、BIND 配置原字节、Main 名字空间实际只读和不可访问路径均已核对。同 UID 外部进程被拒且无回执。该隔离现场用现有持久所有权围栏抑制 NM 后台重配，实际业务由已装 OSGi 服务发起。Main 正常停止、禁用，原探针保留并移出加载目录，三份回执保留。Linux Core 109 项与 Networking Maven 2211 项通过。

当前保留旧包 BIND polkit 兼容授权。跨包配对撤权、实际丢回复与跨 Main 恢复及 BIND 配置发布仍内部待办。已定位 DHCP/dnsmasq、PPP 和 Wi-Fi 等余下进程管理路径，保留完整 Core/OSGi 和六组件/provider/launcher 发行与中断恢复矩阵。原 7fd 41 输入/16 回执保持，父项 0/12，external deferred 仅原三项。见[检查点](actual-core-typed-bind-service-checkpoint.json)。



## 2026-11-19 Main 撤下 CAP_SYS_TTY_CONFIG，实际 OSGi 串口验证

Core a47c41ba97 从 Main 的 ambient 和 bounding 集合撤下 CAP_SYS_TTY_CONFIG。串口仍由安装器登记的 dialout 组与 Core CommConnectionFactory 提供。此变更依据实际调用及 [Linux 虚拟终端 ioctl](https://github.com/torvalds/linux/blob/master/drivers/tty/vt/vt_ioctl.c) 与 [jSerialComm 2.11.4 POSIX 实现](https://github.com/Fazecast/jSerialComm/blob/v2.11.4/src/main/c/Posix/SerialPort_Posix.c)。

JDK 21 从当前 Git 构建，Debian 13 ARM64 隔离 Root 正式 dpkg。容器 PID 1 的 bounding set 保有该位，标准 Equinox Java Main 的五类 capability 掩码均无该位。实际 Main 中的 OSGi factory 使用随包的 jSerialComm 2.11.4，真实打开 root:dialout 0660 伪终端。读回 38400 8N1，逐字节校验双向各八字节，包括 0x00。另用无有效 capability 的 kurad 进程确认组权限足以打开同一设备。现场停放，Main 禁用，探针原字节移出自动加载目录。Linux Core 104 项通过。

伪终端结果覆盖 Core 串口配置与流 I/O。物理串口、RS-485 与实际 USB 设备继续沿用原硬件边界。其余 typed brokers、完整 Core/OSGi、六组件/provider/launcher 和发行中断恢复矩阵继续内部待办。原 7fd 保持 41 输入/16 回执，冻结父项 0/12，external deferred 仅原三项。见[检查点](actual-core-serial-main-capability-checkpoint.json)。



## 2026-11-19 Main 撤下 CAP_SYS_MODULE

Core 1ea5e52b9d 在 Debian 包换版前和 systemd Main 启动前核验 provider 及其发行指纹。Networking fbcebfc 的标准和 firewall-only 包均核验已装 Core modem broker，发布实际 OSGi JAR 指纹。无 Networking 的 Core 可独立启动。Main 的 AmbientCapabilities 和 CapabilityBoundingSet 均撤下 CAP_SYS_MODULE。

在上一轮实际 modem 的同一 Debian 13 ARM64 隔离 Root，先验证带 broker 的上一版 Networking 缺少发行证明时，候选 Core 的 dpkg preinst 拒绝换版。随后依序实装有证明的 Networking 与 Core，启动标准 Equinox Java Main。实际 JVM 的五类 capability 掩码均无 CAP_SYS_MODULE，modem socket 正常监听。同 Root 的三份历史业务文件、锁文件和两份凭据精确保持。两份夹具业务输入与输出在 Core 升级后换了 inode，字节保持。上一轮夹具 bundle 原字节移出自动加载目录，旧业务未重放。现场重新禁用 Main，正常停放。

另一套 Debian 13 ARM64 隔离现场成功启动独立 Core，随后正式安装并启动 firewall-only 配对 Main，两次实际 Java Main 均无 CAP_SYS_MODULE。Core 凭据保持，现场正常停放。Linux Core 99 项与 Networking Maven 2211 项通过。

历史 schema 1 各合法转换沿用已验收证据。实际内核模块装卸和动态注册仍按原硬件边界处理。安装中断及配对恢复、其余 typed brokers、完整 Core/OSGi 和六组件/provider/launcher/安装升级移除 purge 矩阵继续内部待办。原 7fd 保持 41 输入/16 回执，父项 0/12，external deferred 仅原三项。见[检查点](actual-core-modem-capability-cutover-checkpoint.json)。



## 2026-11-19 USB modem 类型化委派与实际 Main 准入

Networking 8da8a33 将模组装卸及 Option 动态注册接到 Core 的本机 broker。Core 核验有效 Main、固定 Networking drop-in、直接子进程和内核 pidfd。模块范围为 cdc_acm、sierra 与 option，配对 USB ID 来自当前支持表。加载前实查接入设备；卸载仅接管有原收据且仍属于原内核实例的模块。内核写入前同步原意图，未结结果阻止同一模块换号派发。通用 Java executor 与直接 new_id 写入已移出该业务路径。

独立 Debian 13 ARM64 正式安装 Core e879266d5a、Networking 8da8a33 及带签名索引校验的 Debian kmod。实际 Main 内已装 OSGi 调用得到未接入拒绝和模块已不存在的无操作成功，后者保留原编号的 Root 收据。同 UID 外部进程被拒，实际内核变更为 0。缺少实物的条件只用于拒绝及无操作结果的实际验收。实际正向加载、动态注册、卸载需原硬件验收。

真实 kmod 发现必须按 argv[0] 选择 modprobe 与 rmmod 模式。Core 73ebb0d0b3 修正固定二进制调用并延长客户端等待上限，真实 kmod 的 modprobe dry-run 与 rmmod help 均识别兼容模式。随后同一隔离 Root 正常 Core 升级，原三份操作文件、原两份 Root 凭据及原 Networking JAR 精确保持，已核原 Root 和挂载配对。Main 保持 disabled，升级后未再次派发旧业务。现场正常停放。Linux Core 95 项，Networking Maven 2211 项通过。

Main 的 CAP_SYS_MODULE 仍为旧 Networking 升级交接保留。该权限撤回、合法历史和中断恢复、全 provider/launcher、完整 Core/OSGi、其余 broker 和完整六组件矩阵仍内部 pending。原 7fd 41 输入/16 回执和原 UNKNOWN 保持。父项 0/12，external deferred 仅原三项。见[检查点](actual-core-typed-modem-driver-checkpoint.json)。



## 2026-11-19 Main 撤下 CAP_SYSLOG 与实际大日志归档下载

Core 7b9bb19324 从正式 Main 单元的 ambient 和 bounding 配置撤下 CAP_SYSLOG。独立 Journal worker 的只读权限和代码配对保持。同一隔离 Debian 13 ARM64 Root 正常升级 Core/GWT，原两份 Root 凭据完整指纹一致，Main 保持 disabled 且由显式启动。实际已装单元、systemd 有效配置及运行进程的五类 capability 位图均核对。旧能力在旧 vendor 单元中有声明，本轮记录的是当前运行位图。

GWT 08712fb 在每个请求自身的私有目录先完成 ZIP，再分块写响应。生成失败在下载标头和完成 cookie 之前返回 503。正常响应发送准确的 Content-Length，请求结束清理暂存。root scope 仍由原 Journal broker 和实际 Main 配对。受限 JVM 测试在 32 MiB 堆下压缩不可压缩的 40 MiB 文件；实际 GWT 管理员另下载 48 MiB 文件和两份 Journal，ZIP 完整且输入 SHA-256 不变。真实响应 Content-Length 与 ZIP 文件大小一致。两个 worker 实测非 Root、五类 capabilities 为零、NNP 1。Main 正常停止后 socket 已撤下，同一隔离现场已重新停放。

Linux ARM64 75 项包装回归、GWT Maven 12 项通过。前一轮的旧 watchdog 测试单独修正，按正式 helper 验证回调返回及 check/disarm。模拟的归档生成失败通过测试；真实磁盘写满继续在原外部边界内。原三个现场、原 7fd 的 41 输入/16 回执、原 UNKNOWN 和已闭环业务保持。其余 Main 权限、typed brokers、provider/launcher、完整 Core/OSGi 与六组件矩阵内部 pending。12 父项关闭 0/12，external deferred 仅原三项。见[检查点](actual-core-journal-bounded-archive-checkpoint.json)。



## 2026-11-19 Core/GWT typed Journal 下载与实际 Main 准入

Core 54fc736fee 与 GWT 862eaa0 通过同机 Unix socket 提供固定的 Kura 与 system journal 查询。GWT 保留原设备权限和 XSRF 检查，有界调用固定客户端，使用每次请求独立暂存并在归档后清理。Broker 核对已装 SHA 清单、实际 vendor 单元、Main PID/cgroup、直接子进程参数与内核 pidfd；仅接收已定义日志范围和字段名。读取每项最多 32 MiB；异常结果不会作为成功条目归档。

实际 Core 安装器会清理模板暂存目录，留存模板已移至正式配对目录。隔离 Debian 13 上动态 UID 的消息总线查询被拒，实装按正常升级改为专用静态系统账号。打包的 worker 源由独立 Root 目录提供，运行时隐藏 Core 与密钥目录，只给 systemd-journal 附加组。最终 Core 原位升级保存两个原 Root 凭据的完整指纹，Main 无自动启动。版本配对安装后显式启动实际 Main，socket 自动就绪。

同 UID 非 Main 进程被实际拒绝，返回零日志字节。GWT 管理员从正式 System Logs 入口发起一次下载，HTTP 200，ZIP 含 22 项。两份 journal 经实际 worker 输出且各自作用范围已核对。普通日志文件保持原字节，请求暂存清理。观测到的三个处理进程全部为专用非 Root UID、五类 capabilities 为零、NNP 1。正常停止 Main 时 socket 撤下，现场 disabled 并正常停放。

macOS 和 Linux ARM64 各 5 项定向合同，GWT Maven 10 项通过。Linux 74 项相关包装选择中一项旧 watchdog 夹具在两种成功分支失败，基线 7d4789fe1d 已复现相同失败。继续收敛 Main 权限、其余日志 provider/launcher、完整 Core/OSGi、typed brokers 与全六组件矩阵。原 7fd 保持 41 输入/16 回执。12 父项关闭 0/12，external deferred 仅原三项。见[检查点](actual-core-typed-journal-export-checkpoint.json)。



## 2026-11-19 已绑定 Agent 同 Root 后继发行重装及真实设备号变化

Agent `f956952` 扩展原后继重装，沿初始化和本次移除原编号核对旧 Kura peer、材料授权、原安装/来源链及新版 archive。新版 Rust 检查器在相同非 Root UID 下认证暂存 DB/WAL 副本，并逐项比较旧 inspector 的结果。configure 只发布已审核的原生、Kura peer、材料公开及私有中继代码绑定。原 grant、角色、权限、Core/Networking 配对、保留任务和 OFF 状态继续严格核对。源码回归覆盖私有中继发布后中断，沿唯一初始事务续接。

上一轮隔离 Debian 13 ARM64 的原绑定和一次成功的 `kura.snapshot.list` 延续到新的升级目的。已完成的原移除回执保持。实际新版经单次 remove、unpack、configure 安装。remove 后同一 OverlayFS backing 重新挂载，设备号从 1048815 变为 1048827，94 项原输入保持。解包状态继续拒绝启动。configure 发布 4 份经准入的代码绑定，90 份其他原输入完全保持，含停机 SQLite/WAL 和原任务。原编号回执为 REINSTALLED，未自动启动。

显式启动后核对真实运行的非 Root Rust 指纹、零 capabilities、NNP 1、Unix socket，及 Main 的 HTTPS 监听。Agent 保留原任务 ID、操作和终态，PostgreSQL 保留原 ID 及原输入和结果密文指纹。三处现场正常停放，中心容器保持原停放状态。Linux ARM64 提交版本 174 项通过，33 项定向回归已包括上述中断和业务漂移拒绝。其余绑定代、已有非空来源历史的实际发行、其余中断时点、全部 provider/launcher 及完整六组件矩阵继续内部 pending。保留原 7fd 41 输入/16 回执；12 父项 0/12，external deferred 仅原三项。见[检查点](actual-native-agent-bound-successor-checkpoint.json)。



## 2026-11-19 已绑定 Agent 保留加密任务和 WAL 的发行生命周期

Agent 2017a39 加入 Root `prepare-retained-enrolled-removal`。原 Kura peer、材料授权、已绑定凭据及控制通道均经现有实现校验，实际非 Root Rust inspector 认证同字节 SQLite 及 WAL 的副本。运行或 UNKNOWN 任务在写入维护意图前拒绝。准入后，包文件缺席时按原 Core loader/有效单元、原角色、来源链及逐项快照核对，同时保留跨重挂绑定。允许同版本、同发行包原位重装。已绑定后继版本还需联合 Kura 和材料来源转换。

专用 Debian 13 ARM64 网关经真实 GWT 首次绑定并由独立 CA 签发。开启 mTLS 后只提交一次 `kura.snapshot.list`，同 ID 为 SUCCEEDED，中心任务输入、结果均保留密文。显式关闭通道后停止并禁用 Main、Agent 和中继，正常停机后的 SQLite WAL 仍非空。全程使用原数据库和 WAL，独立读取仅在临时副本进行。实际 Root 保存 94 项，包含 Core 原 CSR/证书材料、Agent 原绑定、授权及 SQLite/WAL；Rust 回执确认一个 terminal 任务及零未决记录。

正式 dpkg 各一次 remove、purge、unpack、configure 均成功。remove 后同网关重挂，内核复用同一设备号，本轮证据覆盖真实重挂及 94 项严格指纹保持。unpack 后仍拒绝启动，configure 后原回执 REINSTALLED。显式启动后实际非 Root Agent 零 capabilities，GWT 只读核对同一绑定回执和原 OFF，中心密文及本地任务原 ID 保持。真实 purge 未出现旧缓存目录遗留告警，重装后的程序目录无 Python bytecode 缓存。三处新隔离现场正常停放。

Linux ARM64 原生权限和发行回归 172 项通过。其余绑定代、已绑定后继版本、绑定现场设备号变化、未决业务和完整六组件矩阵保持内部待办。原三现场、原 7fd 41 输入/16 回执和原 UNKNOWN 保持。冻结 12 父项仍 0/12，external deferred 仅原三项。见 [检查点](actual-native-agent-bound-business-removal-checkpoint.json)。



## 2026-11-19 Agent 同 Root 后继重装及两次 OverlayFS 重挂

Agent b8a84db 为新移除意图保存内核 OverlayFS 底层指纹。参与的状态必须处于同一原 overlay，拒绝已验证路径的独立挂载。设备号可随相同 backing 重挂变化，其余逐文件指纹保持严格比对。858628a 以原维护编号审核版本严格更高的同 Java/Core bridge 后继包，发布前核对资产、角色、原初始化与来源链。来源链记录绑定原移除和审核摘要。回归覆盖公开代码身份已发布但来源指针未发布时的原编号 configure 续接。

首个原生现场的移除、同 overlay 重挂和后继 unpack 通过。第二次重挂实际改变设备号，早期初始化证明曾固定旧设备号，configure 退出 1。保留原九项、原准入和 `install ok half-configured`，来源链尚无发布，正常停放。9760bb2 使新初始化回执记录 overlay 证明。Python Root 检查、Rust 实际启动与保留状态检查使用相同 backing 绑定，保留原数据库/密钥 inode、计划密钥摘要和原初始化拒绝条件。历史无证明回执继续使用设备号严格比对。97e8eb7 直接编译自身配对的安装控制器源文件，部署验证中隔离 Root 助手没有生成 Python bytecode 缓存。

独立 Debian 13 ARM64 实际将 9760bb2 原包移除，原 Root 同一底层 overlay 重挂后审核 97e8eb7 后继，再在 unpack 状态进行第二次重挂。三个设备号真实不同，overlay 摘要保持，七项停机状态的其余原字段及三个 Core 文件一致。首份同分钟构建的后继版本按 Debian 排序早于原包，写意图前拒绝。按秒构建排序正确的同一 Git 版本，沿原初始化和原移除意图继续。正式 remove、unpack、configure 各一次 exit 0，原移除意图/回执摘要不变。最终 dpkg installed，状态 REINSTALLED 和同编号来源链 APPLIED，仅批准公开代码身份推进，六份其余输入精确。显式启动实际非 Root Rust Agent，零 capabilities、NNP 1、本地 Unix socket 就绪，原初始化、连续性文件和计划密钥保持。Agent 此后正常停机，Core 保持 inactive，两个专用现场均正常停放。

Linux ARM64 Python 170 项及 Rust 状态连续性 1 项通过。有历史无证明的设备重挂、已绑定/业务状态、其他 provider/launcher 及故障时点仍内部待办。保留原现场、原 7fd 41 输入/16 回执及全部冻结 12 父项。最终 0/12，external deferred 仅原三项。见 [检查点](actual-native-agent-successor-overlay-reinstall-checkpoint.json)。



## 2026-11-19 已准入的 Agent postrm 原编号续接

Agent 943a27f 增加 Root `prepare-retained-postrm-recovery`，只接受已准入、负载已不存在、dpkg 为 `deinstall ok half-installed` 的原请求。原初始化、状态完整指纹、版本、Java/Core bridge、原 `postrm` 和被审核归档均核对。旧脚本先不可变保存，新脚本与原意图、原/新两份脚本摘要绑定。准备只更新该 maintainer 文件，dpkg 状态仍保持 half-installed。实际选择 Linux ARM64 定向 48 项通过，包含原设备号变化拒绝、不同脚本拒绝及原回执续接。扩展原生权限和状态回归 167 项通过，两组选择重叠。

原 9ccb 现场只读重挂后，15 个原条目仅设备号变化，原 `postrm` 摘要、原准入记录、Core 三文件和停机状态保持。历史意图没有跨重挂证明，当前严格配对仍拒绝这类变化。原现场原编号保持半安装并已正常停放，未派发 dpkg 或更改 maintainer。

在独立 Debian 13 ARM64 测试现场，4b6271a 首次真实 remove 在 postrm 退出 1，包负载已不存在，保留原准入和七份文件。保留同一 Boot、原 Root、原维护 UUID。用当前 Git 与当前协议构建的正式 943a27f ARM64 deb 提供经过核验的修复脚本。实际 dpkg 续接的进程跟踪只有 `postrm remove`，未再执行 prerm。退出 0，包状态变为 `deinstall ok config-files`，原维护回执 REMOVED。原准入文件的 inode、元数据和摘要、七份 Agent 数据及三份 Core 文件保持，现场正常停放。

较早包的后继发行重装、历史意图跨重挂核定、Python bytecode 残留、已绑定或有业务状态及其他中断阶段仍为内部待办。原 7fd 41 输入/16 回执和原 UNKNOWN 保持，完整 Core/OSGi、typed brokers、六组件矩阵及冻结 12 父项继续原范围。父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-native-agent-postrm-only-recovery-checkpoint.json)。



## 2026-11-19 Agent 已初始化状态的同 Root 移除、purge 与重装

Agent `a500c3d` 增加 Root `prepare-retained-removal` 和 `retained-removal-status`。准备绑定原初始化 UUID、原版本、审核归档、固定二进制/单元/maintainer 摘要、原 UID/GID、Core loader 和停机状态。持久意图保持启动门禁，五个阶段回执核对同一意图摘要。只允许已停用、未绑定且无业务写入的已初始化状态通过本条路径。归档检查排空有界 tar 零填充，避免较大的 maintainer 脚本使 `dpkg-deb` 阻塞。

首个独立 Root 的归档宿主属主和镜像排除的五份文档示例分别在发布意图前触发拒绝。`4b6271a` 兼容这五份固定示例缺席，继续严格核验程序、单元和 maintainer。真实 dpkg 以一次正式源码更新沿原初始化升级，六份原文件精确，公开代码身份按原升级回执更新。唯一 remove 已通过 `prerm` 而后在 `postrm` 因组校验读取已不存在的 package-v2 标记退出 1。原现场为 `deinstall ok half-installed`，15 个已核条目及 Core 文件保持，原准入回执保留，正常停放，无再次派发。

`34d3b5f` 在移除负载后用已配对的原 GID 校验现存控制组。46 项 Linux ARM64 定向回归通过。独立 Debian 13 ARM64 正式包单次 `remove`、`purge`、`unpack`、`configure` 均 exit 0，阶段回执共享同一意图摘要。原包已删除后用同版本、同摘要归档分步重装。unpack 后仍保持启动门禁，configure 后原回执为 REINSTALLED，正式检查通过。七份原数据和初始化回执的内容及元数据保持，三个 Core 文件一致，整个过程没有自动启动。专用现场已正常停放。dpkg purge 仍报告库目录非空，已确认残留 Python bytecode，清理单独待验。

原半安装 remove 的核定续接、具有身份或业务记录的同 Root 维护、跨启动和其余故障阶段均为内部待办。完整 Core/OSGi、其余 typed brokers、六组件矩阵与冻结的全部 12 父项继续原范围。原 7fd 41 输入/16 回执和原 UNKNOWN 保持。最终父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-native-agent-retained-removal-checkpoint.json)。



## 2026-11-19 Agent 原生 remove/purge 和已初始化边界

两个独立、无外网的 Debian 13 ARM64 Root，均安装配对的 Core 7d4789fe1d 和 Agent 3547424 正式 deb。未初始化的现场使用实际 dpkg 各执行一次 remove 和 purge，均 exit 0。remove 后为 `deinstall ok config-files`，purge 后包从 dpkg 清单消失。Agent 负载和控制器移除，专用账号保留，Agent 单元停止，Core 仍安装，三个原文件摘要一致。第一次探针用了错误的服务账号名，在任何 remove/purge 派发前纠正，沿同一次安装继续。

另一个现场单次正常初始化后保持 Main、Agent 和两个 socket inactive。真实 dpkg remove 在 `prerm` 拒绝并返回 exit 1，dpkg 记录为 `deinstall ok installed`。原 11 个状态条目、其中 7 个文件的内容及元数据保持，原初始化回执、已装二进制、控制器、maintainer、Core loader 与服务状态均一致。未再次派发 remove，未派发 purge。两个现场均正常停放。macOS maintainer 契约 8 项通过。

已初始化数据的合法移除、跨中断续接、purge 和同 Root 重装仍为内部待办。原三现场、原 7fd 41 输入/16 回执及已有 UNKNOWN 保持。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-native-agent-remove-purge-boundary-checkpoint.json)。



## 2026-11-19 原生首次绑定、mTLS 与实际 Core 只读业务

在相互隔离的 Debian 13 ARM64 网关、中心及独立 PostgreSQL 验证包级联调。网关安装 Core 7d4789fe1d、GWT 1205092、Networking 4ee16c9 和修复首次绑定的 Agent 3547424。原生中心安装和显式启动均通过，标准安装器为 READY。中心单次初始化 APPLIED，独立 PostgreSQL 应用角色受限，公开 schema 由 0 表增加到 14 表。

实际 GWT 管理员各派发一次 CSR、暂存和绑定，中心单次只登记公开叶证书。两个本机 broker 各接受一次。网关正式身份指针、候选回执和完成意图字节一致，10 份源文件和独立副本摘要一致。首次绑定后通道仍为 OFF，中心无心跳。受控停止本机 Main 和 Agent 后，正式控制器授权 Kura 远程开关并配对独立 gRPC 端口；两份原回执均 APPLIED，身份和初始化保持。此前绑定 UNKNOWN 的现场保持停放。

通道显式开启一次，实际 gRPC mTLS 心跳的叶证书、generation、连接 epoch 和网关启动标识与中心记录一致，中心确认 Kura 可用。匿名客户端收到 TLS 要求客户端证书的拒绝。中心各提交一次配置列表和 ClockService 类型化读取，两个原任务通过本机 Agent 和真实 OSGi 返回 SUCCEEDED，PostgreSQL 的输入及结果均为密文。GWT 启用回包时仍显示 disconnected，显式只读刷新确认 connected，随后关闭一次，中心恢复 offline。

实际停独立 PostgreSQL 后，readiness 由 200 变 503，liveness 仍为 200。同一数据库容器和卷恢复后 readiness 为 200，中心 PID 和 InvocationID 保持。数据库标识、原登记、两条任务及其密文摘要保持，使用原 ID 只读核对，无新派发。另单独正常停止并启动 Agent，保留 OFF 版本、绑定回执和两条 SQLite 执行记录，Core 和中心进程保持。GWT 重新登录后只读读回同一绑定回执及 OFF 状态。

本轮专用网关、中心和数据库正常停放，服务已禁用，数据保留。原三现场及原 7fd 的 41 输入/16 回执保持。其余 Core/OSGi 业务、typed brokers 和完整六组件矩阵仍为内部待办。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-native-positive-mtls-and-business-checkpoint.json)。



## 2026-11-19 当前原生中心、数据库与首次绑定边界

在独立 Debian 13 ARM64 Root 当前 Core/GWT/Networking/Agent 同装。中心生产输入和上轮已验证发行包精确，console HEAD 之后仅变更检查点文档。标准安装器后端实际安装，原回执成功且无自动启动。显式启动后标准状态为 READY，测试宿主提供了读取进程摘要所需的进程可见性，中心服务本身为零 capabilities、NNP 1。独立 PostgreSQL 16.15 以密码认证，应用角色无 superuser、createdb、createrole，初始化前 0 表、之后 14 表。采用独立测试 CA 签发的中心服务证书，中心 API 单次初始化后从正式认证入口读回原 APPLIED，发布后证书和同一中心 PID/InvocationID 验证成功。Cockpit 后端已验证，未走 Cockpit 浏览器页面。

Agent 的版本化 Networking 模板实际为 root:kura-key-control 0640。Agent 3edb9b8 兼容精确模板布局，vendor 生效文件仍只认 root:root 0644。旧本机授权在创建意图及 gpasswd 派发前明确 NOT_FOUND。Agent 6dc9ae3 解决原生包历史 maintainer 复核和新包头输出，用原已装版本、二进制、bridge 和已装源码核实历史包头。已验证新包的维护控制器在受保护 Root 目录准备原操作，真实 dpkg 在同一个初始化现场升级。早期旧控制器、世界可写祖先及非 Root 归档的拒绝均留证，发生在发布维护意图之前。沿原维护编号完成升级，原初始化回执保持。沿已证实未派发的原本机授权编号完成一次 gpasswd，原材料授权随后完成，Main、Agent 和两个只读中继实际启动，远程保持 OFF。Python ARM64 Linux 42 项通过。

实际 GWT 管理员首次改密后，同一 Java CSR 只生成一次，私钥保持在网关。外部 CA 签回后中心只登记公开叶证书，GWT 单次阶段写入成功。首次绑定请求只派发一次，GWT 返回 CONNECTION_FAILURE，原结果按 UNKNOWN 保留。两个 socket 各接受一次，10 份独立源/候选文件摘要相同，Agent 生成 6 份校验派生文件，正式身份、接受回执、提交标记和待提交指针均未出现。中心原登记仍 offline，无首次心跳。保留原 CSR、候选、中心数据库、初始化和 OFF 决定。两个新现场正常停放，无重发、换号或跨 Root 查询。

Agent 3547424 修复候选经过校验后读取尚未发布回执的故障。首次绑定用待提交回执的字节构造连接配置，重新加载已提交身份仍使用原磁盘回执字节。原二进制语义在独立 ARM64 回归复现 ENOENT；修改后 36 项 ARM64 Linux 定向通过。已构建这个修复提交的正式 ARM64 deb。原 UNKNOWN 现场继续按原版本停放，完整首次绑定、原位核定、mTLS、业务读取和发行矩阵继续内部待办。原三现场、个人文件及原 7fd 41 输入/16 回执保持。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-native-current-center-and-first-bind-boundary-checkpoint.json)。



## 2026-11-19 Core HTTP OSGi keystore 生命周期与默认 Docker 原卷重启

Core 50a9028f0b 实现正式 SCR 描述声明的 `unsetKeystoreService`。解绑仅清理当前服务实例，已换绑后的旧实例通知不影响新绑定。对应 Jetty 刷新在单一执行器串行完成，关闭旧 TLS 和双向 TLS 监听，只运行配置里原有的 HTTP 端口。合法 provider 返回时按原配置恢复两类 TLS。未绑定的启动等待仍为 12 秒。组件停机终止后续刷新，等待 Jetty 收尾时释放组件锁。JDK 21 正式候选 HTTP manager 15 项通过，包括 HTTPS、mTLS、CRL、晚到绑定和旧实例解绑。

隔离原生 Debian 13 ARM64 安装从当前 Git 生成的正式 Core 包。实际 Felix SCR 暂停并启用文件 keystore provider，同一 Main PID 与 systemd InvocationID 内由服务 ID 89 变为 176。本机 443 和 4443 实际拒绝连接后恢复，443 的原证书指纹与 Core 凭据指纹保持。标准 systemd 停机用时 1.55 秒，两端口关闭。夹具禁用并停放。原生探针验证 4443 监听，mTLS 正向握手由 Jetty 测试覆盖。

默认 Docker 首次运行配对同一 Core DEB，四份预装 YOFC 部署包成功，SIGTERM 正常结束。Log4j 在 Jetty 收尾阶段已退出，保留首次退出状态与日志。同一容器的下一次启动在 Java 前被明确拒绝。只读原卷复核定位到 Core 的 `Store.stable()`，初读批准的部署包长度上限在二次核对退回默认 64 KiB，实际归档长度 10,528,481 字节。Core 7d4789fe1d 让二次核对重用各文件的原上限，保留原设备和 inode、属主、权限、摘要与换文件拒绝。ARM64 Linux 的 Core 和 Docker 合计 65 项通过。

从修复提交重建并配对的默认 ARM64 Docker 续接这个原失败卷，保持原容器失败状态。启动及修复后的同一容器实际重启均通过。四份归档均从已持久化记录装载并核对原摘要，凭据指纹、原卷与证书保持。JVM 为 UID 122、零 capabilities、NNP 1，默认 Gogo 关闭。两次 SIGTERM 停机都实测清理了原正在使用的 Jetty 工作目录，父级 Equinox 目录仍可读，均无此前的 SCR 解绑缺失错误。所有新夹具已停放。

原三现场及原 7fd 41 输入/16 回执保持。完整 Core/OSGi、其余 typed brokers、全六组件矩阵与全部 12 父项继续原范围，最终 0/12，external deferred 仍仅原三项。参见 [检查点](actual-core-http-ds-and-docker-restart-checkpoint.json)。



## 2026-11-19 当前六组件 ARM64 联合发行与默认 Docker 预装包

从当前 Git 用 JDK 21、Maven 3 和 Linux ARM64 Rust 构建 Core、GWT、Networking、Agent、中心及其安装器、Docker，同时构建发行所需的 Deployment、Wires 和四份 YOFC 部署包。Agent 使用与中心同提交打出的协议 crate，打包复核 Networking Java bridge 与 Core loader 摘要。

Debian 13 ARM64 专用 Root 用真实 dpkg 装 Core、Networking、GWT、Deployment、Wires 和 Agent。默认 Cockpit 安装器包内正式 `installer.py` 完成中心的原上传、安装、回执和摘要验收，原操作回执为 APPLIED，安装时服务未自动启动。测试最初调用了供日常配置使用的 `kura-console-setup`，命令解析阶段拒绝，之后从正式入口执行，中心安装只派发一次。Agent 在 Main 前独立初始化并启动。Main 实际 OSGi 激活 Core、GWT、NM、agent 包中外置的 bridge、Deployment 与 FileMove；Agent 和中心进程的 capabilities 均为零，NNP 为 1。中心显式启动后，同服务 UID 所见在运行二进制摘要，与包内摘要匹配；已装安装器的固定证书 HTTPS 探测确认本机 18443。当前容器宿主侧 `/proc/PID/exe` 访问被拒，安装器的标准状态仍报告 UNVERIFIED。Cockpit 浏览器入口、中心数据库、注册和 mTLS 留待联验。

默认 Docker 镜像首次启动实际发现四份预装 YOFC `.dp` 安装事件均失败。非 root Deployment Agent 试图在持久化后删除镜像自有的只读源。Deployment 5a6025b 只对启动注册表中的本地归档保留原源，将副本同步后原子发布到持久目录；主动安装和远程下载保留原行为。JDK 21 全仓 240 项通过。

重建的默认 Docker 镜像用新卷收到四份实际 OSGi 安装成功事件。另一次使用已明确失败的原 Docker 卷，以新镜像进行受控升级，同样收到四份成功事件。原卷凭据、附带文件指纹和 HTTPS 证书准确保持，两次均核对镜像只读源、私有持久副本和注册表。默认 Gogo 端口关闭，JVM UID 122、无 supplementary group、capabilities 为零、NNP 为 1。原失败容器、新运行容器和 Debian 验证现场已正常停放。修复后的两个 Docker JVM 均在停止时记录 Core HTTP DS 缺失 `unsetKeystoreService`，列入内部待办。

全六组件跨布局及安装、升级、移除、purge、中断矩阵，完整 Core/OSGi 业务及其余 typed brokers 继续内部待办。原三现场及原 7fd 41 输入/16 回执保持，历史 UNKNOWN 沿原记录。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-current-six-component-arm64-release-checkpoint.json)。



## 2026-11-19 Deployment 换包门禁跨系统管理器重启

Deployment fddf031 用持久、事务自有的 systemd generator 建立早期 Main mask。generator 只向 systemd 的 early 输出目录发布 mask，启动时无需已装 Deployment 代码或读取 /opt。Debian 维护只有在同一 Root、原事务文件、generator 及锚点的 inode 和摘要都核对后才续接；配置完成只清理自有 generator。管理员 linked unit、vendor 文件及 Root 原配对保持。旧格式回执保留同 boot 校验。

Debian 13 ARM64 一个独立 Root 以管理员 linked 布局真实 unpack。权限夹具造成实际 half-configured，gate 保持。原测试最初把 FragmentPath 当作解析后的目标，随即按 systemd 实际返回的管理员链接路径验证，未重复创建链接或包操作。实际 systemctl soft-reboot 将计数 0 增到 1，dbus invocation 变化，内核与原 Root 指纹保持。原 generator、回执、链接及目标文件精确。重启前后真实 Main start 均被拒绝。随后对相同字节的异 inode generator 验证拒绝释放，恢复本次自有链接并修正测试权限后，原 dpkg configure 成功。只移除本次 generator 和生成的 mask，管理员链接、Core 凭据和 vendor unit 保持。

另一独立 Debian 13 ARM64 vendor 现场在实际 dpkg unpack 后正常停止并重新启动整个容器。新的 PID 1 出生时间和容器 StartedAt 已核对，仍用原内核，Root 设备号与 inode 匹配。新 systemd 启动时原 gate 再生成 mask，实际 Main start 被拒绝。原 configure 成功，保持既有布局。两个现场均无 Main 执行，正常停放。JDK 21 全仓 239 项通过。

实际硬件冷启动、换设备后的 Root 恢复、旧格式跨 boot、其他 launcher 和完整六组件矩阵仍待验证。本次管理员 linked 布局用于验证换包保护与布局保留，未在该布局启动业务。原三现场、原 7fd 与历史 UNKNOWN 保持。全部 12 父项仍 0/12，external deferred 仅原三项。参见 [检查点](actual-deployment-main-gate-restart-checkpoint.json) 和 [systemd generator 文档](https://www.freedesktop.org/software/systemd/man/latest/systemd.generator.html)。



## 2026-11-19 Deployment 正式 Main 换包准入与半配置续接

Deployment a32aa7e 将 Main 生命周期接入 Deployment 的 Debian 换包。活动 Main 或仍有启动作业时拒绝替换。Main 停止后，维护脚本持久绑定同一 Root、boot 与本次 runtime mask 的 inode，并验证 mask 生效，再允许替换。configure 成功才释放本次自有 mask。既有管理员 mask、Core vendor unit 和 Root 配对保持。preinst/postrm 内嵌同一段正式检查源码。未配置的新包可按正常 dpkg 移除，前提是未创建 FileMove 业务状态、容纳它的服务保持静止。

独立 Debian 13 ARM64 从已装 Deployment 8b6fcd0 和真实活动 Main 开始。在实际 dpkg upgrade 入口拒绝更换，旧 JVM PID/出生时间、实际 OSGi provider、包版本和已装两份 JAR 完整保持。旧 prerm 的 socket 暂停经 dpkg abort 回到原 socket 状态。用标准 systemd 停止专用旧 Main 后实际 unpack 成功，新的临时 mask 与记录精确，真实 Main start 被拒绝。用独立测试目录权限冲突造成实际 dpkg half-configured，现有 gate 与 inode 保持。仅修复测试权限后正常 configure 原包，释放相同 inode 的 mask。正式候选两份 JAR、gate、broker、unit 均与包精确；新 Main 真正加载 FileMove provider。Core canonical key、provisioned.json 和 vendor Main unit 保持。Maven/JDK 21 全仓 239 项通过。

另一个新隔离 Debian 13 ARM64 Root 用标准 dpkg unpack 后直接 remove，保留独立管理员 runtime mask 的完整所测指纹，Core 保持安装，没初始化 FileMove 状态或启动 Main。两个新现场均正常停放。上一轮业务动作及 UNKNOWN 保持。当前覆盖 vendor 布局和同 boot 续接；跨 boot、其他合法布局/launcher、其余 provider 和完整六组件矩阵仍内部待办。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-deployment-running-main-cohort-checkpoint.json)。



## 2026-11-19 受保护 FileMove MOVE 原源清理和实际丢回复

Deployment 8b6fcd0 将目标发布与源清理分别记录。合法 Main 在提交前同步原源路径、设备号、inode、时间与摘要，只把原意图摘要交给 Root actor。目标同步并提交后，actor 生成只读证明，绑定同一个 Root、作业、源意图以及已发布目标的 inode 与摘要。Main 核对目标与源的原身份再清理，并独立确认原清理回执。源未确认时维护保持待办，同一受保护目标由原作业占用。旧协议的受保护 MOVE 需要更新 provider，旧原记录留存可读。

同一 Root 可用已安装 FileMove JAR 的 `org.eclipse.kura.internal.hook.file.move.ProtectedFileMoveSource JOB`，由非 Root 部署属主沿原作业完成源清理。若目标证明还没写，先由 Root 用 `broker.py reconcile JOB` 核定原发布。随后本机 Root 可用 `broker.py ack-source JOB` 核对持久源结果。两个恢复入口均沿原记录。替代 inode、未确认目标和缺失清理证据分别拒绝。

Debian 13 ARM64 用当前 Git/JDK 21 正式安装并核对两份 OSGi JAR、broker 和 unit。实际 Main 对 71660 正常 MOVE，原目标和源清理确认齐全。对 71661 使用 fixture-only systemd drop-in，加载已装的原 broker，在原目标和只读证明落盘后退出 79。原 Main 观察到真实丢回复，源保持，Root 查询为 DESTINATION_APPLIED_SOURCE_PENDING，过早确认与实际 dpkg remove 被拒绝。第一份测试替代文件带宿主属主并被拒；Root 所有、同字节的另一 inode 再被独立拒绝。用专用夹具构造源 inode 已进入原暂存名的边界，并在原路径建立独立新文件。正式非 Root Java 恢复只清原 inode，新文件与目标精确。Root 确认原结果后同作业读回 ALREADY_APPLIED。零目标重派，原 Main 正常停机，Main 与 socket 禁用，独立现场正常停放。Maven/JDK 21 全仓 239 项通过。

源重命名边界由专用进程构造；真实丢回复由实际 Unix socket 上的原 broker 进程退出触发。跨启动或挂载配对、协议不同时的包/运行中 JVM 联合切换、初装半配置及实际云通知仍待验。其他受保护位置、完整 Core/OSGi、其余 typed brokers 与全部六组件发行矩阵继续原范围。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-deployment-protected-filemove-source-checkpoint.json)。



## 2026-11-19 FileMove 原发布核定和 Deployment 包维护

Deployment bd3fbec 保存同一原批准和暂存文件的设备号、inode。原领取、候选发布记录及终态均用同目录原子创建。Root 可用 `/usr/bin/python3 -I -B /usr/libexec/kura-filemove/broker.py reconcile JOB` 核定。只有正式目标可证为原审阅副本时才发布原结果。若原无覆盖动作停在硬链接建立后，核对正式目标与原暂存链指向同一 inode，只移除确切的暂存名。旧领取没有候选记录或当前可见文件无法配对时保持 UNKNOWN。此动作只核定目标发布。

Debian 13 ARM64 当前 Git/JDK 21 正式 deb 标准安装，核对已装两份 OSGi JAR、actor 和 unit。两个专用 Linux 进程加载正式已装发布代码，分别在覆盖目标已同步但结果尚未写入，以及无覆盖硬链接已创建但尚未移除暂存名时退出。两个原作业均为 UNKNOWN。以相同字节的替代 inode 做负对照，保持 UNKNOWN 且原领取、发布证据精确。回到原路径后在同一 Root 沿原作业明确核定。覆盖目标的完整指纹保持，无覆盖目标保留 inode、字节、属主、mode、mtime，移除原暂存硬链接时 nlink/ctime 变化。零重发或跨 Root 查询。

未决时，实际 dpkg remove 和 upgrade 都在建立维护围栏前被拒绝，原部署包、socket、actor 进程与回执保持。核定后，实际标准升级保留原已禁用、inactive 的 socket；标准 remove 与 purge 退出 0，正式 broker 和 unit 移除，两个目标、Root 审批及发布回执精确保留。Main 本次未启动，最终仍禁用，现场正常停放。Maven/JDK 21 全仓 239 项通过。

本轮未重复上一检查点的真实 Main FileMove 业务。单独的真实 Main 业务证据在上一检查点。MOVE 源清理跨中断恢复、真实客户端丢回复、较早未带维护门禁版本的完整迁移、初装半配置及全 provider/launcher 继续内部待办。最初的原 71456 停放现场保持。完整 Core/OSGi、其余 typed brokers 和全部六组件矩阵保留。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-deployment-protected-filemove-recovery-checkpoint.json)。



## 2026-11-19 FileMove 受保护路径和原作业回执

Deployment 2a63783 为 `/opt/eclipse/kura-deployment-files/` 的直接子项使用独立的 systemd Unix socket 和 actor。普通目的地的 COPY/MOVE 保留现有入口。受保护请求使用 DEPLOY-V2 解析得到的原作业号。actor 校验内核 peer credentials、pidfd 和 systemd 记录中的同一活动 Main。Root 审批绑定本地 Root、原作业号、目标名、动作、是否覆盖、长度及 SHA-256。可用已装 `/usr/bin/python3 -I -B /usr/libexec/kura-filemove/broker.py authorize JOB COPY|MOVE OVERWRITE NAME SIZE SHA256` 审批，OVERWRITE 为 0 或 1，`status JOB` 原地只读。actor 不解析源路径，只接收有界载荷。正式目标以原子操作发布。原领取记录先于修改落盘，终态回执后于目录同步。MOVE 只在当前 actor 明确确认后移除同身份源，疑似已提交结果沿原作业保留。

隔离 Debian 13 ARM64 上从当前 Git/JDK 21 正式安装。包中及实际已装的两份 OSGi JAR、broker 和两份 systemd unit 核对。合法 Main 内实际 FileMove OSGi hook 完成一次原子覆盖 COPY 和一次新目标 MOVE。普通旧 MOVE 保留。Main 直接写保护目标、同 UID 的外部进程、无签发和错摘要均被拒绝。实际 actor 的能力位图均为零、NNP 为 1。对第 71456 号原 MOVE 用目录内挂载的合规普通文件制造 rename EBUSY。原领取已落盘，目标和源精确，客户端得到 UNKNOWN，零重派。Main、actor 与 socket 正常停止，原 Root 同作业读回仍为 UNKNOWN，两个旧目标源完整保留。现场 Main 与 socket 禁用后正常停放。Maven/JDK 21 全仓 239 项通过。

本轮是固定受保护目录、正式 Main 内 hook、Debian 套件安装及受控 rename 失败的验收。真实云通知、进程丢回复、目标发布后中断、MOVE 源清理恢复、保留 socket 的禁用状态、未决维护准入及 Deployment 的升级/移除/purge 仍待验证。其他受保护位置、完整 Core/OSGi、其他 typed brokers 和完整六组件矩阵继续原范围。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-deployment-protected-filemove-checkpoint.json)。



## 2026-11-19 历史 SystemUpdate 原文件纳管和无 Verifier 发布

Deployment 3985bfa 增加两步纳管。仅在核实原作业从未派发后，本机 Root 用已装 JAR 的 `org.eclipse.kura.core.deployment.download.SystemUpdateExecution --adopt-undispatched` 签发。参数依次为用于纳管的 UUID、原作业号、当前配置下载目录下的规范脚本绝对路径、Root 审阅副本路径和摘要，成对时再传 Verifier 审阅副本路径和摘要。使用同一个 UUID、原作业号、规范路径，由非 Root 部署存储属主调用 `org.eclipse.kura.core.deployment.download.SystemUpdateLegacyMigration`。配对核对同一个 Root、路径及每份摘要，纳管只登记原文件身份。发现原派发文档、用过的领取记录或现有其他发布回执时保留现场。仅凭旧文件存在或缺少派发文档无法认定原作业未执行。

正常无 Verifier 下载也持久记录原作业及发布 UUID。其授权只包含批准的脚本；同位点或授权出现意外 Verifier 时拒绝。单文件更新成功后报告该原作业 COMPLETED。成对位点保留 Verifier 合同和相关授权。两类更新均经原派发记录。

独立 Debian 13 ARM64 Root 先标准安装上一正式包，在旧包上准备历史文件和对应未派发证明，再标准升级到从当前 Git 构建的包。实际已装的发布、审批和纳管入口保持历史文件字节、inode 与所测元数据。Root 执行纳管按角色被拒绝，存储属主登记成对和单文件两个原作业。带旧派发文档的第三个位点拒绝纳管，原文档和载荷精确，无审批和执行。实际 Main 中两个旧作业各执行一次原主动作，成对作业再执行一次 Verifier。通过同 Root loopback HTTP 下载另一无 Verifier 的新作业一次，按原发布 UUID 授权并执行。所有实际子进程的 CapEff 为零，NNP 为 1；原三作业号各获一次本地探针记录的 COMPLETED。Main 正常停止、禁用，现场正常停放。Maven/JDK 21 全仓 239 项通过。

未知历史结果保持当前判定。同一 Root 启动切换、实际云端通知及硬断电仍待验证。完整 Core/OSGi、保护目标的 FileMove、其他 typed brokers 和完整六组件矩阵继续内部待办。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-deployment-system-update-legacy-admission-checkpoint.json)。



## 2026-11-19 SystemUpdate 原授权签发续接

Deployment 05be6d2 为本机 Root 签发增加原作业锁和持久签发意图。校验审阅载荷后先同步原授权意图，再逐份以原子替换发布首次出现的定稿副本。后续只核对已存在副本，按原摘要补齐缺失项。两份均精确后，以原意图发布正式授权。路径或原 UUID 不符时拒绝续接。显式创建并设置授权、定稿和目录权限，适用 Root umask 000 和 077。已完成的授权再次核对返回 ALREADY_APPROVED。

在全新的隔离 Debian 13 ARM64 Root 用当前 Git、JDK 21 正式 deb 及已装 JAR 验证。第 71237 号在 umask 077 下正常签发，正式回执 0444、定稿 0555。为第 71238 号构造审阅件目的地类型冲突，实际签发器先保留原意图和第一份定稿，正式授权未出现。不同 UUID 被拒绝且原内容、元数据精确。保留测试阻挡物后，沿同一 Root、同一 UUID 只补第二份并发布正式授权。第一份定稿的 inode 和元数据精确，原意图 inode 成为正式授权。两组原部署回执及载荷保持，零脚本执行。此 Root 禁用 Main 并正常停放。Maven/JDK 21 全仓 236 项通过。

本次覆盖正常签发和中途文件系统拒绝后的原地续接。未对本次发行重复运行上一检查点的 Main 及脚本场景。硬断电、跨启动或跨挂载、历史无回执脚本纳管、保护目标的 FileMove 委派、完整 Core/OSGi 业务及六组件矩阵继续原范围。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-deployment-system-update-approval-recovery-checkpoint.json)。



## 2026-11-19 SystemUpdate 本地执行授权与原派发回执

Deployment ee339f3 在安装和 Verifier 入口核对已提交的原发布回执。本机 Root 明确审阅两份载荷，并用已装 Deployment JAR 的 `org.eclipse.kura.core.deployment.download.SystemUpdateExecution` 授权。参数依次是原发布 UUID、作业号、规范化的已发布脚本绝对路径、两份 Root 所有的已审阅副本的绝对路径及各自 SHA-256（每份路径紧跟该份摘要）。授权绑定本地 Root、原 ID、作业、路径和两份摘要。Main 从 `/opt/eclipse/kura-deployment-approvals/<作业号>` 的只读边界启动定稿载荷。固定 setpriv 销权并设置 NNP，取消通用特权命令服务依赖。两种动作都在启动前持久化原领取记录。Verifier 只有在同一更新成功且通知作业、文件与发布者匹配时可运行。未定态保留原领取记录并拦截重派、退役和同位点替换。

Debian 13 ARM64 同一隔离 Root 以 JDK 21 当前 Git deb 正常升级。第一次候选受 Root 命令 umask 影响产生 0666 授权，实际 Main 拒绝且零派发。按原摘要逐份核对后，只修正原授权 mode 为 0444，原 UUID、文件字节与 inode 保持，再用标准 dpkg 升级到显式指定文件权限的最终候选，核对正式包和已装两份 OSGi JAR。未授权对照零执行。实际 Main 中第 71192 号原作业的更新和 Verifier 各执行一次，UID 为 kurad，CapEff 为零，NNP 为 1，仅向探针提供的通知端一次报告 COMPLETED。第 71193 号脚本在原领取记录落盘并输出一次后停住，精确核对 PID、出生时间及 Main 的父子关系后仅终止这一个进程。原记录回报 UNKNOWN，零 Verifier、零重发，原数据和授权完整保留。Main 正常停止并禁用，新 Root 正常停放。236 项 Maven/JDK 21 测试通过。

本轮验证使用受控惰性载荷、实际 Main 和本地观察通知。最终候选读取了沿用的两份授权，显式 mode 的新签发全链尚未重测。无成对发布回执的历史脚本现在保留文件并阻止执行，其原地合法纳管、授权中断恢复、跨启动或跨挂载配对、运行中脚本所需的粗粒度权限替代及真实云端通知交接继续内部待办。受保护 FileMove、完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 与完整安装升级移除 purge/中断矩阵仍在原范围。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-deployment-system-update-execution-admission-checkpoint.json)。



## 2026-11-19 原 SystemUpdate 混合态本地恢复

Deployment 11f4c37 增加仅本地部署存储属主可运行的恢复入口。逐份验证原 ID、文件副本、当前文件及待保留候选，先持久化 ROLLING_BACK 决定，再将原 inode 恢复到对应位置。中断后同一入口只补仍缺的恢复步骤，原候选和回执保留。若两份候选已与原发布精确配对，沿原提交核定；恢复完成的位点留有 ROLLED_BACK，继续拒绝下载复用、安装、Verifier 及替换。恢复入口不负责重新签发原位点执行授权。

重新启动前一轮保留的实际 Debian 13 ARM64 Root，原混合态、第 42 号已提交和第 43 号已退役位点均精确，Main 仍禁用。用 JDK21 从当前 Git 构建并正常 dpkg 升级 Deployment 到 11f4c37，Core 套件、两个已安装 JAR 和三份 Core 保护文件核对。UID0 拒绝且无状态变化。由 kurad 调用正式包的本地恢复入口一次，沿第 41 号原发布 ID 将旧 Verifier inode 恢复到正式路径，内容、mode、属主、mtime 保持，重新硬链接使 ctime 变化。被替换的候选以原 inode 保留，旧更新文件及另两个位点完整精确。此前的部署请求、更新脚本、Verifier 及 HTTP 均未重发或执行。

实际已装 Main 复核旧内容、恢复后禁用执行和下载复用、其他已提交位点仍可准入。随后正常停止，Main 保持禁用，原容器正常停放。全仓 JDK21 构建通过 236 项。恢复过程再次中断在单元测试覆盖；实际硬断电及发生设备号变化的跨挂载恢复尚未验。恢复后的再次准入、受保护 FileMove 与 SystemUpdate 执行授权、完整 Core/OSGi 和六组件发行矩阵继续内部待办。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-deployment-pair-original-root-rollback-checkpoint.json)。



## 2026-11-19 SystemUpdate 成对发布与同 Root 中断核定

Deployment 62a0d36 对更新文件和 Verifier 先持久化同一发布意图、原文件副本位置和指纹，再更新两个正式文件。两次 rename 和终态回执各自同步到持久目录。下载读取、安装和 Verifier 共享 per-slot 进程及文件锁。原发布意图未核定时，拦截执行和重新下载。当前路径的两份内容及 inode 均精确符合原意图时，可用原 ID 确认提交。正常显式退役也有持久记录，受控删除两份载荷。早期无回执旧文件沿既有入口处理。

从当前 Git 和 JDK21 构建 Deployment，Debian 13 ARM64 正式安装 Core 2a3b588e63 和 Deployment 62a0d36。已装 Deployment/FileMove JAR 均与正式包及本次构建精确。两个专用进程调用已安装的 prepare 后，分别在第一份、全部两份文件实际原子替换后直接退出，保留同一 Root 的原记录和旧文件。合法 Main 读取第一个场景时拒绝安装及 Verifier 的 executor，调用为 0，请求也未重发到 HTTP。第二个场景使用原 ID 写 COMMITTED，两份已落盘文件的字节、inode 及元数据精确，无再次替换。另一个正常请求实际通过两次 loopback HTTP 完成成对发布，显式退役后留有 RETIRED 回执且两份正式载荷均消失。脚本执行为 0，Main 正常停机、禁用，现场已停放。Maven/JDK21 全仓通过 233 项。

本轮过程故障由专用探针触发。只完成一份的旧位点仍受控保留，明确的恢复动作、跨启动/跨挂载身份核定、后续执行授权、受保护 FileMove 目的地委派及完整发行矩阵继续内部待办。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-deployment-paired-publication-interruption-checkpoint.json)。



## 2026-11-19 Deployment 校验暂存与实际 FileMove 交接

Deployment 715f48e 与 efa0ca9 将下载和 verifier 的文件名限制为受配置目录下的直接子项，拒绝符号链接和非普通文件。下载先写同目录暂存、校验和同步文件，再分别原子替换正式路径。传输或校验失败留下已有文件，成功发布后才调用 postDownload。异步完成通知等到发布与 hook 结束，同步 pending 查询在传输结束后仍报告进行中。独立安装请求检查它实际指定的产物路径。

当前 Core 2a3b588e63 与 Deployment 715f48e 正式 deb 在同一个 Debian 13 ARM64 隔离 Root 首装，然后标准 dpkg 升级 Deployment 到 efa0ca9。包中、当前 Git 构建产物与已安装的 Deployment/FileMove 两个 OSGi JAR 精确。首个探针缺少 KuraPayload 导入，首轮无发布，保留原诊断和文件。修正探针后在当前合法 Main 实际走同容器 HTTP 和已装 FileMove 服务，共六次请求。新内容校验后复制；校验失败保留原字节、inode 且不调用 hook；verifier 失败保留两份旧文件；两份均校验成功时分别发布。两条 SystemUpdate 路径均未执行脚本。五份原资料指纹精确，Main 正常停机、禁用，现场已停放。Maven/JDK21 全仓通过 229 项。

当前两份文件各自原子发布；需要进一步实现跨 verifier 和更新文件的持久提交、覆盖中断核定、SystemUpdate 执行授权及受保护 FileMove 目的地的窄委派。完整 Core/OSGi、其余 typed brokers、六组件联合发行和全生命周期矩阵继续内部待办。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-native-deployment-staged-publication-checkpoint.json)。



## 2026-11-19 watchdog Debian 维护与正式 Main 停机准入

Core 2a3b588e63 将 Debian preinst、postinst、prerm 和当前 systemd ExecStopPost 的 watchdog 动作接入同一固定 helper。helper 有界读取旧 marker，核对文件权限与身份，并只接受 Linux sysfs 证实的 watchdog 字符设备。固定保活和 Magic Close 动作通过核对后的设备描述符写入。Maven 将 helper 精确嵌入三份脚本，正式 unit 与已装 helper 入 generation 清单。

当前 Git/JDK21 ARM64 deb 在实际 Debian 13 隔离 Root 中验证。普通文件类型的测试记录导致实际 preinst 拒绝，原测试文件及状态精确。移除人工测试记录后完整解包，由于基础镜像缺少 chrony 依赖而留在 unpacked。用 Debian 发行包补齐依赖，在同一 Root 执行 configure，Chrony 保持 inactive。正式 Main 和 watchdog OSGi bundle 实际 ACTIVE。

实际 prerm 再对人工普通文件类型记录拒绝，原 JVM PID/出生时间、文件与配对载荷精确，reboot/key/clock 三围栏未建立。清除测试记录后标准 Main 停机成功，正式 helper pulse 的 ExecStopPost 退出 0，原凭据和正式载荷保持，现场禁用 Main 并正常停放。macOS 36 项，Linux ARM64 14 项通过。

该 Root 无真实 watchdog 设备，本次实际硬件写入为 0。正向实机设备保活、Magic Close、nowayout、热插拔、旧已安装 unit 和 tar 安装器转换继续内部待验。完整 Core/OSGi、其余 typed brokers、六组件联合发行与全生命周期矩阵仍在原范围。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-arm64-watchdog-maintenance-admission-checkpoint.json)。



## 2026-11-19 Docker ARM64 非 Root launcher 与原卷升级

Docker 34fabd8 的正式镜像入口把 Root 限于配对检查、密钥准备和对固定应用目录交接。持久 canonical key 和两份回执保持 Root 所有，JVM 仅读取本次独立运行目录下同摘要的 0400 凭据。默认 Gogo TCP 端口关闭。实际 PID 1 为 UID/GID 122 的 JVM，无 supplementary groups，全部五类 capability 位图为零，NNP 生效。普通日志和审计日志在 Root 保护父目录下由 kurad 创建，实测均为 0600。实际请求 `/admin/auth` 返回 200。初始 Root 使用 CHOWN、DAC_OVERRIDE、SETPCAP、SETUID、SETGID 五项测试启动能力，JVM 持有原卷的同一实例锁。

从当前 Git 经 Maven/JDK21 构建正式 ARM64 镜像，四份正式 deb 与此前同 Git 产物指纹精确，macOS 与实际 Alpine 各 26 项通过。空卷、已中断的原卷、此前 UID0 正常运行过的旧卷三条实际路径通过，三个正向容器均在停机超时前退出。空卷的第二实例在原 JVM 运行时被拒绝，原进程凭据与 HTTPS 证书保持。正常旧卷升级保留了 canonical key 和两份回执的完整指纹，TLS keystore 字节、inode、mode、mtime 与已服务 TLS 证书保持，TLS 文件按运行边界转交 kurad，属主和 ctime 变化。

原中断卷保留了两次入口拒绝。先修正 OverlayFS 父子目录交接顺序，再修正运行凭据先设 mode、再移交的次序。随后沿原卷完成 JVM 真正启动，canonical key 和两份回执自第一次失败保持。该卷首次 JVM 启动前的 TLS keystore 字节在加载期间变化；之后最终镜像保留了该卷实测的已服务证书及同份 keystore。不同进程阶段的证据均已保留。

本次只覆盖显式跳过 YOFC DP 且外网络隔离的 ARM64 Docker 入口。持久卷的其他布局、权限边界、其余 provider/launcher、完整六组件联合安装升级移除 purge、完整 Core/OSGi 和其余 typed brokers 继续内部 pending。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-arm64-docker-nonroot-launcher-checkpoint.json)。



## 2026-11-19 当前 Git 的 Docker ARM64 发行与同卷续接

Docker 6a8a719、a989d3c、fae4711 强制检查四份 deb 的包名及架构、把实际输入指纹写入镜像，并在运行引导前校验 Root 所有的 Core 密钥策略模块及对应清单。缺失依赖、创建账号、解包和配置失败直接终止构建。实际错包构建在解包前拒绝且未生成镜像。可显式指定运行层 Alpine 镜像源和候选镜像名。YOFC DP 默认继续纳入；本次验证显式使用 `-Ddist.dp.skip=true`，过期 DP 不会随该模式混入。

从当前 Git 用 JDK 21 构建 Core fafc5b3a6b、GWT 1205092、Deployment c6e1fd2 和 Wires 93f318b，Maven 产出的 ARM64 镜像内四份 deb 记录均与实际构建包精确。两次隔离容器启动实际观测 Core、GWT、Deployment 和 Wires 对应 bundle 均 ACTIVE，HTTPS `/admin/auth` 均返回 200。第二次沿同一个数据卷启动，canonical key、两份 marker、HTTPS keystore 的内容及元数据精确，实际服务 TLS 证书摘要相同。两次标准 Docker stop 均在超时前退出且退出码 143；明确核对了启动配置中的关闭钩子，未另测每个框架停用回调。另保留首个缺少自身 hostname 映射的隔离容器和卷，该容器未提供 HTTPS，退出码 137。

macOS 和实际 ARM64 Alpine 各通过 24 项契约检查。两个正向容器使用零 capabilities、NNP 和无外部网络的测试参数，当前镜像 JVM 仍以 UID0 运行。networking 普通和 firewall-only 变体本次仅完成构建；native Agent、console 联合配对、其余 Docker 布局和 YOFC DP、其他 provider/launcher、dpkg 安装升级移除 purge、真实中断核定、完整 Core/OSGi 和其余 typed brokers 仍属内部 pending。冻结父项 0/12，external deferred 仅原三项。见 [检查点](actual-arm64-docker-current-core-gwt-cohort-checkpoint.json)。



## 2026-11-19 Chrony 发布中断与 Debian 提前准入

Debian 13 ARM64 隔离 Root 从当前 Git 正式安装 Core 969c016ced。在实际 OSGi 配置更新中，于发布程序创建暂存文件时挂起原 clock actor。发布程序将候选和原副本落盘后，只终止原 actor。Chrony PID 及进程出生时间不变，实际 daemon 未加载候选。原 namespace 与请求只保留原 intent、prepare、commit-intent 及 sender pending/issued。原请求读回 UNKNOWN，未派发重载或重发。已安装的时钟 quiesce 返回 UNRESOLVED_CLOCK_OPERATION，原现场写入保持关闭。

Core fafc5b3a6b 为 preinst 和 prerm 增加配对只读检查，先核已存在的原时钟记录，再进入 reboot 或 key 维护。早期检查既不建立 namespace，也不停止进程。现构建 ARM64 候选包的两个控制脚本均与源码精确。直接运行候选包的正式 prerm，原中断 Root 拒绝卸载准入，Main 与 Chrony 原 PID、原文件和证据精确，三个维护围栏与 retained/preserve 均保持未创建。此次验证没有调度候选 dpkg 事务。

标准 Main 停机后原 UNKNOWN 与已落盘文件保持，试验 bundle 撤下，现场禁用并正常退出。macOS 与 Debian ARM64 各 58 项通过。发布中断之后的原地核定、提前只读检查与最终 quiesce 之间的并发边界、其他 provider/launcher、完整 Core/OSGi、其余 typed brokers、六组件及发行矩阵继续内部待办。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-chrony-publish-interruption-and-early-maintenance-admission.json)。



## 2026-11-19 Main 有序停机与实际 Chrony stop

Core 969c016ced 的正式启动配置启用 Equinox 关闭钩子。已有 `KillMode=control-group` 密钥发布门禁保留。配对同步 ExecStop 仅向 systemd 确认的原 Main pidfd 发一次终止信号，等待 JVM 停用 OSGi 并退出，再由 systemd 清理进程组。Root 配对清单核对固定停机程序，Core 有序停机期间保持时钟 broker 可用。

Debian 13 ARM64 从 Git 和 JDK 21 构建并安装，核对正式 JAR、配置模板、vendor 单元和停机程序四份载荷。从已运行 Chrony 进入无文件变更的 Core profile，单次标准 `systemctl stop` 耗时约 3.0 秒。原 JVM 内实际 bundle 的 stop 回调发生，Core cgroup 清空，Chrony 正常退出，原 namespace 下只有一份终态 CHRONY_STOPPED，sender 和 actor 回执精确。六份原文件、快照和 clock actor 进程均保持，零改时及持久配置更新。

专用测试 bundle 撤下，现场禁用且正常退出。真实停机中断与未决结果核定、其他 provider/launcher 的停机行为、完整 Core/OSGi、其余 typed brokers、完整六组件和发行矩阵继续内部待办。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-core-framework-typed-stop-checkpoint.json)。



## 2026-11-19 Chrony 持久化配置与活动 daemon 重载

Core fd3ff3b4d1 让运行中的成对 Chrony 在新文件发布后沿同一配置事务重载一次。只允许原 clock actor 对经过配对的 Chrony vendor 单元发出固定 restart，随后核对新进程出生时间、原单元和已发布内容。发布后无法确认则保留原提交意图。非空配置让 Chrony 使用其自身的调时策略，Core 不另外派发 makestep。旧权限规则仅在原维护记录和旧 actor 成对时迁移。

Debian 13 ARM64 同一新 Root 使用现构建的 244c3068a6 与 fd3ff3b4d1 标准升级，七份原文件元数据及原历史精确，13 份载荷配对。合法 systemd Main 的实际 OSGi ConfigurationService 更新一次，当前配置与新快照回读精确。已运行的 Chrony 由 PID 1914 成为 PID 2784，实际 chronyc 查询确认候选离线时间源。一次 CHRONY_CONFIGURED，原配置字节及回执保留，两次 daemon 启动均显式禁用改时，零 step 请求。

Main 正常停止后快照、已发布配置和原回执原样。Chrony 仍保持同一运行进程，未观察到 typed stop，停机交接继续内部待办。专用测试 bundle 移除后现场禁用并正常退出。发布后中断的实际原地核定、其他 Chrony 布局、完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 和全发行矩阵继续。冻结父项 0/12，仅原三项 external deferred。见 [检查点](actual-chrony-configuration-service-active-reload-checkpoint.json)。



## 2026-11-19 Chrony 类型化配置发布

Core 244c3068a6 将 Chrony 配置从 JVM 的直接文件操作迁移到配对的发布单元。固定 Debian 配置路径由零 capability、NNP 的独立 Root 服务写入，调用者必须是已配对的 clock actor。NTP 源和支持的校时参数由 broker 类型化检查，原系统路径、权限和其他 Root 管理指令保持。变更先用实际 chronyd 校验，按原请求 ID 保留原字节，再原子发布。相同配置只读确认，发布结果不明时沿原 ID 查询。

从当前 Git 用 JDK 21 构建正式 ARM64 deb，在 Debian 13 与 Chrony 4.6.1 实际安装并核对 13 份配对载荷。标准 systemd Main 内实际 OSGi 读取 Clock 配置，使用已装 provider 的初始化入口。一次配置发布 APPLIED，相同内容零新请求，额外 include 产生确定 EPERM。原文件副本字节精确，默认 chronyd 解析读回实际配置，直接 Root 读 socket 也被拒绝。Chrony 没有启动和改时。Main 正常退出后两份原回执与文件精确，测试 bundle 撤下，新现场禁用停放。

本轮验证止于实际 provider 初始化、发布及解析。通过 ConfigurationService 持久化业务更新、active Chrony 的后续加载、其余发行布局和真实中断核定仍是内部 pending。完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher、安装升级移除 purge 与全部 12 父项维持原范围。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](actual-typed-chrony-configuration-checkpoint.json)。



## 2026-11-19 Core 安装器内阶段续接

Core 5e4f795fdd 把布局、broker、运行文件、HTTPS 身份与权限设置分成五个固定步骤。每步先持久化意图，成功后持久化回执。回执绑定原 Root、维护 ID、包版本、控制脚本与原恢复副本。标准 configure 读取已完成回执，仅继续尚未派发的步骤。

在 Debian 13 ARM64 实际安装与当前 Git 配对的 deb。布局已完成和 HTTPS 已完成时分别中断，同一维护 ID 最终安装完成。五对步骤回执、原 intent、prepared、ready 和唯一 package-history 齐全。先前回执未重写，原密钥与 HMAC 秘密、时钟账户和已生成 HTTPS 身份保留。

独立现场在 keytool 已启动且仅有 HTTPS 意图时中断。标准 configure 返回 1，原围栏、意图及文件观察值保持，未重复派发。两个新现场均禁用 Main 并正常停放。macOS 与 Debian ARM64 分别通过 113 项包契约测试。

步骤内未确认结果的原地核定仍是内部 pending。完整 Core/OSGi、其余 typed brokers 及六组件/provider/launcher、剩余发行与中断矩阵继续。冻结父项 0/12，external deferred 仍为原三项。见 [检查点](actual-core-inner-installer-recovery-checkpoint.json)。



## 2026-11-19 原旧包半配置现场同 Root 恢复与实际 Main

原 43156466fe 半配置现场在同一 Debian 13 ARM64 容器内，仅在重新引导时临时屏蔽 Main，随后恢复原启动选择。原维护 ID、原文件指纹与现场连续。overlay 重新挂载导致设备号一致映射，其余八项原元数据逐项核对。Core cbf7df7fa6 正式 deb 经一次标准 unpack 和 configure 升级恢复，原 install 目的保留。同一原 ID 最终一份 package-history 和三份阶段回执。7 份原运行文件联合核对通过，原业务请求、密钥及 clock 账户保持。

安装与当前 Git 配对的正式 GWT 包后，用标准 systemd 在同原 Root 启动 Main。实际 JVM 内 OSGi ConfigurationService 获取 Clock provider 配置，CryptoService 完成内存加解密，GWT 3.0.0.1205092 处于 ACTIVE。实际 HTTPS 回环经原证书固定校验，认证资源返回 200，未认证 console 请求返回 302。Main NNP1、无 CAP_SYS_TIME 与 CAP_SYS_BOOT。正常停止后原回执和运行文件再次精确核对，移除了专用测试 bundle，Main 禁用，容器正常退出。

旧包半配置恢复与此 Main/GWT 组合通过。安装器内部未解决结果、其余 Core/OSGi、typed brokers 和完整六组件/provider/launcher、剩余发行生命周期与中断点继续内部待办。冻结父项 0/12，external deferred 仍为原三项。见 [检查点](actual-legacy-half-configured-same-root-recovery-checkpoint.json)。




## 2026-11-19 Core 实际 postinst 同原维护目的恢复

Core cbf7df7fa6 为 Debian configure 写入绑定包版本、控制脚本、原 Root 及维护 ID 的 intent、prepared、ready 回执。阶段回执先持久化，再清理已执行的安装脚本或已恢复的备份。READY 可沿用原 package-history，围栏释放后继续激活原 broker。仅有 intent 的安装器结果仍需独立核定。

从 Git 和 JDK 21 构建的 ARM64 包实际安装。Debian 13 对 dpkg 配置进程组执行四处有明确触发点的中断。首次配置在 key 围栏释放前后分别中断，最终原 ID 只保留一份 package-history，原密钥、TLS、快照及阶段回执精确。随后独立 remove/保留数据重装在 READY 后、清理备份前中断，恢复数据标记与原阶段回执精确。另一个独立新现场从 43156466fe 跨版本升级，在相同提交点中断和续接，旧历史、密钥和数据标记保留。恢复完成后两个新现场的 Main 均禁用且正常退出。原旧包失败现场仍保持停放。macOS 和 Debian ARM64 定向 Python 各 79 项通过。

仍需实现安装器内部中断及无阶段回执的旧半配置包恢复。完整 Core/OSGi/合法 Main、剩余 typed brokers、六组件/provider/launcher、剩余安装升级移除 purge 及中断点继续内部待办。冻结父项 0/12，external deferred 仍为原三项。见 [检查点](actual-core-postinst-phase-recovery-checkpoint.json)。




## 2026-11-19 发行包 Git 来源与实际 postinst 中断

13 仓的 14 个实发项目 deb 已按各自 detached worktree 的实际 HEAD 构建，主工作树 HEAD 与其不同。逐包核对文件名、Debian control Version 和 SHA256。Core 43156466fe 保持包脚本过滤在 AntRun 嵌入前完成，JDK 21 JVM 23 项通过。按新模板生成并构建了一个 addon deb，环境变量指向主工作树时仍正确取 detached HEAD。

独立 Debian 13 ARM64 新现场先解包 Core，再在真实 dpkg postinst 进入 restore_retained_sender、释放 key-service 原维护围栏前终止同一配置进程组。原现场为 half-configured。一次标准 dpkg configure 续接因安装器已被前一阶段删除而返回 1。原维护 ID、密钥、clock 账户与 TLS 材料指纹精确，Main PID 为 0，原业务记录保持。该现场保留原数据并正常退出。此点的产品恢复仍内部待办。

历史 Main 转换和已有现场沿用原检查点。完整 Core/OSGi、其余 typed brokers、完整六组件/provider/launcher 和所有发行中断点继续内部待办。冻结父项 0/12，external deferred 仍仅原三项。见 [检查点](worktree-package-provenance-and-interrupted-postinst-checkpoint.json)。




## 2026-11-19 ARM64 Core 时钟 cohort 的正常发行生命周期

新 Debian 13 ARM64 隔离现场使用已安装但停用的 Chrony，Agent 缺席。实际从 e952f82 的四操作时钟 cohort 装机启动，运行中的 Main 通过正式 Debian 生命周期升级到 ef78c11 的五操作 cohort。新 Main 进入 Java，保持 NNP1 且无 CAP_SYS_TIME，relay 保持未激活。实际完成 remove、reinstall 和 purge。升级和 remove/reinstall 保留同一数据标记，purge 后隔离数据标记及暂存目录消失。原加密凭据与时钟账户全程保持同字节、属主、模式和 inode，未创建时钟 namespace。新现场正常退出。

明确核对缺 Chrony 的正式 deb 仍由 APT 拒绝，Core 和时钟状态未创建。历史 detached worktree 的默认包版本错误选用主工作树提交号，native Git 插件开关也未纠正。该产物未安装。历史包在独立构建目录中用实际 Git 头明确固定版本后重新组装，提取的 8 项载荷与原 cohort 匹配。

范围为单个 ARM64 Core profile、Chrony 停用和 Agent 缺席。完整六组件的 provider/launcher、其他包组合和中断恢复继续内部待办。冻结父项 0/12，external deferred 仍为原三项。见 [检查点](actual-clock-cohort-package-lifecycle-checkpoint.json)。




## 2026-11-19 Chrony makestep 类型化入口与真实 UNKNOWN

Core ef78c110fe 移除 Chrony provider 的通用命令执行器。经原时钟事务的准备、提交意图和结果台账，固定 v6 Unix 数据报只派发一次。systemd 监听由 PID 1 持有。独立 relay 为 _chrony、cap0、NNP1，仅向原 clock actor 开放。对端 PID/UID/GID、实际 Chrony 单元、进程出生和 socket 指纹参与绑定。包 cohort 同时核对两份 vendor unit、原助手及新版 Java bundle。原 cohort 仅沿原维护合同核对。

从 Git 构建 JDK 21 和 ARM64 正式包，10 份载荷精确。Debian 13 实际安装后，Main 通过 OSGi ConfigurationService 变更 provider，真实 Chrony 4.6.1 记录一次改时尝试。隔离环境禁止系统改时，原提交回读 UNKNOWN 并关闭写入准入。启动依赖在新现场产生一份 START 终态。正常停 Main 后两份原输入、START 回执和 STEP pending 字节精确，新现场 disabled、正常退出。Linux ARM64 90 项、macOS 89 项通过且 1 项 Linux 专属测试跳过、JDK 21 JVM 23 项通过。

历史 schema 1 static、linked 和 linked-runtime 沿用已验收证据。原三现场、13 个运行中容器和原 7fd 禁用正常停机 41 输入/16 回执已复核。真实正向改时、Chrony 配置写、完整 Core/OSGi/合法 Main、其余 typed brokers 和六组件矩阵继续内部待办。冻结父项 0/12，external deferred 仍为原三项。见 [检查点](actual-typed-chrony-makestep-checkpoint.json)。




## 2026-11-19 原 OBSERVED Root 的合法包升级与运行准入

原 Root 由已装 Agent f054676 升至 7c03712。Debian 先执行旧 prerm，再由已核定新包的 failed-upgrade 和 preinst 分别验证。同一个原 OBSERVED ID、精确候选与已装 bridge、原始租约、已确认的物理头和进程身份保持。Core 328378、NetworkManager 78 未重启，43 份原保护记录及 12 份防火墙文件精确。错误观察 ID 被拒，未发布准入或停机记录。

Agent b5e24b1 让系统 writer 准入直接使用已经验证的 imported 防火墙历史，0f48c7d 增加有限阶段诊断。正式发布 0f48c7d 后，在原 OBSERVED 上独立采样六次，旧状态表拒绝计数从此前 31 条到当前 0 条。实际 Core、NM、原回执及规则保持。ARM64 两个装机版本各 17 项，宿主 94 项和 Debian ARM64 105 项 Python 包回归通过。

同原 JVM 的独立 IPv6 候选完成一次 prepare、apply、显式 rollback，原查询读回历史 ROLLED_BACK。真实 IPv6 候选撤回，之前 IPv4 规则句柄保持，逻辑 revision 2。临时写授权已撤回，中心远程管理关闭。原三现场和原 7fd 禁用正常停机 41 输入 / 16 回执已复核。完整 Core/OSGi、合法 Main、其余 typed brokers 和六组件安装升级移除 purge / 中断恢复矩阵继续内部实施。冻结父项 0/12，external deferred 仍为原三项。见 [检查点](actual-observed-firewall-package-continuation-checkpoint.json)。




## 2026-11-19 原 COMMITTED Root 实际防火墙提交与原 ID 到期恢复

正式 Core JVM 与已安装双族 provider 下，原 IPv4 回环操作 `6b3acbf5` 保持三个原请求 ID，依序完成 PREPARED、WAIT_CONFIRM 与 COMMITTED。独立 outcome 核对原输入、实际内核规则句柄和 revision 2。此前仅等待放行的过期探针缺少发送意图。

Agent `a15fb7f` 将原已确认 Core 的有界读取时限用于同注册 epoch 的 roles 与 writer drain。Debian 13 ARM64 正式 Agent 升级保留同字节 Java bridge，Core/NM 连续，43 份原保护记录和原 UNKNOWN 精确。ARM64 定向 118 项通过。Agent 6de7668 为原 outcome 增加三秒有界排他等待。定向 20 项通过。Agent 0d05072 对 source observation 保留原排他准入且有界等待。定向 15 项通过。

Agent f054676 与 Networking aad948f 对齐 imported 权限证明的固定连接时限，正式配对升级后当前 Core PID 328378，原 NM、43 份记录和实际规则保持。JDK 21 bridge 162 项、ARM64 transport 18 项通过。Agent f8bedd7 普通 imported 排他准入已构建，ARM64 13 项通过。已安装包升级预检拒绝终态 OBSERVED，停服务和安装均未发生。

第二个独立 IPv6 回环候选通过预审和 prepare，apply 只派发一次。调用超时后读取到原 WAIT_CONFIRM 和实际内核效果。现有事务经自动到期回收，由同 JVM 用原请求独立读回历史 ROLLED_BACK，IPv6 回环候选已撤回。IPv4 原规则句柄和历史 COMMITTED 回执、结构化策略与 revision 2 均精确。加载新版 bridge 的正式 Core JVM 查回原 source observation 请求的历史 OBSERVED，实际规则字节和逻辑 revision 2 保持。显式 rollback 的正向验收继续内部待办。临时本地写授权已撤回，当前 Agent PID 349643，撤权期间 Core 与 NetworkManager 进程连续。

历史 schema 1 static、linked 与 linked-runtime 沿用已验证检查点。原三现场实时复核 7 进程、38 私有文件元数据和 6 运行数据文件。原 7fd 保持禁用正常停机 41 输入/16 回执。正常 typed Core 业务、完整 Core/OSGi/合法 Main、RTC/Chrony 等其余 typed brokers 和六组件/provider/launcher/发行生命周期矩阵继续内部待办。12 父项闭环 0/12，external deferred 仍仅原 3 项。见 [检查点](actual-committed-typed-firewall-outcomes-checkpoint.json)。




## 2026-11-19 原 COMMITTED Root 正式 OSGi 防火墙业务预审通过

Agent `3c76d94` 从原密封租约验证历史 CM 源及其原始角色，现行权限使用同一实际 Core JVM 的完整外部 handler 证据。原操作、计划、模板、当前两族确认 revision/digest、原 writer drain、进程/注册、网络和内核代校验保留。旧 CM 捕获与初次迁移逻辑保持原合同。

从 Git 构建 Debian 13 ARM64 Agent。通过同原 Root 已安装的标准包生命周期更新一次 Agent，配对 bridge 来自现场，其字节与已安装 `3723ab2` bridge 一致。Core PID 143427 与 NM PID 78 连续，Agent 为 193534。原 43 份记录、原快照、未结算 UNKNOWN、原 lease / startup ticket 和 native APPLIED 保持，远程关闭。

安装态同 JVM 实际双族 provider 与原 revision 1 的确认源一致。真实 imported 预审返回 REVIEWED，确认同原布局从 114 条到 115 条的回环接口候选。预审的 writeEnabled、dispatchEnabled 和 ownerGrant 均为 false，没有新事务或内核派发。ARM64 三组共 405 项通过、22 项忽略，JDK 21 探针实际运行。

历史 schema 1 static、linked 与 linked-runtime 的合法转换沿用已验证检查点。原三场景 7 进程、38 私有元数据、6 运行数据文件匹配，原 7fd 禁用正常停机 41/16；18 仓同分支干净。实际 forward/confirm/inverse/source observation、完整 Core/OSGi/合法 Main、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断恢复继续内部待办。冻结 12 父项闭环 0/12，仅原 3 项 external deferred。见 [检查点](actual-committed-typed-firewall-business-review-checkpoint.json)。




## 2026-11-19 原 owner 正式 Agent/Java bridge 配对升级与业务源授权定位

在原 COMMITTED Root 从 Git 构建并正式安装 Debian 13 ARM64 Agent `951da5c` 与 Networking `3723ab2` 的 Java bridge。原 Root 原 owner 的维护记录收齐五个独立结果，实际执行一次 Core 正常停止、Agent 停止、同包升级、Agent 启动及 Core 启动。Core PID 143427、Agent PID 143112、NM PID 78。确认实际 OSGi bridge 已加载，43 份原记录指纹完全一致，原 lease、native APPLIED、快照及未结算 UNKNOWN 保留，远程关闭。

实际 JVM 读取双族 typed provider，确认原 revision 和 source digest。布局与绑定原计划的双入口均通过编译预审，正式 imported review 和 source review 均返回 UNSUPPORTED。真实 JVM 内可验证已安装 Java executable，外部 procfs 仍拒绝读取。现行 roles、fence、owner 回调返回 OK。原两族 ConfigAdmin PID 均不存在，Core 的旧 stored revision 接口拒绝已外部保留的 PID。当前 imported 源授权仍调用旧存储路径，需接通现行外部 typed 权限及原始密封源证明。现场没有产生新防火墙事务。

ARM64 Rust 62 项通过、1 项忽略，JDK 21 bridge 161 项通过。原三现场及原 7fd 禁用停机 41 输入/16 回执保留。完整 Core/OSGi/合法 Main、其余 typed brokers 和六组件/provider/launcher/安装升级移除 purge/中断恢复继续内部待办。冻结父项闭环 0/12，external deferred 仅原三项。见 [检查点](actual-imported-firewall-paired-upgrade-checkpoint.json)。




## 2026-11-19 原 owner 的双族 typed 业务读取与 JVM 可执行身份

在原 `COMMITTED` 现场，通过同一实际 JVM 的正式 OSGi 防火墙 provider 读取 IPv4/IPv6 typed snapshot、schema 4 candidate 和同一确认源。正式 imported review 在 Java 探针修正本地时限参数后到达已装 Agent，返回 INTERNAL，现场无防火墙 transaction。实测外部 Root 与完全相同 UID/GID 均无法读取 JVM 的 `/proc/<pid>/exe`。原 lease 与实际 native 回读仍可验证，Agent 本地和远程写授权均未开启。

Networking `3723ab2` 复用已有普通启动回调的扩展查询，由真实 JVM 读取自己的内核 executable 身份。旧请求和注册清单保持兼容。Agent `951da5c` 仅在外部 procfs 权限拒绝时调用，核对 Unix 对端 PID 与注册 epoch，独立绑定实际进程出生及 Root 保护安装路径、device/inode/size/ctime，并保留原 unit、profile、租约和启动证据复核。纯所有权 status 使用既有有界共享锁。ARM64 Rust 62 项通过、1 项忽略；JDK 21 bridge 161 项通过。

实际同 JVM 测量及独立 Root 校验一致。候选桥与 Agent 尚待正式同 Root 配对部署及真实业务写入验收。原三现场、现有进程、原 lease、密钥、快照、原 UNKNOWN 与 7fd 禁用停机 41 输入/16 回执保持。完整 Core/OSGi/合法 Main、拆分 broker 与六组件矩阵仍内部待办，冻结 12 父项 0/12，external deferred 仅原三项。见 [检查点](actual-imported-firewall-executable-observation-checkpoint.json)。




## 2026-11-19 原初始化 Root 受控停止、普通 owner 启动与实际 OSGi 确认

Agent `530f999`、`f027f33`、`3edd3f5` 将 schema 5 接到正式已装 Root 入口。操作使用同一原 ID、实际已装包链、固定 systemd 单元、原 Root 和原始授权。停机前重新采样当前 Agent Unix 对端、旧 JVM 注册、原 Netfilter 和已提交初始化；停机后仍核对同一 Root/NM/Agent，按原序列发布和启动。被隔离的 Agent 通过正式 Root reader 只读核对两道原系统 fence。新 JVM completion 要求实际已确认启动及新的 Java/OSGi 证据。

从 Git 构建正式 Debian 13 ARM64 deb 并按原计划升级，原 JVM 与 NM 在 Agent 替换期间保持。原 ID 实际完成一次 `STOPPED`、一次 `FILES_PUBLISHED` 和一次 `STARTED`，均独立读取同一原回执。新 JVM 通过实际普通 profile 与 OSGi writer 核验，正式同 ID 所有权为 `COMMITTED`。独立复核实际 JVM 加载已发布参数文件，NetworkManager 后端 active，原 native Netfilter 仍 `APPLIED`，实际终结和 lease 摘要一致，原启动参数字节和 inode 保留。原快照、UNKNOWN 回执、原三现场及 7fd 禁用停机 41 输入/16 回执保持。

ARM64 startup 与 continuity 共 61 项通过、1 项忽略。此次完成同 Root 合法 owner 切换，完整 Core/OSGi/合法 Main、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断恢复继续内部待办。冻结 12 父项最终闭环仍 0/12，external deferred 仅原三项。见 [检查点](actual-original-legacy-startup-activation-checkpoint.json)。




## 2026-11-19 原旧 JVM 启动子事务的类型化证据与现场准入

Agent `bcedd4c` 增加启动子事务 schema 5，固定旧 JVM 回执的文件设备号、inode 与摘要，核对父计划、systemd JVM 身份、已签发 profile、原角色和 stop policy。schema 5 的 stop intent 区分旧 JVM 证据与普通 Java report。现有停止、停止后文件发布和未结算结果的门禁复用。隔离回归验证只停止一次、按原记录发布文件；丢失停机应答保留 `STOP_OUTCOME_UNKNOWN`，禁止从后续 inactive 状态合成回执或重新派发。`a7367c2` 恢复历史 schema 2 在任何 unit 探测前拒绝；原字节保持。

原 Debian 13 ARM64 现场从 Git 构建候选二进制，实际核对已安装 Agent Unix 对端、同原 ID 注册、原 JVM/NM、已提交初始化、原 Netfilter、签发 profile 与停机定义。现场返回 `LEGACY_STARTUP_REVIEWED`，给出后续 JVM 参数和 profile 摘要以及 1 个保留、2 个待创建的 fence。错误原操作 ID 被拒。未写入有时效的 proposal 或任何 startup intent，未安装候选；原 Core/NM/Agent 和 17 份原记录、原快照与 UNKNOWN 保持。

最终 ARM64 startup 回归 59 项通过、1 项忽略，continuity 2 项通过。实际 Root 受控执行入口、Core 停止、停止后发布、owner 启动和 OSGi adoption 继续内部待办。完整 Core/OSGi/合法 Main、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断恢复继续。原三现场和 7fd 禁用停机 41/16 保持。冻结父项闭环 0/12，external deferred 仅原三项。见 [检查点](actual-original-legacy-startup-child-review-checkpoint.json)。




## 2026-11-19 原初始化 Root 正式 Agent 升级与实际旧 JVM 绑定

Agent `5a3f852` 支持同一 Root 的原 PREPARED 升级证明续接到 FENCED、native APPLIED 和初始化 COMMITTED。续接重新校验原 plan/加密回执、双 fence、已结算原应用批次与当前真实 Netfilter；首次候选在记录和停止 Agent 前明确拒绝。现场回读定位到旧 JVM 和 NetworkManager 的 procfs inode 分配变化。 `76bacc9` 保留单次采样的文件身份核对；跨期比较要求原证明有同一 PID 命名空间，再核对实际 PID、启动时刻、凭据、systemd InvocationID、cgroup 和 unit。没有命名空间的历史凭证仍用原严格比较。

原 Debian 13 ARM64 Root 以同一个原 ID 通过正式 `dpkg` 升级，随后显式启动一次已安装 Agent。实际 Unix 对端通过同 JVM 注册核验。经 Root 本地入口对当前 JVM、已密封的 12 份普通启动 profile 输入、原角色和原初始化出具独立 `LEGACY_JVM_BOUND` 回执。原 ID 读回与受保护文件摘要一致。错误 token 在写入前拒绝。现行 Core 与 NetworkManager 进程保持，原 17 份记录、旧包证明、数据、原快照和 UNKNOWN 回执均保持，远程维持关闭。

本次未发出 Core 停机或 owner 启动。后续需在原 startup 子事务内消费独立旧 JVM 证明，落实原 Root 的停机、文件发布和实际 owner 启动。完整 Core/OSGi/合法 Main、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断恢复继续内部待办。ARM64 定向 19 项通过、2 项忽略。全 handover 套件 254 项通过、16 项忽略。Debian 打包源码与 115 项已验证版本一致。原三现场及原 7fd 禁用停机 41 输入/16 回执保持。冻结父项闭环 0/12，external deferred 仅原三项。见 [检查点](actual-original-legacy-jvm-startup-binding-checkpoint.json)。




## 2026-11-19 原初始化 Root 普通启动 profile 签发

Agent `936ddd4` 识别现行 Core 的受密钥服务管理的 packaged-background 启动链，并将密钥包装器及凭据读取脚本纳入固定输入。普通参数文件仅接受附加 JVM 参数。新 Root 本地签发入口核对原 FENCED 计划、该 Root 的实际升级/停机记录、发布凭证、已提交初始化文件、当前真实 native 回执和原 JVM/NM 进程，再密封指定已装 Core 单元、实际有效定义、stop policy 和输入文件。`64d1eb9` 以现有全局锁作有界排他等待。首候选因锁争用在签发前已知拒绝，无原 profile 文件生成。

原 Debian 13 ARM64 Root 以原 ID 实际布置仅包含三个附加 JVM 选项的受保护参数文件和一份 systemd drop-in。一次 daemon-reload 后，采用新 Git 构建 deb 所提取的精确签发组件发布 Root 私有 `nm-ownership-profile.json`。签发绑定现行凭据管理启动链、12 份固定文件及原实际 Netfilter/初始化回执。独立读回 systemd 定义和所有文件一致。原 Core/NM/Agent PID、快照和原 UNKNOWN 记录保持。当前运行 Agent 包仍为 `ed4a2d5`，本轮候选为单独 Root 签发工具。

当前真实 JVM 启动时没有普通 profile 标识，后续实际启动需用原合法 JVM/Root 证明单独处理旧态路径。受控停止、发布、owner 启动、完整 Core/OSGi/合法 Main、其余 typed brokers 和六组件/provider/launcher/安装升级移除 purge/中断恢复继续内部待办。ARM64 定向 15 项、Debian 打包回归 115 项。原三现场和原 7fd 禁用停机 41 输入/16 回执保持。冻结父项最终闭环 0/12，external deferred 仅原三项。见 [检查点](actual-original-nm-live-startup-seal-checkpoint.json)。




## 2026-11-19 原 PREPARED 同 Root 完成双 fence、原生批次和初始化

Agent `9cbdba3` 将后续 Debian 包候选的凭证按实际二进制摘要存放。正式升级核对当时已安装的前任版本、其私有计划和停机回执、原 JVM/NM 与原 Netfilter 来源。历史记录保持原字节。Root arm 保留原计划中的 Agent 注册，另记录实际新 Agent 注册与原升级摘要。正式 Root publisher 校验安装包和原计划、两个注册绑定之后，才写两道物理 fence。`ee3046e` 在原 FENCED 计划的后续 native/初始化入口继续严格核对同 Root、原 JVM 的当前 Unix 注册、真实 Java writer 排空、原 CM/NM 和不可变计划。`ed4a2d5` 在续接预检使用既有共享锁作有界等待读取。首个候选在非原 ID 的预检遇到锁争用，只增量落盘候选文件，原操作未进入停机或派发。

原 PREPARED Debian 13 ARM64 Root 使用 `ed4a2d5` 正式生成并安装 deb。链式凭证与旧 `87bbf02` 记录精确匹配。受控启动后通过标准 UDS 核验原 JVM 注册。按同一原 ID 从正式 systemd 单元派发一次，获得真实双 fence、schema 2 的 arm 和完全相同的唯一 dispatch。随后同一原操作 Netfilter 一次批次返回 APPLIED，初始化一次返回 COMMITTED。另以原 ID 经两个正式只读入口核对原内核回执和实际初始化文件摘要。旧计划和六份加密输入/回执、原快照、Core/NM 进程、配置和原配置 UNKNOWN 回执均保持。远程仍关闭。另一原 FENCED Root 仅读取核对原计划、内核和 JVM/NM 身份，保留其已安装版本和现有状态。

`ee3046e` ARM64 相关四组 79 项通过，`ed4a2d5` ARM64 定向 16 项、相同打包源码 Debian Python 115 项通过。当前已初始化 Root 的普通启动还没有正式安装启动 profile。后续普通 Core/OSGi owner 启动、签发、完整合法 Main、其余 typed brokers 与完整六组件/provider/launcher/安装升级移除 purge/中断恢复继续实施。原三现场、7fd 禁用停机 41 输入/16 回执和全部 12 父项保持。最终闭环 0/12，external deferred 仅原 3 项。见 [检查点](actual-publication-and-initialization-of-original-nm-checkpoint.json)。




## 2026-11-19 原 NM 计划期间的正式 Agent 包升级和同 JVM 注册

Agent `99b46b0` 将 Root 固定原操作、当前 Agent 与候选二进制和原版本的绑定接入 Debian 正式升级入口。旧 prerm 对活动守护继续拒绝。新包仅在原 Root 私有停止记录可验证、其余生命周期门禁满足的情况下处理 failed-upgrade。Stop intent 持久化一次，preinst 核对原进程实际已停，同一 JVM/NM、全量 Netfilter 源、密文、计划与 fence 再校验，然后允许解包。实际 postinst 保持守护停止，后续以原正式 systemd 单元显式启动。启动后的 Root 本地核对使用实际 Unix 对端 PID、实时 CM 角色、stored firewall 与完整 writer 模型。

原 FENCED 的 Debian 13 ARM64 现场正式升级到 `99b46b0` 并启动。原 Core/NM、12 份原记录、数据库身份与远程关闭保持，正常安装版 UDS 同 ID 回读 FENCED。新注册证明返回 CONFLICT。已在其真实 Root 对比证实 procfs 在受保护 systemd 沙箱内重挂后，同一进程的 procfs device/inode 与宿主视角不同。保留这次正式安装及第一次启动。原现场此次没有应用修正版。

Agent `87bbf02` 在同一视角保留对 procfs 文件身份的核对，跨挂载使用实际 PID 命名空间、systemd InvocationID/cgroup、PID、启动时刻和凭据，既有共享锁仅在有争用时作有界等待读取。另一原 PREPARED Root 沿其原 ID 用修正版 ARM64 正式 deb 升级并显式启动，实际 Agent 的内核对端 PID、原 CM 角色、存储防火墙和 writer 模型均通过核验。同 Root 读回 PREPARED，原 Core/NM、8 份原文件、快照、数据和原 UNKNOWN 回执保持。ARM64 Rust 18 项、Debian 包测试 115 项通过。两边均未派发原生或 owner 写入。

原 FENCED 的修正续接、原 PREPARED 的后续 Root 派发、签发、初始化、实际 owner 启动继续内部待办。完整 Core/OSGi/合法 Main、其余 typed brokers 与六组件/provider/launcher/安装升级移除 purge/中断恢复及全部 12 父项维持原范围。原三现场和原 7fd 禁用停机 41 输入/16 回执保持。最终闭环 0/12，external deferred 仅原三项。见 [检查点](actual-paired-nm-package-upgrade-checkpoint.json)。




## 2026-11-19 两个原 NM 现场的 Agent 续接准入检查

Agent `ba636ed` 新增 Root 本地命令 `inspect-original-nm-continuity`。在已有共享锁下校验原 ID、Root owner、计划、加密传输完整回执与原来源。PREPARED 须无原派发记录且 fence 仍保持原样。FENCED 须有与原计划严格绑定的 arm/dispatch 和两道真实 fence。已派发未决的动作、startup 子事务及矛盾结算记录拒绝。检查同时取原 Kura、Agent、NetworkManager 的 systemd InvocationID 与内核进程出生凭据，以原计划及当前真实 nftables JSON/raw dump 校验全量源并生成本代候选 batch 摘要。入口只读。

从 Git 构建 ARM64 deb，以包内二进制在两个原 Debian 13 Root 各执行原 ID 检查。原 FENCED 经过配对 systemd Root 只读 socket，原 PREPARED 读取本地实际 fence 缺席。两边真实 Netfilter generation 与计划验证通过，各拒绝随机非原 ID，分别保持 12 和 8 份原文件、原进程及日志。定向 Rust 原生套件通过 10 项，另 2 项需专用夹具。候选仅增量落盘用于检查，原已安装守护保持，未派发新原生批次。

仍需正式 Agent 受控替换、以实际新注册核验原 JVM/CM/NM 绑定，再继续签发、初始化和实际 owner 启动。完整 Core/OSGi/合法 Main、其余 typed brokers 与六组件/provider/launcher/安装升级移除 purge/中断恢复继续内部待办。原三现场及 7fd 停机 41 输入/16 回执保持。冻结 12 父项仍 0/12，external deferred 仅原三项。见 [检查点](actual-nm-root-continuity-review-checkpoint.json)。




## 2026-11-19 原 FENCED 的配对 Root 只读证明

Agent `c835d15` 新增 legacy Debian 的 socket-activated Root 读取单元。文件路径固定，socket 为 root:root 0600，并检查对端凭据。每次读取核对包来源、实际 systemd unit、Core loader 与 Java bridge，拒绝别名、硬链接和变更中的文件，只返回两道 marker 的设备号、inode、SHA-256。沙箱中的 Rust 读取方核验 PID 1、socket 身份和原计划摘要，共享已有执行锁，并保持原 Root 的路径和写入权限。

在原 Debian 13 ARM64 `FENCED` Root 上从候选 deb 仅增量放置四份读取单元文件。正式 socket 经 systemd 启动但未 enable。以候选二进制和正式只读挂载验证同 Root 同 ID 返回 `FENCED`。无 socket、外来 ID 和非授权 UID 均被拒。12 份原 marker、计划和加密回执的身份与摘要、快照、旧版 Agent 以及原 Core/NM 进程保持。实际 JVM 只读网络角色和完整 writer 模型匹配原计划。现装 `bc8e1ea` 主守护仍返回 `CONFLICT`。尚未把新读取逻辑部署到该守护，没有派发原生 netfilter 写批次。另一原 Root 用原 ID 仍可读出 `PREPARED`，五份加密文件指纹匹配，原两道 fence 仍不存在。

ARM64 Rust 定向通过 19 项，另需隔离挂载或原 Java writer 夹具的 2 项保持忽略。Debian 包 Python 定向 95 项通过。正式守护在原操作期间的安全续接、签发、初始化和实际 owner 启动继续列为内部待办。完整 Core/OSGi、合法 Main、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge 及中断恢复矩阵继续实施。原三现场和 7fd 停机 41 输入/16 回执保持。父项 0/12，external deferred 仅原 3 项。见 [检查点](actual-paired-root-fence-readback-checkpoint.json)。




## 2026-11-19 正式 Root 双 fence 发布及 Java writer 排空

Agent `bc8e1ea` 发行独立 `kura-management-nm-fence@.service`。Root 发布单元核对包内 loader、bridge、已装二进制、控制脚本、来源及实际 unit；用受保护 UDS 和进程凭据绑定当前 Agent，并比对双方运行二进制摘要。原注册的 JVM/CM/NM/原生来源重新核验，在同一事务内按原 ID 留下 arm 和唯一发布意图。Root 从固定路径发布两道原 fence，用真正文件设备/inode/摘要结算。无共享 Root-only 数据目录重新映射，无自动启用单元。

新隔离 Debian 13 ARM64 以 Core `e952f82bb9`、Networking `180ed6e`、Agent `bc8e1ea` 验证。JDK21 正式 Core 双族 CM 一次落盘，原 Java 加密准备一次进入 PREPARED。实际发布单元先拒绝同 Root 的全新非原 ID，原记录保持；随后正式 Root 单元对原 ID 启动一次，成功 FENCED。实际两道原 marker 权限、文件身份、计划和加密回执核对通过。真实 OSGi writer 证实双族防火墙及 NM writer 排空。原生内核 handle 保持，尚无初始化或首个 netfilter 写批次。Agent 自己继续在只读 /etc/kura 沙箱，查询该 FENCED 结果返回 CONFLICT，待接独立配对的只读证明。ARM64 Rust 15 项、Debian Python 包 92 项通过。

此前独立 PREPARED 原现场仍运行，数据、原编号和两道空 fence 保留。配对只读证明、该旧原计划的安全续接、签发、初始化、真实启动、其余 typed brokers、完整 Core/OSGi/合法 Main 及六组件矩阵继续实施。原三现场与 7fd 41 输入、16 回执保持，12 父项仍 0/12，external deferred 仅原 3 项。见 [检查点](actual-typed-root-fence-publisher-checkpoint.json)。



## 2026-11-19 双 fence 派发前准入及原 NM 维护记录保全

Agent `232945a` 将真实目录只读检查和外来 network marker 冲突移到 FENCE_INTENT 前。原 actor、token、注册和双族来源见证继续核对。真实 ARM64 systemd 测试用 `TemporaryFileSystem=/etc/kura:ro`，确认拒绝时原 PREPARED 计划及两个空 fence 位置保持。首次探针因 /run 本身 noexec 返回 203，随即从可执行的隔离路径通过；原操作未派发。ARM64 handover 247 项、独立 bind mount 1 项、systemd 1 项；macOS 外来 marker 1 项通过。

Agent `7be3275` 将原 NM ownership 和加密模板流水接入 legacy 包维护准入。未结算或孤立原记录拒绝；正常结算仍核对双侧的原 ID、计划、收据和租约摘要。purge 前保护原交接证据。在原隔离 Root 上只读执行新 ARM64 包提取的真实 preinst 检查，原 PREPARED 拒绝，8 份原计划/分片/回执的内容和元数据精确。当前安装仍为 `8033e43`，原 Core/NM/Agent 进程保持。Debian ARM64 Python 包测试 91 项通过。

配对 Root publisher 和原计划续接、实际两道 fence/签发/初始化/启动、其余 typed brokers、完整合法 Main/OSGi 业务及六组件生命周期仍为内部 pending。原三现场、个人配置、运行中 runtime、原 7fd 停机 41 输入/16 回执继续保全。冻结 12 父项仍 0/12，external deferred 仅原 3 项。见 [检查点](paired-root-fence-admission-checkpoint.json)。



## 2026-11-19 原 JVM 加密导出与单次实际 PREPARED

同一隔离 Debian 13 ARM64 Root，沿执行库正式升级 Agent `8033e43`。保留已注册 Java 桥及 Core loader、同一 Core 和 NM 进程、两份快照及原配置收敛 UNKNOWN 记录。通过实际 OSGi CryptoService 确认原部署密钥可用，仅读取布尔结果。私有 NM 配置显式授予该隔离现场的本地 Root 执行器，接口范围只含 lo，远程关闭。

Agent 在升级后重新配对实际 Java 桥，从新预览沿原双族存储和 114 条原生规则绑定，执行一次正式 prepare。真实 Java 生成 1 个 1025 字节自定义密钥 AES-GCM 密文分片。Agent 返回 PREPARED。同 Root 同 ID 原始查询仍为 PREPARED，分片、manifest、原回执和两侧计划文件权限及指纹精确。实测已安装 legacy Agent 的 /etc/kura 挂载为只读，两道原 fence 均保持不存在。后续必须由配对的 Root 发布路径继续原计划，不能改变沙箱权限归属。

原三现场、C/D/E、个人配置、数据和 7fd 停机 41/16 保持。完整 Core/OSGi/合法 Main、其余 typed brokers、六组件/provider/launcher/安装升级移除 purge/中断及全部 12 父项保持内部台账。最终闭环 0/12，external deferred 仅原 3 项。见 [检查点](live-encrypted-firewall-prepare-checkpoint.json)。



## 2026-11-19 双族正式 CM 基线与原生防火墙准备预览

Networking `07b00a6` 在桥连接注册时声明原 writer 读取能力，读取时核对当前 provider。Agent `20724a5` 在无原 writer 模型时拒绝为未托管防火墙准备委派，`8033e43` 保留配对防火墙读取的 CM CONFLICT。实际 Debian 13 ARM64 以 JDK 21 从 Git 构建 Core `e952f82bb9`、Networking 和 Agent。正式 Core 条件批处理仅调用一次，紧随其后的读回遇到 CM 收敛门禁，原结果保留 UNKNOWN。同一 Root 独立只读证实两族 stored CM 与实际 writer 一致、原快照保留且新增一份快照。该调用未重发。

原生只读诊断定位到 IPv6 filter input-kura 模型序列歧义。实际威胁防护另提交了与内置规则完全相同的 38 条 IPv6 ICMP ACCEPT，两份均进入内核。Networking `180ed6e` 在内置 ICMP 启用时省去完全相同、位于其后的附加规则。未启用内置 ICMP 时仍刊布附加规则，其他威胁规则顺序保留。真实包在同一隔离 Root 升级，38 条内核规则均由两份变为一份。Core 按正式单元启动，Agent、NetworkManager 进程及执行库 device/inode 保持。前后两份快照、原日志与两族规则精确，存储 revision 随 Core 重启重新计算。

实际 Agent 原源审查返回 `legacy.raw.source.v1`，同源准备预览返回 `legacy.native.source.v1`。114 条原生规则唯一匹配，43 条未选规则保留。两个读入口配对同一 stored CM 和分类摘要。状态为 UNMANAGED，远程关闭，原布局保留，后续需要初始化转换，尚无签发、fence、Java 加密导出或所有权派发。Networking JDK21 定向 99 项，Agent 原安装版与冲突回归共 30 项通过。

原三现场、C/D/E、个人配置、数据及 7fd 停机 41/16 按原指纹保持。后续签发及启动、其余 typed brokers、完整 Core/OSGi/合法 Main 和六组件矩阵为内部 pending。完整 12 父项 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](stored-dual-firewall-preparation-checkpoint.json)。



## 2026-11-19 真实 JVM/NM 旧源只读审查

Agent `09c349d` 将本地 ownership status 和原源审查接入 NM `writeEnabled=false`。沿用原 Root 目录、同一系统锁、已注册 JVM 和现有 CM/内核核对。观察路径不建写事务目录。prepare、原动作结算、cancel、fence、activate 和 Core 启动动作仍要求独立写执行器。相关 ARM64 Rust 23 项通过。

新隔离 Debian 13 ARM64 在 Core `e952f82bb9`、Networking `d949ec1` 和正式 legacy-profile Agent deb 上验证。沿包自动启动已建立的执行库 device/inode 配置观察模式，实际 Java 桥注册，NetworkManager D-Bus 可读，ownership status 为 UNMANAGED。初次原源只读在 NM DS 就绪前为 NOT_FOUND。同一 Core JVM 的真实 NM writer ACTIVE 后，返回 `legacy.kernel.source.v1`，见证两个固定 PID 的 stored CM 投影和真实内核双族 iptables。该现场两族 PID 尚无原存储配置，审查标记 preparationReady=false，单独的准备预览返回 INTERNAL 原码。均为只读采集，未派发 ownership 建计划、加密导出、持久 fence 或委派启停操作。观察现场继续保留运行。

真实正向原源 prepare、两族合法原存储、原签发与启动、其余 typed brokers、完整 Core/OSGi 和六组件矩阵继续内部 pending。原三现场、C/D/E、个人配置、数据和原 7fd 停机 41 输入/16 回执保持。冻结父项最终 0/12，external deferred 仅原 3 项。见 [检查点](live-readonly-nm-source-checkpoint.json)。

## 2026-11-19 typed firewall provider 进入正式 Networking 包

Networking `d949ec1` 将 typed facade 作为 Root 所有的 0644 bundle 安装到既有 `5s`。Core loader 和原 Agent Java 桥配对指纹保持。可选 Java 包导入允许独立 Core 解析该 bundle。选择 typed profile 时，两族服务需要真正的 Java 桥服务和 NM writer observer。已安装的旧 bundle 要经过两项原 fence、实际 writer drain 和独占 facade 检查。

同一个新 Debian 13 ARM64 现场从 Git 构建 Core `e952f82bb9`、Networking `d949ec1` 和 Agent `ff36191`。未装 Agent 时及装入精确配对 Java 桥但 Agent 停机时，真实 OSGi 两族 legacy facade 均 ACTIVE，typed facade 留在未满足状态。后者确认 typed bundle 真实导入该配对桥。隔离测试临时选择 typed profile，原所有权未签发且无 fence，两族均在 NM writer 检查因找不到 durable network owner fence 拒绝激活，legacy 同时被抑制。测试选择文件已移除。

正式移除和 purge 清除 typed bundle，Core 钥、快照及配对桥原指纹精确，NetworkManager 原进程保持。其后实际 Core 和配对桥再启动，旧和 typed firewall bundle 均不存在。测试现场正常退出保留。JDK21 相关 66 项通过。原三现场、C/D/E、个人配置和 7fd 41 输入/16 回执保持。见 [检查点](packaged-firewall-provider-checkpoint.json)。

原真实 JVM/NM 签发与正向所有权过渡、完整 Core/OSGi 业务、Native 其余 typed brokers、六组件/provider/launcher/安装升级移除 purge 和中断恢复矩阵继续内部 pending。冻结 12 父项最终 0/12，external deferred 仍仅原 3 项。

## 2026-11-19 真实 Core、Networking、Native Agent 本地配对

新 Debian 13 ARM64 使用 JDK 21，从 Git 构建并实际安装 Core `e952f82bb9`、Networking `4b58a55` 和 Native Agent。首个本地配对被旧守卫拒绝。只读核定原编号为 NOT_FOUND，组成员未变化、两单元均停止。正式安装布局将 Networking 包内 Root 模板复制到 vendor drop-in。有效 Main 原已有该模板声明的两项网络能力。

Agent `9abe64a` 和 `ff36191` 对该布局增加 schema 2 原授权。Root 预启动核对 Networking 包归属、已配对 Core 版本目录里的原模板、实际 vendor 文件和 systemd 有效能力。仅接受这一份已审查的额外声明，要求两项能力都已在原 Core 单元生效，拒绝其他 drop-in、变化字节和新增能力。Native 进程校验可见的实际 vendor 文件，无需读取 Core 私有目录。原 schema 1 独立 Core 仍按原合同读取。

同一新 Root 用原初始化编号完成一次受控源码升级到 `ff36191`。原初始化、continuity、执行库及 plan key 指纹精确。新配对具备独立原记录，随后正式单元一次启动完成实际 Java/OSGi 桥注册，NetworkManager 保持原 PID。Native Agent 零 capabilities、NNP1、远程关闭。Core Main 的 systemd 声明为 9 ambient、11 bounding、NNP0。此 Docker 现场受外层 capability 围栏与 NNP 约束，Java 进程实测 5 ambient、7 bounding、NNP1。最终版相关 Rust 16 项和 Python 40 项通过。运行中 OSGi 确认 Core 配置、NM、Bridge 三 bundle 均 ACTIVE，实际 NetworkWriterStateService 已绑定，NM 配置 DS 组件 ACTIVE。现场继续用于后续真实业务。

完整 ordinary Core/OSGi 业务、真实 JVM/NM 所有权签发和过渡、可选 typed firewall provider 发行映射、其余 typed brokers、已授权 v1 现场后装 Networking 的明确联合变更及六组件矩阵仍内部 pending。原三现场、C/D/E、个人配置和原 7fd 停机 41 输入/16 回执保持。冻结 12 父项最终 0/12，仍仅原 3 项 external deferred。见 [检查点](installed-core-networking-native-peer-checkpoint.json)。

## 2026-11-19 imported 共享防火墙链早启与事务链重绑

Agent `c53279c` 和 `3e3fb75` 增加共享布局的正式早启恢复。原 schema 5 配对、Root、租约、原证据和逻辑版本继续逐项验证。Agent 先核对独立服务恢复的全部声明、外部规则顺序和原始 Netfilter 表达式。schema 3 意图同时固定实际外部基线和单次派发批次，内核世代作为写入围栏。只使用本次启动的外部 handle 插入或追加原 typed 规则。读回重新计算外部基线摘要，独占布局仍要求完整独占镜像。

新 Debian 13 ARM64 systemd 在同一专属 Root 启动。独立 nftables 服务先恢复 6 表、58 链和 2 条 `numgen` 规则。正式 Agent 单元在 network-pre 前补回 144 条 Kura 规则，单次内核世代 2→3。全部声明与 2 条外部规则保留物理 handle，外部规则两侧的 Kura 规则按原序恢复。正式重绑产生 `BOOT_RESTORE` 链接并保持逻辑版本 1、原配对文件和完整规则，现场正常停放。原初始化的 JVM、NM 和源内核见证使用测试夹具。此现场部署正式 ELF 和 vendor unit，完整发行安装仍待验证。

真实 JVM/NM 签发、原共享恢复缺失或负回执核定、共享重绑后普通 typed 更新、完整 Core/OSGi、其余 typed brokers 和六组件矩阵继续内部 pending。原三现场、C/D/E、个人配置与 7fd 停机的 41 输入/16 回执保持。冻结 12 父项最终 0/12，external deferred 仍仅原三项。见 [检查点](firewall-imported-shared-boot-checkpoint.json)。
## 2026-11-19 imported 早启回执进入事务链

Agent `43c1ebc` 增加固定 Root 的 `firewall-rebind-imported-boot`，Agent 启动恢复也走同一绑定实现。它从原已完成 schema 2 早启回执验证 schema 5 租约、原源摘要、初始化锚、实际 boot/netns、内核世代和完整原生读回。`BOOT_RESTORE` 链接以物理文件身份和摘要固定原回执及前序，保留既有逻辑版本，发布新的物理源摘要和已验证 handle。已有事务历史及原回执保留。新事务不得重用初始化操作 ID。Agent `4aec38a` 保留旧版逐命令 ACK 的精确摘要校验，原负回执必须与其原派发意图使用同一编码。新派发仅使用批次结束 ACK。

新 Debian 13 ARM64 systemd 容器从固定 Git ELF 签发真实格式的原租约，正式早启恢复独占 `ip`/`ip6` 布局。用正式命令接入事务链后逻辑版本仍为 1，原规则、原授权文件及早启回执的指纹精确。然后同一 Root 一次完成新转发端口的 typed prepare、内核 apply 和 confirm。实际 Netfilter 世代从 2 到 3，形成新规则回执及逻辑版本 2，重绑链接和早启回执的物理文件身份和内容都保持。初始化、JVM/NM 见证和后续 Core 注册授权为测试夹具，正式读回、重绑、事务持久化及内核效果真实。新现场正常停放。88 项 Agent 包测试通过。固定 ARM64 release ELF 的并行全量为 776 通过、2 失败、49 跳过。两项失败都触发原启动执行锁冲突，沿用同一 ELF 的串行定向复测两项及旧编码合同均通过。

真实 JVM/NM 签发与正式安装态业务、共享链先恢复原所有者基线、缺原或负回执的早启核定、完整 Core/OSGi 及六组件矩阵继续内部 pending。原三现场及 C/D/E、个人配置、7fd 停机 41 输入/16 回执保持。冻结 12 父项仍 0/12，仅原 3 项 external deferred。见 [检查点](firewall-imported-boot-lineage-checkpoint.json)。

## 2026-11-19 imported 防火墙正式早启派发与内核回执

Agent `6ad4667` 将独占 imported `ip`/`ip6` 布局接到正式 `firewall-restore-confirmed` 和既有可选 systemd 单元。固定 Root、原 schema 5 配对租约、原结算策略头、初始化回执摘要、重新编译的镜像摘要及实际新 boot/netns 进入 schema 2 意图。空命名空间和所需转发状态在原锁内核对。落盘后只派发一个世代围栏批次。收到批次结束 ACK 并完成声明、规则顺序和原生 payload 读回后，写唯一原回执，保留完整 canonical 内核观测。schema 1 可继续读取。独立零 capabilities CLI 夹具证实缺回执的 schema 2 原意图保持 UNKNOWN，派发和确认均拒绝，锁及原数据精确。

本次在新 Debian 13 ARM64 容器，用当前 Git 构建的正式 Agent ELF 和 vendor unit，沿专属持久卷的同一 Root。用测试见证签发正式 schema 5 租约的采集命令超时。未重发原命令，进程退出后用正常只读命令在原 Root 核定已提交租约、原 native APPLIED、初始化 COMMITTED 和启动完成回执，再显式启用单元。随 PID 1 正常退出及重启一次，单元在 `network-pre.target` 前恢复。读回为 6 表、58 链、144 规则，内核世代 1→2。唯一原回执保留全部 144 个 raw 规则指纹及载荷。十份原授权文件的内容和物理文件身份精确。末次正常停放首次观察超时，沿原退出任务确认 PID 1 结束且退出码为 0。15 项定向 Rust 回归及 88 项 Agent 包测试通过。

旧 JVM、NetworkManager 见证以及初始化时的 kernel 源数据为测试夹具。启动恢复使用正式入口及真实内核。本次直接放置正式 unit 与 ELF，未在该现场安装 deb。新物理 epoch/handle 接入后续正常事务、共享链基线、原始无回执或负回执核定、真实 JVM/NM 签发、完整 Core/OSGi 和六组件矩阵继续内部 pending。原现场、C/D/E、个人配置及 7fd 原停机 41 输入/16 回执保留。冻结 12 父项最终 0/12，仅原三项 external deferred。见 [检查点](firewall-imported-early-actor-checkpoint.json)。

## 2026-11-18 imported 防火墙早启预检与真实内核批次

Agent `086dbd2` 增加固定 Root 的 `firewall-restore-imported-review`。预检取已提交的 schema 5 配对租约、原运行态物理 epoch 和结算后的原策略头，按 typed 模型生成 `ip`/`ip6` 的 filter、nat、mangle 表及规则。只读共享锁下复核原租约和文件身份，命令输出镜像指纹及对象计数。共享链中的未授权规则、额外对象、base hook 漂移、缺失原证据及未决日志均阻止生成整表计划。镜像不创建历史回执表或历史规则标记。正式 release CLI 在 capabilities 为 0 的独立空现场拒绝缺租约和 Root 参数，原锁及目录指纹精确。另一个 capabilities 为 0 的夹具在查找 owner 前保留待确认原意图的 UNKNOWN，原意图和锁指纹精确。

Agent `557f7b3` 修正 Netfilter 大批次的成功 ACK 请求。批次结束时请求一个成功 ACK，内核继续主动发送命令 NACK。首个旧编码夹具在读取 ACK 时得到 UNKNOWN，该意图及日志保留，未再次派发。在全新 IPv6 OUTPUT DROP 策略夹具中，真实 Linux 一次原子创建 6 表、58 链和 144 规则，内核 generation 只递增一次，完整读回符合 typed 模型。另一全新夹具用 EEXIST 原始负回执核定原子拒绝，内核保持空规则集。两个测试进程均正常返回 0。外层保持命名空间的容器在完成采集后因停止超时退出 137，测试和采集已先完成。最终固定 ARM64 ELF 的全量 Rust 套件为 778 通过、0 失败、47 跳过。

真实内核验证的输入是从仓内测试数据生成的独占布局，并未经过正式 systemd imported 恢复入口。正式 dispatch 与新物理 epoch/handle 接管、共享链先恢复原所有者基线、真实 JVM/NM 签发和后续合法更新仍内部 pending。完整 Core/OSGi、其余 typed brokers 和六组件矩阵继续保留。原三现场、C/D/E、个人配置与 7fd 停机 41 输入及 16 回执保持。冻结父项 0/12，仅有原 3 项 external deferred。见 [检查点](firewall-imported-boot-review-checkpoint.json)。

## 2026-11-18 配对租约的正向防火墙早启验证

Agent `a497845` 增加独立 Linux 集成夹具。正式防火墙事务在真实 nft 内核上完成 prepare、apply 和 confirm，形成 revision 1 确认策略和原提交日志。正式 coordinator 生成并核验原 schema 4 配对租约、双标记和启动完成回执。NetworkManager D-Bus 和 Kura JVM 见证使用替身。两项启动控制器回归通过。

在独立 Debian 13 ARM64 容器用当前 Git 构建的 Agent release ELF 和原 vendor unit。显式启用后经一次正常 PID 1 退出和启动，单元在 `network-pre.target` 到达前写入唯一 `RESTORED` 回执。正式只读命令从同一 Root 返回原回执摘要。原确认策略、提交日志、双标记、启动完成回执、租约、ownership 指针和原锁的摘要及文件身份逐项精确。内核读回除重新分配的表 handle 外完全相同。普通 Agent 单元未安装。现场已正常停止，保留两个专属持久卷。仅夹具存储选型使用实测设备号和 inode 恒定的持久卷，生产 Root 配对条件保持原样。

此前实际旧态现场保持停止 UNKNOWN。实际 JVM/NM 原见证的签发链、imported ip/ip6 正向早启、缺原回执时的独立运行态核定、剩余 typed brokers 以及完整 Core/OSGi 与六组件矩阵继续内部 pending。原三现场、C/D/E、个人配置和 7fd 停机 41 输入及 16 回执保持，冻结父项仍为 0/12，仅原三项 external deferred。见 [检查点](firewall-paired-positive-boot-checkpoint.json)。

## 2026-11-18 防火墙早启原结果只读查询与回执确认

Agent `116e8e0` 增加固定 Root、本地管理员专用的 `firewall-restore-confirmed-status` 与 `firewall-restore-confirmed-acknowledge`。两条入口均不接受调用方 Root、boot ID 或规则。查询共享锁下读原待确认意图及配对回执；没有待确认意图时，只读当前 boot 已有的回执。确认用同一原共享锁的排他模式，只在原回执及身份完整时清理待确认标记。原回执和原锁保留，缺回执继续 UNKNOWN。复制到另一 Root 的意图在查原回执前拒绝，两条入口均无 nft 后端调用。

Rust 1.95 从当前 Git 构建 Linux ARM64 release ELF。11 项定向 Rust 合同和 88 项包维护测试通过。两处有效 capabilities 为 0 的隔离 Linux 使用正常 ELF：历史待确认意图没有回执时保持 UNKNOWN；真实包维护 guard 拒绝。合成原意图配有精确回执时，只清理标记并放行包维护检查，原回执、状态文件和锁精确。并发占锁、调用方指定 Root/ID 及复制跨 Root 均拒绝。当前提交固定 ELF 的完整 ARM64 Rust 套件为 776 通过、0 失败、44 跳过。

已关闭的现场和既有停止 UNKNOWN 保留，未重新派发。原三现场、C/D/E、个人配置和 7fd 停机 41 输入/16 回执保持。实际已提交 owner lease 的正向 systemd 早启、imported ip/ip6 布局、缺原回执的运行态证据核定、剩余 typed brokers、完整 Core/OSGi 与六组件生命周期矩阵继续内部 pending。冻结父项 0/12，仅原 3 项 external deferred。见 [检查点](firewall-confirmed-original-outcome-checkpoint.json)。

## 2026-11-18 已确认防火墙恢复的可选早启发行单元

Agent `44e023b` 只在 legacy-root-v1 包内增加可显式启用的 vendor oneshot 及其入包摘要。默认不启用、不运行。明确启用后进入多用户启动事务，拉起并排序在 `network-pre.target` 前。单元只有 NET_ADMIN，开启 NNP，只有原 firewall 子树可写，沿原锁 inode 只读打开并排他锁定。包维护核对 vendor 身份并拒绝正在执行的 actor，移除时撤销原启用链接。native-nonroot-v1 包没有该单元或 manifest。

由 Git 以 Rust 1.95 和 JDK 21 实构 Linux ARM64 release ELF、正式格式的本地协议 crate、Java bridge、Core deb 与两种 Agent deb。9 项 Rust 定向、88 项打包、160 项 Java bridge 通过。上一提交的 816 项全量 Rust 记录为 769 通过、3 失败、44 跳过；3 项因并行构建替换其子进程 executable，已在最终 Rust 源码的固定 ELF 副本单独复测通过。当前完整 suite 未重跑。

独立 Debian 13 ARM64 用同一次 Core 安装，首装 legacy Root，普通 Agent 实际运行、远程关闭，早启单元 disabled，站点 nft 完整。显式 enable 后正常停止 PID 1，续接同一容器；实际 systemd 早启调用一次，因缺少原 owner lease 报拒绝，未创建意图或内核表，同一个 Root 锁、配置及 Core 文件精确。实际 remove/purge 保全独立站点 nft 和 Core，撤销启用链接。随后实装 native 包，早启仍无出口，普通 agent 和 Core 均未启动，夹具正常停机。

实际已提交 owner lease 的正向 boot、imported ip/ip6 布局、明确 UNKNOWN 的原编号核定、其余 typed brokers 和完整六组件/provider/launcher/生命周期矩阵继续内部 pending。原三现场、C/D/E、个人配置、7fd 停机 41 输入/16 回执保持。冻结父项 0/12，external deferred 仅原 3 项。见 [本轮检查点](firewall-confirmed-early-unit-checkpoint.json)。

## 2026-11-18 已确认 typed firewall 策略的 Root 恢复执行器

Agent `24d8a47` 提供固定入口 `firewall-restore-confirmed`。只承认固定 Root 的原已提交 schema 4 配对租约，以及私有布局中与原已结算日志一致的 V3/V4 确认策略。入口从 typed policy 重新编译规则，只允许在目标表不存在时独占创建，遇到其他写入方或现有表漂移则拒绝。先同步带 boot ID、Root 与网络命名空间身份的原意图，再单次派发。无原回执保持 UNKNOWN，跨 boot 禁止再派发；复制到其他 Root 的原意图在读取原回执路径前拒绝。打包生命周期继续保全未决意图和历史回执。

从当前 Git 用 Rust 1.95 构建 Linux ARM64。最终提交 5 项恢复合同、3 项共享锁合同及 86 项打包测试通过。两处隔离真实 nft 命名空间验证：仅创建一次，原回执再次调用只读，异配命名空间在内核前拒绝；外来表拒绝且整个规则集精确。正向内核场景用合成已确认状态及租约见证，只证明真实执行原语。正常 ELF 的生产 CLI 拒绝缺原 lease 和调用者指定其他 Root，实际内核无变更。

没有启用生产早启单元。正式 systemd 启动、实际原 owner lease 的整合、原生 imported ip/ip6 布局早启、显式故障核定与其余 typed brokers 继续内部 pending，完整 Core/OSGi、六组件及全部 12 父项范围保持。原场景、个人配置及原 7fd 停机 41 输入/16 回执保持。冻结父项 0/12，external deferred 仍仅原三项。见 [本轮检查点](firewall-confirmed-boot-actor-checkpoint.json)。

## 2026-11-18 firewall-only 移除、purge 与跨变体恢复

Networking `4b58a55` 移除 firewall-only 时先停止已加载 provider 的 Main，仅停用配对的 vendor 早启单元，保留站点单元或 stop 覆盖。卸载不清表、不重设内核默认策略，postrm 在文件移除后刷新 systemd。两变体共用严格校验的能力配置助手，各自保留独立 Root 回执和配置段。切换到 firewall-only 时保全 Networking 的原段，返回 Networking 时按配对记录分别结算。10 项包脚本合同、171 项 Linux 模块测试通过。

旧停机夹具只读确认过往脚本把 Networking 原配对段内的 firewall=false 改成了 true。新助手对这一损坏格式和非标准 dpkg Root 均拒绝，原文件 inode 和字节保持。历史损坏文件的显式修复仍内部 pending。

JDK 21 从当前 Git 构建 Core ARM64 deb、两种 Networking deb 和部署包。新 Debian 13 ARM64 夹具实际安装 Networking，经管理员选择 net=true/firewall=false 后，切换 firewall-only。原 Networking 回执逐字节保留。普通 Main 实际激活两族服务，移除钩子让活跃 Main 正常停止。remove 和 purge 前后，IPv4/IPv6 的 filter/nat/mangle/raw、8 个独立哨兵链、规则文件、快照及两份 Root 回执精确。Networking 解包后停机，续接同一容器时仍为 unpacked，配对记录和文件完整。一次 configure 结算两回执并恢复管理员原配置，Main 保持 disabled，夹具正常退出。

typed firewall broker、确认态早启与显式内核交接、历史损坏拒绝记录的迁移、旧站点文件迁移、NAT/远程及完整六组件/provider/launcher 继续内部 pending。原三现场、C/D/E、个人配置和 7fd 停机 41 输入/16 回执保持。冻结父项 0/12，external deferred 仍仅原 3 项。见 [本轮检查点](networking-firewall-only-removal-checkpoint.json)。

## 2026-11-18 Debian 普通 Main 防火墙规则保存路径

Networking `2fa2fa8` 为 Networking 与 firewall-only 两种 deb 安装独立的 `/var/lib/kura-legacy-firewall/rules`。外层由 Root 管理，内层为 `kurad:kurad/0700`。初始化按地址族保留已有站点文件，已存在的同族包管理文件优先。规则发布同步临时文件及目标目录。实际 Linux 普通 UID 路径检查覆盖历史文件、混合地址族、保留重配及链接拒绝。Linux 防火墙模块 171 项通过。

JDK 21 从当前 Git 构建 Core ARM64 deb、两种 Networking deb 和部署包。隔离 Debian 13 ARM64 首装 Networking 后，规则目录为空、`/etc/sysconfig` 未创建，安装前后的两族内核表精确。实装普通 Main 写入两族内核表和各自的 `0600` 文件。随后实际移除且 purge Networking，再安装冲突变体 firewall-only。安装路径全程保留文件内容、inode、权限和内核规则。夹具正常停机并在同一容器使用新的网络命名空间续接，普通 Main 激活两族 OSGi provider，重新写入内核及各自规则文件，保留独立哨兵。早启单元保持 disabled，夹具再次正常停机。

typed firewall broker、确认态早启加载、旧站点文件的显式迁移、NAT/远程及 firewall-only 移除的内核清理继续内部 pending。其余 Core/OSGi、broker、六组件/provider/launcher、完整生命周期矩阵和全部父项保持原范围。原三个现场、C/D/E、个人配置和 7fd 停机 41 输入/16 回执保全。冻结 12 父项仍 0/12，external deferred 仅原三项。见 [本轮检查点](networking-debian-rule-state-checkpoint.json)。

## 2026-11-18 Networking 旧防火墙规则检查、应用与保存

Networking `cb871ef` 在修改 IPv4/IPv6 内核规则前预写同目录临时文件，检查原目标身份和所需内核表。命令全部成功后才原子替换规则文件。原文件的 owner、group 和权限需要保持，目标为链接或并发改动时拒绝。所需命令失败时保留原保存文件，使尚未确认的新模型不可读。Networking Linux 防火墙模块 168 项通过。

JDK 21 从当前 Git 构建 Core ARM64 deb、Networking deb 和部署包，核对九个 sibling JAR 与防火墙实际入包 JAR。独立 Debian 13 ARM64 使用无外网的网络命名空间和夹具限定的 NET_ADMIN。使用实装普通 systemd Main，缺少旧 `/etc/sysconfig` 时，两族内核规则逐字节一致，保留独立哨兵链。夹具提供 `kurad:kurad/0700` 旧目录后，两族实际生效并发布各自的 `0600` 规则文件，独立哨兵仍在。Main 已 disabled 并正常停止，PID 1 正常退出。

标准 Debian 首装的保存路径、独立 typed firewall broker、分步写入途中内核状态恢复、NAT/远程/早启和完整安装矩阵继续内部 pending。原三现场、C/D/E、个人配置和原 7fd 停机 41 输入/16 回执保持。冻结 12 父项仍 0/12，external deferred 仅原三项。见 [本轮检查点](networking-legacy-firewall-publication-checkpoint.json)。

## 2026-11-18 Networking 保留重装与 OSGi provider

Networking `2ce5250` 在移除前保留独立 Root 0600 回执，以该回执绑定的临时配置段禁用两个应用能力。重装只撤回配对的临时配置段，保留原设置和管理员后来追加的属性。旧版本的无回执 `false` 在实际跨版本升级时保持原字节和 inode。四项源码检查覆盖行边界、原始组合、重试以及修改/异配的拒绝。

按原检查点续接同一独立 Debian。JDK 21 从 Git 构建并核对完整 Networking deb 和部署包。夹具管理员显式设置两项初始值，移除后追加无关属性，解包并正常重启夹具 PID 1 后仍为 unpacked，回执和配置一致。配置一次后恢复原 `true` 值及追加属性，删除已结算的回执。七份已核私有文件、站点 NM 文件和 Core 策略保持。

该夹具用原 systemd Main 实际启动，Core 读取两项 `true` 和新增属性，`org.eclipse.kura.nm` 注册状态和配置元数据服务，实际 NM 状态查询返回 1 项。IPv4/IPv6 防火墙 provider 均注册，启动时保存规则报 IO_ERROR，实际防火墙规则写入仍内部 pending。已正常停止 Main，保全只读验收 bundle 到自动加载目录之外，原夹具再次正常停机。

原三现场、C/D/E、个人配置、7fd 停机 41 输入/16 回执和原 UNKNOWN 已复核。完整 Core/OSGi、typed brokers、六组件/provider/launcher、全部生命周期及 12 父项继续实施。冻结父项仍 0/12，external deferred 仅原 3 项。见 [本轮检查点](networking-capabilities-and-provider-checkpoint.json)。

## 2026-11-18 Networking 旧 NM 配置跨 purge 保全

Networking `167ea8b` 在 dpkg 仍登记旧 `99-kura-nm.conf` 时，先落 Root 0600 记录，再以不改名的临时 diversion 将 dpkg 的清除目标指向受保护的空路径。purge 或重装确认旧登记消失后解除。外部 diversion、危险路径和被占用的目标拒绝处理。桥接构建器 `ef19810` 在宽松 umask 下仍生成受保护的归档目录和 conffiles 元数据。

JDK 21 从 Git 构建完整 Core ARM64 deb、Networking deb 和部署包。独立 Debian 从最小历史普通载荷夹具进入当前 bridge 和正常包，得到实际 obsolete conffile。移除后保留 `config-files`，管理员再修改活动文件。原容器正常停机并续接后，实际 purge 清除了 dpkg 登记和临时 diversion，重装也保留该文件。已核文件内容、inode、所有权、模式和时间精确。五项独立 dpkg 钩子试验通过，涵盖直接 purge、结算前后已知失败再续接、保留目标占用及其他 diversion。

Networking `bc90625` 保全 Root 注册表的组和模式。实际 bridge→正常包升级保留字节、顺序和原 inode，移除与重装仅在成员变化时原子替换，保持 Core 的 `0:992/0640`。重装后的两个应用能力标志仍是移除时的 `false`，恢复原能力待实施。Main disabled，七份已核私有文件精确，夹具正常停机。

原三现场、C/D/E、个人配置、原 7fd 停机 41 输入/16 回执已复核。完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher/生命周期与全部 12 父项继续内部 pending。冻结父项仍 0/12，external deferred 仅原 3 项。见 [本轮检查点](networking-legacy-nm-purge-checkpoint.json)。

## 2026-11-18 Core 与 Networking 的 systemd 授权顺序

Core `e952f82bb9` 把共享规则发布到 `51-kura-systemd.rules`，让 Core 在旧 Networking 规则之前决定 `kurad` 的 systemd 与 logind 授权。新版规则发布后，原 `kura.rules` 与可见的旧 wildcard 规则停用并保留原文件归档。Networking `2fe49eb` 的 `52-kura-networking.rules` 仅保留 NetworkManager、ModemManager 和 wpa_supplicant 授权。

从 Git 用 JDK 21 构建两代 Core deb、两代 Networking deb 和部署包。独立 Debian 实装旧组合后，只升级 Core 并保留旧 Networking。两项 Chrony 管理动作和一项越界 named 动作的实际 polkit 决策转为拒绝。允许的 named/bind9 动作及 NetworkManager 授权仍有效。旧规则按原字节归档为 Root 0600。Main 保持 disabled，实际服务、电源和业务写入派发均为 0。

新版 Networking 解包后容器停止超时，Docker 发送 SIGKILL 并以 137 退出。同一容器恢复后仍为 unpacked，原 Core 授权、现场 NM 文件及七份已核私有文件保留，Docker 重挂的设备号单独核对。继续原 configure 一次成功，九个 JAR 和注册顺序保持。注册表内容相同，原子重写后 inode 变化，属组及模式从 0:992/0640 变为 0:0/0644。实际移除成功，撤下 Networking 的规则与 drop-in，独立站点 NM 文件和 Core 授权保留。普通包移除后已为 not-installed，随后 purge 无待处理对象。夹具最终由 systemd 正常退出。

旧 NM obsolete conffile 的实际 purge、保留重装的应用标志、注册表权限连续性和完整运行矩阵仍内部 pending。原三现场、C/D/E、个人配置与 7fd 停机 41 输入/16 回执已复核。冻结父项仍 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](core-networking-polkit-package-checkpoint.json)。

## 2026-11-18 普通 Main 重启权限撤回

Core `6a8a19c8ac` 从普通 Main 的 ambient 和 bounding 集合移除 `CAP_SYS_BOOT`。升级根据同 Root 的包历史核对保存的原软件包和原单元，再采用入包的配对 vendor 单元。保留重装复用已有 Main 回执，实际加载配置在解除维护围栏前核对。Core 拒绝 `kurad` 的 logind 电源动作并归档旧规则。Networking `dc8cd36` 的兼容脚本停止创建或删除共享规则，保留 NetworkManager 等专用规则。

JDK 21 从隔离 Git 构建 Core ARM64 deb、Networking deb 和部署包，核对实际入包文件。macOS 合同 250 项通过、24 项跳过。Linux ARM64 的普通 UID 合同 242 项通过、18 项跳过。Core `c77d6a0357` 只修复两套既有测试的输入，另有 21 项生成代包合同和 6 项历史日志合同通过。

独立 Debian 实际升级一次。重启 broker 的新版本只替换 cohort 中的 Main 单元。原五份密钥及快照文件和原八份 broker/sender 记录保持，旧 logind 规则按原字节归档为 Root 0600。实查 19 项 logind 电源动作均拒绝，旧规则时期其中 6 项曾直接放行。普通 `kurad` Main 实际启动，OSGi SystemService 与 Jetty 就绪，JVM 五个 capability 集合均无 `CAP_SYS_BOOT`。原 UNKNOWN 和 sender 待办各一条，实际派发 0，夹具保持 disabled 并正常停止。

保留重装权限变更的实装交叉矩阵、Networking 实际安装升级移除 purge、真实 reboot/boot 和业务恢复、完整 Core/OSGi、其余 typed brokers 与六组件/provider/launcher/安装升级移除 purge/中断恢复继续内部 pending。原三现场、C/D/E、个人配置、停机 7fd 的 41 输入/16 回执及原 Chrony UNKNOWN 均复核。冻结 12 父项仍 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](core-main-reboot-privilege-cutover-checkpoint.json)。

## 2026-11-18 Core 与部署重启入口接线

Core `4ee120cf53` 将 Linux `SystemAdminService.reboot()` 和 watchdog 切到安装态 broker 的固定 helper，维持公开 API。客户端只对确定未派发的情况提供可重试结果，超时、断连、无效回执及 UNKNOWN 保持不确定。watchdog 保留先 sync、停机取消和硬件兜底。deployment `bca16d3` 改用已有 `SystemAdminService`，安装及移除的原业务结果与重启请求分开报告，缺服务时没有命令回退。

macOS 与 Linux ARM64 的 JDK 21 检查每端 Core 系统模块 42 通过、2 跳过，watchdog 114 项、部署 123 项均通过。两份 Core bundle 与从隔离 Git 构建的 ARM64 deb 逐字节配对。deployment deb 的 bundle 和 OSGi 服务引用也已核对，部署包仍待实装。

独立 Debian 从 `120853ec99` 正常升级一次至新完整包，重启 broker 的 Python 和 systemd cohort 相同，Main 的 disabled 状态保持。旧夹具探针保留在自动加载树之外。以正常 Main 内的 OSGi 探针调用一次公开重启入口，Root actor 实际启动，Java 记录 `UNKNOWN or unavailable`，watchdog 的新包导入实际解析。原 Root 恰一条合成 UNKNOWN，sender 恰一条原待办，八份文件在升级、调用和停机间完整精确。实际重启派发 0，夹具正常停机。

保留 Main 单元的 CAP_SYS_BOOT 与旧 logind 授权迁移、实际重启与业务恢复、deployment 实装及硬件 watchdog、跨 broker cohort 升级、完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 和全部生命周期矩阵继续内部 pending。原三现场、个人配置、C/D/E、7fd 停机 41 输入/16 回执及旧 UNKNOWN 已复核。冻结 12 父项仍 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](core-reboot-callers-checkpoint.json)。

## 2026-11-18 Core 重启 broker 自动安装与 purge 后续接

Core `120853ec99` 将重启 broker 接入 dpkg。首次配置先保留唯一安装标记，再发布配对 Root、发送端和已校验的 systemd 单元。升级和移除在已配对日志锁内设置围栏。卸载与 purge 保留独立 Root 及 sender，已建立配对缺文件时拒绝重新初始化。配置核对实际单元与 socket 启用后才解除维护围栏，原 UNKNOWN 仍阻止新派发。

macOS 43 项重启合同通过、2 项 Linux 专属跳过。Linux ARM64 45 项均通过，两平台各 86 项时钟回归通过。JDK 21 从 Git 构建的完整 ARM64 deb 在新的独立 Debian 13 上实际首装、卸载、purge、解包、配置各一次。解包后正常重启夹具 PID 1，dpkg 仍为 unpacked，socket 未加载，原围栏与八份记录不变。跨该次重挂仅设备号改变，文件原内容、inode 和其余已核元数据精确，内核 boot ID 保持。配置重新启用配对 socket。

单条 UNKNOWN 由夹具的派发替身建立，实际重启派发为 0。恢复配置后，普通 Main 通过 OSGi 探针和生产 helper 查回同 Root 的原 ID，返回 `currentRequest=false`，Root 仍单条 UNKNOWN、发送端仍单条待办。八份原记录在查回及正常停机后保持，Main 已 disabled。此证据覆盖同包卸载重装、purge 与解包后中断，跨版本实际升级、脚本内更多中断点、产品调用接线、旧权限撤回与实际重启、内核 boot 和业务恢复仍内部 pending。

完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 和全部生命周期矩阵继续实施。原三现场、个人配置、C/D/E 和 7fd 停机 41 输入/16 回执已复核，旧 UNKNOWN 留在原 Root。冻结 12 父项 0/12，external deferred 仅原 3 项。见 [检查点](core-reboot-package-lifecycle-checkpoint.json)。

## 2026-11-18 Core 重启 broker 实装 socket 与 Main 准入

Core `47b3906027` 将固定 reboot 协议接入 systemd 激活的 Unix socket。客户端验证 PID 1 持有的监听端。Root actor 用内核 pidfd、实际 MainPID、InvocationID、父子关系、账号和 cgroup 核对固定 helper。actor 的 capability 集合为空，NNP 为 1。包保留三份单元副本，核对实际加载单元和源码 SHA。Root 核对并接受密钥服务预留的固定 Root 0700 空目录，活动覆盖仍拒绝。派发器固定调用 systemctl reboot，受理和实际 boot 变化仍分开。

macOS 35 项重启合同通过、2 项 Linux 专属跳过。Linux ARM64 37 项均通过，两平台的 86 项时钟合同均通过。JDK 21 从隔离 Git 构建的完整 ARM64 deb 在新 Debian 13 现场完成一次首装和两次纠错升级。最终普通 Main 内 OSGi 探针通过真实 helper 到达 Root 维护围栏，返回 `ADMISSION_CLOSED`。同 UID 的 Main 外进程在未发送应用帧时由已配对监听端返回 `UNAUTHORIZED`。外进程直接走完整 helper 时仅得到通用不可用错误。Root 原绑定与围栏跨最终升级和停机逐字节精确，重启日志、发送 pending 和实际派发均为 0。独立现场已正常停机。

夹具手动配置 Root 配对和启动 socket。自动安装激活、Root 与 sender 的发行保全、实际重启及 boot/应用恢复、产品 Main/watchdog/部署调用和原权限撤回继续内部 pending。完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 和全部生命周期矩阵继续实施。原三现场、个人配置、C/D/E 和 7fd 停机 41 输入/16 回执已复核，旧 UNKNOWN 留在原 Root。冻结 12 父项 0/12，external deferred 仅原 3 项。见 [检查点](core-standalone-reboot-socket-checkpoint.json)。

## 2026-11-18 Core 重启请求与发送回执持久化

Core `e113ccb0f0` 实现独立的固定类型重启协议。Root 核对预期 namespace 和当前代码 cohort，在调用派发器前同步保存与 boot ID 绑定的原意图。受理与后续观察到的 boot ID 分开，原记录只读。对同一次启动只允许一条已受理的重启，未知结果会跨启动继续封住派发。发送端先保存原 ID，恢复时先核 Root 配对并仅查原记录。原 Root 无记录时仍保留 UNKNOWN，其他 Root 收不到旧 ID。

macOS 与 Linux ARM64 各通过 23 项重启协议和 86 项既有时钟合同。两个独立进程退出用例覆盖 Root 意图已持久化但无回执，以及发送端丢失已受理的回执。Linux 以普通 UID、无 capability 和无网络执行，boot 变化用独立 ID 输入模拟，实际重启派发为 0。

生产 socket/peer 和 systemd 固定动作、Main 与部署组件调用切换、CAP_SYS_BOOT 和旧 logind 授权撤回、发行安装与中断恢复均内部 pending。完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 及全部 12 父项继续实施。原三现场、个人配置、C/D/E 和停机 7fd 的 41 输入/16 回执仍沿用，旧 UNKNOWN 留在原 Root。冻结父项 0/12 闭环，external deferred 仅原 3 项。见 [检查点](core-standalone-reboot-journal-checkpoint.json)。

## 2026-11-18 watchdog 重启结果与配置变更

Core `ce1f4f7ec2` 将确定未启动的重启和已启动但结果不明的重启分开。无硬件 watchdog 时，仅确定未启动进入软件重试。已启动后非零退出、超时或等待中断均保留 UNKNOWN。设备更换保留原待重启状态、原因和硬件兜底截止时间。SystemAdminService 同步修正命令失败日志判断。

macOS 与 Linux ARM64 的 JDK 21 模块回归每端 watchdog 116 项、core.system 33 项通过，core.system 每端 2 项跳过。Linux 合同使用普通 UID、空 capability 集合及模拟进程和设备。完整 ARM64 deb 从该提交构建，两份包内 OSGi bundle 与 reactor 产物逐字节一致。验证范围为源码合同和包内容。本轮未部署该包，实际重启派发为 0。

跨 JVM 或系统重启的持久回执、原 Root 配对的 typed reboot broker、Core/watchdog/部署组件调用切换、Main CAP_SYS_BOOT 和旧 logind 权限撤回仍内部 pending。完整 Core/OSGi、Chrony 剩余动作、其余 typed brokers、六组件/provider/launcher 及安装升级移除 purge 和中断恢复矩阵继续实施。原三现场、个人配置和 C/D/E 已只读核对。原 7fd 停机状态与 41 输入/16 回执沿用。原 Chrony UNKNOWN 现场仍正常停放。冻结 12 父项 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](core-watchdog-reboot-outcomes-checkpoint.json)。

## 2026-11-18 Core sender 回执跨 purge 保全

Core `5f719e43b3` 在卸载时把固定 sender 文件经原 Root 核对后原子写入 `/etc/kura` 的 Root 0600 文件。副本绑定原 clock namespace、维护 ID 和两侧 UID/GID。重装在 key 和 clock 准入开放前恢复或核对原记录。接收方尚无意图的 pending 路径通过合同验证，保留原字节且派发计数为 0。macOS 和 Linux ARM64 各 86 项 clock 合同及 23 项 JDK 21 检查通过。

新源码完整 ARM64 deb 在原独立 Debian 13 夹具上实际升级、移除、purge、同包重装各一次，均返回 0。purge 后保留目录和可执行安装树已删除，Root 副本和原围栏跨夹具 PID 1 正常重启完整精确。重装恢复五份 sender 的原内容、权限及 mtime，inode/ctime 随恢复变化。原 Root 两条 APPLIED、namespace、账号和 14 份外部文件完整指纹精确。key 包历史沿原 remove ID 完成，写入准入恢复。Main 和 Chrony 启动次数均为 0。purge 后重装采用默认 enabled，验收后独立夹具调回 disabled 并正常关停。

由旧软件包移除后直接执行旧 `postrm` 的历史 purge、其它中断点、Chrony 剩余写入和运行权限、完整 Core/OSGi、其余 typed brokers 和六组件发行矩阵仍内部 pending。原 7fd 停机状态及 41 输入/16 回执精确，原三现场、个人配置、C/D/E 与旧 UNKNOWN 已核对。冻结 12 父项仍为 0/12 闭环，external deferred 仅原 3 项。见 [检查点](core-clock-purge-sender-checkpoint.json)。

## 2026-11-18 Chrony 回执随保留重装跨解包中断续接

在原独立 Debian 13 ARM64 夹具上，使用与 Core `0ed95fa4fe` 完全配对的完整 deb，实际 `dpkg --remove`、`--unpack`、`--configure` 各一次均返回 0。停在 `unpacked` 后正常关闭并重启夹具 PID 1。重启前后状态均为 `unpacked`，Main 与 clock 单元未加载，Chrony 的 polkit 规则缺席，写准入关闭，原 clock 和 key 维护 ID 及保留副本精确。配置完成后规则和 socket 恢复，两个围栏解除，key 包历史按原 remove ID 追加一条回执。

全流程未启动 Main 和 Chrony。原 Root 两条 Chrony `APPLIED` 只读查回，14 份文件完整指纹精确，原 key 历史两条保持；五份 sender 内容、权限和 mtime 精确，常规复制更新 inode/ctime。最终 Main/Chrony 仍 disabled，夹具正常退出。该证据覆盖 `--unpack` 完成至 `--configure` 之间的 PID 1 重启。

源码核对发现 `postrm purge` 会删除整棵 `/var/lib/kura-retained`，其中包含 clock sender 的 `issued` 和 `completed`，而 actor 原 Root 日志保留于独立路径。具有 sender 历史的 purge 需要补齐持久保全及同 Root 续接；其实际验收、dpkg 脚本执行中的中断、Chrony 配置/`makestep`、完整 Core/OSGi、其余 typed brokers 和六组件矩阵均继续内部 pending。原 7fd 为 41 输入/16 回执，原三现场与旧 UNKNOWN 停放状态已复核。冻结 12 父项仍 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](core-chrony-retained-interruption-checkpoint.json)。

## 2026-11-18 Chrony 校时事件的 typed 读取

Core `0ed95fa4fe` 的 Chrony provider 经原配对 clock broker 读取本次启动、当天的最近校时事件。查询固定 Chrony 单元、真实可执行路径和消息格式，响应只有 schema 和两个时间戳。provider 用单调时间去重，系统壁钟退回后仍能识别后续事件。`systemd-journal` 读取组只配置于独立 actor 单元，`kura-clock` 系统账号本身没有该组成员资格。日志不可读和有权限但无匹配分别处理。

macOS 和 Linux ARM64 各 83 项 clock 合同通过，12 项 polkit 合同和 23 项 JDK 21 检查通过。已更新旧 JVM 测试的空结果 mock。JDK 21 从 Git 和独立缓存构建的完整 ARM64 deb 在原独立 Debian 13 夹具上单次升级成功。实际 Main 经 OSGi 生产 client 查询，排除了普通 UID 写入的同名日志，同 UID 的 Main 外进程返回 `UNAUTHORIZED`。真实校时事件的时间戳通过代码合同验证，实装夹具验证空结果和权限边界，真实 clock step 仍待验。

原 Root 两条启停回执、namespace 和账号连续。17 份文件内容、属主、模式、链接数、大小及 mtime 精确，随标准升级复制的五份 sender 文件改变 inode/ctime，另外 12 份完整指纹精确。Main 和 Chrony 均 disabled，夹具退出 0。原 7fd 仍沿用停机 41 输入/16 回执，旧 UNKNOWN 原现场停放状态精确。Chrony 配置、`makestep`、Main 停机阶段与旧总线兼容，以及完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 和全生命周期矩阵继续内部 pending。冻结 12 父项仍 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](core-chrony-step-journal-checkpoint.json)。

## 2026-11-18 Debian 13 ARM64 实装 Chrony 正向启停

Core `9949693770` 从 Git 隔离检出并以 Maven 3.10.1、JDK 21、独立缓存构建完整 ARM64 deb。22 项 JDK 21 检查通过。Debian 13 原生 systemd 257、D-Bus 1.16、polkit 126 和 Chrony 4.6.1 上首装成功。正常 Main 中的 OSGi 探针通过实际 ClockService 的生产 client 启停固定 `chrony.service`，原 Root 分别持久返回 `APPLIED/CHRONY_STARTED` 和 `APPLIED/CHRONY_STOPPED`。系统总线观察到 StartUnit 和 StopUnit 各派发一次，polkit 分别检查各自的可信 bus name。日志显示同一实际 chronyd PID 启停各一次。

Main 的五类能力均无 CAP_SYS_TIME，独立 actor 的五类能力均仅 CAP_SYS_TIME，NNP 为 1。夹具只有 loopback，使用发行版 `/etc/default/chrony` 的 `-x`，原厂单元保持精确，seccomp 拦截壁钟和 RTC 写入，实际两类请求均为 0。单次正常停机后两条业务的 12 份记录哈希精确，Main 与 Chrony 均 disabled，容器退出 0。

Ubuntu 26.04 ARM64 原生总线也返回 `ProcessFD`，原厂 Chrony 单元在 Docker 下条件为 false，该夹具在调用前正常停机。Ubuntu 24.04 的旧请求仍停放于原 Root，未重发。旧总线兼容、按单元条件安全准入、deactivating Main、Chrony 配置/`makestep`/事件访问、RTC 正向写入与热插拔、完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 及全生命周期矩阵继续内部 pending。原三现场和个人配置保全核对通过，7fd 仍为 41 输入/16 回执。原 12 父项仍 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](core-chrony-positive-service-checkpoint.json)。

## 2026-11-18 Chrony 启停事务与系统总线身份准入

Core `a0eb7e7da8` 将 Java ClockService 的 Chrony 启停接入原 Root 的 prepare/commit 日志。actor 只接受实际配对的固定单元和启停请求，按最终单元状态写终态回执。一次 ARM64 整包升级成功，Main 配置仍为 disabled，Chrony 配置和原锁指纹精确。实机 polkit 检查确认旧 `kurad` 的直接启停授权已撤回，服务外的 `kura-clock` 同 UID 也被拒绝。

正常 Main 的首次 `start-chrony` 留下 UNKNOWN。实际 D-Bus 1.14 凭据无 `ProcessFD`，polkit 无法验证调用者的服务单元。Chrony 未启动，未发送 stop。沿原 Root 只读查回原 ID 的 `NO_DURABLE_RESULT`，正常停机前六份记录哈希精确，无重发。旧探针原文件留存。夹具重启时恢复了本地 loopback 主机名解析，整包未作现场修改。

Core `9949693770` 将 `ProcessFD` 准入检查前移至 prepare 和派发前，两平台各 80 项 clock 合同通过，另有 12 项 polkit 合同和 22 项 JDK 21 检查通过。首次 Linux 合同运行使用了 Root，触发 sender 身份拒绝，按产品身份要求以普通 UID 重验通过。新检查在实机总线上返回 `EOPNOTSUPP`。新提交仍待整包实装，完整成功启停和 deactivating 生命周期仍内部 pending。原 7fd 停机状态实时一致，沿用 41 输入和 16 回执。

Chrony 配置、`makestep`、事件访问授权、RTC 正向写入与热插拔、完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 和安装升级移除 purge/中断恢复仍内部 pending。冻结 12 父项 0/12 最终闭环，external deferred 仅原 3 项。见 [检查点](core-chrony-service-control-checkpoint.json) 及 [polkit 124 源码](https://github.com/polkit-org/polkit/blob/124/src/polkitbackend/polkitbackendjsauthority.cpp#L652-L675)。

## 2026-11-18 Chrony 状态接线与 Main 时钟能力移除

Core `9e59cb6004` 用现有已配对的 clock broker 查询 Chrony 单元状态。请求不接受服务名或操作 ID，也不创建时钟日志。Chrony 事件读取改用固定 `journalctl` 参数。Main 的 ambient 和 bounding 集合均移除 CAP_SYS_TIME，clock actor 保留独立身份和仅有的 CAP_SYS_TIME。

同组 72 项 Python 在 macOS 和 Linux ARM64 各通过，另有 21 项 JDK 21 检查通过。新 ARM64 deb 实装后，正常 Main 中的实际 Chrony provider 初始化一次选中 `chrony.service`。同 UID 的独立进程被拒绝为 UNAUTHORIZED。实测 Main 五类能力均无 CAP_SYS_TIME，actor 五类均仅该项，Root 和 sender 均无 clock 事务。旧安装器在 Main 启动前停用夹具自启的 Chrony，原配置指纹精确。新夹具已正常停机。

真实 ARM64 `chronyc tracking` 能由 cap0 的 Chrony UID 在固定 Unix socket 执行。无应答的独立 socket 探针测得默认 3 包和零重试 1 包。正式 `makestep` 仍需单次发送并单独处理协议版本回退。Chrony 配置、启停、校时写与事件授权，以及 RTC 正向写入和热插拔仍内部 pending。完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher、安装升级移除与中断恢复及 12 父项继续实施。最终 0/12，external deferred 仅原 3 项。见 [检查点](core-chrony-status-capability-checkpoint.json) 和 [Chrony 4.5 客户端文档](https://chrony-project.org/doc/4.5/chronyc.html#_client_commands)。

## 2026-11-18 RTC 准备记录绑定实际设备

Core `29c92f0427` 在 prepare 保存内核设备和投影节点的身份指纹，commit 在打开设备前核对原指纹。别名改指、节点换代或准备时设备缺失均无法转成对其他设备的写入。旧未提交的无绑定请求保持 UNKNOWN，旧终态回执按原格式读取。

同组 67 项合同在 macOS 和 Linux ARM64 各通过。ARM64 实际缺投影探针验证 prepare 保存 ENOENT，重新实例化 actor 后只完成同一请求的确定失败，RTC/壁钟执行均为 0。Chrony 实机只读核对确认 `chrony.service` 状态可由 cap0 账户读取。配置写入、启停、`makestep` 与校时事件读取各自的 typed 接线仍内部 pending。

从 Git 隔离重建的 ARM64 包在原独立 RTC 夹具上单次实装升级成功。新代码同 Root 读回旧 FAILED/EPERM，7 份原记录精确。升级期间 Main disabled 且未启动，actor 未启动，新增 clock 请求为 0。夹具正常停机。原 7fd 仍保持 41 输入/16 回执及原停机状态。

详见 [检查点](core-rtc-prepared-device-checkpoint.json)。RTC 正向写入、热插拔和剩余包生命周期、完整 Core/OSGi、其余 typed brokers、六组件/provider/launcher 和全部 12 父项继续实施。冻结台账仍为 0/12，external deferred 仅原 3 项。

## 2026-11-18 RTC 生产接线及实装拒绝路径

Core `228233f2d0` 将 Java ClockService 的 RTC 写入切换到已配对的 actor。独立启动单元以 CAP_MKNOD/CAP_CHOWN 生成 Root 所有的临时 RTC 投影，保留宿主设备原权限。actor 保留私有 `/dev`，以只读 bind 和 `char-rtc r` 使用投影，仍只有 CAP_SYS_TIME。RTC 调用沿用同一个 pending、原 Root 和不重发规则。

同一组 Python 61 项在 macOS 与 Linux ARM64 各通过。JDK 21 的 18 项 Java 定向检查通过。新 Git 完整 ARM64 deb 实际首装后，正常 Main/OSGi 单次提交 `/dev/rtc0`，实际投影为 254:0，actor 生效挂载只读。同容器直接只读 open 也得到 EPERM，生产回执为 FAILED/OS_ERROR/errno1，未达 ioctl。原请求、issued、回执及 ClockEvent 实际核对通过。新夹具已正常停机，7 份记录保持，原 7fd 仍为 41 输入/16 回执。

RTC 正向设备打开/写入、热插拔与新投影升级移除恢复继续待验。完整 Core/OSGi、Chrony/其余 typed brokers、六组件/provider/launcher 与整个安装升级移除、purge 和中断矩阵仍内部 pending。冻结 12 父项继续 0/12，external deferred 仅原 3 项。详见 [检查点](core-rtc-installed-cutover-checkpoint.json)。

## 2026-11-18 RTC typed 协议与 ARM64 验证

Core `4512ac8573` 已实现独立 RTC 入参、回执和 Linux ioctl 边界。RTC 与壁钟沿同一 Root、同一 pending/issued 日志准入。旧壁钟 APPLIED 和 UNKNOWN 按原格式读回，跨版本夹具的 9 份文件逐字节精确。两个平台各通过同一组 60 项合同。ARM64 系统头文件验证 ioctl ABI。隔离 Linux 缺设备得到 ENOENT 确定失败，ioctl 次数 0。

生产 actor 私有设备授权和 Java ClockService 切换仍内部 pending。完整 Core/OSGi 业务、Chrony/其余 typed brokers、六组件/provider/launcher、安装升级移除与 purge、中断恢复及全部 12 父项继续保留。原 7fd 停机基线 41/16 沿用。最终 0/12，仍仅原 3 项 external deferred。详见 [检查点](core-rtc-typed-protocol-checkpoint.json)。

## 2026-11-18 历史 static、linked 与安装态 OSGi 业务

Core `77d53eda4a`。历史 schema 1 static 的原 manifest 由同一 Root 最后已完成包历史及原 HMAC/UID/GID/围栏配对。真实缺清单拒绝一次，配对后沿旧围栏重装成功，24 输入保留。受保护永久和 runtime linked 实际迁移为 disabled，25 输入保持。从旧 40268c05c3 的 linked 经新包控制入口迁移并升级成功，23 输入连续，原源文件保留。74 项定向中 73 通过、1 个 macOS/Linux-only 跳过。

独立安装态 Main 探针已过 65,329 字节 AES 流、两个实际 CM 存储视图及一个逻辑视图，实际 Root lease 和原数据精确。探针只读续验，既有 Root 业务和已通过的 AES 步骤保持一次。原 7fd 保留停机状态和 41/16 原基线。完整 Core/OSGi 业务、RTC/Chrony/其余 typed brokers、六组件/provider/launcher 和通用中断继续内部 pending。原 12 父项完整保留、0/12 最终闭环，仅原 3 项 external deferred。见 [审查](../../reviews/core-historical-main-migration-review-20261118.md) 和 [检查点](core-historical-main-migration-checkpoint.json)。

## 2026-11-18 配对 static 转换与原 7fd 实际 Core 启停

Core `40268c05c3` 为经过精确包定义及实际有效单元配对的 static 保存原 Root HMAC 回执，标准包重装沿原移除 ID 转为 disabled。ARM64 实际首装/移除/保留重装 0/0/0，23 旧输入保持。独立后续 purge 及沿原围栏重装通过，15 份外部输入继续保留。50 定向通过，另 69 项相邻回归中 68 通过、1 项 Linux renameat2 在 macOS 跳过。

同一原 7fd 从 e99 单次正常升级，39 原输入与新回执连续，真实普通 Main / Equinox / writer lease / ClockService 通过。首次预检失败与首次 Main 停机超时留存，隔离 fixture 的 `/run` 传播及本机名解析修正后真实启停通过。最终 41 份输入（含新增原配置分派锁）、16 正常回执，Main disabled 及正常停放。原现场和亲缘 Root 的业务意图保留。

继续历史 schema 1 static、linked 审核迁移、完整 Core/OSGi/合法 Main 的实际业务、RTC/Chrony/其余 typed brokers、完整六组件/provider/launcher/purge/通用中断恢复及下列冻结台账的全部范围。12 父项仍 0/12 最终闭环，external deferred 仍为原 3 项。详见 [检查点](core-paired-static-retained-checkpoint.json) 和 [实际审查](../../reviews/core-paired-static-retained-review-20261118.md)。

## 2026-11-18 用户要求本轮收尾后暂停

用户明确要求本轮完成后停止目标、从新会话续接。phase33代码/新包/实际拒绝路径/保全/官方父知识库已完成收尾，未开启下一轮实施。最新[完整交接](../../reviews/continuation-paused-20261118-main-layout-admission.md)及[暂停检查点](main-layout-pause-checkpoint.json)；交接备妥后将目标工具置paused，最终状态以回执目录pause-goal-result.json为准，不把暂停称为目标完成。包含交接提交的确切18仓HEAD/tree/status在pause-final-repositories-and-ledger.json；新会话仍实时核对。

Core d49e65824f（代码e99df17793）、GWT18c1b5eed4，console本轮实施3fff782后仅追加暂停交接提交。原7fd完整安装e99、39输入/15回执、disabled且Main从未启动、正常停止；原3/个人/C/D/E和两VM状态保留。完整12父项及仅3 external deferred不变，0/12最终闭环；继续权限、旧态/完整六组件/provider/launcher/安装恢复矩阵及全部原范围。已授权现有积分继续，新会话无需重复询问积分许可。历史active条目保留为当时记录。

## 2026-11-18 Core Main 布局维护前拒绝

e99df17793把linked/linked-runtime等不支持Main选择的拒绝前移到initialize、新维护围栏和stop之前；schema2/static还核固定vendor与原manifest的unitSha256，不认领新路径、不读取key、不放宽Root配对。缺Main不引入完整reader依赖，有原围栏不重新解释unpack中间态。66宿主选择65过/1既有Linux renameat2在macOS skip。新Git/private缓存/JDK21完整ARM64包6.0.0~git202611180255.e99df17-1/SHAf99692a6…ddb0a1从原44正常升级一次exit0，38输入保持、新增1正常回执，总39/15，Main disabled未启。

三项完整实际dpkg拒绝观察linked-observed、linked-runtime、未配对static各一次exit1：原39数据及所选unit/link完整指纹、5辅助单元属性/活跃进程ticks精确，无新维护围栏/retained/upgrade stage或业务。首次另有linked采集不完整：socket属性和脱敏消息断言错误，实际动作已知拒绝但调用前helper快照未持久化；不计完整通过、不回填。原失败留存、39数据精确且无新ID后只恢复夹具布局，新linked-observed独立观察，非UNKNOWN重发或旧UUID业务重做。总4次已知拒绝、本轮完整3次；不算成功移除/通用中断恢复。

观察完成后才恢复夹具vendor布局和dpkg install选择；最终key完整generation及clock canonical/actor/effective配对通过，39输入/15回执、原UID/clock目的/密钥/.data历史保持，原7fd完整安装e99、disabled、从未启动Main，正常停止exit0。03:03UTC原3/个人25/C/D/E原身份/文件/进程/ON保持，两VM stopped；E Main仍11/13caps/NNP0。见[检查点](core-main-layout-admission-checkpoint.json)、[审查](../../reviews/core-main-layout-admission-review-20261118.md)。

合法旧static转换/linked审核迁移、purge/通用中断及完整Core/OSGi/当前合法Main/RTC/Chrony/其余typed brokers、六组件/provider/launcher/资源/平台矩阵和原14组/API/R017/GUI/网络/密钥/CA/客户DB/上游/正式发行12父项继续内部pending。仅原3external deferred，冻结全文SHA不变，最终0/12、无加权百分比；G034/协议未封签发布。goal active/现有积分继续，无push/JDK27/活动runtime清理；UNKNOWN/丢失CSR不重发换号跨Root查、闭环密钥/归档/900秒等不重放。

## 2026-11-18 Core 实际 Main 四状态

97dbbc06e9修复普通disable遗留/run enable链接，追加--runtime且失败前不删vendor，补cron/logrotate/tmp失败传播；凭据准备只认固定Root/单链接/受保护父目录/精确/dev/null Main mask，必须原canonical+回执完整、拒绝bootstrap/普通override/其他目标和mask变更。44b4281923修复clock安装拒绝合法Main masked：明确inactive/PID0/control0+固定Rootmask才接受，clock service/socket masked及原代码/有效unit检查仍拒绝，不读key。135宿主选择134过/1既有Linux-only归档用例在macOS skip不算通过，7实际LinuxRoot key/mask、6shipped preRemove/systemd条件通过，不累加旧JVM/crypto。native首夹具umask000被正确拒绝，失败保留新独立umask077夹具通过；生产检查未放宽。

18仓/官方父知识库初始与前轮精确。7fd重挂overlay只st_dev变化，原30文件inode/uid/gid/mode/nlink/size/mtime/ctime/SHA九字段全同，原失败和旧记录留存、当前boot基线另记，产品Root/namespace检查未改；无GWT binding/clock namespace/业务。packages/log扩展覆盖原dpa.properties总31。新Git/private缓存/JDK21完整97包及44包分别单次升级通过；最终44包6.0.0~git202611180229.44b4281-1/SHAe3f8d8fa…02c407。

原同现场enabled-runtime/enabled在97各自单次正常remove/reinstall 0/0，同目的68bd1736…、16c8ecb7…完成，32→33→34库存。97 masked-runtime remove0、reinstall在clock拒绝exit1/half-configured，原2041f9fd…/mask/全部34外部与retained完整指纹保持；只发布新Git完整44的独立8文件clock code cohort、key manifest及原维护不动，单次configure同原目的完成，库存35。该有界修复不算通用/未修改产品通过；随后完整44正常masked-runtime升级0/库存36，真正未改产品脚本masked-runtime/masked各自remove/reinstall 0/0，3793c1ea…/7b160323…同目的完成、36→37→38，原mask inode/属主/模式/链接/mtime/ctime保持。原外部完整/8Core数据逻辑及各副本精确，Rootcanary/.data历史/原UID/钥保持，无Core/key/clock业务，Main从未启动。每次仅正常package-history追加。

四profile验证后单独恢复夹具原disabled停放选择，非产品修复；最终ExecMainStartTimestampMonotonic0、key完整generation及clock canonical/actor/effective配对通过，actor protocol324441c5…/manifest文件SHAfb0da9f0…分别记录。原7fd健康安装完整44、38输入/14正常回执、停止exit0；独立命令探针也停止，不重初始化或重放本轮已完成目的。02:39UTC原3/个人25/C/D/E原数据/身份/配对/进程/ON保持，两VM实时stopped、旧+1ms未重放；E Main仍11/13caps、NNP0。见[检查点](core-main-boot-choice-matrix-checkpoint.json)、[审查](../../reviews/core-main-boot-choice-matrix-review-20261118.md)。

继续static/linked实际Core/legacy转换、purge/通用中断/半配置恢复、全部六组件/provider/launcher/资源/平台矩阵、完整Core合法Main/RTC/Chrony/其余typed brokers/API/R017/GUI/网络/密钥/CA/数据库/上游及发行12父项，不缩目标。仅原3external deferred、冻结完整12父项SHA不变，最终0/12、无加权百分比，G034/协议未封签发布。goal active/现有积分继续，无push/JDK27/活动runtime清理，旧UNKNOWN/丢失CSR不重发换号跨Root查，闭环密钥/900秒等不重放。

## 2026-11-18 Core 正常保留重装与 NM 授权撤销

代码38a983787e。原7fd的1fab失败维护先在原Root/ID/代码/副本/身份/27输入完整核对后做自有夹具局部续接，从未到达账号回调开始，不重做key/clock移除和数据复制；第一次只读预检因dpkg暂态half-configured拒绝，另次发布因dpkg改脚本755拒绝，账号回调仍0。指纹上下文最终移Root0600；之前该夹具脚本短暂可读的仅测试元数据，无密钥载荷。原日志不改，此修复不作通用中断恢复。新Git/private缓存/JDK21的14f单次正常保留重装exit0，原1fab由产品同ID完成，总28输入；原身份/密钥/data/Main disabled保持。

发现并修复Core残留kura-nm.rules网络授权：固定原精确字节/Root父目录/属主/单链接/稳定读，未知site规则不删不采纳；独占完整发布，安装前check，卸载用Root bin清规则，补错误传播。63宿主回归、12真实LinuxRoot条件过/无skip；最初自查readlink改atime的测试失败留存、未回填时间。新Git完整38a ARM64包6.0.0~git202611180130.38a9837-1/SHAe365e1ab…a1c2caf在同一原现场正常升级/移除/保留重装各单次exit0，未改产品脚本。原29输入22外部完整/7Core逻辑及retained副本精确，Root0/0/0600 canary和历史.data保持，新正常remove维护4f52e089…由产品同ID完成，总30。Main始终disabled/inactive/PID0/NRestarts0、最终ExecMainStartTimestampMonotonic=0，clock namespace/operations/key业务/startups0，原UID/clock目的保持。正常package本地key副本不等于重放Root备份。

真实polkit、同一UID997/cap0/NNP1/PID1574/ticks22949568 subject对无handler fixture action，移除前0/移除后1/重装后0，daemon原PID/ticks/NRestarts0，0网络写。subject/action清理，私有上下文0600；正常原7fd健康停止exit0，安装38a/30输入保留，不能重初始化。1fab/4f52已完成，不重放这两条验收。见[检查点](core-retained-reinstall-policy-checkpoint.json)、[审查](../../reviews/core-retained-reinstall-policy-review-20261118.md)。

01:39UTC原3/个人25/C/D/E原身份/数据/进程/ON保持；两VM实时stopped、旧+1ms未重放；E Main仍11/13caps、NNP0。文档前18仓干净同分支仅Core38a变更，冻结12父项完整SHA不变。继续purge/legacy/通用中断/其他boot profile、完整Core/当前合法Main、六组件/provider/launcher/资源/安装升级矩阵、RTC/Chrony/其余typed broker/API/R017/GUI/网络/密钥/CA/数据库/上游发行及全部12父项；仅原3external deferred，最终0/12、无加权总百分比。目标active/现有积分继续，无push/JDK27/活动runtime清理；旧UNKNOWN/丢失CSR不重发换号跨Root查，闭环密钥/900秒不重放。

## 2026-11-18 Core 保留卸载候选与实际失败

4b8171c新增.data独立保留、卸载回调wait/失败传播、原remove fence/HMAC/unit摘要/UID绑定的Main boot选择保留，以及保留数据时不回收kura UID。52项当前定向回归过，含后续安装目录删除后仍执行已安装Root bin helper。新Git/private缓存/JDK21完整构建4b ARM64包6.0.0~git202611180104.4b8171c-1/SHA2014aec5…f1e2a1，同原7fd8…唯一一次升级exit0；原26输入19外部完整/7 Core逻辑字段保持，新增1正常package-history，Main仍disabled/PID0、clock namespace及业务0、key业务及Core启动0。

唯一一次真实remove exit1：已保留完整数据/disabled选择并移除clock/key listeners，新增prerm误调postinst已删除的install回调，尚未进入账号回调。这是本轮引入错误，源码b509d5d3f7恢复Root bin路径并加回归；新修正尚未重建或安装。失败不记通过、不重发remove。原27输入20外部完整/7 Core逻辑字段及对应retained副本再次精确，产品原Root/fence/HMAC/身份验证通过，原账号/目的保持。原remove维护1fab699a…与retained/canonical双份状态及clock维护均保留，同容器正常停止exit0，不能重初始化/改ID/清副本；先独立核对已完成步骤并做可审查精确续接，普通升级不能制造第二份preserve。

01:09UTC原3/个人25/C/D原Main3135及E原身份/配对/全部进程/ON保持，VM未启动、旧+1ms未重放。见[检查点](core-retained-remove-checkpoint.json)、[审查](../../reviews/core-retained-remove-review-20261118.md)。实际保留重装、修正版remove、purge、中断/legacy/所有boot状态与授权清理仍内部pending，完整Core/六组件/provider/launcher/安装升级矩阵及全部12父项未缩减。最终0/12闭环，无可靠加权总百分比；时间只作数周、可能超过一月的粗估。仅原3external deferred，G034/协议未封签发布；目标active/现有积分继续、无push/JDK27/活动runtime清理，旧UNKNOWN/丢失CSR及闭环密钥/900秒不重发换号跨Root查或重放。

## 2026-11-18 当前 actor 实际权限与 Core 升级数据保留

Core b49eb6cb20修复升级强制enable，e1c40469d9修复历史.data恢复及数据属主，合同aa8f086b50。原VM按机器/原namespace/APPLIED/sender/未启probe核对后，沿原维护1284ae68…只归档发布新Git a54的7代码/unit/JAR及manifest，产品install/resume不重身份、不复制真实数据/重建namespace。实际actor cohort07212c1f…，PID4181/ticks41703，UID992/GID970/组970/五cap仅SYS_TIME/NNP1/NRestarts0，通过当前有效unit自配对；一次无ID的Root context被UNAUTHORIZED。原namespace/operation/sender精确、操作数仍1/新clock0，合法Main业务未验。10生产文件与当前逻辑相同；正常quiesce后停机维护4322e5d4…保留同namespace/当前cohort，VM正常poweroff回stopped，旧probe/+1ms未重放。非完整deb/OSGi安装。

Main新逻辑保留已有标准位置unit的enable/mask链接，fresh reload后enable且错误传播，消息不再强制承诺自启；5合同过。原7fd8…同现场从9066到b49新Git/private缓存完整重建包6.0.0~git202611180028.b49eb6c-1/SHAca68e097…669fd3唯一一次升级exit0，Main仍disabled/PID0无后补disable；17外部完整指纹、4权威user逻辑字段精确，2历史副本mtime刷新实录。其源恢复new默认优先/快照强刷及chown-R风险已修：旧.data优先、既有历史快照/链接不重写、缺失填充失败传播、真实数据属主不递归改，Root代码独立libexec/code-only；5合同过，不重跑/累加旧49Python/57JVM。

在该自有夹具归档两原副本、明确追加公开历史标记和Root0600数据canary，权威快照/密钥未改；原始失败/时间不回填。b49到e1新Git完整包6.0.0~git202611180039.e1c4046-1/SHA5df08c91…db66d5唯一一次升级exit0：原25输入，18外部dev/inode/uid/gid/mode/nlink/size/mtime/ctime/SHA精确、7Core数据历史uid/gid/mode/nlink/size/mtime/SHA精确，Root0/0/0600及2不同历史内容保留；Core复制inode/ctime差异实录，NOATIME自查不声称atime一致。每次新增1正常package-history旧回执留存。Main一直disabled/inactive/0，clock actor未启/namespace及operations未创建/业务0；原账号目的2a388683… UID995/GID988保持。最终e1 actor cohort a16faa5e…/manifest文件1798b28d…分开。新7fd8…正常停止保留全部数据/标记/属主/回执，不重当空主机、重初始化或误启Main；私有日志指纹仅本地0700/0600。

00:44UTC原3/个人25/C9及进程计数/D29原Main3135、E原配对/身份20/Core6/local7/material5/switch9/transport7及原全部进程/ON保持。文档前18仓仅预期Core提交，冻结完整12父项SHA不变。见[检查点](clock-actor-core-upgrade-preservation-checkpoint.json)、[审查](../../reviews/clock-actor-core-upgrade-preservation-review-20261118.md)。当前联合包合法Main/完整CoreOSGi、六组件/provider/launcher/模式资源平台、e1首装/其他enable状态/保留数据重装移除purge恢复中断、RTC/Chrony/其余typed broker/clock UNKNOWN容量及全部API/R017/GUI/网络/密钥/CA/数据库/上游/发行12父项仍内部pending；E实际Main11/13caps/NNP0。仅原3external deferred、最终0/12不等于实现0%、无加权总百分比，G034未封存/协议未发布。目标active/现有积分继续、无push/JDK27/活动runtime清理；旧UNKNOWN/丢失CSR不重发换号/跨Root查，闭环密钥/900秒/原clock+1ms不重放。

## 2026-11-18 Clock 有效 unit 与完整 Core 实际首装

Core9066ce7996/测试817ff3cfa2/合同a54af33949：从PID1真实UnitPath核对完整Root加载目录，拒绝control/attached/generator、前缀/类型drop-in、替代fragment与依赖目录；权限拒绝不当不存在。加载Id/Names/LoadState/FragmentPath/SourcePath/DropInPaths/NeedDaemonReload/Transient须配对，异常缺失/重复关闭准入。安装前先查全部unit输入；resume保留原维护gate直到产品reload、加载配对、启socket及复核成功。原密钥Root配对不改。49项Python全过/新增11方法，Java/manifest/DS未变，前57项不重跑/不累加。新systemd255.4 ARM64夹具60条件通过/37拒绝23接受恢复，含12实际加载目录、真实set-property/global/prefix/stale；cap0/NNP1 sleep仅After引用用于保留inactive fragment，无SYS_TIME/clock namespace/请求，actor/socket未启动，夹具停止保留。

新Git/private Maven缓存完整重建support/Core/tools/distrib，ARM64包6.0.0~git202611172300.9066ce7-1/SHA c6a53072…bb918e、203543854字节。manifest文件SHA57b7f686…7e442c与协议actor cohort cc0a32d5…43efaf7分开，JAR28ea41f1…65b11b。Root7载荷/guard/维护shell/Main依赖通过；第二全新依赖齐全Ubuntu ARM64/JDK21现场完整包唯一一次dpkg首装exit0/installed，实际固定别名/两套代码/账号/已加载unit配对通过。UID995/GID988仅自己组，状态0700/空lock、无namespace/operations；Main/actor inactive/PID0/NRestarts0，socket listening/连接0。原维护目的5e33127e…实际quiesce后control override使resume明确拒绝，原gate字节及指定元数据/目的精确；仅撤销自建输入后，产品自身reload沿同一目的恢复，23份Core/密钥/账号文件及原进程保持（NOATIME自查、不断言atime），未发clock/密钥业务请求。新7fd8c6a0…现场随后仅为停放禁用Main并正常停止保留，不能重当空主机；普通boot/完整CoreOSGi/当前actor实际权限进程仍未验。

原PID1/复制属主及777/stale/宿主os导入失败均留记录；os异常发生在dpkg前，核实实际分发0后沿原容器/包单次执行，无重身份或盲改真实数据。私有安装日志/指纹不进Git/知识库。23:16UTC原3/个人25/C9及进程计数/D29原Main3135、E原配对/身份20/Core6/local7/material5/switch9/transport7及原全部进程/ON revision保持，Parallels未启动/原+1ms未重放。文档前18仓仅预期Core提交、冻结完整12父项SHA不变。见[检查点](clock-effective-unit-install-checkpoint.json)、[审查](../../reviews/clock-effective-unit-install-review-20261118.md)。

完整Core/OSGi/实际非Root actor、六组件/provider/launcher/模式/资源平台、升级移除purge恢复中断、RTC/Chrony/其余typed brokers、clock UNKNOWN容量及API/R017/GUI/网络/密钥/CA/数据库/上游/发行全部12父项仍内部pending；E实际Main仍11/13caps、NNP0。最终0/12闭环不等于实现0%，无整体可信加权百分比；仅原3external deferred，G034未封存/协议未正式发布。目标active/现有积分继续、无push/JDK27/活动runtime清理；旧UNKNOWN及丢失CSR不重发换号/跨Root查，闭环密钥和900秒不重放。

## 2026-11-18 Java NTP 独立时钟 actor 与新 ARM64 包

Core实现b72fa0de7f、固定安装别名修复0f409edde9、合同43204a916a：Java NTP壁钟写改用独立非Root kura-clock/仅CAP_SYS_TIME/NNP1 typed actor，不加入密钥组；Root精确配对4helpers/2units/实际Clock JAR与专用只读代码，双方状态隔离。socket只准当前Main固定helper直接子进程；只传偏移，原namespace/UUID prepare/issued/commit/result持久化、最多一次commit，UNKNOWN/UNSEEN不重发换号/跨Root查，不回落date。按当前realtime补偿RPC耗时，同boot/30秒样本门禁；失败/旧恢复样本不发当前事件或写RTC。独立账号/安装目的、维护guard与保留日志路径已接入；固定canonical别名只接受Root单跳/同父匹配版本真实Root目录，不放宽其他链接/原Root配对。新前缀显式755，既有目录不自动改属主/权限。

新源码JDK21/Maven3.10.1重建，57项JVM/Core33+Clock24无跳过、当前Python38项和Linux固定别名8项通过；重叠不求和。既有Parallels独立新组件实际ClockServiceImpl：JVM cap0/NNP1，actor仅SYS_TIME/NNP1；一次guest-only +1ms，namespace a23fb4e9…、原请求c35584c9… APPLIED/errno0/ClockEvent1。Root/非Main peer、额外代码/标准unit override拒绝，公开canary直达与proc别名EACCES、未读真实钥；后续实际观察事务数1/原文件精确，首canary固定计数不作证明。组件quiesce正常停机，原数据/维护目的保留，VM正常poweroff回stopped，不重放该请求。新真实Git0f409检出/private Maven缓存完整重建support/Core/tools/distribution，ARM64包6.0.0~git202611172245.0f409ed-1/SHAe88f8302…a6313，7载荷/父目录Root权限摘要、内嵌guard/维护shell/Main socket和遮蔽核对通过；两生产类与VM字节相同，但完整JAR/cohort不同、完整包未安装/运行。b72旧包缺固定别名修复，仅历史保留。

22:45UTC原3/个人25/C9及进程计数/D29原Main3135精确；E原配对/身份20/Core6/local7/material5/switch9/transport7与原native29323/Core29609/key4714/recovery4640/NM4668/ON revision5e6e429f…保持，未部署候选。文档前18仓仅预期Core提交/新合同，冻结完整12父项SHA不变。原预检/GECOS/父目录、Git/工具target和检查器错误均留原失败，未重身份/放宽门禁。见[检查点](core-clock-broker-checkpoint.json)、[审查](../../reviews/core-clock-broker-review-20261118.md)。

完整Core/OSGi/有效unit-profile/安装升级移除恢复与真实故障矩阵、RTC/Chrony和其余typed brokers/provider/launcher、clock UNKNOWN管理/容量、六组件/资源平台/R017/GUI与全部12父项仍内部pending；实际Main仍11/13caps、NNP0。最终0/12闭环不等于实现0%，整体无可靠加权百分比，仅原3 external deferred，G034未封存/协议未正式发布。目标active/现有积分继续、无push/JDK27/活动runtime清理；旧UNKNOWN和丢失CSR意图不重发换号/跨Root查，闭环密钥及900秒不重放。

## 2026-11-18 Core 同身份普通命令前置

Core本地代码84d6a58新增仅限同一OS非Root身份、进程/当前线程身份及附加组一致、五cap0/NNP1的直接普通命令路径，不信任user.name；Root/保留身份/不同用户/NNP0/非零cap/缺失异常字段仍走原su。固定env/timeout/argv、显式shell和同步异步语义保留，不自动改command user。JDK21/Maven3.10.1从Git与明确差异导出全新源码并重建test-support/API/util/Core，33项JVM全过/无跳过，含9新方法；8条Linux ARM64/JDK21真实条件通过，含实际同步/异步/参数环境/超时及Root、NNP0、CapBnd、附加Root组、用户名伪造/不符拒绝。五类cap逐项为JVM合同检查，不外推全部真实cap组合。首次只读rootfs复制夹具失败发生在Java前，保留并修正为从未运行的暂存容器封存测试镜像。

原3/个人25/C9进程计数/D29原Main3135再次精确，E原配对/身份20/Core6/local7/material5/switch9/transport7及原native29323/Core29609/key4714/recovery4640/NM4668保持，原ON revision5e6e429f…精确。只读观察器误用Root授权reader读取UID997状态的拒绝保留，按真实属主独立观察后通过，未放宽产品检查。文档前18仓同分支干净，仅Core预期提交，冻结完整12父项SHA不变。

见[检查点](core-unprivileged-executor-checkpoint.json)、[审查](../../reviews/core-unprivileged-executor-review-20261118.md)与Core合同。本次尚未打deb/部署/降低service权限；实际Main仍11/13caps、NNP0。完整typed broker及全部provider/不同command user/launcher、六组件/安装升级移除恢复/平台资源/R017/GUI和全部12父项仍内部pending，最终0/12闭环不等于实现0%，整体无可靠加权百分比。仅原3external deferred，G034未封存、协议未正式发布；目标active/现有积分继续、无push/JDK27/活动runtime清理，旧UNKNOWN和闭环密钥/900秒不重发换号重放或跨Root查。

## 2026-11-18 同E业务保留实际升级与配置读取

原E已实际安装代码eab6821/包0.1.0~native202611171954.eab6821-1（SHA0dc111eb…3f5b0/source0a5eb472…d157c/ELFc03bbb72…3691）。新维护OFF目的bda873d9…在原ON bc29b319…已核后写前留存；第一次会话过期时实际RPC发送0，同目的恢复认证后单次HTTP200//OK，OFF revision03991e78…。source **b479b232-38d2-436d-9566-3f0e33c25bb3** 各一次prepare/install APPLIED，不自动启动。原加密SUCCEEDED业务及72停止态资产精确，原身份20/材料/Core6/local7/material5/switch9/transport7和所有权限范围保留，不重签/重绑定/重授权/重配。安装基线无WAL/SHM，未补造/截断/checkpoint；不能外推非空WAL或UNKNOWN安装。

显式恢复后native29323/ticks21272446 UID/GID997/groups996/997/五cap0/NNP1/NRestarts0，Core29609/ticks21272461仍11/13caps/NNP0内部待办；key4714/recovery4640/NM4668原ticks不变。原socket enabled/listening/NConnections0/NAccepted4、6精确。新恢复ON目的2aa54a8d…单次GUI确认/HTTP200//OK，当前 **ON revision5e6e429f-13e4-4066-a61e-2bb218c51cc1**、CONNECTED/activeRequests0，同证书3681eb86…/generation1/11能力，新epoch771630d7-7f22-4617-a1db-3a56fc26f8ce。原Source/grant结果remoteEnabled=false只描述原动作，不能误判当前OFF。

GUI一次配置清单：原keyda951403-bdcb-42e7-8733-57bd3b31349c、task2841b777-1f58-43ba-a5ef-b949c4993062，SUCCEEDED/19 PID。选ClockService时工具超时自动重置浏览器，详情purpose/dispatch/ack尚不存在，PG/Native仅原status/list2条，未重发清单。恢复原认证会话后，独立受控API一次get：key97cd0e4b-55ae-4c97-af85-6e88f10f9dbd、taskd2fc3e47-1ec4-4458-bbdc-b1f0c48eef94，SUCCEEDED/13字段/英文元数据，结果在任务GUI查看；**GUI表单提交未验**。配置选择未跨客户端恢复，继续内部pending。writable=true是组件支持，实际updateEnabled=false且不宣告update capability，未写配置；两UNKNOWN字段因NO_METATYPE隐藏，不外推所有secret/provider。

PG/API/Native对齐三条原ID/op/key/SUCCEEDED/generation1。Native真实加密库存认证后，仅专用UID997/cap0/NNP1在副本读取元数据；原status7e30af94… hash78ab76b2…、加密114/153字节不变。当前真实WAL32992字节SHA4ea7fd8f…e7960承载合法新读取，schema70be30f7…/logicald1a5a1e2…，不导出载荷/密钥、不prune/recover/重放，也不把安装后WAL当安装验收。20:37:56UTC原3/个人25/C9原进程计数/D29原Main3135再次精确；文档前18仓与phase24完全一致干净、冻结12父项SHA不变，本轮只改文档，无实现/旧测试重跑。

见[实际检查点](native-retained-business-installed-checkpoint.json)、[审查](../../reviews/native-retained-business-installed-review-20261118.md)。继续真实非空WAL/RUNNING/UNKNOWN/renewal/legacy source、全部provider/launcher/安装升级/移除恢复/R017/typed brokers/Core最小权限和GUI及全部12父项。仅原3 external deferred，其他内部pending；G034未封存/协议未正式发布。无push/reset/clean/JDK27/活动runtime清理，旧UNKNOWN和C丢失CSR ID不重发/换ID/跨Root查，闭环备份/归档/轮换/恢复/900秒不重放。新浏览器保留默认拒绝写入保护，私密恢复状态不进Git/知识库，Node不要reset，定位器超时短于工具超时。

## 2026-11-18 真实业务只读检查与安装维护候选

agent eab6821已接入独立保留业务source事务，文档0755565；原空业务入口继续拒绝非空表/WAL。新路径仍检查原初始化、完整Root代码/unit/source配对、原local/material权限、首次完整身份、remote OFF、停止/排空及writer锁；RUNNING/UNKNOWN只保留、不重发。所有公开source prepare/status/complete增加必需--initialization-id，原pending不允许同包另换ID。只复制加密DB/WAL到新/run夹具，原钥不复制；准入/发布绑定原库存、输入摘要和全部状态指纹。续期/多候选/legacy/未知provider文件等内部pending保持。

真实UID997夹具32,992字节WAL及SUCCEEDED/RUNNING/UNKNOWN各1认证通过，原目录及5文件字节和含atime元数据精确；Root/错误UID/非零cap拒绝。旧atime失败保留并修正原库SQLite打开，没有回填时间戳。当前Python284选择/282过/2历史导出合同跳过，含18新方法；选择重叠不累加，模拟检查器的事务夹具不等于真实安装。当前Git新包0.1.0~native202611171954.eab6821-1（SHA0dc111eb…3f5b0/source0a5eb472…d157c/ELFc03bbb72…3691）及4控制脚本通过，协议本次重新从声明Git1c5842a打包；新核验使用真正拥有方crates/management-protocol，旧错误路径回执不改。

19:56 UTC同E完整候选配对后的实际Root Python/非Root sealed memfd检查通过：原库69,632字节、executions1/SUCCEEDED1、其余6业务表0、generation1，原字节及含atime元数据精确，无source intent/安装/服务/任务/remote写入。检查前已无WAL/SHM，不归因原因，也不冒充非空WAL现场升级；原12,392字节WAL旧观察保留。新代码仅暂存/opt/kura-retained-business-inspection-f6e198ad-6752-4d90-88f0-c6074b8787f1，未分配source request。E仍24552f6/native23882/Core24168/NRestarts0，原已知ON bc29b319…未改。19:58 UTC原3/个人25/C9原进程计数/D29原Main3135再次精确；18仓同分支，冻结完整12父项SHA不变。

见[检查点](native-retained-business-checkpoint.json)、[审查](../../reviews/native-retained-business-review-20261118.md)。下一步继续同E实际source维护：独立已知ON后维护OFF目的写前留存、单次GUI确认；停止排空后重取基线，原source目的各一次prepare/install，UNKNOWN原ID/原Root查询及发布续接、不重装。随后继续完整六组件/provider/launcher/安装升级矩阵和全部12父项。最终仍0/12闭环，不等于实现0%，整体无可靠加权百分比。仅原3 external deferred；其余内部pending。闭环备份/归档/轮换/恢复/900秒不重放，无push/JDK27/活动runtime清理，界面改进仍次要，本轮未改client JS。

## 2026-11-18 Netplan能力范围与真实状态任务

agent实现5f95a7e/测试修正24552f6：Hello清单复用network固定接口范围，无后端不宣告network.*；有后端/空范围仅inspect、transaction、takeover.plan；显式非空范围才宣告四个既有写能力。实际空范围E旧Hello误宣告写能力但执行门禁仍拒绝，本次只修宣告，不授新权限或认领数据。transport18过/5显式故障夹具ignored、network35过/0ignored，含4新方法；首次未引入tempfile编译失败保留，改现有临时目录方式无新增依赖。Python/Root相对3e28a44逐字节不变，沿用已验266/264过/2历史排除证据，本轮未重跑、不累加。

当前Git自包含构建新包0.1.0~native202611171836.24552f6-1，SHA239eac99…41f0fc/source44a72498…2ead9/ELF03b87f80…7baa9，协议本轮从已核验声明Git检出重新打包、bridge只读当前Root配对E。已知ON后的维护OFF目的ecddaf54…一次HTTP200//OK，revision790a3e0b…；source8a93b64a-0c41-4816-b092-29eb683f783e各一次prepare/install APPLIED、不自动启动，72停止态资产精确，原switch49e58164…的9证明、transport2031e3d3…的7证明及原身份/材料/env保留，不重授权或配置。显式恢复后native23882/ticks20724103 UID997/五cap0/NNP1；Core24168/ticks20724118仍11/13caps/NNP0内部待办，key4714/recovery4640/NM4668不变。

恢复目的a2cb7bad…确认后一次HTTP200//OK，当前ON revision bc29b319-608b-4920-bef3-9a161b0f5a11/actor kura-uid:996，同证书3681eb86…/网关native-e-a60111a6/generation1，实际新epoch7787b274…；中心Hello15→11，四个未授权网络写能力消失，读取/核定保留。中心Query status只发1次，原key4f46051a-eeff-4aef-ae9d-f8debfd82a51、task7e30af94-6bcd-40cb-a0e4-af475360cab6，202入队后仅读原ID；中心/API/网关现行executions均SUCCEEDED，agent/kura=true。中心1网关1任务，native executions1/旧results及其余5表0，加密plan114/result153字节未导出；WAL12392字节合法保留，不截断/checkpoint/清数据凑准入。后续source必须先有保留真实业务的显式维护，当前空业务门禁不放宽。

初次只读核验误用Fetch.status方法、jsonb长度函数和旧results表，拥有方journal.claim/finish及正确只读查询核对后通过，失败回执保留，无任务重发或产品日志修补。两端UI连接/任务Completed，CSR/stage/bind/登记总各1，页面错误0。原身份20/材料32/Core6/local7/material5/native selected5及grant9/transport7精确；18:46:34UTC原3/个人25/C9进程计数/D29原Main3135再次精确，文档前18仓干净、冻结12父项SHA不变。

见[检查点](native-capability-status-checkpoint.json)、[审查](../../reviews/native-capability-status-review-20261118.md)及agent Netplan能力合同。只证明agent.status任务，继续实际configuration等受限读取、真实业务/续期/TLS/UNKNOWN/source及升级移除恢复、typed brokers/Core最小权限、完整能力/Mode原目的UNKNOWN/地址GUI、六组件/provider/launcher/R017和全部12父项，G034未封存，仅原3 external deferred。目标active/现有积分继续、无推送、不加27、不清active runtime，旧UNKNOWN不重发/换号/跨Root查，闭环备份/归档/轮换/恢复/900秒不重放；仍0/12父项最终闭环，不折算实现0%或编造整体百分比。

## 2026-11-18 同一原身份的首次 native mTLS 通道

agent 3e28a44 新增独立 Root gRPC 连接地址配置：15字段/原安装-peer-result-角色/同网关及原回执/最低generation、同HTTPS host严格端口；原材料18443保留，连接18444。Root全局原意图先存、原号补全、result/公开/current/ACK完整，停机排空/远程OFF/业务0/原完整首次身份及全部Root配对准入保持，不改.data或重身份。首次u16类型编译错误及65536端口解析缺陷修复后，266 Python中264过/2历史导出夹具排除（16新方法）；干净source Rust身份15/15、enrollment/renewal30过/4显式Root/cross-UID夹具ignored，未算通过、不累加。原失败保留。

当前Git重新导出/协议重新从声明Git打包、bridge只读当前配对E；新包0.1.0~native202611171817.3e28a44-1，SHAbb3230eb…3c13/source0cfe4cdf…72135/ELFf53f7994…1bdaa，四控制脚本编译。同E source a12f9c21-c02c-4c7a-a63e-99cbfc4a6c8f仅一次准备/安装APPLIED、不自动启动；独立Root地址配置2031e3d3-a90b-4ad8-8445-f5a5138ecb0f一次APPLIED/READY。65停止态资产精确，原grant49e58164…的9证明与新配置7证明启动后精确；原init/CSR/stage/bind/register/身份材料及env保持。本地记录文件名冲突在任何Root分发前O_EXCL拒绝并保留，未覆盖旧证据。

native20323/ticks20606914 UID/GID997、五cap0/NNP1/NRestarts0；Core20608/ticks20606930仍11/13 caps/NNP0内部待办，key4714/recovery4640/NM4668不变。原身份20/材料32/Core6/local7/material5精确，7业务表/Root业务启动0。沿原目的8808df94…与OFF原revision148047bd…，先核Root namespace/source/route、写前留存及单次guard，再真实GWT一次开启，HTTP200//OK；当前ON revision c693589f-03e5-4dc1-be19-56bd87363ea8/actor kura-uid:996。agent真实CONNECTED，中心同证书3681eb86…/同网关/generation1、epoch4b8e3040…、18:25:27 UTC心跳seq16在线且Kura可用，1网关/0任务。两端UI在线/截图，CSR/stage/bind/登记总各1、页面错误0；不把独立TLS探针当真实流。Root授权/config回执false仅指其动作不启服/开通，当前ON另有remote决策与live证据。

见[检查点](native-first-mtls-checkpoint.json)、[审查](../../reviews/native-first-mtls-review-20261118.md)及agent地址配置合同。18:25:51 UTC原3现场/个人25/C9及进程计数/D29原Main3135只读精确，文档前18仓干净、冻结12父项SHA不变。实际受限只读任务、能力宣告与实际授权、开关跨刷新原目的/UNKNOWN和地址GUI完整生命周期、保留业务/续期/TLS/UNKNOWN/source/旧态迁移、typed brokers/Core最小权限、六组件/provider/launcher/安装升级移除恢复/R017及全部12父项仍内部pending，仅原3 external deferred。全部12父项最终闭环0/12不等于实现0%，没有可靠加权总百分比；目标active/现有积分继续，无推送、不加27、不清active runtime，旧UNKNOWN及闭环密钥/900秒不重发重放、不跨Root查询。

## 2026-11-18 独立本机开关授权与主机入口

agenta7e5d3c新增 Root 原号/原意图/前后环境/公开证明/ACK/current 与同号补全，Rust严格验证13字段及环境一致，先核本机namespace再查旧号；原Root代码/peer/material/source检查保持。consolea88ad2f新增固定主机bridge及双语表单、发送前公开原号留存/Web Lock、跨Root/双tab/存储失败/确认后identity-source变化保护。250 Python中248过/2历史夹具排除，含23新方法；当前Git source Rust身份10/10；console打包129/129；最终浏览器60/60含13新场景与双语390px图。原失败均保留，计数重叠不求和。

新包0.1.0~native202611171716.a7e5d3c-1，SHA7175a667…184cb/sourcefb2a9b26…10476a/ELFdb55b68b…5c92ba；协议从声明Git重新打包SHA61163caf…e70c2、与现源码/清单/锁一致，bridge只读当前Root配对E，不用旧中间产物。原E source a8226dd5-fe5e-4631-a9ea-76bb89ee3130一次准备/安装APPLIED、不自动启动；56停机资产/原身份及权限精确。显式恢复后独立本机开关授权49e58164-08a1-4511-8b61-ab0e585c2467由固定Root控制器一次APPLIED/READY，仅env本机开关权限0→1，通道仍OFF，原grant/初始化/CSR/stage/绑定不重做。授权停机58对象中57原样/9新证明启动后精确；新增空WAL/32KiB SHM为原协议支持，固定数量及只读观察器脚本/目录/context失败均保留，未改产品准入或重发授权。

最终native16554/ticks20298790 UID/GID997、五cap0/NNP1/NRestarts0；Core16836/ticks20298805仍11/13 caps/NNP0待办，key4714/recovery4640/NM4668不变。原身份20/材料32/Core6/local7/material5/native selected6精确，agent/kura=true，7业务表/Root业务启动0，两socket监听/连接0。原GWT现用密码登录读回：开关确认可用、未勾选/未开启，remote原revision148047bd…OFF，CSR/stage/bind/登记各总1次，页面错误0。主机installer新包529f4699…541dd/20 critical files/无maintainer脚本仅构建；Cockpit/PAM实机及更轻网关依赖仍内部pending，110新增包/1 Perl升级仅预演未安装，不外推夹具为实机。

见[检查点](native-kura-switch-checkpoint.json)、[审查](../../reviews/native-kura-switch-review-20261118.md)与agent授权合同。继续先核GWT通道变更的原revision/发送前留存/UNKNOWN，再真实mTLS/心跳/只读任务；完整保留业务/TLS/UNKNOWN/source/旧态迁移、typed broker/Core最小权限、六组件/provider/launcher/安装升级移除恢复/R017与全部12父项均内部pending，仅原3 external deferred。目标active/现有积分继续，无推送、不加27、不清active runtime，旧UNKNOWN/闭环密钥/900秒不重放、不跨Root查询。

## 2026-11-18 原首次身份与材料的联合source维护

agent代码fd771f1/81c1e9b新增独立enrolled-material source动作，仅原授权/Core-native停机/两socket停用排空、远程关、业务0及单一完整首次身份。Core上下文/CSR/stage、native指针/候选/完成回执/独立副本严格只读盘点，类型/权限/链接/哈希/key-CSR-证书与到期一致；不重身份、不认领修补或清理数据。原摘要/完整指纹入不可变source意图/结果，准入核对原意图，丢摘要拒绝；控制入口锁争用立即BUSY。227 Python中225过/2历史夹具排除，含17新方法，前次计数重叠；实际只读先核32文件，不外推完整运行故障矩阵。

当前Git锁定离线新包0.1.0~native202611171614.81c1e9b-1，SHAc5744ad7…b0a22d/source0ce25b5d…9de9da；协议从声明Git1c5842a重新打包且与当前源码/清单/锁一致、SHA61163caf…e70c2，未正式发布；未变bridge直接读当前配对E，非旧中间产物。ELF334a3fb8…53877c/unit1a1579c7…736ca不变，4脚本编译。首次OCI参数过长在Python启动前拒绝，后续只读缺helper失败保留；确认目录缺省/Main不变，同原source df26b4ab-9b0a-434f-a8d3-1168cc63f954改stdin流，准备/分发各一次APPLIED、不自动启动。56停机资产/原身份20/Core6/local7/material5精确、原init/grant仍APPLIED/READY，仅代码绑定推进，权限/身份/原回执不改。

显式恢复后native12359/ticks19860202 UID/GID997、五cap0/NNP1/NRestarts0；Core12644/ticks19860220仍11/13 caps/NNP0待办，key4714/recovery4640/NM4668不变。身份20/材料32及现用私有精确、agent/kura=true、7业务表/Root业务启动0、remote原revision148047bd…仍OFF。现用密码GWT重登录及原CSR7c3361b3…/stage adf0acc7…/绑定回执读回；CSR/stage/bind/登记各总1次，页面错误0，不重放身份或闭环密钥验收。

见[检查点](retained-enrollment-source-checkpoint.json)及[审查](../../reviews/retained-enrollment-source-review-20261118.md)。本次后原3/个人25/C9进程计数/D29原Main3135只读精确，18仓文档前干净、完整冻结12父项SHA不变。继续独立native Root远程开关授权及产品UI、实际mTLS/心跳/只读任务、保留续期/TLS/业务/UNKNOWN/旧态迁移、typed broker/Core最小权限及完整六组件provider/launcher/安装升级移除恢复/R017/平台资源矩阵与全部12父项，均内部pending，仅原3 external deferred。目标active/现有积分继续，无推送、不加27、不清active runtime、不重发旧UNKNOWN或跨Root查询。

## 2026-11-17 同E真实材料FD接收及中心公开证书登记

Core50855bc/agent代码a3b13ea/GWT6353614保持。原E CSR7c3361b3-3073-4394-be1c-e18d359525df公开下载、外部CA一次签发，CA钥/证书/序列文件精确；两次OpenSSL4输出格式预检在签发意图/分发前失败并保留。真实GWT公开材料暂存一次、首次接收一次，叶证书3681eb86…79f1a与stage adf0acc7…76ca8匹配。实际cap0/NNP1 native通过paired relay/publisher，双方socket各新增1接收，10独立副本哈希同源/inode不同；生产Rust完成PKCS8/CSR/证书校验。候选42e96468-bcf9-4940-9b81-0bc4fe70d13f及20私有文件997:997/0600/0700，指针/完成/原回执匹配，真实操作者admin。Core原CSR/上下文/stage及Core6/local7/material5/current2/native其他5精确，仅产品remote原revision正常推进，enabled仍false。预检观察器误查未用目录的历史字段已显式更正、不改原回执。

Core10205/ticks19592759、native9001/ticks19348899均未为此流重启，native五cap0/NNP1/NRestarts0；Core11/13 caps/NNP0义务保留。native7业务表/Root业务启动0。原D界面只登记公开叶证书一次201，数据库1条gateway.register成功审计、generation1、无bundle钥/token；列表1网关离线、无心跳/boot/epoch/任务。中心enabled不等于本机远程开关，后者仍关闭且因缺独立native Root授权禁用。当前source维护仍拒绝真实stage/身份；下一步显式保留身份/证书的联合source维护与独立远程开关授权，不改env绕门禁、不重初始化/重grant/换请求或身份。

见[检查点](native-enrollment-fd-checkpoint.json)及[审查](../../reviews/native-enrollment-fd-review-20261117.md)。本次后原3/个人25/C9进程计数/D29原Main3135只读精确，18仓文档前干净、冻结完整12父项SHA不变。真实mTLS/只读任务/通道、typed broker/Core最小权限、保留TLS/业务/UNKNOWN/旧态迁移、完整六组件provider/launcher/安装升级移除恢复/R017与全部12父项继续内部pending，仅原3 external deferred。目标active/现有积分继续、无推送；旧UNKNOWN及闭环密钥/900秒不重放。

## 2026-11-17 CSR发送前原ID留存与同E真实恢复

GWT6353614新增发送前Web Lock内公开原ID/上下文/网关UNKNOWN记录及读回，缺存储/锁/安全API或损坏记录拒绝新写；超时/丢回复/刷新不重发换号，先核对Core上下文再scope读取，匹配公钥/CSR后OBSERVED并显式确认。Core原目录下0600单链接上下文仅首次授权CSR创建；读不创建、不同Root不查旧ID。native v2菜单单标记/Root保护检查，不降低原Root配对。JDK21新隔离构建、Java11 GWT目标，47 JVM和11浏览器场景通过/页面错误0，覆盖双tab/失败/超时/晚回调/中文390px；初次fixture导航及指纹换行失败保留。浏览器夹具不冒充Root验收。

新GWT包3.0.0~git202611171528.6353614-1在同E仅一次安装，2 JAR Root0644/3 libexec Root0755、5脚本解析；不自动启动。显式Core停启后Main10205/ticks19592759，native9001/ticks19348899原进程保留，cap0/NNP1；Core11/13 caps/NNP0待办仍开。bundle218/DS56 ACTIVE/TLS1.3。首次登录及仅新密码/确认强制改密各一次成功；错误响应端点超时只读确认，没有重发。WAL观察器初次要求文件存在失败保留，仅探针改为缺省或空，不改产品准入。

独立E CSR原7c3361b3-3073-4394-be1c-e18d359525df、上下文43d34f65-3d6c-4f98-af9d-0fd4d6e3e465在POST前已留UNKNOWN；真实公钥52a2f8af…7b6eb2/CSR验签匹配、新文件Core996:989/0700或0600，UI转OBSERVED。真实reload只读scope恢复、总CSR分发1次，原C保留请求不动。Core6/local7/material5/current2/native6私有精确，原grant/init仍APPLIED/READY、远程关。

见[检查点](remote-csr-original-id-checkpoint.json)及[审查](../../reviews/remote-csr-original-id-review-20261117.md)。本次后原3/个人25/C9及进程计数/D29原Main3135只读精确，18仓文档前干净、冻结完整12父项SHA不变。正向真实native证书/FD/crypto/通道、typed broker/Core最小权限、保留态/业务/TLS/UNKNOWN/旧态迁移、完整六组件provider/launcher/安装升级移除恢复/R017及全部12父项继续内部pending，仅原3 external deferred；目标active、现有积分继续、无推送，旧UNKNOWN和闭环密钥/900秒不重放。

## 2026-11-17 保留原材料授权的source联合演进

agenta3b13ea/文档3acb8b0新增独立material联合source动作：Core/native及两材料socket停用并排空、初始空业务/无stage，原env/权限/组/Core/JAR/loader保持；普通/local-only/未装Core动作仍拒绝材料能力。Source前后绑定锚定原local及material结果SHA，原local7/material5证明资产不重写；仅当前native/public与私有relay代码指纹推进。丢材料链拒绝readiness，原fate保留。原号complete只补已准入发布，不重装/重授权/启动；5项初次fixture发布失败及修正保留。210 Python中208过/2历史夹具排除，含13联合方法；Rust未改，既有7/1/30按原范围、4提权互操作未执行，计数重叠。

当前Git自包含锁定离线新包0.1.0~native202611171450.a3b13ea-1，SHAd4077f2b…79f8fa、4脚本编译。宿主回执名冲突在Root分发前拒绝，失败保留；同E原source76dc94bb-fc6f-4ee3-9990-0f8809437fd3一次准备/分发APPLIED，16停机资产/Core6/local7/material5/两socket启用链接含元数据精确。原material13d50bed…结果SHA4247575e…593dbc及peer25abd835…/init24560864…仍APPLIED/READY，权限/env/数据/启用决定不变、不自动启动。

显式恢复后native9001/ticks19348899 UID/GID997、groups996/997、五cap集合0/NNP1/NRestarts0，Core9276/ticks19348922保留11/13 caps/NNP0待办；key4714/recovery4640/NM4668不变。两socket启用监听/连接0，agent/kura=true、bundle216/DS53 ACTIVE；native6/Core6/local7/material5/current material2精确，7业务表及Root业务/启动0、stage缺省/远程关。现场未注入发布故障，不外推fixture到完整故障验收。

见 [检查点](native-material-source-continuity-checkpoint.json)及 [审查](../../reviews/native-material-source-continuity-review-20261117.md)。本次原3/个人25/C9与进程计数/D29及原Main3135只读精确，18仓文档前干净，冻结完整12父项SHA不变。继续GWT发CSR前耐久原ID、正向native材料/通道、typed broker/Core最小权限及真实材料/TLS/业务/UNKNOWN/旧态迁移、联合升级移除恢复/R017与完整六组件provider/launcher矩阵和全部12父项；均内部pending，仅原3 external deferred。原C保留CSR/UNKNOWN及闭环密钥验收不重发重放；目标active、现有积分继续、无推送。

## 2026-11-17 原生材料授权与实际socket拒绝

agent材料实现3ed06c2、Core版本链接修正269cfb3/文档71f5c2e：独立Root原UUID材料授权、严格固定UID/路径/代码配对、Rust保护能力校验；publisher隐藏/run和/proc，仅只读stage绑定。通用拒绝链接规则不变，只专门校验Root拥有的Core版本入口；data/stage拒绝链接及错误属主/权限，不创建认领/修改.data。197 Python中195过/2历史夹具排除，Rust身份材料7/连续性1/注册续期30过、4提权互操作未执行，计数重叠不累加。

同E两次不同代码目的source66c36d19…/d620ab81…各准备/分发一次APPLIED，16停机资产/Core6/原local grant7精确，权限/env/初始化不变、不自动启动。首个材料预检因真实Core链接拒绝，授权前修正并保留失败。新包0.1.0~native202611171436.269cfb3-1从当前自包含Git源码锁定离线新构建，SHA277883c7…675f1，四脚本编译；JAR/loader未变。

材料原13d50bed-dab2-412c-90ed-73d634258fb9一次授权APPLIED/READY、远程关、不自动启动，无CSR/钥/材料源/身份/通道。随后显式启用两socket及启动native/Core：native7887/ticks19257379 UID/GID997、groups996/997、五cap集合0/NNP1/NRestarts0；Core8162/ticks19257403保留11/13 caps/NNP0待办，key4714/recovery4640/NM4668原进程不变。agent/kura=true、bundle216/DS53 ACTIVE，native6/Core6/原local grant7私有精确、Root业务/启动0。实际socket合法UID缺材料REFUSED/no FD、错误UID拒绝、直达私有publisher EACCES13；探针解析/健康路径两次错误保留，同只读号续接，没有业务重发。

见 [检查点](native-material-authority-checkpoint.json)及 [审查](../../reviews/native-material-authority-review-20261117.md)。本次原3/个人25/C9与进程计数/D29及原Main3135只读精确，18仓文档前干净、冻结完整12父项SHA不变。正向真实Core材料/crypto/通道未验；已封材料能力的原证明联合source维护、broker/Core最小权限、保留态/旧态/UNKNOWN迁移、联合升级移除恢复/R017及六组件provider/launcher完整矩阵和全部12父项均内部pending，仅原3 external deferred。旧CSR/UNKNOWN及闭环密钥验收不重发重放；目标active、现有积分继续、无推送。

## 2026-11-17 保留原本地授权的source联合演进

agent代码85784f2/文档8bc267b新增显式local-peer联合source动作，只接受两Main停止、原env/空业务运行态/Core unit/JAR/loader/组不变；普通source及未装Core动作仍分开拒绝。Source结果记录前后代码绑定并锚定原授权结果SHA，原UUID/权限/回执/current指针/发布回执不改；丢链拒绝当前readiness，原fate不变。185 Python中183过/2历史夹具排除，含8联合方法，focused8额外核对原回执元数据；210编译输入与上一新构建精确，Rust未改，4脚本编译，计数重叠不累加。

同一E source原862826c6-67a3-4cf8-baf8-70d964f50cd6一次准备/分发APPLIED，不自动启动；16停机资产/Core6私有/原授权7资产含指针字节及元数据精确。原授权25abd835…仍APPLIED/READY，原结果SHA806ae290…25147e与全部权限/env不变，仅当前native身份哈希8609c04e…→6394f9b9…推进；原初始化24560864…APPLIED/READY，无加组/重授权/重初始化。

显式启动后native6574/ticks19080145、UID/GID997、groups996/997、五cap集合0/NNP1/NRestarts0；Core6849/ticks19080165、UID996/GID989、groups20/987/989/997，既有11/13 caps/NNP0义务仍开。Key4714/recovery4640/NM4668原身份不变；首次只读status agent=true/kura=true，native当前5/Core6/原授权7私有指纹精确，Root业务/启动0。此范围仅本地初始空业务授权态，不代表TLS/材料/真实业务/UNKNOWN迁移全覆盖。

见 [检查点](native-local-authority-source-checkpoint.json)及 [审查](../../reviews/native-local-authority-source-review-20261117.md)。18仓文档前干净、冻结完整12父项SHA不变，其他现场未改；原3/个人/C在phase14、D在phase13只读精确。下一步独立材料/relay与通道Root授权，原本地grant不重写/远程不开；broker/Core最小权限/完整保留态迁移/联合升级移除恢复/R017及六组件provider/launcher全矩阵和12父项均内部pending，仅原3外部deferred。原CSR/UNKNOWN/闭环密钥验收不重发重放；目标active、现有积分继续、无推送。

## 2026-11-17 固定Kura UID授权与原生真实注册

agent代码d50ac96/文档6a28741新增固定Root本地peer原UUID授权、单次gpasswd与最终发布回执；回复丢失只读原状态、完成动作不重发加组，缺标记/历史阻止新号与启动，闭环fate与当前readiness分离。Root与Rust校验精确账号/组、Core unit/loader/bridge、native身份及原初始化，Core/GWT Root门禁未放宽。177项Python中175过/2历史夹具排除，含9项授权；focused9、Rust身份5/连续性1/注册续期30过，4提权互操作未执行，计数重叠不累加。

当前Git自包含新构建包已在同一E以source原号3c04982b…一次升级APPLIED，16停机资产精确，Core期间继续运行；安装保持native停止。再以peer原号25abd835-cf55-4871-929d-87abee746024一次授权APPLIED/READY、不自动启动/远程仍关；固定Kura UID996/GID989仅加control997，env只改UID，原初始化24560864…不变。授权env之外15停机资产/新Core6私有精确，无重新初始化/CSR/材料/通道。

显式先native后Core启动，native Main5719/ticks18960007、UID/GID997、groups996/997、五cap集合0、NNP1、NRestarts0；Core Main5994/ticks18960028、UID996/GID989、groups20/987/989/997，既有11 ambient/13 bounding/NNP0义务仍开。Key4714/recovery4640原身份不变；Root业务/启动计数0，native4原文件/Core6私有精确。agent.status实际agent=true/kura=true，bundle216/DS53 ACTIVE；无关UID65534即使有control997也在任何frame前EOF拒绝。普通source对已授权peer仍拒绝，下一步必须实现保留原授权的显式联合source/authority演进，不删grant或撤销重做绕过。

见 [检查点](native-kura-peer-registration-checkpoint.json)及 [审查](../../reviews/native-kura-peer-registration-review-20261117.md)。原3现场/个人25/C9及进程计数本次后精确，D29/原Main3135前次精确且未动；18仓文档提交前干净，完整冻结12父项SHA不变。材料/通道与提权broker、Core最小权限、保留态/旧态/UNKNOWN迁移、联合升级移除恢复/R017及全部矩阵/12父项继续内部pending，仅原3外部deferred。原CSR与闭环密钥验收不重发重放；目标active、现有积分继续、无推送。

## 2026-11-17 原运行态盘点、loader配对及当前Core实际组合

agent2b2ed3c（文档6ee303f）已将原禁用remote、空构造目录、零字节锁/WAL等按含义盘点；非空WAL、原remote丢失/改变、真实恢复/网络记录、凭据及仍持写锁均拒绝，不删改/认领数据。168项Python中166通过、2历史夹具排除，含21项source方法；Core50855bc的v2可选加载及严格单标记/Root配对10项Linux通过。计数重叠不累加。

同一E两次不同代码目的原操作a0365464…和a06216e8…各只准备/分发一次，均APPLIED；16停机资产与原初始化精确，安装不自动启动。第二次为Core尚未安装的独立loader指纹变化，Java JAR不变；包残留/真实Core数据/已装unit或阶段间Core出现均拒绝，普通source不放宽Java/Core门禁。前后配对进入Root不可变历史，Core安装后该窄动作已拒绝。

当前Git Core50855bc已从隔离检出构建并安装到同一E，233归档JAR/loader Root、四维护脚本通过解析。初次导出缺Git元数据失败、宿主复制501:20与改属主超时、同原安装意图改用Root600校验流、NM缺file警告、WIP哈希版本dpkg降级警告均保留，不删现场/降检查。实际控制版本6.0.0~git202611171018.50855bc-1；后续候选用单调时间戳版本。真实生成配置位于Main隔离/tmp；adapter bundle216/DS53 ACTIVE，ConfigurationService/revision/CryptoService已绑定。

Core Main4976/ticks18777309，UID996/GID989、11 ambient/13 bounding、NNP0仍为内部待办；native Main1562/ticks18708735，UID/GID997、groups996/997、五cap集合0、NNP1、NRestarts0。Root key4714/recovery4640 cap0/NNP1；NM4668随Core启动，不外推接管。新Core6私有及native5原文件精确，Root业务/启动计数0。显式Kura UID/control组授权仍缺，本地status agent=true/kura=false，未发CSR/材料grant/通道激活。见 [检查点](native-runtime-inventory-core-loader-checkpoint.json)及 [审查](../../reviews/native-runtime-inventory-core-loader-review-20261117.md)。

原3现场7进程/38私有/6旧数据、个人25、C9私有及进程/零计数、D29私有及原进程精确；18仓本次文档提交前干净，冻结12父项SHA不变。全部12父项、完整六组件/provider/launcher/安装升级移除/恢复/R017及原生授权broker均内部pending，仅原3 external deferred。原CSR/UNKNOWN及已闭环密钥验收不重发重放。用户已明确“使用现有积分继续”，替代下文历史额度仅收尾/暂停文字；目标active，无推送。

## 2026-11-17 同现场 source 维护及非Root Main 实际续接

agent e06139b 修复固定PID1挂载/root上下文的Root预检，Main隔离不放宽；原source操作26ea376c-81ff-4cdd-b8b9-3ebfcc7c4105在同一E a60111a6…44414只准备/分发一次，实际dpkg升级后APPLIED、未自动启动。旧prerm与完整源配对后私有保留；数据/配置/额外控制包项提前拒绝，原DB/计划钥/初始化回执等6输入字节及记录元数据精确，原初始化24560864…仍APPLIED/READY，没有改写/重做。

原首次启动目的沿配对修复续接：Main795/ticks18465663，UID/GID997、groups996/997、五cap集合0、NNP1、NRestarts0，本地只读status可用。实际Main挂载命名空间中，合成Root0600公开文件直达隐藏、经Root/cap0进程根别名EACCES、Root0600合成IPC EACCES；未读真实Core钥/HMAC。JDK21仅在agent独立启动后安装供实际已装JAR的peer校验：专用user/group接受，冲突Root属性拒绝，无业务frame/OSGi注册。Core尚未安装，不外推真实Core/provider/OSGi验收。

231源码文件自包含离线构建，201 Rust输入未变且实际重建ELF同指纹；四脚本可编译，158项Python中156通过/2历史夹具排除（包含11项source维护，选择重叠不累加）。运行已创建自有禁用remote记录、空network/firewall/recovery目录及零字节锁/WAL；7业务表0、native generation1，后续须按含义盘点维护，不删数据凑准入。见 [检查点](native-source-maintenance-main-checkpoint.json)及 [审查](../../reviews/native-source-maintenance-and-main-review-20261117.md)。

原3现场7进程/38私有/6旧数据、个人25、新C9私有/进程/零业务、中心29私有/原进程、新E原4私有与现用进程再次精确；18仓检查时干净，冻结12父项SHA不变。Native授权/提权、当前Core联合、完整运行态/迁移升级移除/恢复及R017 GUI与全部矩阵/12父项继续内部pending，仅原3 external deferred。旧Root现场同UID反例仍保留；原CSR与闭环密钥验收不重发重放。目标active、现有积分继续、无推送。

## 2026-11-17 原生 peer、状态连续性及首包原失败续接

networking d226b61 的精确 native peer 校验已通过160项JVM及8项Linux/JDK21检查，Root进程即使伪装socket属主仍拒绝；Core/GWT Root transport未放宽。agent 3f7c5b6 增加显式非Root包、固定账户、代码/unit/source配对、原UUID初始化及DB/计划密钥结构连续性；145项Python通过、2历史导出夹具未执行，后续32项为重叠子集；Rust身份3/连续性1/注册续期30通过。

当前Git自包含230文件源码构建的ARM64 native包已在新E a60111a6…44414安装，18运行载荷精确；5份文档由基础镜像既有dpkg策略排除。原初始化24560864-f974-46aa-940a-0a97ad926118唯一完成，APPLIED/宿主READY、远程关闭、7业务表0。首次Main启动在Root预检失败，Main从未运行；24次自动预检后仅停止该新unit。只读诊断证实systemd255.4的“+”未消除TemporaryFileSystem遮蔽，Root env/admin不可见；Root helper为完整容器caps/NNP0，不能称Main cap0/NNP1已验。保留同一E、原DB/计划钥/初始化回执与失败，不重新初始化、换号、换环境或改写历史回执；继续Root检查上下文修复和有原意图的精确source/pin维护。空Root0755挂载点与真实旧数据须分别识别。

见 [首包检查点](native-agent-first-package-checkpoint.json)及 [审查](../../reviews/native-agent-peer-and-first-package-review-20261117.md)。原3现场7进程/38私有/6旧数据、个人25文件、新C9私有与进程/零业务计数、中心29私有及原进程再次精确；18仓检查时干净，冻结台账SHA不变。Native实际Main/隔离、授权/提权broker、迁移/升级移除/恢复、R017及全部六组件矩阵和冻结12父项继续内部pending；仅原3 external deferred。原CSR及闭环密钥验收不重发/重放，目标active、现有积分继续、无推送。

## 2026-11-17 专用非 Root agent 与窄委托源码续接

agent b893964 新增 native-nonroot-v1 的固定身份/路径/Root程序与unit及源码指纹门禁，daemon 必须 cap0/NNP1；Root 提权后台未接入时明确拒绝。新 runtime、控制 socket、Root管理/配置与公开身份分开；不复用旧目录，不让 StateDirectory 递归更改持久数据属主。只读材料经不同端点的 Kura UID/cap0 → Root/cap0窄委托 → 专用 agent UID/cap0 传递，Core Root key transport 不放宽。

3项Rust身份、8项Linux窄委托、9项原生预检夹具及30项受影响注册/续期检查通过；另一次显式三进程 parent/child 以真实 UID995/cap0/NNP1完成独立证书校验、创建自有0600候选，源字节/完整元数据含atime精确，没有发布身份/未决指针。其程序/源码元数据明确为文件系统夹具，不能称原生发行配对验收。既有新现场的UID0反例仍适用，任何运行服务未替换。

见 [源码检查点](native-agent-identity-source-checkpoint.json) 和 agent 的 docs/native-agent-identity-v2-candidate.md。新文件尚未纳入deb映射，未构建/部署；账户创建、Root授权/恢复、Core peer映射、旧数据/凭据/UNKNOWN迁移及状态丢失保护、真实systemd与GUI仍内部pending。原CSR意图及闭环密钥验收不重发/重放；完整六组件/全部冻结12父项继续内部pending，仅原3 external deferred；目标active、现有积分继续、无推送。

## 2026-11-17 注册材料 FD 与 Root 同 UID 反例续接

agent 75ebf3c/9a25c91/36fff96/8a7c03e 保存只读 FD 发布/消费、精确包/源码/unit 配对、原 UUID 授权与 purge 保留候选。30 项 Rust 常规检查及一次显式 Root 跨 UID parent/child 通过；扩展 Python 116 通过/2 历史导出夹具未执行，后续 purge 相关 14 通过（重叠不累加）。未构建、安装或启用新包，未结算任何业务 CSR。

公开临时探针确认：既有新组合现场中，UID0/NET_ADMIN/NNP1 可通过 Root key-service 的 /proc/PID/root 绕过直接路径遮蔽。未读任何钥/HMAC/凭据/日志，探针已移除，/var/lib 目录时间戳变化保留。此前“agent 看不到原钥/HMAC”只代表直接路径观察，不能外推完整隔离；Root-actor 候选暂停部署，继续专用非 Root 身份、窄委托及准确 peer/发行包配对。此项仍是内部工作，不新增 external deferred。

见 [检查点](enrollment-custody-runtime-identity-checkpoint.json)与 [审查](../../reviews/enrollment-custody-runtime-identity-review-20261117.md)。原3现场7进程/38私有/6旧数据及个人25文件精确，新C9私有/进程/零Root业务计数、新中心29私有/原进程保持。combination-c-ebdbf564 不重生成/换号/换Root；R017 GUI、完整六组件/provider/launcher/安装升级移除与全部冻结12父项继续内部pending。仅原3 external deferred；现有积分继续、目标active、无推送。

## 2026-11-17 组合网关、首改密码及正式数据目录续接

同一新 agent-first 现场新增 networking5d27fea/GWT 并实际普通启动，Core/agent/networking/GWT configured，NM/GWT/bridge ACTIVE；health 为惰性 SATISFIED，不宣称业务健康已验。GWT0d6dba8 修复首改只填新密码/确认及事件会话锁，46a2d92 改用 Core SystemService 数据目录并拒绝旧 override 冲突。最终 20 项选择检查、两模块12 GWT变体通过；当前 GWT 原生包已在同一新现场升级，9私有完整元数据/agent进程保留，Root operations/startups与agent执行表0。唯一密码更新200/服务端成功审计，现有新密码实际登录通过；一次门禁探测先使测试登录失效，XSRF403时密码写0，记录保留。

CSR 自动化意图 `combination-c-ebdbf564` 原响应/客户端UUID未恢复，无申请目录/受理审计；新只读列表为空。异步错误弹窗可解释点击未触发，但不据缺失或推断结算；不再生成、不换ID/标识、不中转到其他Root重做。身份目录错误已实际修复，原意图和 GWT 发出前持久保存请求编号的缺项继续内部 pending。本机未授权的首次接收/通道按钮保持禁用；R017 本机授权/维护/独立agent GUI 未关闭。

见 [检查点](combined-gateway-runtime-checkpoint.json)及 [审查](../../reviews/combined-gateway-runtime-review-20261117.md)。原3现场7进程/38私有/6旧数据、个人25文件精确；新中心29私有及原进程身份精确。方案A与后备CLI停机顺序文档已校正。完整六组件/provider/launcher/升级移除和全部冻结12父项继续内部pending，仅原3 external deferred，目标 active、现有积分继续；旧UNKNOWN及已闭环密钥验收不重发/重放，无推送。

# 未验收与剩余实施台账

## 2026-11-17 继续：中心原生 GUI 引导与独立工具更新

新空主机实际 Cockpit/PAM 发现并修复 sudo 必需依赖；9 项 Root 打包/源码检查通过。中心包由 GUI 唯一上传/安装，原实际 dpkg＋postinst 回执与 9 个 Root 载荷核对，安装保持停止；之后 GUI 显式启动、可信凭据/实际 TLS 核对、中心生成 CSR、外部测试 CA 签发、GUI 专用空库初始化及管理员登录通过。TLS 切换后的原初始化 8d038ae0…仅在同一中心登录后只读取得 APPLIED/observedConfiguration=true，没有重发换号。独立工具在运行中更新，7 私有元数据和 PID/ticks 保持；中英文不同主机名帮助及无障碍关联实际验证。

见 [检查点](native-console-empty-host-checkpoint.json)及 [审查](../../reviews/native-console-empty-host-review-20261117.md)。最终中心 PID3135、cap0/NNP1、29 私有文件，原 7 bootstrap 元数据精确；外部 PG16.15 应用角色无 superuser/createdb/createrole。OS 图形安装/GTK/人工证书信任、gateway mTLS 与完整六组件/provider/launcher/安装升级移除及全部冻结 12 父项仍内部 pending，原 networking inode/ctime 偏差继续保留；仅原 3 外部边界。原 3 现场/7 进程/38 私有/6 旧数据及个人 25 文件再次精确，目标 active，无推送。

## 2026-11-17 继续：旧 NM 配置保留与原失败续接

原 networking 失败现场经显式 conffile 过渡及修复后正常包续接，Core＋12 sibling 全部 configured，64 个 Root/不可由 group/other 写入的 JAR，12 注册项无重复；Main 启动/Root operations/startups 0。活动 NM 文件原完整元数据、网络服务 PID/ticks 保持。首次过渡暴露空 configured-version 误判首装，给该新测试现场属性追加两标志；已严格按原前缀/已知后缀指纹撤销，字节/属主/模式/mtime 恢复，但 inode/ctime 不可恢复，偏差保留。preinst 持久安装模式及损坏准入拒绝已修复；24 项 sibling、9 项 dpkg 检查通过。最新修复版过渡归档已组合，尚未另作完整实际 Kura 路径验收。

见 [检查点](legacy-nm-policy-continuation-checkpoint.json)及 [审查](../../reviews/legacy-nm-policy-continuation-review-20261117.md)。resolver 仅 ctime 变化已记录，不宣称全部系统元数据精确。原 3 现场/7 进程/38 私有元数据/6 旧数据及个人 25 文件再次精确。完整六组件/provider/launcher/升级移除、obsolete conffile purge、R017 GUI 与全部冻结 12 父项继续内部 pending，仍仅原 3 外部边界，目标 active。以下 half-configured 描述是各历史检查点当时状态。

## 2026-11-17 继续：agent 先装与精确 loader 配对

Java adapter 已移到 agent 包自有路径，Root 保护的元数据/loader/JAR 精确绑定；agent-first 不再先占用 Core 未初始化目录。动态父目录隔离修复了启动时不存在密钥路径的漏洞，公开 CLI 支持 kurad。新原生 ARM64 agent/console/installer 已组合；同一 agent-first 失败现场原维护记录续接成功，Core 配对升级及一次普通 Main 首启通过。OSGi bridge ACTIVE、三项 Core 服务绑定，实际 kurad 只读 UDS 得到 kuraAvailable=true；6 份私有文件元数据保持，agent 看不到新原钥/HMAC，Root operations/startups 仍为 0。Main 仍 11/13 caps、NNP0；无 networking 的 health DS 和中心/安装器未实际验收。

见 [检查点](agent-first-paired-loader-checkpoint.json)及 [审查](../../reviews/agent-first-paired-loader-review-20261117.md)。原失败/命令前端/parser 记录全部保留，不重新 provision、不绕过 inactive guard 或 Root 初始化检查。原 3 现场/7 进程/38 私有元数据/6 旧数据及个人 25 文件再次精确。完整六组件/provider/launcher/安装升级移除、旧活动 NM 配置迁移及冻结 12 父项继续内部 pending，仍仅原 3 项 external deferred，目标 active。

## 2026-11-17 继续：默认 NM、Core 保留与源码 cohort

默认 networking 已取消自动系统接管/快照改写，旧活动包配置的 obsolete-file 转换会提前拒绝，安全保留迁移仍 pending。22 项 sibling、9 项变体、8 项 Core 文件系统检查通过；同一原失败夹具的一次实际 Core 升级保留 56 份 Root addon 代码、12 份外部私有完整元数据与 7 份用户文件内容/属主/权限，Main/Root 业务请求 0；networking 仍 half-configured。agent/中心源码绑定和默认 Core 显式授权已修复（12/10/5 项各有限检查），独立 ARM64 Rust/前端构建完成，实际原生组合尚未完成。

见 [检查点](default-nm-core-code-cohort-checkpoint.json)与 [审查](../../reviews/default-nm-core-code-cohort-review-20261117.md)。原 3 现场及个人数据再次精确；不重放旧密钥验收或重发 UNKNOWN。用户已授权现有积分继续，目标 active。完整六组件/provider/launcher/安装升级移除及冻结 12 父项继续内部 pending，仅原 3 项 external deferred；以下 e016 及早期场景均为历史有限范围。

## 2026-11-17 继续：兼容变体及普通启动

firewall-only 已补齐4个JAR Root权限、升级阶段/agent ownership保护、受限注册表与失败传播，9项独立源码/Linux原生检查通过。对应新实际systemd profile的Core＋12 sibling全部配置成功，一次普通Main启动/HTTPS通过；59个sibling JAR为Root所有且不可由group/other写入，6份凭据/TLS/HMAC元数据保持，Root业务及日志化启动请求0。Main仍11/13 caps、NNP0；MQTT默认clientId与历史额外JAXB边界分别记录，完整provider/broker没有关闭。Netplan兼容适配只完成源码及5-JAR包核对，未部署/切换NM。

见 [兼容变体检查点](networking-variants-code-ownership-checkpoint.json)及 [审查](../../reviews/networking-variants-code-ownership-review-20261117.md)。原普通networking失败现场仍half-configured，继续原现场处理；新profile不替代该失败。完整六组件/provider/launcher/升级移除矩阵及冻结12父项继续内部pending，仍仅3外部边界。

## 2026-11-17 当前续接：sibling 代码权限与安装链路

用户已明确选择在周额度 100% 时使用现有积分继续，目标 active；不兑换 reset。11 个剩余主 sibling 的 49 处 JAR 映射、提权脚本路径及失败传播已修复，GWT 补齐卸载遗漏。19 项源码/Linux 原生 test methods 通过；实际 12 个新包的 64 个 Root/0644 JAR、56 份代码/模板及 54 条 API 声明已核对。从当前源码构建，不依赖还原旧证据。

新的独立 systemd fixture 已安装 Core 并完成 11 个 sibling 配置；Networking 因真实 udev 控制通道缺失而失败。新候选已在同一失败现场验证提前拒绝，19 份私有/用户文件完整元数据保持，Main 启动/Root 密钥请求均为 0。该现场继续保留，不重复 provision；此项仍内部 pending。历史 Networking 包的旧 prerm 首次升级路径、完整六组件/provider/launcher/变体/安装升级移除矩阵及全部 12 父项仍内部 pending，仅原 3 项 external deferred。原 3 现场的 7 进程/38 私有元数据/6 旧数据及个人当前 25 文件复核一致；配置/密钥/数据及运行中 target/runtime 保留；UNKNOWN 和已闭环密钥验收不重发、不换号、不重放或跨 Root 查询。

见 [sibling 检查点](sibling-code-ownership-checkpoint.json)及 [本轮审查](../../reviews/sibling-package-security-review-20261117.md)。Core 新增仅为通用安装夹具的测试入口；生产包仍与 e016 源码一致。全部更改仅本地 WIP，无推送；冻结 12 父项原文不变。

## 上一阶段：实际 Main 联合检查点（历史）

2026-11-17 当前 Core 源码 `de5f4e6901`（生产包来自 `e016f60c03`，其后只追加测试/说明）、GWT `f135710e00`。实际 Ubuntu24.04 ARM64 / systemd / Main / Root UDS / HTTPS / ADMIN/XSRF 联调已通过一个受限新环境：正常首次登录改密，一次新随机测试钥的加密备份下载，原 LEGACY 和 ADMISSION 各一次元数据归档，独立恢复 HTTPS API 只读解密核验。Root 原密钥操作记录原字节/元数据保留；6份测试凭据/TLS/HMAC文件及现用Main PID不变，没有恢复、发布、换钥或日志化启动。浏览器由Playwright驱动；恢复页健康态按合同禁用材料，没有重放冷恢复验收。

本轮修复发行包旧Crypto API消费者混入（增加打包前源码契约门禁）、GWT隐藏页签初始化过早、插件JAR/提权脚本归属错误及并发历史读取BUSY。181项相关JVM、7项包输入、7项安装器检查通过，双GWT模块12变体构建通过；实际两次页签选择的8个只读调用全成功。新Core包15个Crypto契约和47个包内文件核对，GWT实际包内JAR及Root所有权核对。原3现场/7进程/38私有元数据/6旧数据保持。已删除本轮完成容器、测试备份/口令及重复包等712,958,966字节文件；容器可写层逻辑大小1,294,621,968字节不能等同物理释放量。无备份、无推送。

见[实际Main联合检查点](installed-main-key-archive-checkpoint.json)和[本轮审查](../../reviews/installed-main-key-archive-review-20261117.md)。当前仅闭环上述新测试子场景；完整12父项继续内部pending，G034未封签，仅3外部边界不变。其余11个sibling包发现同类daemon所有代码/安装器映射，优先按功能和数据目录逐项修复、验证。界面按modern-web-guidance随功能渐进处理，仍是次要任务。历史阶段细节留在Git及各原检查点，以下冻结台账原文不能被局部联调结果替代。

## 冻结完整台账

2026-11-24 按原合同重新核定，冻结闭环 **0/12**。逐项证据与缺项见 [本次父项复核](parent-status-review-20261124.md)。

2026-12-01 已确认父项 #2 的[本版范围](../20261201/client-ca-release-scope.md)，并在当前版本[验收通过](../20261201/client-ca-release-acceptance.md)。当前累计 **1/12**。2026-12-05 追加：#5（[R292](../20261201/parent5-signoff-r292.md)）、#10、#11 按各自核定范围签收，#12 以正式标签 `v2026.12.0-yofc` 按本版范围签收（[R300](../20261201/parent12-signoff-r300.md)），累计 **5/12**。2026-12-06 追加：#6 按原冻结范围签收（[R336 核对](../20261201/parent6-signoff-r336.md)），累计 **6/12**。下列条目保留 2026-11-24 原台账，其他条目引用本次下线的中心批量入口时沿用同一决定。


1. **完整密钥生命周期**：Root 可恢复轮换事务、原意图/回执及 UNKNOWN 门禁；原/新代双侧持久保留；多代加密备份与严格原钥恢复；安全的停机/启动交接；全部 provider 数据盘点、逐项原子重加密、原文件保留、重启核对和 GUI 下载/核对/确认。当前已有新 reader、Root多代备份、严格原集合缺失文件恢复与显式启动门禁的未部署候选；离线及Java受控reader现已支持显式指纹绑定的多代文件，修复logical-V1形似密文的合法密码恢复值错误（70测试及macOS/Linux实际JAR通过）。Root已增加不切换现用钥的代准备、不可变暂存历史及原加密备份上传核验；普通单钥/多代共同Root启动门禁已加入source默认unit和3个实际启动入口，原UNKNOWN即使单钥完好仍拒绝启动。reader/launcher/Core单元包文件配对、绑定包指纹的JVM运行期锁、核验原备份后的原生发布事务及独立generation-core-start授权已有候选。此前228检查点的Linux195项原生检查、2种权限的真实systemd/JDK21锁交接及1次实际Core闭环通过，当时ARM64 deb的43个实际文件及提取JAR通过；主Kura损坏不拖住冷恢复基础服务。原生故障测试继续使用明确的systemd/进程替身；另已通过一次实际发行包安装后的Core停机/发布/独立重启：真实Crypto与配置审计facade、快照reader就绪，旧密文保留且仍可解密、新密文代号切换。安装后模板清理缺陷已修复，195项原生+2种权限的systemd锁+1实际Core闭环通过；当时228包非缓存载荷逐项等同于实际验收包，不适用于后续已改变的候选。此为单个Ubuntu24.04 ARM64独立Core/合成数据profile，完整provider/runtime盘点、原子重加密及更多模式仍pending。维护后多代启动授权、原发布UNKNOWN恢复以及取消/已提交历史的GUI处置仍pending；原生历史/取消的当前有限范围见页首。agent已具备Core保管下的只读FD委托候选，完整运行时准入/权限仍pending，不能扩大agent原钥读取权。完整中断发布恢复（含缺原停止凭据/跨boot）、完整恢复/启动界面、provider重加密和正式六组件安装单元配对尚未完成，不能启用实际轮换或自动删除旧钥。旧弱钥仅迁移保留尚未完成安全轮换。
2. **CA custody**：保持用户选定方案A、外部签发；中心不默认保存 CA 私钥。多人保管/审批、quorum、批量管理仍需实施和验证，不能把“同一人持钥”改称已解决。
3. **最小权限与完整发行**：完整 privileged broker、各 provider/launcher/模式/资源/平台/purge 组合；Main 仍11 ambient/13 bounding caps、NNP0。当前三运行场景使用已安装 Core12 等旧组合；最新候选ARM64 Core deb已包含reader及包文件配对，已在全新隔离环境完成单个Core profile安装/换钥，但尚未正式发行或完成全平台安装验收。完整当前源码六组件发行、包配对、安装升级卸载、凭据连续性和全平台门禁仍待完成。
4. **原14组及 API**：原1–6核心/编辑语义、7与12直接 CA/非DS ownership及生命周期、8与9广义配置恢复、10与11 NM/远程管理、13一致备份/迁移/发行、14历史边界全部保留；七个 API2、R017、全部消费者与实际 provider 验证未因局部修复关闭。配置 API 历史运行1.2/构建1.8、后续1.9的正式配对仍需明确。
5. **完整实际接管链**：合法原记录恢复；registered CM/runtime/source→一次加密导出→paired fences→真实 Java drain→native/realStore 初始化→startup/Core owner→ordinary boot/recovery→原 forward/confirm/inverse/source observation/stopped/expiry。已经发生的 UNKNOWN 不可绕过以重做整轮；未执行/未证明的阶段保持 pending。
6. **网络矩阵及历史**：ordinary/recovery、NetworkManager/CM/runtime、双族、NAT true/false、多WAN/modem/DHCP/DNS/Wi-Fi/VLAN/packet/fragment/unsupported；boot/netns/handle 重建后的合法 restore；初始化先退役再原 native inverse；子记录结算、退役、历史、重新接管。原 forward/confirm/inverse、observation、stopped/expiry 的实际完整接受不以模型/临时存储验证替代。初始 INTERNAL 生命周期根因和并行 maintenance-lock flake 保留。
7. **中心与部署 GUI**：中心地址、数据库、CSR legacy、半凭据、首次 TLS UNKNOWN、容量与归档；完整主机/实例/容器用户流程及错误恢复。已完成的首次配置、TLS联合切换、CSR、续期和只读恢复资料各自有限范围保留，不能外推整套正式交付。
8. **数据库与协议**：客户旧加密任务库及完整 GUI 数据库备份/恢复；协议0在线升级、正式发布的校验和协议 crate、跨组件 joint generations。已通过的是合成 schema9 的真实PG备份恢复/当前迁移/rekey，不能重放或替代客户场景。
9. **R017 及文档/技能**：单机部署中安装器已启动 agent 与要求 inactive 的 import/CSR 顺序；统一方案A、工作空间知识库交接；完整 TLS reload/bulk/证书下载上传及平台体验的父项验收。后续用户操作从界面完成，不能以设置环境变量/运行脚本代替产品流程。
10. **G021/G022**：实际 LDAP present/absent；Go31 vet 债务、三个非Java模板 POM、可选生成与未执行.NET范围。保持内部 pending。
11. **上游逻辑同步**：按实际 fork 与依赖关系继续，非fork不直接 merge。保留11 fork/7 nonfork关系与已审查游标，不能因 WIP 提交/推送而前移。PLC4X 两个新增逻辑组、shared SLMP/.NET 三提交等剩余范围继续 review；不盲目批量 merge，不恢复 YOFC 明确删除的模块。
12. **正式源码/发行门禁**：WIP 已保存完整447候选并不等于原 guarded apply/正式发布通过。继续以新源码执行必要范围验证和全盘 review，不把旧报告、green manifest 或已闭环写操作重新跑一遍当作证明。

## 仅有的 external deferred

- 实际 NM/cloud-init/物理硬件交接。
- amd64。
- 磁盘满/硬断电。

其余缺项均为内部 pending。现有内存/磁盘/构建环境问题、产品流程未完成、provider 缺失及 UNKNOWN 都不能自动移入 external deferred。

## 下一步建议顺序

1. 先审查其余11个sibling发行包的Root代码所有权、提权安装脚本路径及失败传播。GWT已修；不得把真实运行数据改成代码权限，也不能降低Root配对检查来绕过。网络包有不同的安装布局，需单独分析。
2. 继续当前源码完整六组件、全部provider/launcher/模式及安装升级移除矩阵，完成密钥全生命周期、原文件保留和GUI流程。新环境Core＋GWT通过不代表全部provider重加密或正式发行通过。
3. 按以下完整12父项继续网络/API/中心部署与数据库/CA custody/上游逻辑同步等工作。只读查询短暂排队；写入仍立即拒绝争用，跨进程内核锁非阻塞，不重发Root请求。

本轮关闭的测试备份编号 `cd2ee5cd-1c6c-4e6f-9e82-c545231c50d8`，LEGACY归档 `eb3a5a16-256f-4626-a8b4-8ee7af425b9c`、ADMISSION归档 `47ecb515-0524-4b6f-82b5-1eaed22ac737` 仅保留历史；专用容器和测试秘密已删除。不能重建、重发或在其他Root查询这些编号。原UNKNOWN `767863a9-fe6b-4135-9783-ddcb131030af` 及原startup.stop仍保留在原现场，绝不重发或换ID。

以Git源码和当前环境继续，不依赖旧中间产物或恢复旧证据链。保留原3现场、个人现用配置/密钥/数据及正在运行的target/runtime；确认停用的产物直接删除。JDK最低21，不追加27。周额度耗尽时按用户要求保存必要交接并暂停，只为必要收尾使用少量credits；当前接口周用量显示100%（ordinaryUsageAllowed仍true），按用户额度边界完成必要收尾后暂停；额外credits仅可用于必要交接，不开启新任务。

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

R80 对 R4 留存的中心原响应、React 导出、GWT APPLIED 及两代 mTLS 逐项核证。当前 GWT 对两种原件得到同一结果。批量写入退出本版门禁，旧批次原件缺口保留；服务端叶证书热切换已由 R71 验证。3/12。[R80 核对](../20261201/gwt-receipt-r80/README.md)

R81 核对 R70 图形原号补全并修复已登记身份快照不符时先写私有索引的问题。五个实进程中断点按原号恢复 READY，远程保持 OFF。3/12。[R81 证据](../20261201/switch-index-r81/README.md)

R82 实现独立端口的 Cockpit 配置及原号续接，ARM64 包载荷与浏览器交互测试通过，实际新端口 mTLS 待验。3/12。[R82 回执](../20261201/transport-r82/README.md)

R83 在独立 Debian 13 ARM64 网关正式安装 R82，实际 Cockpit 配置同一主机的新端口，正式 Agent mTLS 上线，原登记地址、身份回执、证书和代际均一致。3/12。[R83 联合验收](../20261201/transport-live-r83/README.md)

R84 将历史部署入口的清场改为只读。实查原卷消费者、Parallels 测试 VM 与关机快照，现有资源全部保留。独立命名空间已核对，当前候选四网关终验仍待跑。3/12。[R84 证据](../20261201/deployment-preflight-r84/README.md)

R85 当前 18 仓候选正式构建并实装首台 Debian 网关。Core 已绑定 R65/R66/R67 前代，当前候选首台以新 CSR 登记并实际 mTLS 上线。已停放，候选 1/4，父项 3/12。[R85 证据](../20261201/candidate-r85/README.md)

R86 用 R85 的七件候选实装三台 Debian 13 OrbStack 与一台 Ubuntu 26.04.1 Parallels。四台在同一窗口通过 React、中心 API 和独立 PostgreSQL 核验，现场已正常停放，完整父项仍为 3/12。[R86 终验](../20261201/candidate-r86/README.md)

R87 修复历史身份导入在配置暂存文件刚创建后的中断。在新 Debian ARM64 实装后复现，原 Root 冷启，实际 Cockpit 按原号续接并启动 Agent。已核对原钥、备份、远程关闭和终态幂等，完整父项仍为 3/12。[R87 证据](../20261201/legacy-settings-r87/README.md)

R88 实装现行非 root Agent 及七件候选，在已登记通道验证 React 中心叶证书热切换和同卷中心重启。Agent 保持原进程并两次自动重连，三次实际只读任务核对各自连接纪元。完整父项仍为 3/12。[R88 证据](../20261201/tls-live-r88/README.md)

R89 从正式历史中心构造新测试批次，在同一新 Root 和独立库升级到当前镜像。原编号、公开 CSR 包、两份 v2 子回执与 DB 核证，角色隔离和旧写退役通过。当前 GWT 审查通过，实际提交待验。完整父项仍为 3/12。[R89 证据](../20261201/batch-read-r89/README.md)

R90 在独立 Debian ARM64 实装当前 GWT，经正式历史中心生成原 v2 批次子回执。实装 GWT 原号 APPLIED 时通道关闭，同一 Agent 随后以第 2 代上线，两代均处理真实只读任务。R017 的停机前持久意图与未决审查仍待，完整父项 3/12。[R90](../20261201/batch-gwt-r90/README.md)

R95 在新 Debian 13 ARM64 实装 `legacy-root-v1`，核证 Cockpit 在途审查、显式停机、刷新按原号读回、导入后保持停机和单独激活。保留原维护号和 Agent 导入号，核对原 CSR 公钥与已装身份，以及远程 OFF 和启用状态。历史签回 CSR 的统一持久停机链仍待补证，完整父项 3/12。[R95](../20261201/legacy-bundle-maintenance-r95/README.md)

R96 将历史 CSR 签回纳入持久停机。新 Debian ARM64 上实测 Cockpit 审查、确认后的停机、配置写入前中断、PID 1 冷启拒绝、Cockpit 同号续接和单独启动。原私钥与远程 OFF 保持。现行包无注入的浏览器签回正向链及其余未决业务继续核证，完整父项 3/12。[R96](../20261201/legacy-csr-maintenance-r96/README.md)

R97 用现行正式包补齐无故障注入的完整 Cockpit 签回，实测普通账号拒绝、确认停机、刷新按原号继续、错误端点拒绝、浏览器实际导入和单独启动。原钥、中心登记和远程 OFF 保持。继续实装核对真实未决业务与 NetworkManager 委托事务，完整父项 3/12。[R97](../20261201/legacy-csr-live-r97/README.md)

R98 由实际 GWT 派发首次绑定，Agent 在原意图落盘后中断并由 PID 1 恢复。Cockpit 识别原 PENDING，禁用停机，固定停机入口两次拒绝，原记录与相关服务状态保持。当前非 root Agent 在真实 NetworkManager 环境返回 `UNSUPPORTED`，正式 NM typed broker 和实际委托链仍为内部待办。完整父项 3/12。[R98](../20261201/maintenance-live-r98/README.md)

R99 实装同版本 `kura-management-nm-observer`。非 root Agent 通过固定本机协议读取真实 NetworkManager 来源，使用既有规则拒绝过期摘要、未授权网卡及外部临时配置的预览。单独 remove、保留重装及 purge 通过，Agent 和 NetworkManager 的实际状态保持。正式 NM 委托写入、确认、回滚与真实未决的停机门禁仍待验。完整父项 3/12。[R99](../20261201/nm-observer-r99/README.md)

R141 已核实 R139 三代 Core 包的 Git、Debian 顺序和 JAR 差异，并从已停 R140 复核当前已装载荷。单 VM 上限下 R21 保持原 boot，R139 实机交还尚待。完整 3/12。[最新审计](../20261201/current-parent-audit.md) · [R141](../20261201/nm-release-lineage-r141/README.md)

R142 从无已接管所有权的独立 Debian ARM64 现场验证 NM 配套包的 socket 准入、单独移除、同 Root 冷续配、显式重启用及直接 purge。两个系统服务与五份原数据已核对。已接管状态的维护仍待，完整 3/12。[R142](../20261201/nm-broker-lifecycle-r142/README.md)

R143 修复首次 NM 写事务持原独占锁、尚未建日志时维护检查误报 ABSENT。ARM64 正式包安装后对照复验，旧包退出 1，新包退出 0；协调器 137 项通过、5 项跳过，系统变更锁 8 项通过。在途事务下的包移除和 R139 跨 boot 交还待验，完整 3/12。[R143](../20261201/nm-maintenance-first-lock-r143/README.md)

R144 修复 NM 配套包移除直接停服务的问题。正式 ARM64 安装后核验两种在途原锁、四个围栏和新 PREPARED 事务；无事务时 purge/重装通过。实测 systemd 停 socket 时三把锁仍在，独立容器冷启后原 PENDING、原号和原数据连续。真实已接管及交还后的移除和中断矩阵仍待，完整 3/12。[R144](../20261201/nm-companion-removal-r144/README.md)

R145 正式卸载在 systemctl stop 成功、disable 尚未执行时中断，dpkg 恢复 installed 并保留 deinstall 选择，冷启后 socket 按原 enabled 设置重新监听。原写锁忙时正式续接拒绝，释放后 remove、独立 purge、保留重装及第二次冷启动通过，五份文件连续。父项 #3、#12 增量，完整 3/12。[R145](../20261201/nm-companion-interruption-r145/README.md)

R146 在正式 prerm 退出 0、两个 socket 已 disabled、包文件尚在时中断原 dpkg。半配置状态及禁用设置跨 PID 1 冷启保留，同 Root 直接 purge 后保留重装和第二次冷启通过。真实已接管场景及 R139 仍待核验。父项 #3、#12 增量，完整 3/12。[R146](../20261201/nm-companion-disabled-r146/README.md)

R147 修复父项 #4 的 Asset 服务更替缺陷。正式 Core ARM64 与 OPC UA 双端点复验通过，旧注册撤销保留当前读取，当前注册撤销回退至备用端点，最后撤销后按约报告未接入。保留旧包失败、184 项模块测试及正式载荷 SHA-256。其余消费组和网关门禁继续核验，完整 3/12。[R147](../20261201/asset-driver-replacement-r147/README.md)

R148 以正式 Core、当前 Wires 和 OPC UA 包走通两条真实 WireAdmin 连接，核对 Driver 更替时的读写归属与 PreparedRead 释放。历史 Wires 与新 Core 同名 script-provider 摘要差异已留证；新 Wires 包与 Core 的两项共享载荷相同。完整 3/12，原配置 writer 和最低版本准入剩项继续按合同核验。[R148](../20261201/wire-asset-prepared-r148/README.md)

R151 取代 R148 中 Wires 重复发布 script-provider 的安排。脚本引擎源码和发行载荷归 Core 独有，Wires Filter/Conditional 直接复用。ARM64 包升级、旧包清理及单独移除后的 Core 脚本校验均有实测。完整 3/12，R149 与网关门禁继续。[R151](../20261201/wires-script-source-r151/README.md)

R149 补齐三版配置 API 的反向准入、热刷新及冷启动证据，装机 API、配置和桥接字节与正式输入一致。父项 #4 原组 7 的具名计划审计、未注册所有者授权移交和整机混版门禁继续。完整 3/12。[R149](../20261201/config-api-floor-r149/README.md)

R152 为父项 #4/#12 补充具名计划审计、会话事件及 Core/GWT 正式升级证据。提交 7cbf79b3dc 与 7880866，原号 UNKNOWN 保留，已关机。未注册所有者授权、正式 Main 双浏览器以及其他父项继续。完整 3/12。[R152](../20261201/recorded-plan-audit-r152/README.md)

R153 为 #12 补充逐机配对摘要、安装状态和四个独立网关身份核对。脚本 eb2f01d 的安装段经 Debian ARM64 实测，R152 Core 保持、Agent R143 → R144b 及错包拒绝通过。六组件正式 Main 和四网关上线继续。完整 3/12。[R153](../20261201/release-pair-r153/README.md)

R154 为 #4/#12 核对 Wires 脚本来源。Core 5/5、Wires 394/394，两个 Wires 包均无 Core provider。保留 R151 已装机字节码对照和 R21 原 boot，正式网关门禁仍待验。完整 3/12。[R154](../20261201/wires-script-cleanup-r154/README.md)

R155 为 #3/#4/#12 增补六组件安装、Wires 后继解包后的冷续配、Core 包级 READY 与实际脚本 provider 验证。正式 Main 的凭据预检失败及标准 systemd 样本复验已留证。当前候选四网关未终验，完整 3/12。[R155](../20261201/six-component-release-r155/README.md)

R156 为 #3/#12 接通六包正式安装、摘要和逐机清单核对。同版本不同 Wires JAR 的实装反例被拒，正式重装恢复；9443 门禁仍未通过，四机当前候选待验。完整 3/12。[R156](../20261201/six-package-install-r156/README.md)

R157 · 父项 #12、关联 #2/#4。当前 GWT 包 22 项通过，四份独立后端 CSR 在真实 ARM64 中心与独立 PostgreSQL 完成登记及绑定前离线读回。Wires 使用 Core 引擎的来源和载荷核对通过。候选实机浏览器绑定、9443/Main、四网关完整终验仍待，完整 3/12。[可冷读回执](../20261201/gateway-enrollment-r157/README.md)

R158 · 父项 #3/#4/#12。修复隔离系统容器的 /run 凭据挂载传播，正式六包安装完成。Wires 换版前后实际 Main 持有租约并提供 GWT，9443 返回 200；同 Root 冷续配、265 份载荷和原网关 CSR 通过。独立 VM 及候选四机终验继续待办。完整 3/12。[去敏回执与截图](../20261201/main-cold-r158/README.md)

R159 · 父项 #5/#6/#7/#12、关联 #2。R158 原请求完成正式 GWT 绑定、远程通道关闭及恢复；Agent、中心及 Kura Main 的单独中断均核对状态、原绑定与业务回执。中心页面三项真实任务均获 PostgreSQL 原号记录。当前单网关证据已补，独立 VM 和四机实部署继续待办，完整 3/12。[现场与公开凭据回执](../20261201/gateway-bind-r159/README.md)

R160 · 父项 #3/#12，关联 #5/#7。新 Debian 13.7 ARM64 systemd 容器用新 CSR 绑定中心。已复验 GWT 的 postrm 登记锁中断、原地续接、从已安装态独立 purge 及两次原包重装。GWT 缺席时中心三个只读任务由原 Agent 完成，最终原 GWT 回读同一请求与绑定。独立 VM、剩余组件矩阵与候选四网关终验待验，完整父项 3/12。[R160 回执](../20261201/gwt-purge-r160/README.md)。

R161 · 父项 #7/#12。四机入口已固定中心镜像 ID 和 Git 提交，核对设置与终验的实际容器。两次真实 ARM64 中心构建、候选独立 PostgreSQL 的 pair→operations 及管理员登录通过；错配源码、换容器和已停容器均拒绝。重编脚本改用新目录并保留原 PKI，故障后原回执及载荷核对通过。候选四台 VM 联验和剩余生命周期矩阵待验，完整父项 3/12。[R161](../20261201/center-image-r161/README.md)。

R162 对照冻结父项复核了 #9 的原维护号、TLS、历史 CSR、平台及文档交接。已实证的 NM 拒停从待办移出。旧 229 的原始 Root 身份缺口单列记录；其余按原父项结算，当前 3/12。[R162 核对](../20261201/parent-review-r162.md)。

R163 · 父项 #9 补证。Ubuntu 26.04.1 ARM64 系统容器的正式 Cockpit 完成管理员显式停机、原 CSR 签回导入、刷新后的同号独立激活。首次容器的权限缺失导致 UNKNOWN，原地保全。同 Ubuntu 版本的独立 Root 补齐整条界面链，退出 0。旧防火墙原 Root 缺证保持，完整父项 3/12。[R163 回执、制品摘要及截图](../20261201/ubuntu-cockpit-r163/README.md)

R164 · 父项 #9。修复历史 Agent 启动后读不到进程可执行文件时 Cockpit 未显示 UNKNOWN 的问题。新正式安装器在独立 Ubuntu ARM64 Root 实装退出 0。原启动意图保留，刷新后同号读取，启动禁用。历史缺证及父项计数维持 3/12。[R164 原件](../20261201/legacy-activation-r164/README.md)

R165 · 父项 #7。正式 Agent 支持已有终态任务的已绑定网关改端口，原待续接 v1 回执仍能核定。Debian 13.7 ARM64 系统容器通过真实 GWT 和 Cockpit。中心三条已结算任务及 Agent 执行库逻辑摘要跨原号发布和实际 mTLS 重连保持。同主机端口场景已验，跨主机名、再次迁移与中心地址维护按原合同继续。完整父项 3/12。[R165 原件](../20261201/transport-business-r165/README.md)

R166 · 父项 #7。已绑定网关实装两次从 Cockpit 换端口，正式 Agent 回到原登记端口。重复发布核对上一原号及摘要，过期审查被拒，首笔回执和三条中心任务均保留。完整父项 3/12。跨主机名及其他中心与网关地址维护范围继续核证。[R166 原件](../20261201/transport-replace-r166/README.md)

R167 · 父项 #7。正式 Agent 在原 Root 核证两代身份及原续期终态，真实 GWT 续期后沿旧发布继续 mTLS，再由 Cockpit 按新原号实际回到登记端口。63 件原材料、两笔端点回执和三条中心任务保持，跨主机名及中心发布地址维护待核，完整 3/12。[R167 原件](../20261201/transport-renewed-r167/README.md)
