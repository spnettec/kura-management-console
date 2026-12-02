# R98 真实首次绑定未决时的 Cockpit 停机门禁

2026-12-02。父项 #9 增加真实未决业务证据，#12 增加当前配对制品实装证据。完整父项 **3/12**。

## 现场和制品

- 新 Debian 13 ARM64 OrbStack `01M8TCNVEV4NXEBJ10DS5GF4JT`。从 Agent `28351ad` 和 Console `b2f0233` 正式打包，分别显式选用 `native-nonroot-v1` 和带 Cockpit 的独立安装器。两包均通过 Debian 版本顺序核对。Agent Rust 输入与 R93 一致，复用已验 ELF，正式包核对协议 crate、Java 桥及 Core loader。先装 Agent，再装 Core、Networking、GWT、Deployment、Wires 和 Cloud，来宾核对 API2、已装载荷及 JDK 21。 [来宾](gateway-id.txt) · [两包制品与 SHA-256](build-pair.log) · [七组件包](seven-candidate.sha256) · [合法运行载荷](final-runtime.txt)
- 独立 Rust/React 中心、PostgreSQL 和独立卷先完成 `setup pair → operations`。实际运行的 GWT 生成新的 CSR 和私钥，公开 CSR 由宿主隔离 CA 签发。中心登记叶证书后，实际浏览器将公开材料暂存给原申请。 [中心](center-identity.txt) · [先登记](center-single-register.json) · [实际 GWT 暂存](gwt-scheme-a-stage.png)

## 真实登记未决和门禁

1. 干净安装面显示远程 OFF、空执行库、首次绑定 ABSENT，允许停机。首次绑定由实际 GWT 提交一次。隔离探针只观察 Agent 自己的持久意图文件，文件出现且链接数恢复为一后，核对本机申请号再终止原 Agent 进程。原申请 `8aa2e116-e0c9-4a7f-bb21-fe381d0482f7`，原候选 `8808fe62-8075-4d74-b280-cd256eec5553`。持久意图已在，身份指针尚未发布。PID 1 记录原进程收到 SIGKILL，之后重启正式 Agent。 [原浏览器提交](gwt-original-bind-dispatch.png) · [干净审查](pre-enrollment-review.json) · [观察探针](observe-enrollment-cut.py) · [实际原件摘要](enrollment-cut.log) · [PID 1](agent-restart.txt)
2. 重启后通过实际本机 socket 查得 `agentAvailable=true`、`kuraAvailable=true`、`recoveryRequired=true`、`canEnroll=false`。Remote 为 OFF 且处于 `RECOVERY_REQUIRED`。Cockpit 读到 `First binding · PENDING` 并禁用停机。分别带干净审查摘要及刷新后的未决摘要调用固定停机入口，均返回 1，两个尝试号都没有落盘。 [原业务只读状态](original-status.json) · [实装审查](pending.json) · [界面](gateway-enrollment-pending.png) · [两次拒绝](refused.tsv)
3. 采样显示 NetworkManager 和 Kura Main 的 PID 跨 Agent 重启保持，停机拒绝前后三个服务的 PID、启动策略、未决文件、远程决定和执行库的 inode、权限及摘要逐项一致。中心仍为代际 1、原登记指纹、离线。原 PENDING 记录保留在本轮来宾，后续只在原 Root、原申请和候选号上核定。 [门禁前](before-gate.txt) · [门禁后](after-gate.txt) · [原中心回读](final-registered.json)

## 失败、发行缺口和停放

首轮传输的 tar 排除规则也排除了新 Agent 包，来宾在 SHA-256 校验前置步骤退出 1。查明原目标路径为空且没有安装后，只补送缺件，在同 Root 走正式 APT。初次 GWT 在已有 peer 和材料授权、缺本机远程开关授权时未获得登记入口的预期状态。核对没有任何 CSR 派发及绑定意图后，走正式维护停机、显式授权、同号激活，随后用原已改密管理员会话从正式界面生成新 CSR。第一次只读控制器调用误加 Python `-I` 导致本地模块未加载，按实际 Cockpit 的启动形式复验。 [传输失败](gateway-transfer-first.log) · [授权前](authorization-before.json) · [原授权](authorization-granted.json) · [激活](authorization-activated.json) · [退出码](exit-codes.tsv)

来宾 NetworkManager 1.52.1 的系统 D-Bus 读出成功。现行非 root Agent 的正式本机 socket 对 NM inspect 和 ownership status 返回 `UNSUPPORTED`。当前 runtime 的委托环境门禁要求另有正式 typed broker。这是内部发行缺口，实际 NM 委托的停机、写入、确认和回滚继续待验。 [实际服务和接口回执](native-backend-boundary.txt)

本轮 VM、中心及独立 PostgreSQL 正常停放，保留原未决记录、正式制品和卷。R21 VM 和 R35 三容器继续运行。只清理可从 Git 再生且无消费者的源码导出。 [资源状态](gateway-parked.txt) · [容器与卷](container-parked.txt) · [实际空间计量](cleanup.tsv)
