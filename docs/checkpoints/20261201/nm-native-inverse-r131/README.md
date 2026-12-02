# R131 退役后按当前内核代际核验原生逆向

2026-12-02，补父项 #3、#5、#6、#12。完整通过仍为 **3/12**（#2、#10、#11）。

## 正式制品与升级

Agent `80db9344e020dc4b427f69caf78a874076155174` 新增本机 Root 的 `native-nm-startup <原接管 ID> retired-inverse-review`。入口核对原号、令牌、退役回执和同 Root 的原生租约，在共享锁下复查停机的 Core、当前 NetworkManager 配置、检查点、已确认的防火墙规则及物理代际。生成批次时从原始记录读取所选规则的完整 Netfilter 参数，用当前已核准的受管句柄和外方相邻规则定位。共享规则的顺序、表达式与原始参数均参与核验。结果返回批次和编码后字节的摘要。[原始制品与源码](artifacts.tsv) · [运行身份](case.tsv)

Rust 1.95 从已登记的 Git 提交和正式协议源包离线构建，按 `native-nonroot-v1` 打包。配对检查涵盖 Debian 版本顺序、ARM64 ELF、Core loader、内嵌 Java bridge 和正式启动模板。沿用 R130 已核证的 Core API2 和 Networking。首次 macOS 编译暴露出本机连接处理无条件读取 Linux 专有字段的问题，修正平台条件后，两项定向回归通过。Linux ARM64 同一发行源码的接管、逆向、冷启及系统变更锁回归为 42 项通过、2 项忽略、0 失败。[首次编译](host-compile-first.log) · [本机回归](host-tests.log) · [正式打包](agent-package.log) · [Linux 回归](linux-inverse-lineage.log)

本轮只使用 R130 的独立 Ubuntu 26.04 ARM64 Parallels 网关。先保存已退役状态的关机快照，再走已装的维护入口，用原初始化和一个新的维护号保留式升级。维护意图由 `UNKNOWN` 到同号 `APPLIED`，两件包版本匹配，升级期间 `unitStarted=false`。随后的冷启保持原租约、确认指针、退役回执、业务归档和双 WAN NAT。Core 仍由启动条件停在 PID 0，Agent 与 NetworkManager 正常。[升级过程](approved-upgrade.log) · [冷启实测](candidate-cold.log)

## 实机核验的批次

错误原号和错误令牌均被拒绝。正确原号连续两次返回相同的 `RETIRED_INVERSE_REVIEWED`。当前内核代际 3 的批次含 120 条命令，线格式 28,732 字节。原退役回执和六份在用证据的文件身份与哈希在核验前后一致。用另一个程序从已保留的原始参数和这次冷启的实际回执逐条重建，得到同一批次 SHA-256。120 条中有 117 个句柄发生变化，43 条外方规则和 2 条自动 NAT 保持。[已安装 CLI 输出](candidate-review.log) · [独立重算](independent-batch.log) · [重算方法](check-batch.py)

## 实际内核执行与失败现场

在同一台隔离 VM 内新建网络命名空间。试验先核对安装版审查回执的批次和线格式摘要，再用命名空间自己的代际和实际句柄执行。VM 初始网络命名空间的表、规则顺序及句柄在试验前后一致。三个试验均使用独立目录、命名空间和启动代，每次结束正常关机。

- 首次夹具直接重建所有原始规则。内核在建立基线时以 `EINVAL` 拒绝第 100 条命令，涉及外方 mangle 链的 `conntrack/tcpmss`。检查留存的前后规则集均为空，逆向意图缺席。首个测试源码为 `891d352`。[首轮记录](kernel-r131a-run.log) · [原现场核定](kernel-r131a-diagnosis.log)
- 测试源码 `7911c40` 将基线构建改为安装版 Networking 的原模型发布和 Agent 的已确认防火墙恢复。首次运行使用 Root 默认组，读取归属 `root:kura-management` 的私有原证据被拒绝。核对原文件所有者、权限、链接数和已装服务的组后，使用相同测试二进制，按正式服务身份在另一新命名空间复验。[组权限拒绝](kernel-r131b-run.log) · [现场身份](kernel-r131b-diagnosis.log)
- 最终内核应答成功，独立命名空间的代际从 3 变成 4。120 条恢复规则逐条比对原始 Netfilter 表达式、参数和用户数据，43 条外方规则和 2 条自动 NAT 的句柄和原始参数保持。此项在真实 Linux 内核执行。已退役网关的正式入口本轮仅执行审查，网关自身的逆向派发和重启后的所有权交接继续沿原号验收。[最终内核回读](kernel-r131c-run.log) · [执行入口](kernel-guest.sh) · [命令退出码](exit-codes.tsv) · [最终关机](kernel-r131c-park.log)

后续需在正式网关原 Root 下将审查结果绑定一次性逆向意图、当前启动代和代际，验证内核应答、完整原始参数回读、超时或失联时的同号核定。还需验证逆向后下次启动的发布方、自动 NAT 归属以及再次接管。公开记录保留上述缺口，完整父项计数维持 3/12。

保留 R130 关机快照、原网关、原号回执、当前制品与两代测试 ELF。仅清理已比对且无消费者的四份暂存 ELF，目录减少 142652 KiB，宿主实际可用空间增长 142628 KiB。[清理计量](cleanup.tsv)
