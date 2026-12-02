# R137 退役网络交还发布入口与 Core 升级后的围栏失配

父项 #3、#5、#6、#12 增量。完整闭环 3/12。R133 在 Core 升级后拒绝原号来源核验，交还未发布。

## 实现、制品与现场

Core 的 nm-handback review、publish、continue、status 入口校验已暂存的候选、原最高快照、静态 IPv4 地址差异、原退役和 NM 事务。Agent 增加 retired-handback-source-fd，使 Core 和 Agent 能在同一份已加锁的文件描述符下读取来源。Core 提交 1b931b3393、665fc217e4、9f73769264，Agent 提交 b58b456。使用 JDK 21 独立 Maven 缓存、正式 Core reactor 和 Debian 打包，Rust ARM64 使用 native-nonroot-v1。包 SHA、配套 bridge、API JAR、实装脚本和命令退出码见附件。[三份正式包](artifacts.tsv) · [包和载荷](core-installed-pair.log) · [配套输入](pair-inputs.log) · [退出码](exit-codes.tsv)

首轮回归中 28 项因测试启动缺少已构建仓库参数失败。修正测试入口后两组分别通过 43 和 28 项。对最终登记提交另行复跑交还投影、恢复输入、启动和 cohort 共 50 项，全部通过。[71 项回归](core-regression-repeat.log) · [最终提交复跑](final-revision-regression.log)

本次仅操作 R133 Parallels，VM UUID 90612c5a-f944-407b-9660-15e82d3d42d0，系统 Root 2050:2，writer Root 2050:2883592。原接管号 bb32c2de-d4fb-4cf6-8bc0-1d5b34fce233，原 NM 事务 cd2c5ad6-1295-48c8-81b6-9e6d982e567c，Core 暂存号 rec-f31bdc22-e56a-4908-a0a4-5e7f8748cb19。Agent 维护号 405cc8ff-7a04-460d-a782-7064be0b2941 经正式维护入口到达 APPLIED。保留关机快照后，Core 正式解包到 iU，再 configure 成功，MainPID 为 0，原计划和原普通快照 SHA 核对通过。[Agent 升级](approved-upgrade.log) · [升级前关机快照](retained-snapshot.json) · [Core 升级](core-upgrade-result.log)

## 实际拒绝及边界

升级后冷启，错误令牌、错误事务、正确令牌与正确事务三次核验都退出 1。第三次返回 original startup parent was replaced。再次冷启只读对照原启动意图，定位到 /opt/eclipse/kura/framework 的原 inode 1310725 已变为 1311374，设备号均为 2050。新目录缺失 network-owner-agent 和 firewall-owner-agent。另三处父目录身份匹配，Core 交还日志缺席。未执行发布、注入发布中断、交还写者、启动 Main 或重放任何 UNKNOWN。[实际拒绝](post-upgrade-source.log) · [各目录实测身份](parent-identity.log) · [只读核验程序](observe-parent.py)

原机保留升级后的失败状态，升级前的冷快照单独留存。下一步修正 Core 升级对已接管 framework 原目录和围栏身份的处置，另在候选先装的独立新 Root 验证交还发布与冷续接。继续使用原 R102、R134 的各自边界。验后 R133 已关机，既有 OrbStack 与 Docker 运行集核对一致。清理仅涉及由留存正式包生成的最终解包校验目录。[关机核验](diagnose-park.log) · [目录计量与宿主空间](cleanup.tsv)
