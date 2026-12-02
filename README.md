# YOFC Kura Management Console

多网关管理中心：**Rust（Axum + Tonic）服务端 + React + TypeScript 前端**。
中心通过 gRPC 双向流、Protobuf 和 mTLS 连接独立 Rust agent（`kura-management-agent`，
独立仓库、独立进程，不进入 Kura JVM）。

架构要点：

- 浏览器 ↔ 中心：HTTPS REST API + SSE（端口 18443）。
- 中心 ↔ agent：agent 主动建立的 gRPC 双向流（端口 18444），mTLS 双向认证。
- 持久化：PostgreSQL（compose 里独立容器 `yofc-e2e-pg` 同网络）。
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
├── migrations/          # PostgreSQL 迁移（sqlx）
├── docker/              # compose.yml、Dockerfile（node 构建 React、rust 构建服务端、ubuntu:24.04 运行）、entrypoint
├── packaging/           # 中心实例与桌面/驾驶舱部署工具（agent_control、docker_control 等）
├── scripts/             # 历史 phase1/phase2 验证脚本与 sibling 包检查工具
└── docs/                # 设计、交接、检查点证据；E2E 脚本与操作手册见下
```

## 构建与运行

中心停机维护期间可从独立 HTTPS 页面执行 [PostgreSQL 备份与恢复](docs/database-recovery.md)。
中心与 Agent 的 Cargo 归档、来源校验和配对步骤见 [管理协议 crate 发行](docs/protocol-release.md)。

```bash
# 服务端（Rust 1.95，见 rust-toolchain.toml）
cargo build --release --workspace --locked

# 前端（类型检查 + Vite 构建，产物 frontend/react/dist）
cd frontend/react && npm ci && npm run build

# 容器（多阶段：node 构建前端 → rust 构建服务端 → ubuntu:24.04 运行）
cd docker && docker compose build --no-cache && docker compose up -d
```

开发期前端热更新：`cd frontend/react && npm run dev`（默认指向本机中心的 HTTPS API）。

## 测试与端到端验证

- 服务端单元测试：`cargo test --workspace`。
- 前端：`npm run build` 内含 TypeScript 类型检查。
- 单网关采用方案 A。在原 GWT 的远程管理页生成并下载 CSR，外部 CA 签回后，将公开叶证书登记到中心，回到网关暂存并核对材料，再绑定并单独开启中心通道。续期时按原网关及绑定代际核对回执。[单网关操作和实装回执](docs/checkpoints/20261201/client-ca-release-acceptance.md)
- 维护既有身份包或已留存的 CSR 时，管理员在 Cockpit 审查本机状态，确认进入维护，读取原停机回执后再导入。导入完成后单独激活。页面显示 UNKNOWN 或有未决事务时，保留原维护号和现场供核对。[身份包](docs/checkpoints/20261201/legacy-bundle-maintenance-r95/README.md) · [CSR 签回](docs/checkpoints/20261201/legacy-csr-live-r97/README.md)
- 四网关验收采用三台 Debian OrbStack、一台 Ubuntu Parallels、Docker 中心和独立 PostgreSQL。R86 保留了该版的 4/4 原始结果。[R86 图文手册](docs/manual/e2e-deployment-manual-r86.html) · [R86 演示文稿](docs/manual/e2e-deployment-manual-r86.pptx) · [当前部署入口](docs/e2e-scripts-20261126/README.md)


## 历史说明

迁移前的 Java（Spring Boot）/Vue 基线已于 2026-11-28 移除；当时保留它的原因、
过渡期验证与证据见 `docs/checkpoints/` 与知识库台账。如需查阅旧实现，请从 git
历史（2026-11-28 之前的提交）读取。
