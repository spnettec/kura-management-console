# v2026.12.0-yofc · YOFC Kura 2026.12.0 正式发行记录

2026-12-05。标签名由用户核定，发行内容取 R300 四网关终验实装的同一组制品：六组件正式包 + 中心镜像。逐仓元数据（tag 对象、提交、deb 文件名与 SHA-256、镜像 ID）见 [manifest.json](manifest.json)；验收证据见 [R300 检查点](../../checkpoints/20261201/release-tag-r300/README.md)，父项签收核对见 [parent12-signoff-r300](../../checkpoints/20261201/parent12-signoff-r300.md)。

## 标签（附注 tag，均已推送到 fork）

| 仓库 | 远端 | 标签指向 | 发行包 / 镜像 | SHA-256 |
| --- | --- | --- | --- | --- |
| kura（Core） | `heyoulin` | `995be9ce0b`（2026-12-08 第三次移动：`a04b2f533a` → `9b62139d88` → `1a23894fa9` → `995be9ce0b`，见下三节） | `kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb` | `7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9` |
| kura-networking | `heyoulin` | `3b40be2921`（2026-12-08 两次移动：`729c66146d` → `5f8d68f861` → `3b40be2921`） | `networking-r386.deb`（all） | `6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68` |
| kura-management-agent | `heyoulin` | `23508cac83`（2026-12-08 移动，原 `017f79922f`） | `kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb` | `8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3` |
| kura-management-ui（GWT） | `heyoulin` | `e03c807426` | `kura-management-ui_3.0.0+api2~git20261203075433.e03c807-1_all.deb` | `6ee7203d6325328878b66aca2c2f064b127d4467dc7f54e381695062a2b54176` |
| kura-deployment | `heyoulin` | `a893fa5dfc` | `deployment-successor.deb`（arm64） | `38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9` |
| kura-wires | `heyoulin` | `36b6aff110` | `kura-wires_3.0.0+api2~git20261202191014.36b6aff-1_all.deb` | `55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706` |
| kura-management-console | `origin` | `fd1f9063b5` | 中心镜像 `sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` | 见镜像 ID |

Core、Networking、Agent 的标签自 2026-12-08 起都在各自仓库的 HEAD 上（Core 最后一次移动见下面“第三次”一节）；不在 HEAD 的只有 console，为有意：

- **console** 打在与运行镜像配对的 `fd1f9063b5`。其后 110 个提交只改 `docs/` 与 `packaging/`（宿主侧安装器，不在 `docker/Dockerfile` 的 COPY 内），镜像构建输入（`frontend/react`、`crates`、`migrations`、`Cargo.*`、`docs/openapi-v1.json`、`docker/`）0 文件变化；2026-12-07 另有一个提交在 `crates/console/tests/` 新增一条 `#[ignore]` 的契约测试（不参与镜像二进制的构建，[R378](../../checkpoints/20261201/protocol-mismatch-r378/README.md)）（[核对](../../checkpoints/20261201/release-tag-r300/evidence/console-image-inputs-check.txt)）。

## 2026-12-07 更正：Core 的标签移动

用户 2026-12-07 决定：R366 发现的两个问题随本标签发行，**移动标签**（不出新标签、不另出补丁包）。kura 的 `v2026.12.0-yofc` 从 `a04b2f533a` 移到 `9b62139d88`，新标签对象 `ce94e3dd706786d9863578f158d0d62d76e771a1`，只推送到 fork `heyoulin`（上游 `origin` 没有这个标签）。其余六个组件的标签与制品不变。

- 多出来的两个提交：`9896e3e836` 惰性包停在“启动中”时也登记它的组件定义（[R367](../../checkpoints/20261201/lazy-metatype-fix-r367/README.md)）；`9b62139d88` 出厂快照去掉本分支不发行的三个组件的配置（[R373](../../checkpoints/20261201/phantom-snapshot-r373/README.md)）。
- 发行包随之换成 `kura_6.0.0+api2~git20261207045339.9b62139-1_arm64.deb`（SHA-256 `afbe0446…`），用与 R291 相同的三个 Maven 步骤与缓存链构建。与原包逐文件对照：659 个文件清单相同、610 个逐字节相同；45 个 jar 里 43 个只差 `MANIFEST.MF` 的构建时间戳，只有配置 bundle 里 tracker 的三个 class 不同，另有随包摘要两份。[对照](../../checkpoints/20261201/phantom-snapshot-r373/deb-build/evidence/deb-compare.txt)
- 本提交上的实证：R367 发行集原位升级（加密钥与快照不变、bundle 状态逐一相同、H2 定义 38/38 登记、实例修改生效）；R373 发行集全新首装与冷启（被跟踪实例 25 → 22，三个幽灵 pid 不再出现，被跟踪却没有定义的实例 0 个）。下文 R300 的四网关终验是在 `a04b2f5` 上做的；这两个提交不改变 R300 覆盖的路径（部署、登记、绑定、上线），但**没有在 `9b62139d88` 上重跑四网关**。
- 逐仓元数据与原标签的记录见 `manifest.json` 的 `amendments`。

本版“按现状发布、写明即可”的行为集中在 [运维说明](operations-notes-zh.md)。

## 2026-12-08 更正：Core 与 Networking 的标签再移动

用户 2026-12-08 决定：R379、R380 两项修复随本标签发行——**移动标签**（只推送到 fork `heyoulin`，上游 `origin` 没有这个标签）。其余五个组件的标签与制品不变。

- **kura**：`v2026.12.0-yofc` 从 `9b62139d88` 移到 `1a23894fa9`，新标签对象 `2710be499b87b54dc5892c17261271311cbc9107`。多出来的提交 `1a23894fa9`：没有定义的 pid 的更新在派发前被拒（REST 404、整批不落）；写入方在服务锁之外等自配置组件报出提交的键，最多两秒（[R379](../../checkpoints/20261201/write-path-r379/README.md)）。发行包换成 `kura_6.0.0+api2~git20261207121054.1a23894-1_arm64.deb`（SHA-256 `fcf4e2fc…`），用与 R291 相同的三个 Maven 步骤与缓存链构建。与 12-07 的包逐文件对照：659 个文件清单相同、612 个逐字节相同；45 个 jar 里 42 个只差 `MANIFEST.MF` 的构建时间戳，只有配置 bundle（含 key-recovery 里的那份）的 `ConfigurationServiceImpl` 与 REST 配置入口的 `ConfigurationRestService` 不同，另有随包摘要两份。[对照](../../checkpoints/20261201/release-tag-move-r385/evidence/core-deb-compare.txt)
- **kura-networking**：从 `729c66146d` 移到 `5f8d68f861`，新标签对象 `9744f7f0710ffb2952cf7a2d57ce3d01ba1c19ed`。多出来的提交：`3b05b49` 放行“无地址地址族”的 `-1` 前缀（[R336](../../checkpoints/20261201/rest-roundtrip-r336/README.md)）；`41e6397` 读不出的防火墙规则属性保留生效规则（[R344](../../checkpoints/20261201/firewall-selfguard-r344/README.md)）；`5f8d68f` 及其前的两个更正提交：启动恢复被拒的那次启动落到封闭规则，Root 的 `--disposition status|abandon-restore|complete-restore` 处置未决恢复（[R380](../../checkpoints/20261201/firewall-disposition-r380/README.md)）。发行包换成 `networking-r380.deb`（SHA-256 `b0dbb2d8…`，正式测试 2,299 项 0 失败）。与 12-05 的包逐文件对照：52 个文件清单相同、31 个逐字节相同；10 个 jar 里 8 个只差构建时间戳，网络配置 REST 与防火墙配置两个 bundle 各有一个 class 不同；启动器 `bin/firewall` 与 `kura_firewall_boot.py` 是 R380 的改动，另有 9 份随包摘要。[对照](../../checkpoints/20261201/release-tag-move-r385/evidence/networking-deb-compare.txt)
- **本组制品上的实证**：[R384](../../checkpoints/20261201/release-set-r384/README.md) 以这两个新包加其余四包做全新首装与冷启——两次读数 PASS、防火墙都发布（5 项完成、0 失败、规则 361 行），没有定义的更新 404 且整批不落，PUT 之后 0.027 秒的第一次 GET 已含新规则，处置入口应答。下文 R300 的四网关终验是在 `a04b2f5` 上做的，当时没有在这组制品上重跑四网关（同日晚些时候已在这组制品上重跑通过：[R391](../../checkpoints/20261201/four-gateway-r391/README.md)）。
- 逐仓元数据与两次原标签的记录见 `manifest.json` 的 `amendments`。

## 2026-12-08 更正（第二次）：Networking 与 Agent 的标签再移动

用户 2026-12-08 决定：恢复失败的启动改为**放行并记录原因**（取代同日早些时候的封闭规则），且 **Agent 不应强依赖 Kura 的 Networking**——两项随本标签发行，**移动标签**（只推送到 fork `heyoulin`；kura-networking 的上游 `origin` 没有这个标签）。其余五个组件的标签与制品不变。

- **kura-networking**：从 `5f8d68f861` 移到 `3b40be2921`，新标签对象 `6a740b855dec9df3f81a6067b8aa17be9aab5901`。多出来的提交 `3b40be2921`：恢复被拒的那次启动内核保持启动自带的状态（没有任何规则、策略全 ACCEPT），LAN 侧服务与管理通道照常；原因写进 `boot-restore/refused.json`，`--disposition status` 以 `refusedRestore` 报出；R380 的 `--disposition status|abandon-restore|complete-restore` 保留（[R386](../../checkpoints/20261201/firewall-refused-r386/README.md)）。发行包换成 `networking-r386.deb`（SHA-256 `6a984efe…`，正式测试 2,299 项 0 失败）。与 `networking-r380.deb` 逐文件对照：52 个文件清单相同、32 个逐字节相同；10 个 jar 只差构建时间戳，`kura_firewall_boot.py` 是 R386 的改动，另有 9 份随包摘要。[对照](../../checkpoints/20261201/release-tag-move-r388/evidence/networking-deb-compare.txt)
- **kura-management-agent**：从 `017f79922f` 移到 `23508cac83`，新标签对象 `75fa4ca7aa4900e4d7c5c18bd1013c3eace15d19`。多出来的十个提交：`757e120` 移除豁免认得带防火墙顺序的 Core Networking drop-in——**清掉 `kura-networking` 之后的那次启动里 Agent 照常启动、照常运行**（R238/R382 登记的缺口关闭，[R387](../../checkpoints/20261201/agent-head-r387/README.md)）；`23508ca` 虚拟以太网链路按 ETHERNET 角色采用（[R335](../../checkpoints/20261201/eth-adoption-r335/README.md)）；`b3dc4b7`、`13627be` 拒绝说明原因（[R334](../../checkpoints/20261201/settle-diag-r334/README.md)）；其余是导入防火墙策略所需转发族的持久化、测试与属主更正。发行包换成 R335 的 `kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb`（SHA-256 `8018aa2e…`；Linux 全量测试 860 通过、0 失败、54 忽略）。与 12-05 的包逐文件对照：24 个文件清单相同、22 个逐字节相同，只有二进制与 source-manifest 不同；包内 source-manifest 与提交 `23508ca` 逐文件相同。[对照](../../checkpoints/20261201/release-tag-move-r388/evidence/agent-deb-compare.txt)
- **这组制品上的实证**：[R386](../../checkpoints/20261201/firewall-refused-r386/README.md)（Core `1a23894` + Networking `3b40be2`：全新首装、冷启、恢复被拒的两种启动放行并记录、处置命令，66 步退出码全 0）；[R387](../../checkpoints/20261201/agent-head-r387/README.md)（同上 + Agent `23508ca`：首装、冷启读数 PASS，用普通 dpkg 清掉 Networking 后的两次冷启 Agent 都 active 且无重启、Kura 照常，装回后最后冷启防火墙发布）。四网关终验已在**这组制品**上重跑通过（[R391](../../checkpoints/20261201/four-gateway-r391/README.md)，见下面“四网关终验”一节）。
- 逐仓元数据与原标签的记录见 `manifest.json` 的 `amendments`。

## 2026-12-08 四网关终验：在现在的发行集上重跑通过（R391）

R300 的四网关终验是在 Core `a04b2f5`、Networking `729c661`、Agent `017f799` 上做的；标签移了三次之后才有机会在**与标签完全相同的一组制品**（上表的六个包与中心镜像）上从空环境走安装器自己的入口 `00-run-all.sh`：**12 步 12 OK、一次跑完、`ALL STEPS PASSED`、中间没有人工干预；4/4 台 `online=True` 且 `kuraAvailable=True`；日志扫描 0 行错误类命中（20 行警告全是第三方包维护脚本的 `update-rc.d` 与 `dpkg-statoverride`）；四份安装回执与六组件摘要一致；中心运行镜像与源码配对；四个独立 CSR、证书、绑定回执和在线身份均已核对。** 这一轮新验证到的是**绑定到中心**这条路径在 Agent `23508ca` + Networking `3b40be2` 上的实况（此前这两个包只在没绑中心的场景里验过）。环境为 OrbStack Debian 13 ARM64 来宾 ×4 + compose 中心。[R391](../../checkpoints/20261201/four-gateway-r391/README.md)

如实登记：前面四次尝试都停在驱动脚本上——run1 的 httpd 没退、占着下一轮的端口；05 步在 Main 的 HTTPS 端口刚开、web 控制台还没登记的那几秒里导航一次，拿到 404 就在错误页上等满 180 秒（旁观的浏览器读到了 `/admin/auth` +5 秒是 404、+11 秒起是 200）。修法在 `05-gateway-enroll.sh`：启动浏览器之前等到 `/admin/auth` 返回 200（console `1a810984`）。这个竞态 R300 那一轮就存在（gw-1 的登记当时花了 3 分 24 秒），只是没撞上。四台来宾与中心容器、数据卷跑完后已删除。

## 2026-12-08 更正（第三次）：Core 的标签移到 `995be9ce0b`

用户 2026-12-08 决定（“需要移”）。给 #3 那条“暂存恢复输入跨 purge”的路径补证时发现：**全新安装的网关上这条路走不通**——`kura-recovery-input.service` 以自己才创建的目录为启动条件，Agent 第一次读或暂存恢复输入得到 `UNKNOWN`，一次请求后 socket 单元就 `failed (trigger-limit-hit)`。修复四个提交：服务不再以目录为条件、由 systemd 在启动前建好状态目录（`StateDirectory=`），目录不存在时未授权的读写答 `FORBIDDEN`；`kura-recovery-main.service` 按发行原样（它的目录是受控恢复选择的标志，预先建出来 Kura 起不来）。[R392–R396](../../checkpoints/20261201/recovery-input-r392/README.md)

- **kura**：`v2026.12.0-yofc` 从 `1a23894fa9` 移到 `995be9ce0b`，新标签对象 `2cfce5079f02732e0195e34b49c44bcdaa7e8aa4`，只推送到 fork。发行包换成 `kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb`（SHA-256 `7e45cb73…`）。与 `1a23894` 的包逐文件对照：659 个文件清单相同、610 个逐字节相同；45 个 jar 只差构建时间戳；非 jar 的不同只有 `bin/kura_native_recovery_input.py`、`install/kura-recovery-input.service` 和两份随包摘要。[对照](../../checkpoints/20261201/recovery-input-r392/build-4-995be9ce/evidence/core-deb-compare.txt) · [标签](../../checkpoints/20261201/release-tag-move-r399/README.md)
- **这组制品上的实证**：R396（恢复输入路径 33 步全过）与 **[R397](../../checkpoints/20261201/recovery-input-r392/four-gateway-r397/README.md)：四网关终验 12 步一次过、`ALL STEPS PASSED`、4/4 在线且 Kura 可用**——这就是现在标签所指的那组制品的终验。
- 如实登记：这条路径在产品里没有操作员入口（Agent 的暂存要管理员先用 root 命令授权并带验证绑定摘要，管理员的 `stage` 也要它），`kura-recovery-main` 的同形毛边按发行原样保留——见运维说明第 10 节。

## 验收

- **R397**（2026-12-08，**现标签的全部六个包与中心镜像**，Core `995be9ce0b`）：四网关终验 12 步一次通过，4/4 在线且 Kura 可用，见上面“第三次”一节。
- **R391**（2026-12-08，上一组：Core `1a23894`）：四网关终验同样 12 步一次通过，见“四网关终验”一节。
- **R386、R387**（2026-12-08，现标签的 Core、Networking 与 Agent）：发行集六包全新首装、冷启读数 PASS；恢复被拒的启动放行并记录；清掉 Networking 后的两次冷启 Agent 照常；见上节。
- **R384**（2026-12-08，Core `1a23894` 与当时的 Networking `5f8d68f`）：发行集六包全新首装、冷启，读数 PASS，防火墙发布；见上节。
- **R300**（`.management-restart-20261201/four-gateway-r300/root-run2`）：`00-run-all.sh` 12 步 12 OK；4/4 网关 `online=True` 且 `kuraAvailable=True`；日志扫描 0 条错误类命中；四份安装回执与六组件摘要、中心镜像与源码配对、四个独立 CSR/证书/绑定回执逐项核对。环境为 OrbStack Debian 13 ARM64 来宾 ×4（用户核定可接受；宿主路由覆盖 OrbStack 网段，GWT 登记经 `ssh <gw>@orb -L` 转发）。
- **R294**：同组 Core/Agent/GWT/Deployment/Wires 与中心镜像在 Networking `9ef768b` 下的上一轮四机终验；R300 以含 R297 修复的 Networking `729c661` 复验。
- **R293**：已提交树全盘冷读 190 个检查点目录（SHA256SUMS 全通过）与 86 个 `verify.py`（全通过）。
- **包生命周期实证（#3/#12 原数据）**：Camel `9ec44ad`（R278）、OPC UA `31c6363`（R279）、Cloud `6344527`（R280）、Container `f5e7571`（R281）、Triton `7642e95` 与 yofc-runtime `b48f7ea`（R270/R271）、Artemis `29af8b9`（R296）。这些仓库各自 HEAD 即实证提交，但**不在四机安装集内，本版未打标签**（manifest `lifecycleValidatedUntagged`）。

## 边界

- 发行包未复制入库，按 `manifest.json` 的 `artifactSource` 在工作区现场冷读，SHA-256 由 [deb-sha256.txt](../../checkpoints/20261201/release-tag-r300/evidence/deb-sha256.txt) 重新计算核对。
- Parallels 第四台因无“干净且装有 Tools”的基线改用 OrbStack 来宾；原验收条件中的 Parallels 组合留作登记，不主张通过。
- 签收范围与未闭合项见 [parent12-signoff-r300](../../checkpoints/20261201/parent12-signoff-r300.md)。
