# R294 · 当前候选四网关终验：中心 + 4 台网关 4/4 online、kuraAvailable（OrbStack ×4）

父项 #12，关联 #7/#2。按 `docs/e2e-scripts-20261126` 正式流程，以**各仓当前 HEAD 的正式包**完成四网关部署与终验：Core `a04b2f5`、Networking `9ef768b`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`，中心镜像 `fd1f9063`（服务端代码最新提交，`sha256:1263304717f8…`，带 revision 标签）。[发行清单](evidence/run4/gateway-manifest.json)

## 结果

`check-run.py` 归档：**12 步 12 OK、0 失败；4/4 台 `online=True` 且 `kuraAvailable=True`；四份网关下载回执、六组件安装回执与本轮摘要一致；中心运行镜像与源码核对一致；四个独立 CSR、证书、绑定回执和在线身份均已核对。** [RESULT](evidence/run4/RESULT.md) · [步骤表](evidence/run4/steps.tsv) · [终验](evidence/run4/verify.txt) · [中心配对](evidence/run4/console-final.json) · [总览截图](evidence/screenshots/gateways-overview.png)

| 网关 | 安装 | 方案 A 登记 | 原件 |
| --- | --- | --- | --- |
| yofc-gw-1 | 六份 deb 摘要/包名校验，`PACKAGE-PAIR core=563cf2f1… agent=8810f872…` | CSR `90d674a9…`，证书 `d96da50f…`，身份本地接受并绑定 | [目录](evidence/gateway-enrollment/yofc-gw-1/) |
| yofc-gw-2 | 同上 | CSR `610ecec9…`，证书 `c28a8fec…` | [目录](evidence/gateway-enrollment/yofc-gw-2/) |
| yofc-gw-3 | 同上 | CSR `ebbcb9c0…`，证书 `445335f5…` | [目录](evidence/gateway-enrollment/yofc-gw-3/) |
| yofc-gw-4 | 同上 | CSR `edd020c9…`，证书 `5d6823fb…` | [目录](evidence/gateway-enrollment/yofc-gw-4/) |

登记均为 Kura 后端生成私钥与 CSR、宿主只取公开 CSR、外部 CA 签发、中心登记先于绑定、原请求导入证书并打开中心通道（方案 A）。

## 环境与范围说明

- **第四台改用 OrbStack 来宾**（`GATEWAY_4_KIND=orb`）。用户已核定 OrbStack 来宾为可接受环境；原流程的 Parallels 第四台在当前没有“干净且装有 Parallels Tools”的基线：R285 克隆未装 Tools（`prlctl exec` 无法开会话，[尝试](evidence/attempts/run5-gw4-install-r285-no-tools-attempt.log)），从 `Ubuntu 26.04 ARM64` 新建的 APFS 克隆带 Tools 但其当前快照已装 Kura（基线不干净，[尝试](evidence/attempts/run5-gw4-install-parallels-dirty-baseline-attempt.log)）。两个 Parallels VM 已停放；新克隆 `YOFC E2E ARM64 R294 20261205`（[标识](evidence/attempts/parallels-clone-ids.txt)）保留未改。
- **宿主到 OrbStack 网段被企业路由覆盖**（`192.168.0.0/16 → 172.20.1.1`，[证据](evidence/host-route-evidence.log)），浏览器登记经 `ssh <gw>@orb` 把来宾 443 转发到本机端口（`GWT_LOCAL_PORT`）；来宾内 443 与 `input-kura` 全程正常。
- 日志扫描唯一“错误”命中是第一次 Parallels 尝试遗留的 `baseline-yofc-gw-4.log`（`E2E-EXIT 1`，见上）；20 条警告为 `update-rc.d`/`dpkg-statoverride` 的 Debian 包脚本常规告警。`RESULT.md` 记“transcript 末尾没有 `ALL STEPS PASSED`”是因为各步在排除环境阻断后逐个续接而非一次 `00-run-all.sh`；12 步回执本身全部 OK。
- 四台网关登记的首次浏览器访问遇到登录表单未渲染（gw-2/3 首次 30 s、gw-4 首次 180 s 的 `locator('#login-user')` 超时，[示例](evidence/attempts/run5-yofc-gw-2-enroll.log)），数分钟后重试均通过。复核 Kura 日志：首轮尝试期间服务端 **0 条请求**（Console 已于安装后 8 s 激活，Jetty 443 已监听），说明浏览器导航没有连到来宾，不是 GWT 就绪问题；归为宿主/浏览器侧首次连接的夹具观察（#7），不作产品缺陷判定。E2E 脚本已改为等待登录表单最多 180 s。

## E2E 脚本修正（console 仓）

`COMPOSE_PROJECT`/`PG_CONTAINER`（只读预检遇 2026-11-27 遗留卷时改用新名字，不删除原资源）、`GWT_LOCAL_PORT`（ssh 转发登记）、`GATEWAY_4_KIND`、登记前等待 GWT 登录表单。默认值保持历史行为。[run1–run3 的环境失败](evidence/attempts/)

## 清理与停放

移除 42 个无消费者的悬空 Docker 网络（停放容器自有网络保留）。四台 OrbStack 网关 VM 与中心/PostgreSQL 容器、`yofc-r294` 卷保留为现场并已停放（停止），`E2E_ROOT` 保留（pki 与安装凭据为私密原件，不入库）。R21 仍运行。完整父项仍 **4/12**；四机终验条件在可接受环境中已满足，#12 其余为后继/组件生命周期原数据与全盘门禁复核。
