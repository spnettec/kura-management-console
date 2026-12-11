# YOFC Kura `v2026.12.1-yofc` 发行候选说明（2026-12-11）

> **状态**：候选发行集已完成全部功能实机联验（R405–R407）及四网关全量终验（R408，12/12 步一次通过），**待用户确认后统一打 `v2026.12.1-yofc` 附注标签并推送至 7 仓各自的 `heyoulin` 远端**。`v2026.12.0-yofc` 标签与制品未动。

## 相对 `v2026.12.0-yofc` 的变更

| 组件 | `v2026.12.0-yofc` | `v2026.12.1-yofc` 候选 | 主要变化 |
| --- | --- | --- | --- |
| `kura` (Core) | `1011f51307` | `1011f51307`（不变） | 同 R404 |
| `kura-networking` | `3b40be2` | `2f1454e` | 桥新增 16 个只读目录方法（`CatalogReads`）、6 个部署包上传/安装/卸载方法（`DeploymentCommands`）、9 个核心管理写方法（`AdminCommands`，含 `org.eclipse.osgi`/`bridge` 停止保护）；兼容旧 Agent 自动回退注册；单测 179/179 通过 |
| `kura-management-agent` | `23508ca` | `817cafc` | 支持 op 49–54、流式 `DownloadArtifact` + SHA-256 校验；新增 `kura-management-package-updater.socket/@.service` + root helper `package_updater.py` 实现非 root 沙箱下的受控 `.deb` 升级（能力 `system.package.upgrade.v1`）；随包打包 `2f1454e` 桥 JAR |
| `kura-management-console` | `fd1f9063` | `e8f7b6c3`（镜像） | 协议扩展至 op 49–54 与 `DownloadArtifact` gRPC 流；迁移 0033–0035；`.dp`（64 MiB）与 `.deb`（256 MiB）受控上传接口；React 双语 `CatalogPanel`（目录浏览、部署包管理、系统包 `.deb` 升级、工厂/Bundle/防篡改/密钥库管理） |
| `kura-management-ui` / `kura-deployment` / `kura-wires` | 同原发行集 | 不变 | — |

## 验证汇总

- **R405（第一批 1–11 项 + #15 部署包）**：全新 OrbStack 网关实测 16 个只读方法 + `.dp` 上传/安装/验证/卸载全链路通过（`ALL R405 LIVE CHECKS PASSED`，`rc=0`）。
- **R406（第二批 #14/#16/#17/#18）**：全新 OrbStack 网关实测工厂新建/删除、受保护桥 Bundle 停止被 `FORBIDDEN` 拦截、普通 Bundle 启停、密钥库 RSA-2048 密钥对/CSR/删除全链路通过（`ALL R406 BATCH 2 LIVE CHECKS PASSED`，`rc=0`）。
- **R407（网关软件 `.deb` 升级）**：全新 OrbStack 网关实测经中心上传 `networking-r405.deb` → 派发 op 54 → root helper 验签并 `dpkg --install --force-confold` → `kura.inventory.systemPackages` 回读版本升级成功（`ALL R407 PACKAGE UPGRADE LIVE CHECKS PASSED`，`rc=0`）。
- **R408（四网关终验）**：官方 12 步入口 `00-run-all.sh` + `07-screenshots.sh` + `check-run.py` 一次通过（`ALL STEPS PASSED`，4/4 `online=True` + `kuraAvailable=True`，0 条错误类日志命中，`rc=0`，现场零残留且 R21 未动）。

详见 [manifest.json](manifest.json)。
