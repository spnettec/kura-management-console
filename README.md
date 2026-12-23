# YOFC Kura Management Console

多网关管理中心：**Rust（Axum + Tonic）服务端 + React + TypeScript 前端**。
中心通过 gRPC 双向流、Protobuf 和 mTLS 连接独立 Rust agent（`kura-management-agent`，
独立仓库、独立进程，不进入 Kura JVM）。

架构要点：

- 浏览器 ↔ 中心：HTTPS REST API + SSE（端口 18443）。
- 中心 ↔ agent：agent 主动建立的 gRPC 双向流（端口 18444），mTLS 双向认证。
- 默认使用内置 SQLite，`console.db` 位于中心的 `console-data` 持久卷。首次配置可选外部 PostgreSQL。
- 仅网关 agent 执行 Netplan/nftables 与离线恢复；中心不直接写网关文件。
- 首次配置：从数据卷读安装凭据 `installation-credential.json`，
  `/api/setup/pair` → `/api/setup/operations`，完成后 setup 路由下线。

完整改造方案与验收边界见
[docs/management-redesign-plan.md](docs/management-redesign-plan.md)；
迁移交接与验证台账见 [docs/management-redesign-handoff-20261101.md](docs/management-redesign-handoff-20261101.md)。

## 目录结构

```text
kura-management-console/
├── crates/              # Rust 工作区：console（Axum+Tonic 服务端）、management-protocol（Protobuf 契约）
├── frontend/react/      # React + TypeScript + Vite 前端（中英文，词库约定见 docs/console-i18n-20261101.md）
├── migrations_sqlite/   # 默认 SQLite 迁移
├── migrations/          # PostgreSQL 迁移（sqlx）
├── docker/              # compose.yml、Dockerfile（node 构建 React、rust 构建服务端、ubuntu:24.04 运行）、entrypoint
├── packaging/           # 中心实例与桌面/驾驶舱部署工具（agent_control、docker_control 等）
├── scripts/             # 历史 phase1/phase2 验证脚本与 sibling 包检查工具
└── docs/                # 设计、交接、检查点证据；E2E 脚本与操作手册见下
```

## 构建与运行

先阅读[网关健康、日志与 Kura 软件包管理图文手册](docs/manual/gateway-health-agent-first-20261212/index.html)。首次部署可在没有 Kura 的网关上手动安装 Agent，完成证书登记和双向认证后，再从“管理 → 软件包管理”上传 deb。SQLite 请停机备份完整数据卷。

### 原生 Agent 的首次安装和跨版本升级

在中心发布同架构的 Agent 和日志包。网关使用已受信任的 HTTPS 地址获取 `/installer.sh`。首次注册运行 `sudo yofcgw start --auth-key-stdin` 并输入授权密钥。连接建立后可从看板进入网关管理。

```sh
CENTER=https://center.example.org:18443
curl -qfsS --proto '=https' "$CENTER/installer.sh" | sudo sh
sudo yofcgw start --auth-key-stdin
sudo yofcgw status
```

从旧版 Python 维护程序首次切换到 Rust 版时，在已登记网关执行 `curl -qfsS --proto '=https' "$CENTER/installer.sh" | sudo sh -s -- upgrade`。使用私有 CA 时加 `--cacert /path/to/approved-ca.pem`。旧安装器和旧网关的在线更新程序可能要求包内存在已移除的 Python 文件。新版安装器直接调用经校验的目标包内的 Rust 程序。保留旧 dpkg 钩子依赖，直至过渡完成。后续可用管理中心的一键升级。

改绑网关不会替换网关上已核定的发行签名公钥。跨中心使用不同签名密钥时会拒绝升级。核对发行来源和签名公钥后再安排维护。遇到未决升级应保留原请求号和原始文件，先核对状态。

升级中心前，在受信任的发行机上设置 `YOFC_AGENT_SIGNING_KEY` 指向原发行私钥，使用 `scripts/publish-online-join.sh` 重新发布原卷或新版本。脚本同时生成 `agent.sig` 和 `logs.sig`，私钥留在发行机。仅有旧版 `agent.sig` 的卷必须补签才能重新提供安装器。网关已固定公钥时，中心缺少公钥、公钥不一致、任何一包缺签或验签失败都会中止安装。未固定密钥且完全未配置签名的旧部署仅适用于受信任的初次引导。

执行 `curl | sudo sh` 本身授予脚本 root 权限。若怀疑中心失陷，请在独立可信渠道核对安装脚本及发行公钥，或使用已审核的离线安装器。包签名不能约束已被替换的安装脚本。

### 网关管理

远程安装、升级和重装 Kura 模块需要支持 `system.package.signed.v1` 的 Agent。旧 Agent 可继续查询和卸载，安装前请先升级 Agent。在可信发行机上复核构建来源、软件包名称和 SHA-256，使用与网关已固定的公钥配套的发行私钥签名。

```sh
export YOFC_AGENT_SIGNING_KEY=/secure/offline/release.pem
./scripts/sign-kura-release.sh /approved/kura-core.deb
```

在「管理 → 软件包管理」中读取已装模块，选择目标和操作，再选择 `kura-core.deb` 和 `kura-core.deb.sig`。签名是对完整 deb 做 `openssl dgst -sha256 -sign` 的二进制结果。API 的 `releaseSignature` 字段使用小写十六进制。网关先复制到受保护的临时目录，再用 `/etc/yofc-gateway/agent-update.pem` 验签。缺签、错误的密钥和被篡改的包均无法进入 dpkg。公钥缺失时由网关管理员从独立受信任的发行渠道核对并配置，不能随任务临时替换。中心只接收软件包和签名，禁止上传私钥。

签名证明发行方批准了这些字节。已授权中心仍可发起允许的卸载、重装或重新安装已签名的历史版本。升级必须版本递增，重装必须版本一致。中心或账户疑似失陷时，在网关执行 `sudo yofcgw logout` 并核对原任务回执。

新版原生 Agent 配对后自动检查并授权受支持的本机 Kura 服务。已通过 `kura-agent-pair` 配对的老网关可以安装独立兼容包，保留原证书和任务。首次授权时服务会短暂重启。看板依据 Agent 的实际连接心跳显示“已连接”，其他情况结合近期上报区分“未安装”“未授权”“连接异常”。缺少诊断信息时保留“未连接”。参见[本机桥接与旧网关升级](docs/manual/gateway-health-agent-first-20261212/index.html#bridge)。

网关列表的“管理”打开独立详情页。“日志”按网关展示中心连接和操作记录。管理员安装配套的 Agent 日志组件后，还可以直接读取 Kura 应用日志及 Kura、Agent 的 systemd 日志。组件使用原配对证书，无需 Kura 进程在线。详见[日志安装与故障分析](docs/manual/gateway-health-agent-first-20261212/index.html#logs)。

中心记录和网关服务日志都按从新到旧的顺序显示。每页最多 100 条，在记录区向下滚动或点击“加载更多”可追加更早的记录。筛选范围涵盖已经加载的所有页。点击“刷新日志”返回最新一页。Kura 应用日志只读取网关当前的 `/var/log/kura.log`。

网关服务日志按原文显示，可能含凭据或业务数据。中心仅记录读取操作和结果，不保存返回的日志正文。分享截图或复制日志前，请检查其中的敏感信息。

使用外部 PostgreSQL 时，停机维护期间可从独立 HTTPS 页面执行 [PostgreSQL 备份与恢复](docs/database-recovery.md)。
中心与 Agent 的 Cargo 归档、来源校验和配对步骤见 [管理协议 crate 发行](docs/protocol-release.md)。

```bash
# 服务端（Rust 1.95，见 rust-toolchain.toml）
cargo build --release --workspace --locked

# 前端（类型检查 + Vite 构建，产物 frontend/react/dist）
(cd frontend/react && npm ci && npm run build)

# 容器（多阶段：node 构建前端 → rust 构建服务端 → ubuntu:24.04 运行）
(cd docker && docker compose -p yofc-center up -d --build)
```

开发期前端热更新：`cd frontend/react && npm run dev`（默认指向本机中心的 HTTPS API）。

## 测试与端到端验证

- 在完整多仓工作空间中，从本仓库运行 `python3 -B scripts/test_sibling_package_security.py` 检查各模块的 JAR 输入和安装脚本权限。管理 UI 按共享后端、React、Web2 和 CSV 依赖分别核对。防火墙独立包使用 `python3 -B scripts/test_networking_variants.py`。
- 给上述命令加 `--container` 可在一次性 Ubuntu 容器内验证安装和卸载。脚本只读挂载源码，用 Core 的配套文件构建测试包并实际查询 dpkg 归属。systemd 和网络工具由测试替身提供。请勿在网关或已有运行环境直接执行内部参数 `--linux`。
- 服务端单元测试：`cargo test --workspace`。
- 前端：`npm run build` 内含 TypeScript 类型检查。
- 在新网关上安装 Agent。由中心管理员[生成授权密钥](docs/manual/gateway-health-agent-first-20261212/index.html#trust)，在网关执行 `sudo yofcgw start --auth-key-stdin` 并粘贴密钥。确认看板显示在线后，再测试 Kura 安装或管理操作。[旧版 GWT 与外部 CA 的 CSR 配对记录](docs/checkpoints/20261201/client-ca-release-acceptance.md)。
- 首次配置的 Playwright 测试会写入中心。中英文用例各自使用全新的临时中心，将 `YOFC_INITIAL_SETUP_SCENE` 指向该次测试目录。`live-center/browser-input.json` 默认只需 `username` 和 `password`，测试会验证内置 SQLite。测试外部 PostgreSQL 时同时提供 `databaseHost`、`databasePort`、`databaseName`、`databaseUser` 和 `databasePassword`。每次使用独立空库。
- CA 变更测试仅在专用测试中心运行。将 `YOFC_TLS_LIVE_URL` 指向该实例，为 `tls-browser-admin` 和 `tls-browser-approver` 创建两个独立的管理员账号，分别用 `YOFC_TLS_LIVE_PASSWORD_FILE` 和 `YOFC_TLS_LIVE_APPROVER_PASSWORD_FILE` 指定受限的密码文件。两个浏览器会话审批同一提案后才能激活。
- 旧版配置并发测试使用本机内存数据，覆盖冲突和写入回执丢失。构建 `KURA_UI_MODE=dual` 或 `web2`，在 `frontend/react` 运行 `npm ci`，安装 Chrome 后，从多仓库根目录执行 `python3 kura-management-ui/bundles/org.eclipse.kura.web2.test/src/browser/run_configuration_browser.py --console "$PWD/kura-management-console" --maven-repo "$HOME/.m2/repository" --java-home "$JAVA_HOME"`。使用自定义 Maven 缓存时传入实际路径。
- 维护既有身份包或已留存的 CSR 时，管理员在 Cockpit 审查本机状态，确认进入维护，读取原停机回执后再导入。导入完成后单独激活。页面显示 UNKNOWN 或有未决事务时，保留原维护号和现场供核对。[身份包](docs/checkpoints/20261201/legacy-bundle-maintenance-r95/README.md) · [CSR 签回](docs/checkpoints/20261201/legacy-csr-live-r97/README.md)
- 历史 R86 四网关验收采用三台 Debian OrbStack、一台 Ubuntu Parallels、Docker 中心和独立 PostgreSQL。R86 保留了该版的 4/4 原始结果。[R86 图文手册](docs/manual/e2e-deployment-manual-r86.html) · [R86 演示文稿](docs/manual/e2e-deployment-manual-r86.pptx) · [历史 PostgreSQL 验证入口](docs/e2e-scripts-20261126/README.md)


## 历史说明

迁移前的 Java（Spring Boot）/Vue 基线已于 2026-11-28 移除；当时保留它的原因、
过渡期验证与证据见 `docs/checkpoints/` 与知识库台账。如需查阅旧实现，请从 git
历史（2026-11-28 之前的提交）读取。
