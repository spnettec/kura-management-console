# R361 · 发行集上 Core 的 remove → 冷启 → 不 purge 直接重装：封存的用户数据逐字节回填

父项 #3（purge 组合、安装升级卸载、凭据连续性），关联 #12。R360 走的是 remove → purge → 重装（数据清除）；本轮走另一条：**remove 之后不 purge，冷启一次，再重装同一份发行 Core**——安装器自己承诺的那句 `previous user data was restored` 到底还了什么。做法是先埋下可辨认的用户数据，移除、冷启、重装后逐项读回。**每一步的退出码都是 0，读回与封存前逐字节相同。** 另有一条附带发现（见下）。不改签收，完整父项仍 **6/12**。

## 现场与埋点

容器 `yofc-core-restore-r361-20261207`，Root `44:14040438`，machine-id `ccfa31be…`，发行集（Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`，与 R360 同一批 deb）。安装完成后经产品 REST 做了四件事，作为之后的辨认物：

- 首登后把 `admin` 的口令改成随机夹具口令（`changePassword` 204）；
- 建一个 `H2DbService` 工厂实例 `r361-mem`（`db.connector.url = jdbc:h2:mem:r361`，带快照）；
- 在运行数据目录放一个标记文件 `/opt/eclipse/kura/data/r361-marker.txt`（kurad 所有，74 字节）；
- 记下此时全部快照（6 份）与标记文件的 SHA-256、HTTPS 证书和加密钥的摘要。

## 顺序与结果

顺序同 R360（依赖 Core 的四个包先移除；Core `remove` 时 `prerm` 封存用户数据并立围栏），只是中间**不做 purge**。

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 | 六包 installed；首登改口令 204；`snapshot_0.xml`；无封存、无围栏；Agent `APPLIED/READY` | [baseline](evidence/baseline.log) |
| 埋点 | 建实例 200；标记文件落盘；6 份快照（其中 3 份内容相同，见“如实登记”第 2 条） | [seed](evidence/seed.log) · [seeded-2](evidence/seeded-2.log) |
| 移除四个依赖包 | 退出 0；包脚本停掉 Kura（143）且不重启；埋点文件在移除前后逐字节不变 | [remove-dependencies](evidence/remove-dependencies.log) · [seeded-final](evidence/seeded-final.log) |
| **Core `remove`** | 退出 0 到 `config-files`；`kura.service` not-found；封存目录 376K，6 份快照与标记文件**逐字节相同**；围栏 `MAINTENANCE`/`remove`；加密钥不变；Agent `APPLIED/REFUSED` | [remove-core](evidence/remove-core.log) |
| 冷启 | D-Bus 标识已变；Root 不变；封存内容与围栏原样 | [cold-removed](evidence/cold-removed.log) |
| **重装 Core（不 purge）** | 退出 0；安装器：`INSTALLER reinstall` → `Restoring preserved user/, data/, packages/ and siblings/` → `previous user data was restored`；封存目录被收走、围栏消失、加密钥不变；**Kura 首次启动之前**，6 份快照与标记文件已回到原位且逐字节相同（快照 `kurad:kurad 600`、标记 `kurad:kurad 644`）；启动后合法 Main | [reinstall-core](evidence/reinstall-core.log) · [安装器日志](evidence/guest/var/log/kura_core_install_20261206223837.log) · [Main](evidence/main-after-core-reinstall.log) |
| 重装后读回 | **夹具口令登录 200，`admin/admin` 401**；`r361-mem` 仍在；标记文件内容相同；**HTTPS 证书仍是首装签发的那一张**；Agent 自动回到 `APPLIED/READY`（登记与密钥服务 socket 都在） | [restored](evidence/restored.log) · [Agent](evidence/agent-after-core-reinstall.log) |
| 重装四个依赖包 | 这次按安装器的顺序先停 Main 再装：一次退出 0，audit 空；埋点文件不变；启动后合法 Main | [reinstall-siblings](evidence/reinstall-siblings.log) · [Main](evidence/main-after-siblings.log) |
| 再冷启 | 夹具口令 200、`admin/admin` 401、实例与标记文件读回相同、6 份快照不变、HTTPS 证书不变、Agent `READY`、合法 Main | [readback-cold](evidence/readback-cold.log) · [Agent](evidence/agent-after-cold.log) · [Main](evidence/main-after-cold.log) |
| 终态 | 六包 installed、audit 空；Root 与 machine-id 不变；加密钥 `14c98573…` 不变 | [final-state](evidence/final-state.log) |

来宾里拷出的原件：[evidence/guest](evidence/guest)（埋点摘要 `seed-hashes`、两次 D-Bus 标识、各步 dpkg/apt 日志、REST 读回体、Agent 状态 JSON、Kura 与安装器日志）。[退出码](evidence/exit-codes.tsv)36 条，35 条为 0。

## 这说明什么

- **remove 不 purge 之后重装，等于原样恢复。** 快照（含配置与控制台用户库）、运行数据、TLS 身份都在；管理员口令还是移除前的那一个，出厂口令不再可登。与 R360 合起来，Core 的两种移除路径（保留/清除）在发行集上都有了实证。
- **恢复发生在 Kura 首次启动之前**，是包脚本自己做的（重装模式 `reinstall`），不是 Kura 启动后从快照“重建”的——快照文件本身逐字节相同可以证明这一点。
- **凭据连续**：加密钥、HTTPS 证书、Agent 的登记关系全程不变，Agent 不需要重新授权。
- **两条产品规则**（与 R360 相同）：移除 sibling 包会停掉 Kura 且不自动重启；改 Deployment 代码要求 Main 停止。本轮按这个顺序做，一次通过。

## 附带发现（诊断，不是签收项）：H2 的两个工厂定义要等惰性 bundle 被激活后才登记；此前 REST 改它的实例回 200、不生效、却写快照

埋点时我对 `r361-mem` 发了一次 `_update`（把 URL 改成 `…-changed`），REST 回 200 并写了快照，但读回值没变。本轮末尾做了对照，机制是清楚的：

| 时点 | 观察 | 证据 |
| --- | --- | --- |
| 发行集装好后（以及每次重启后） | `org.eclipse.kura.db.h2db.provider` 是惰性激活（`Bundle-ActivationPolicy: lazy`），一直停在 `STARTING`；`GET factoryComponents` 列出 24 个工厂，**没有** `H2DbService`、`H2DbServer`；对 `r361-mem` 做 `_update` → **200、值不变**，Kura 日志 `UpdatingConfiguration ignored as OCD for pid r361-mem cannot be found`，快照照写 | [diag-before](evidence/diag-before.log) · [seeded-2](evidence/seeded-2.log) |
| 一个消费者取走它的服务之后（R359 的探针 bundle） | bundle 变 `ACTIVE`，启动后新出现两行 `Registering metatype pid: org.eclipse.kura.core.db.H2DbServer/H2DbService`；工厂变 26 个；同一份 `_update` → 200 且**生效**（读回 `jdbc:h2:mem:r361-changed`，默认值也合并进来：`db.user=SA` 等） | [diag-request](evidence/diag-request.log) · [diag-after](evidence/diag-after.log) |

- **代码路径**：元数据登记只在 bundle 变为 `ACTIVE` 时发生（`ComponentMetaTypeBundleTracker` 以 `Bundle.ACTIVE` 为掩码，上游同名的 tracker 也是这个掩码）；没有登记定义的 pid 走到 `ConfigurationServiceImpl.updateConfigurationInternal` 时只打一行 INFO 就返回，REST 层据此回 200，并按请求写快照。这一段（含那句 FIXME）与上游相同。
- **没核的**：上游发行包里是否有组件在启动时就取 H2 服务、从而使该 bundle 当即 `ACTIVE`（本轮没有对上游包实测）；GWT 界面改 H2 属性是否同样无效（按代码它走同一个 `updateConfiguration`，属推断，未在浏览器实证）。
- **影响面**：首装的发行集上，H2 的属性在“有东西用过它”之前改不动，而界面/REST 看到的是成功。**是否在第一版处置需要你定**——两个方向：让元数据登记也覆盖停在 `STARTING` 的惰性 bundle（只动本分支自己的 tracker）；或让被忽略的 `_update` 回错误而不是 200（动的是上游的返回路径）。

## 如实登记

1. `seeded` 退出 1 是我的预期错了（以为 `_update` 生效）。原记录保留，上面的附带发现就是从它查出来的。
2. 22:28–22:31 我另做了 4 次不记退出码的探查（`evidence/guest/probe-*`）：重发 `_update`、核对每个 pid 的定义、核对会话。连同埋点时的那一次，共 3 次被忽略的 `_update` 各写了一份内容相同的快照，所以埋点是 6 份快照。它们的会话文件不入记录。
3. 第一个驱动在停机（park）之后才去拷来宾证据，容器已关；于是把停着的容器**再启动一次只为拷证据**（Kura 带着诊断夹具又启了一次）、再停机、再删除。那次驱动里的容器清单比较拿未排序的一侧对已排序的一侧，打印了差异；两侧都排序后的比较为空（[diff-docker](evidence/diff-docker.txt)）。
4. REST 会话的 cookie 在一次写入之后会更换，客户端不保存新值就 401（我第一次探查遇到的）；是客户端用法问题，不是缺陷。

## 未做

Core 的安装中断、unpacked 跨冷启、purge 中断；发布代/暂存恢复输入那条路径（标签前原件不在本机）；附带发现的 GWT 路径与上游对照。容器用后删除，其余环境不变。完整 **6/12**。
