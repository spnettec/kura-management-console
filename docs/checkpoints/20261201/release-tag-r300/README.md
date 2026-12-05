# R300 · 正式发布标签 v2026.12.0-yofc：以含 R297 修复的 Networking 复验四机终验并签收 #12

父项 #12，关联 #3/#7。用户核定正式发布标签名 **`v2026.12.0-yofc`**。R294 四机终验用的 Networking 是 `9ef768b`，其后 R297 为受托 DHCP/DNS 修复改到 `729c661`（2293 项回归通过，R297/R298 实机通过）；本轮先用**与发布完全相同的一组制品**重跑四机终验，再在七个仓库打附注标签、写发行清单、按本版范围签收 #12。签收核对见 [parent12-signoff-r300](../parent12-signoff-r300.md)，发行记录见 [docs/releases/v2026.12.0-yofc](../../../releases/v2026.12.0-yofc/README.md)。

## 结果

**R300：`00-run-all.sh` 12 步 12 OK、0 失败；4/4 台 `online=True` 且 `kuraAvailable=True`；日志扫描 0 行命中错误类模式（20 行警告为 `update-rc.d`/`dpkg-statoverride` 常规告警）；四份网关安装回执与六组件摘要一致；中心运行镜像与源码配对；四个独立 CSR、证书、绑定回执和在线身份均已核对。** [RESULT](evidence/run2/RESULT.md) · [步骤表](evidence/run2/steps.tsv) · [终验](evidence/run2/verify.txt) · [扫描](evidence/run2/scan.json) · [清单](evidence/run2/gateway-manifest.json) · [中心配对](evidence/run2/console-final.json) · [总览截图](evidence/screenshots/gateways-overview.png)

| 组件 | 标签指向 | 发行包 | SHA-256 |
| --- | --- | --- | --- |
| Core | kura `a04b2f533a` | `kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb` | `563cf2f1…` |
| Networking | kura-networking `729c66146d` | `networking-r297.deb` | `ba1e18b5…` |
| Agent | kura-management-agent `017f79922f` | `kura-management-agent_0.1.0~r289.017f799-1_arm64.deb` | `8810f872…` |
| GWT | kura-management-ui `e03c807426` | `kura-management-ui_3.0.0+api2~git20261203075433.e03c807-1_all.deb` | `6ee7203d…` |
| Deployment | kura-deployment `a893fa5dfc` | `deployment-successor.deb` | `38a8dc7f…` |
| Wires | kura-wires `36b6aff110` | `kura-wires_3.0.0+api2~git20261202191014.36b6aff-1_all.deb` | `55bf27dd…` |
| 中心 | kura-management-console `fd1f9063b5` | 镜像 `sha256:1263304717f8…` | — |

| 网关 | 安装 | 方案 A 登记 | 原件 |
| --- | --- | --- | --- |
| yofc-gw-1 | 六份 deb 摘要/包名校验 | CSR `f6de87ca…`，证书 `69fd53e9…` | [目录](evidence/gateway-enrollment/yofc-gw-1/) |
| yofc-gw-2 | 同上 | CSR `a8a5740b…`，证书 `d7eb62ab…` | [目录](evidence/gateway-enrollment/yofc-gw-2/) |
| yofc-gw-3 | 同上 | CSR `235a3111…`，证书 `c3de7611…` | [目录](evidence/gateway-enrollment/yofc-gw-3/) |
| yofc-gw-4 | 同上 | CSR `a1898e7c…`，证书 `ada029df…` | [目录](evidence/gateway-enrollment/yofc-gw-4/) |

## 标签

七仓各建一个附注 tag `v2026.12.0-yofc`，推送到 fork（六个有上游的仓库推 `heyoulin`，console 推 `origin`），并用 `ls-remote` 逐一回读标签对象与 peeled 提交（[tags-readback.txt](evidence/tags-readback.txt)）。打标签前核对：七个目标提交均已存在于 fork 的 `heyoulin-kura`；六份 deb 重新计算 SHA-256 与清单一致（[deb-sha256.txt](evidence/deb-sha256.txt)）。

两处标签不在仓库当前 HEAD，均为有意：

- **agent → `017f79922f`**：其后 `757e1205518`（removal allowance 识别两种 Networking drop-in 摘要）是发布后修复，尚未构建发行包。
- **console → `fd1f9063b5`**：与运行镜像配对的提交。其后 110 个提交只改 `docs/` 与 `packaging/`（宿主侧安装器，不在 `docker/Dockerfile` 的 COPY 内）；镜像构建输入 0 文件变化（[核对](evidence/console-image-inputs-check.txt)）。

## 环境与过程说明

- 环境：OrbStack Debian 13 ARM64 来宾 ×4（用户核定可接受，R286）+ `docker compose` 中心（`yofc-r300-console-1`、`yofc-r300-pg`，卷 `yofc-r300_console-data`）。入口 `docs/e2e-scripts-20261126/00-run-all.sh`，`GATEWAY_4_KIND=orb`。
- 第一次启动（18:41）在 `04-gateway-install` 处因 R294 遗留的 httpd 仍占 18999 端口而失败，前三步（wipe/ca/console）已 OK；终止遗留 httpd 后以新 `E2E_ROOT` 重跑，原目录保留为 `root-run1-stale-httpd`（[步骤表](evidence/attempts/run1-stale-httpd-steps.tsv)、[日志](evidence/run-logs/run1.log)）。
- `root-run2` 的 gw-1 首次登记不经 ssh 转发直连来宾，`#login-user` 等待 180 s 超时（来宾 443 正常，宿主路由 `192.168.0.0/16 → 172.20.1.1` 覆盖 OrbStack 网段，R294 已登记）；改回 `ssh <gw>@orb -L 18460:…` 转发后通过，原件保留在 [attempts/gw-1-attempt1-direct-route](evidence/attempts/gw-1-attempt1-direct-route/) 与 [run2.log](evidence/run-logs/run2.log)。因此 12 步是分段续接而非单次 `00-run-all.sh` 跑完，`RESULT.md` 记“transcript 末尾没有 `ALL STEPS PASSED`”；12 步回执本身全部 OK。
- 与 R294 的差异只有 Networking（`9ef768b` → `729c661`）及由此重建的证书体系、VM 与容器名；其余五组件与中心镜像为同一组制品。

## 入档范围

`evidence/run2` 为 `check-run.py` 归档（RESULT/steps/verify/scan/清单/中心配对/安装与预检日志），`evidence/screenshots` 3 张，`evidence/gateway-enrollment` 四个网关的 CSR、证书、登记/在线回执与浏览器截图，`evidence/run-logs`、`evidence/attempts` 为分段日志与两次失败尝试。**未入档**：`pki/`（CA/服务端私钥）、`console/`（中心凭据与会话）、`gwt-admin-password`、`share/`（244 MB 发行包与安装脚本）；这些留在 `E2E_ROOT` 原现场。入档前按口令值全量扫描，0 个文件含口令。

## 停放

四台 OrbStack 网关已停止，`yofc-r300-console-1`、`yofc-r300-pg` 已停止（Exited 0），卷与 `E2E_ROOT` 保留为现场；R21 仍运行。完整父项 **5/12**（#2、#5、#10、#11、#12）。
