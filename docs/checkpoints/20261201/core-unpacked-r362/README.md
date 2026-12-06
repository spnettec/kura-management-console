# R362 · 发行集上 Core 的 `dpkg --unpack`（原位升级停在解包之后）跨一次冷启：门禁拦住 Kura，续配后数据回填

父项 #3（purge 组合、安装升级卸载、凭据连续性），关联 #12。R360/R361 走的是 remove 之后的两条路；本轮走**原位升级被打断在解包之后**：对已安装的发行 Core 执行 `dpkg --unpack`（同一个 deb、同一个版本，dpkg 走的是 upgrade 分支），在这个状态下冷启一次，再 `dpkg --configure` 续配。**解包、冷启、续配每一步退出 0**；冷启时维护门禁按设计拦住了 Kura，续配后埋下的用户数据在 Kura 首次启动之前逐字节回填。不改签收，完整父项仍 **6/12**。

## 现场与埋点

容器 `yofc-core-unpacked-r362-20261207`，Root `44:14046305`，发行集（Core `a04b2f5` 等六个包，与 R360/R361 同一批 deb；四个依赖包全程保持 installed）。埋点与 R361 相同：首登改掉的 `admin` 口令、经产品 REST 建的 `H2DbService` 实例 `r362-mem`、运行数据目录里的标记文件、全部快照（3 份）的 SHA-256。

## 顺序与结果

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 | 六包 installed；首登改口令 204；Agent `APPLIED/READY` | [baseline](evidence/baseline.log) |
| 埋点 | 建实例 200；标记文件落盘；3 份快照 | [seed](evidence/seed.log) · [seeded](evidence/seeded.log) |
| **`dpkg --unpack core.deb`** | 退出 0。旧包的 prerm：`Upgrading KURA: stopping the running instance; snapshots, deployment packages and keys are preserved.`；新包的 preinst 立围栏 `MAINTENANCE`/`upgrade`、把旧安装树整体摘到 `/opt/eclipse/.kura-preserve/.old-home`、发布升级恢复副本（user、data、packages、siblings、log、encryption、addon-data、systemd、framework）；随后 `Unpacking kura-core (…a04b2f5-1) over (…a04b2f5-1)`。终态 `iU unpacked`，`dpkg --audit` 点名 kura-core；**安装树只剩包自带的出厂文件**（`/opt/eclipse/kura` 指向新解包的目录，快照目录里是出厂 `snapshot_0.xml`）；Kura 停着；单元断言两行：围栏不得存在、加密钥必须存在；Agent `APPLIED/REFUSED`，服务在跑、0 次重启 | [unpack-core](evidence/unpack-core.log) · [unpacked-state-2](evidence/unpacked-state-2.log) |
| **冷启（unpacked 状态）** | D-Bus 标识已变；包仍是 `iU unpacked`、audit 原样——**没有任何东西替操作者续配**；围栏原样；Kura `inactive`、MainPID 0、`AssertResult=no`（就是围栏那一行断言）；埋点文件在升级恢复副本与旧安装树里各 4 份逐字节相同；加密钥不变；Agent 仍 `APPLIED/REFUSED`、0 次重启 | [cold-unpacked](evidence/cold-unpacked.log) |
| **`dpkg --configure kura-core`** | 退出 0，`CONFIGURED upgrade`；恢复副本被收走；安装器自己的记录：`INSTALLER upgrade` → `PREPARED upgrade` → `Upgrade complete: previous snapshots, deployment packages and keys restored.` → `READY upgrade`；**Kura 首次启动之前** 3 份快照与标记文件已回到安装树且逐字节相同；加密钥不变；手动启动后合法 Main | [configure-core](evidence/configure-core.log) · [安装器日志](evidence/guest/var/log/) · [Main](evidence/main-after-configure.log) |
| 读回 | 夹具口令 200、`admin/admin` 401；`r362-mem` 仍在；标记文件相同；HTTPS 证书仍是首装那张；Agent `APPLIED/READY`；登记表顺序未变（没有重装依赖包） | [readback](evidence/readback.log) · [Agent](evidence/agent-after.log) |
| 再冷启 | 以上各项不变，合法 Main | [readback-cold](evidence/readback-cold.log) · [Agent](evidence/agent-after-cold.log) · [Main](evidence/main-after-cold.log) · [终态](evidence/final-state.log) |

来宾里拷出的原件：[evidence/guest](evidence/guest)（埋点摘要、D-Bus 标识、dpkg 日志、REST 读回体、Agent 状态 JSON、Kura 与安装器日志）。[退出码](evidence/exit-codes.tsv)26 条，22 条为 0；4 条非 0 见“如实登记”。

## 这说明什么

- **原位升级停在解包之后是安全的。** Kura 被 `AssertPathExists=!/var/lib/kura-key-service/maintenance.json` 拦在门外，包保持 `unpacked`，没有任何半新半旧的代码在跑；用户数据在续配前有两份（发布的升级恢复副本、摘走的旧安装树），逐字节等于升级前。
- **冷启不会替操作者续配**，续配是显式的 `dpkg --configure`，它从 preinst 留下的阶段接着走完，恢复发生在 Kura 首次启动之前。
- **凭据连续**：加密钥、HTTPS 证书、管理员口令、Agent 的登记关系全程不变，Agent 不需要重新授权。
- 至此 Core 在发行集上有四条路径的实证：remove→purge→重装（R360）、remove→不 purge→重装（R361）、两个真实版本之间的 uninterrupted 升级（R302，VM 上）、以及本轮的升级中断在解包后（同版本包）。

## 如实登记

1. `unpack-core` 的非 0 是我的读法错了：解包后我去安装树里找埋点文件，而此时安装树只有包自带的出厂文件，埋点在升级恢复副本和旧安装树里。来宾证据里的 `seed-hashes.final` 是那次读错留下的半份记录（只有出厂 `snapshot_0.xml` 的摘要）。
2. `unpacked-state` 的非 0 是我脚本里摘要文件名写错。
3. `copy-out`、`copy-out-2` 的非 0：我的文件名检查把记录下来的“出厂口令被拒”的响应体（`login-default-*.json`）也算成了会话文件；第二次检查发现会话头 `rest-xsrf-*` 被拷了进来，已移到场景的 `private/`，不入记录。
4. 因此本轮分了四段驱动（[driver-attempts](evidence/driver-attempts)），容器清单比较两侧都排序后为空（[diff-docker](evidence/diff-docker.txt)）。
5. 容器里的 `uptime -s` 给的是共享内核的启动时间，不是容器的；冷启的凭据是 D-Bus 标识变化。
6. **场景身份更正（也适用于 R361）**：R361、R362 两个容器开机后的 `/etc/machine-id` 相同（`b4ddda98…`）。原因是 systemd 在首次启动时把我放进 `identity.tar` 的带连字符 UUID 换成了它对本 VM 的确定性默认值；R360 用的 32 位十六进制形式则被保留。我用一个一次性容器做了对照（[探针脚本](control/machine-id-probe.sh)：拷入前无此文件、拷入后是我的文本、启动后变成 `b4ddda98…`），用后已删。产品身份是每次安装各自生成的（两轮的加密钥分别是 `14c98573…` 与 `553d54ad…`），本轮证据不依赖 machine-id；之后的场景改用 32 位十六进制。

## 未做

Core 的安装中断（postinst 进行中被杀）、purge 中断、发布代/暂存恢复输入那条路径（标签前原件不在本机）、Artemis 换版中断；本轮的解包用的是同版本包，不同版本的升级中断未做。容器用后删除，其余环境不变。完整 **6/12**。
