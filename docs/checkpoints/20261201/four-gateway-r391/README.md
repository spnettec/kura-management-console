# R391 · 四网关终验在现在的发行集上重跑：12 步一次通过，4/4 在线且 Kura 可用

R300 的四网关终验是在 Core `a04b2f5`、Networking `729c661`、Agent `017f799` 上做的；此后标签移了三次（R375、R385、R388），发行记录一直写着“四网关终验没有在这组制品上重跑”。本轮用**与标签完全相同的一组制品**——Core `1a23894`、Networking `3b40be2`、Agent `23508ca`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`，中心镜像 `1263304717f8…`（`fd1f9063b59f`）——从空环境走安装器自己的入口 `00-run-all.sh`。原件在 [evidence](evidence)（`python3 -B verify.py` 退出 0）。

## 结果（[run5](evidence/run5)）

**12 步 12 OK、0 失败，一次 `00-run-all.sh` 跑完，transcript 末尾 `ALL STEPS PASSED`，中间没有人工干预（07:18:02 → 07:25:51，7 分 49 秒）；4/4 台 `online=True` 且 `kuraAvailable=True`；日志扫描 0 行命中错误类模式，20 行警告全是第三方包维护脚本的 `update-rc.d`（16）与 `dpkg-statoverride`（4）；四份安装回执与六组件摘要一致；中心运行镜像与源码配对；四个独立 CSR、证书、绑定回执和在线身份均已核对。** [RESULT](evidence/run5/RESULT.md) · [步骤表](evidence/run5/steps.tsv) · [终验](evidence/run5/verify.txt) · [扫描](evidence/run5/scan.json) · [总览截图](evidence/screenshots/gateways-overview.png)

| 网关 | 安装 | 方案 A 登记 | 原件 |
| --- | --- | --- | --- |
| yofc-gw-1 | 六份 deb 摘要/包名校验 | CSR `77642e79…` | [目录](evidence/gateway-enrollment/yofc-gw-1/) |
| yofc-gw-2 | 同上 | CSR `003f1b75…` | [目录](evidence/gateway-enrollment/yofc-gw-2/) |
| yofc-gw-3 | 同上 | CSR `f228d336…` | [目录](evidence/gateway-enrollment/yofc-gw-3/) |
| yofc-gw-4 | 同上 | CSR `9abed98b…` | [目录](evidence/gateway-enrollment/yofc-gw-4/) |

这一轮新验证到的是**绑定到中心**这条路径：Agent `23508ca` 与 Networking `3b40be2` 此前只在没绑中心的场景里验过（R387 的网关远程开关是关的），矩阵（R381）里也没有中心。现在四个网关经 GWT 生成私钥与 CSR、外部签发、登记、绑定、打开通道、上线并保持在线，都与 R300 相同。

## 过程：四次没走通，原因都在驱动脚本，不在产品

| 尝试 | 现象 | 原因 |
| --- | --- | --- |
| [run1](evidence/attempts/run1)（06:52） | gw-1 装好，登记等了 180 秒没等到登录框 | 当时没看明白 |
| [run2](evidence/attempts/run2)（07:00） | 第 04 步一上来就停 | run1 的 httpd 还占着 18999 端口（与 R300 第一次相同） |
| [run3](evidence/attempts/run3)（07:05） | 我加的“等登录页”等了 120 秒就停 | 加错了：登录框是 GWT 模块在浏览器里画出来的，页面源码里没有 `login-user`（提交 `5614acf0`，已在 `5fc559d4` 撤回） |
| [run4](evidence/attempts/run4)（07:12） | 原脚本再加一个旁观的浏览器：`/admin/auth` 在转发刚起来时是 **404**（+5 秒），+11 秒起才是 200；旁观的浏览器在 +0.5 秒拿到 404 页，之后 180 秒一直停在“Error 404 Not Found”上 | **根因**：Main 的 HTTPS 端口先开，web 控制台晚几秒才登记；05 步只导航一次，拿到 404 就在错误页上等到底 |

修法（console `1a810984`，`05-gateway-enroll.sh`）：启动浏览器之前，沿浏览器将要走的同一条路径等到 `/admin/auth` 返回 200。run5 里 gw-1 的登记 16 秒完成（run1 是 180 秒超时）。这个竞态在 R300 里就存在（那一轮 gw-1 的登记花了 3 分 24 秒），只是恰好没撞上。

## 环境与收尾

- OrbStack Debian 13 ARM64 来宾 ×4（`GATEWAY_4_KIND=orb`，用户核定的可接受环境）；`docker compose` 中心（项目 `yofc-r391`，镜像 `1263304717f8…`）+ PostgreSQL 16；入口与 R300 相同；GWT 经 `ssh <gw>@orb -L` 转发（宿主仍没有到 OrbStack 网段的路由）。
- 跑完后四台来宾**已删除**，中心的容器、数据卷、网络已删除，18443/18444/18999 没有监听；OrbStack 只剩 R21，它的 Root 与 boot 没变；宿主上的容器清单与入场时相同（[收尾](evidence/scene/after-teardown)）。`E2E_ROOT`（五次尝试的现场）留在工作区，不入库。
- 入档范围：`run5`（RESULT、步骤表、终验、扫描、清单、中心回执、安装日志）、3 张截图、四个网关的 CSR/证书/登记与在线回执/浏览器截图、四次失败的尝试与旁观记录、驱动的宿主侧脚本与清单。**未入档**：`pki/`（CA 私钥）、`console/`（中心凭据）、各网关的 `gwt-admin-password`、`share/`（发行包副本）。入档前按口令值逐个扫描，没有命中（唯一的匹配是日志里的安装号，不是口令）。

## 如实登记

- 没有取到四台来宾的最后一次逐机读数（我的一行命令引号写错，来宾随后已删除）；终态以中心自己的 `verify.txt`（4/4 在线且可用）与安装回执为准。
- 本轮没有重跑“中心下发任务”的操作（R300 也没有）：核的是安装、登记、绑定、上线。
- 驱动脚本的两处改动都在中心仓库的 `docs/e2e-scripts-20261126/05-gateway-enroll.sh`，不在发行包里。
