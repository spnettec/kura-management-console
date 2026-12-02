# R93 NetworkManager 原事务的停机门禁

2026-12-02。父项 #9 R017 的停机审查和 #12 配对制品补证。完整通过 **3/12**。

## 现场和制品

新 Debian 13.8 ARM64 OrbStack `01M8T9FK87QNXT4X7HEWDTCXZH`，Root `172:257`，初始化号 `bc9598d4-5d4b-49fe-babb-66669e51d95b`，JDK 21.0.13.1。按 Agent、Core、Networking/GWT/Deployment/Wires/Cloud 的顺序正式安装，再安装 Cockpit。使用已有 Java 配对制品，核对 Agent ELF、桥、Core loader、两处 API2、四个已装 JAR 和合法 Main。Agent `d85dfa9` 用 Rust 1.95.0 与固定协议制品重新编译，并以明确的 `native-nonroot-v1` 打包；Cockpit `0d69a42` 与之配对。两份后继包版本均高于各自的 R91/R92 制品。NetworkManager 保持运行。[现场和源码](guest-root.txt) · [Git lineage](lineage.tsv) · [Agent 包及 ELF SHA-256](agent-package.log) · [Cockpit 包 SHA-256](console-package.log) · [安装](installed.txt)

## 原意图与回执判定

实装审查增加 NetworkManager 协调事务及接管/模板两类状态。已验证的 Rust ELF 经封印后以网关专用 UID、零能力和 NoNewPrivs 读取原生状态。底层复用两个原有事务准入读取器；有原件时使用既有的系统变更锁，核验原意图和终态回执。输出只含 ABSENT、PENDING、SETTLED 或 UNVERIFIED 的公共状态。未决和无法核实均阻止申请停机。

第一次 Rust 测试发现，协调器会预建空目录，首次写入前可无锁。修正后沿原读取判定区分空目录、未决原件和缺回执。复验用当前协调器生产日志和模拟 NM 线协议，覆盖 PREPARED、WAIT_CONFIRM、原回滚回执和暂缺回执时的 UNVERIFIED。随后直接从准确的测试 ELF 复验现有协调和接管原件验证共 19 项。Python Agent、Cockpit 及已保留源转换共 111 项通过。[首次失败](rust-nm-test-attempt1.log) · [复验](rust-nm-test.log) · [原准入回归](rust-admission-regression.log) · [Python](python-tests.txt)

## 实装门禁

干净 Root 的实际审查允许停机。把同一轮 Rust 测试产生的 PREPARED 日志和对应原意图作为专用测试输入，原字节装入隔离来宾，专用 UID/GID 和文件模式匹配来宾 profile。原测试操作号为 `588b1e5a-f38a-49ae-82b6-448542611b2c`。实装 Agent 返回 PENDING，执行库仍核实为空，审查也确认无停机维护编号。真实 Cockpit 显示该状态并禁用停机。分别携带测试输入装入前的审查摘要和装入后刷新的摘要调用固定安装器，两次均返回 1，且未写入各自的停机编号。测试令牌保留在私有夹具中。[干净审查](clean.json) · [未决审查](pending.json) · [拒绝退出码和编号](refused.tsv) · [界面](gateway-network-pending.png) · [浏览器断言](browser.json)

前后核对 NetworkManager、Core Main 和 Agent PID、开机策略、NetworkManager 活动配置与默认路由，及远程决定和执行库摘要一致。测试日志与原意图摘要保持。上述实装证据覆盖停机门禁，协调器日志由模拟 NM 后端的测试产生。真实已接管环境上的 NM 命令发起、确认和回滚仍随网络父项验收。[前后实测](before.txt) · [样本摘要](fixture.sha256) · [退出码](exit-codes.tsv) · [复核脚本](verify.py)

## 停放

已关闭 R93 的测试通道和 VM，保留来宾、私有样本、正式 DEB、ELF 和来源清单。原 R21 及 R35 仍按身份运行。仅清理无消费者的源码导出和 COW Rust 构建目录，目录计量减少 661,388 KiB，宿主同期可用空间增加 154,732 KiB。Chrony 与 debugfs 来宾失败单元已留证。[停放](gateway-parked.txt) · [空间](cleanup.tsv) · [关机前核证](pre-park.txt)
