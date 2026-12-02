# R91 Cockpit 网关停机前审查

2026-12-02。补证父项 #9 R017 和 #12。完整通过 **3/12**。

## 现场和制品

新 Debian 13.8 ARM64 OrbStack，VM `01M8T7JRD6XQCMMFEK4XDXA0PN`，Root `169:257`，初始化 `c417b272-b201-425e-a4a0-44f5ab0991cf`，OpenJDK 21.0.13.1。按 Agent → Core → Networking、GWT、Deployment、Wires、Cloud 的顺序安装，再安装带 Cockpit 的正式安装器。校验来宾 Root、启动 ID、包版本、Agent ELF、桥、Core loader、两处 API2、Core 清单及四个 JAR 载荷。检查了 Main 的 Java 进程和文件描述符 9 上的写租约，同时确认 Agent 以专用账号运行、零有效能力、`NoNewPrivs=1`。NetworkManager 保持 active。[现场](guest-root.txt) · [制品 SHA-256](seven-candidate.sha256) · [安装与载荷](installed.txt)

Agent `da15b922548f527c047faec68361f1503d25f129`、Cockpit `c895b7b7199a10f386edfa9d996a91476b80ba6e`。Agent 使用明确的 `native-nonroot-v1`，按照登记清单装配，版本高于 R88。Rust 的构建输入与 R85 登记版本相同，复用 R85 的 ELF 并与 R88 DEB 中的 ELF 逐字节对照。其余六个 Java DEB 沿用 [R90 的配对制品](../batch-gwt-r90/README.md)。本轮重打包 Agent 和 Cockpit 安装器，无新的 Rust 或 Maven 编译输出。[Git lineage](lineage.tsv) · [打包入口](build-pair.sh)

## 正式入口核证

- 真实 Cockpit 通过 HTTPS 登录并提升为本机管理员。审查读出同一安装 ID，显示身份未绑定、远程通道明确关闭、执行库为空及 16 个事务域均无记录。页面的状态播报保留按键焦点，本机网关和中心维护区分别使用对应帮助说明。普通用户在同一安装不能读取维护详情，直接调用安装器以 1 退出。[管理员截图](maintenance-admin.png) · [普通用户截图](maintenance-viewer.png) · [浏览器断言](browser.json)
- 审查只使用已装 Agent 的固定入口和配对检查器。用专用账号读取经过哈希校验的执行库副本，只返回按状态分组的计数。真实执行库、WAL、SHM、远程决定、Main/Agent 的 PID、两路 socket 和开机策略在审查前后逐项一致。[审查 JSON](after-review.json) · [服务与数据](after-service-data.txt)
- Agent 147 项、Cockpit 安装器 41 项通过。另以隔离文件测试核证两代身份字段投影、`RUNNING` 与 `UNKNOWN` 的计数、读取期间出现事务的拒绝、软硬链接的拒绝，以及数据库未核实与已核实为空的区别。本轮实机属于干净 Root，上述未决状态以契约测试验证。[测试结果](test-results.txt) · [退出码](exit-codes.tsv)

## 失败与修复

第一次 Agent 契约运行的新增测试引用了入口局部的 `legacy`，改为从 `setup` 导入后全组复验通过。首次 Cockpit 打包脚本遇到 macOS Bash 的空数组加 `nounset`，改为让挂载数组始终包含工作目录。首次 Agent 打包将协议包挂载成通用文件名，正式构建器根据发行回执拒绝；改用登记文件名后核对原协议修订与摘要并通过。Cockpit 预检版发现重复的帮助元素 ID，正式安装版修正后验证两处帮助内容各自对应。

首个只读探针用了安装器未使用的 Python `-I`，依赖加载失败。改用与 Cockpit 相同的命令后拿到报告，并按报告修正探针预期为明确 OFF。首次浏览器运行时 SSH 前转随命令会话退出，确认端口已释放后用前台会话重开，并核对来宾与前转端提供同一 HTTPS 证书。其后两次浏览器检查通过。此 OrbStack 来宾还记录了 Chrony 的 `adjtimex` 权限拒绝、dnsmasq 的 53 端口占用和 debugfs 挂载失败，仍按各自的原台账核证。[来宾失败单元](failed-units.txt) · [日志](failed-unit-log.txt)

## 同 Root 后继复验

后继 Agent `b5e0b86` 和 Cockpit `61ec3e3` 使用十进制字符串传递绑定代际。原 Rust 合同接受至 `9223372036854775807`，此值在浏览器数字中无法无损表达。两端契约用该上限核对精确值，实机继续使用原未绑定身份。[完整修订](generation-pair/lineage.tsv) · [后继包 SHA-256 和测试](generation-pair/package-results.txt)

从完全关机启动，确认 Root 和机器摘要与首轮一致，boot ID 更新。首次停机打断 Main 的启动控制进程，核对无持久原号及包变化后，走正常启动入口核证 Java Main 与写租约，才正式停机。后继包第一次进入维护预检时，来源目录归属 `501:50`，被管理员安全门拒绝。核对正式意图尚无、包仍为旧版、原执行库和远程决定摘要一致，将同一 DEB 暂存到 Root 所有的专用目录后，用同一操作号 `96263353-7226-4279-8870-fd1d854295c1` 完成准入。[启动中断核定](generation-pair/stop-attempt1-state.txt) · [归属门禁核定](generation-pair/prepare-attempt2-state.txt)

沿正式 `prepare-material-kura-source-update` → `dpkg --unpack` → `dpkg --configure` → `complete-source-update` 续接，原号从 UNKNOWN 正式读到 APPLIED，配置完成后核对执行库与远程决定摘要未变，再明确启动。新版 Agent READY，仍沿用原 GRANTED 授权和初始化号，Main 持写租约。安装了相互匹配的后继 Cockpit 和 Agent，在新浏览器会话复验管理员读回、普通用户拒绝及审查期间进程与数据不变。[后继续接日志](generation-pair/upgrade.log) · [READY 与原授权](generation-pair/overview.json) · [浏览器与服务状态](generation-pair/browser.json) · [退出码](generation-pair/exit-codes.tsv)

## 停放和后续

测试通道已关闭，R91 VM 正常停放。R21 VM 和 R35 的三只容器按名称与 ID 复核。两次仅清理无消费者的临时源码导出，目录分别减少 184,904 和 191,768 KiB，宿主同期可用空间分别增加 188,328 和 217,656 KiB。来宾、正式制品和可复核原件保留。[最终停放](generation-pair/gateway-parked.txt) · [首装空间计量](cleanup.tsv) · [后继空间计量](generation-pair/cleanup.tsv)

R017 接下来需要将已核实的审查与停机前持久原意图关联，并走明确停机、同号只读核定、导入或授权、单独显式激活。需要在真实未决执行、持久意图已写但停止结果丢失和错误现场的路径核证，原流水按各自 Root 与围栏继续保留。
