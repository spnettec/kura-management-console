# R105 绑定 NetworkManager 写入审查与当前 Kura 所有者

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

Agent 提交 `f1876ac9aa1822d8a22638c79e3675b0a8b1e8ef` 使用 Rust 1.95、已发布的协议 crate 和 `native-nonroot-v1`，从 Git 归档构建 Agent 与同版本配套观察包 `0.1.0~r105.1.f1876ac-1`。Debian 版本顺序高于 R104。Core 与 Networking 采用 R37 登记的原 ARM64 制品，安装前逐件核对 SHA-256。本轮实装 JDK 21，核对 R37 API2 JAR、Agent 发布与运行 ELF、Java bridge、Core 装载脚本和两份 writer 单元摘要。[源码与制品摘要](artifacts.tsv) · [Agent 构建记录](agent-build.json) · [配套包构建记录](observer-build.json) · [版本和单元](guest-version-pair.log)

新 Ubuntu 26.04.1 ARM64 Parallels `035cc274-bec4-40c7-9601-f8ee114cd22e`，4 GiB，系统 Root `2050:2`，boot `5840d8e3-0a73-4308-b5b6-a22b6e061f64`，隔离测试目录 `/srv/yofc-r105`。保留 R37 原关机快照，在新 VM 专用快照完全关机还原核对后才启动并轮换机器与 SSH 身份。仅副网卡交由 NetworkManager，主路由前后逐字节核验一致。[克隆记录](parallels-clone-after-restore.json) · [新身份](new-identity.txt) · [原 VM 前](parallels-source-before.json) · [原 VM 后](parallels-source-final.json)

- Root worker 使用 Agent 传来的原系统变更锁，核对历史接管原号及原租约摘要。存在已提交的原租约时，Agent 从实际注册的本机 JVM 读取当前凭据。第二次 Root 审查再核对同一份租约、原操作、计划、镜像、CM 角色及已确认防火墙摘要和修订。Agent 再读一次以核对 JVM 注册世代仍相同。现行审查回执始终保持 `writeEnabled=false`。
- 新 VM 先装 Agent 再装 Core 和 Networking。通过正式本机授权取得 READY，确认 Kura Main 实为持原写租约的 Java 进程，Agent 以专用 UID 运行、无 capability、NNP=1，远程通道 OFF。实际 JVM 已注册时，允许读取缺少原接管记录的现场，回执为 `lockVerified=true`、`ownership=ABSENT`、`writeEnabled=false`。调用者附带伪造的 `owner` 字段被拒绝，`network.nm.prepare` 保持 `UNSUPPORTED`。[实机回执与载荷](guest-core.log) · [复验命令](core-live.sh) · [协议验证器](current-probe.py)
- ARM64 定向回归 **146 项通过**，另有 **5 项忽略**并保留原因。现行所有者比较使用合成授权数据，覆盖同一记录及原号、计划、镜像、CM 角色和防火墙变更。首次宿主命令缺少安装退出值，按实际状态读回，保留初始化原回执，再从正式入口安装 Core。[回归](linux-tests.log) · [首个命令与处理](first-invocation.txt) · [安装读回](guest-packages-readback.log) · [退出码](exit-codes.tsv)

只启动一台新测试 VM，验收后正常关机。R37 原快照、原 R21、R35 与其他原现场保持。保留制品、正式源码归档、验证器和测试 VM。仅清理本轮两个已确认无消费者且可重建的目录，目录计量减少 557708 KiB，宿主实际可用空间增加 71400 KiB。[关机](parked.txt) · [末次实装读回](final-installed.log) · [空间实测](cleanup.tsv)

下一轮需要由真实 Kura 正式接管产生原租约，实证 `CURRENT_CORE_VERIFIED`，再接通五种类型化动作，复验实际 NAT 和 R017 停机门禁。原 R102 的未决 `CHECKPOINT_INTENT` 保留在原 Root 和原号下。
