# R294 · 四机终验开跑：中心与首台网关六组件安装通过，登记被宿主路由阻断

父项 #12/#7。按 `docs/e2e-scripts-20261126/00-run-all.sh` 以**当前候选**开跑四网关终验：Core `a04b2f5`、Networking `9ef768b`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`（均为各仓 HEAD 的正式包）+ 中心镜像 `fd1f9063`（`sha256:1263304717f8…`，服务端代码最新提交，带 revision 标签）。[清单](evidence/gateway-manifest.json)

## 结果（run4）

| 步骤 | 结果 |
| --- | --- |
| 01 只读核对 | OK：资源未占用，Parallels 基线（R285 未配置克隆，关机快照 `52a07925…`）已核验 |
| 02 证书体系 | OK |
| 03 管理中心 | OK：compose 项目 `yofc-r294`、PostgreSQL `yofc-r294-pg`，中心容器与发行镜像 ID 匹配，初始化完成、管理员可登录 |
| 04 `yofc-gw-1` 六组件安装 | OK：六份 deb 摘要与包名逐一校验，`PACKAGE-PAIR core=563cf2f1… agent=8810f872…` |
| 05 `yofc-gw-1` 方案 A 登记 | **FAIL：`GWT TLS connection timed out`**——宿主到 OrbStack 来宾的 443 不通 |

[run4 日志](evidence/run4.log) · [步骤表](evidence/run4-steps.tsv) · [安装](evidence/run4-logs/install-yofc-gw-1.log) · [浏览器](evidence/run4-gw-1-browser.log)

## 阻断归因：宿主路由，不是产品

宿主路由表把 `192.168.0.0/16` 指向企业网关 `172.20.1.1`（en0），覆盖了 OrbStack 的 `192.168.139.0/24`：宿主 ping/HTTPS 到 `yofc-gw-1` 的 IPv4 超时，其 `orb.local` IPv6（`fd07:…:cafe::3`）同样不通；来宾**自身** `https://192.168.139.13/` 返回 302，`input-kura` 对 443 全源放行，GWT 证书在来宾内可取。`sudo -n` 需要口令，无法在本会话加 `/24` 主机路由。[宿主路由证据](evidence/host-route-evidence.log)

解除方式（任一，需管理员/网络侧）：为 `192.168.139.0/24` 添加指向 OrbStack 网桥的主机路由，或调整/断开宣告 `192.168.0.0/16` 的 VPN/网络。解除后从 05 续接：现场保留（`yofc-gw-1` VM 运行中、中心 `yofc-r294` 容器与卷、`E2E_ROOT=…/four-gateway-r294/root-run4`），按脚本“保留原现场及请求”的语义复验原请求后续接。

## 本轮对 E2E 脚本的修正（console `5544018e`）

01 的只读预检因 2026-11-27 E2E 遗留的 `docker_console-data` 卷拒绝继续（不得删除原资源）。新增 `COMPOSE_PROJECT`（默认 `docker`）与 `PG_CONTAINER`（默认 `yofc-e2e-pg`），compose 项目名、网络、卷与容器引用统一取自变量；默认值保持历史名称。run1–run3 的失败分别是：Docker 预定义地址池被 42 个悬空网络占满（`docker network prune` 清理后恢复，删除本轮自建的空卷）、PostgreSQL 容器硬编码 `docker_default`、健康检查硬编码 `docker-console-1`。[run1](evidence/run1.log) · [run2](evidence/run2.log) · [run3](evidence/run3.log)

清理计量：移除 42 个无消费者的悬空 Docker 网络（各停放容器自有的网络保留）；本轮新建 `yofc-gw-1` VM（2G）、中心与 PostgreSQL 容器、卷保持运行供续接。R292/R290 等 VM 停放，R21 运行。完整父项仍 **4/12**。
