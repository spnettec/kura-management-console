# R191 · 固定交接满额回执与 GWT 历史边界

父项 #7，关联 #1、#12。完整签收仍为 **3/12**。沿用 [R190](../handoff-capacity-r190/README.md) 的真实 32 份满额样本。R190 的原现场和原号保持。本轮用独立 Debian 13.7 ARM64 systemd 容器 `793e3acb2086efdcea39290f61304b1805dd164523453bd128f06a21d4417d89` 实装新包，Root `1048610:12570604`。[现场](scene.log) · [包源流和 SHA-256](package-inputs.tsv)

## 修复与回归

- Core `5a188710ed98fdb112dc5547cd6f1fd181eb802c` 修复满额时 GWT 本地意图缺少 Root 终态。原业务号未入库且发送日志仍有空间时，Root 在原锁内记录签名的 `NOT_ADMITTED`。原号失去派发资格，继续走 GWT 现行未发送回执。满额旧实现回归退出 1，修复后 ARM64/JDK 21 容量套件 23 项通过，包括缺失原件的旧 INTAKE 保持未决。容量回归使用正式 Root 存储、签名与配额计算，建模运行进程身份及历史填充。[失败栈](baseline.log) · [容量回归](capacity-regression.log)
- GWT `8899f7d7bb14f1341a0330d4e3a621aea3852f7b` 修复关闭历史达到 32 条后无法更新当前工作流。只有经原号确认已结算的步骤才进入最近记录。浏览器保留最近 32 条，服务端保留原始回执。正式 JDK 21 reactor 558 项通过。[GWT 构建](gwt-build-summary.txt)

## 正式制品与实际界面

Core 和 GWT 分别使用新的 Debian 升序制品。先装 Agent 后装 Core，七包 273 件载荷逐项与发行包相符。Core 内 Python 脚本与提交 SHA-256 相同，两份内嵌 API2 JAR 摘要一致。GWT 登录实际由持 FD 9 写租约的 Main 提供。[Core 制品](core-package-check.log) · [GWT 制品](gwt-package-check.log) · [实装载荷](installed-payload.tsv)

实际浏览器先签发并撤销原号 `d1b0f9be-9e4e-4c56-b9a8-5fc66f7c686b`。为定点测试浏览器存储边界，在新测试会话仅设置 32 条合成的本地已结算历史，随后由正式界面查询真实原号并确认重新发放。按浏览器断言，最近历史仍为 32 条，新结算原号进入末尾。正式 GWT 签发新号 `03b78a04-6309-49c9-8130-5855777dd088`，独立 HTTPS 撤销并按原号核对两份回执。原 Root 实有两份真实授权与撤销回执，发布和启动记录均未生成。[浏览器验收实现](browser-acceptance.mjs) · [原号操作](steps.jsonl) · [Root 回读](post-rollover-native.json) · [界面](gwt-rollover.png)

独立 HTTPS 归档第一份撤销凭据，原归档号为 `0c7fcd7d-2f61-4c77-b84b-5543489bfc32`。GWT 正式采纳同号证明。Core Main 从 PID 3046 重启到 4687，写租约 inode 578、Root、两份原回执、原业务、Agent invocation 和源密钥文件一致。新浏览器从独立 HTTPS 核对原撤销和归档号。隔离容器已正常关机退出 0。[归档](browser-archive.json) · [GWT 证明](browser-adopt-local.json) · [冷读](browser-cold-read.json) · [重启后 Root 状态](cold-native.json) · [停机](park.log)

首轮浏览器遗漏专用 relay，登录前退出 1，零授权操作。修复传输后，两份真实新授权及撤销均已送达并核对，第二轮在浏览器验收截图写入后因报告名碰撞退出 1。随后只读核对这两个原号，补得原件。构建包装脚本首次交接因并发编辑退出 2，正式 Maven 打包退出 0，沿原输出归档。首次 Core 包校验期望名抄错，按原包元数据纠正并复验退出 0。[退出码](exit-codes.tsv) · [首次浏览器失败](browser-rollover-before-relay.json) · [报告名冲突](runner-rollover-wired.log)

当前包的满额拒绝已通过 ARM64 回归，真实浏览器的本地历史边界及同 Root 归档读回已通过。当前正式包在 32 份真实活动原件下从拒绝到归档再补位的整条链仍待验。R190 原 UNKNOWN 保留。#7 其余原条件继续按父项台账核对。

确认正式包摘要、干净构建提交、无运行构建或挂载消费者后，清理本轮两份独立构建工作树和 Maven 写缓存。目录块计量减少 2,165,608 KiB，宿主可用空间增加 1,406,104 KiB。正式包和 R191 冷读原件保留。R190b 原容器保持运行，R21 是唯一运行中的测试 VM。[空间计量](cleanup-space.tsv) · [发行包复核](artifact-recheck.log)
