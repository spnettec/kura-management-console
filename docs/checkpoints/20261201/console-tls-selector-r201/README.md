# R201 活跃 TLS 选择器缺失的拒绝与同 Root 原件恢复

父项 #7，关联 #8、#12。R193 的已发布引导凭据、R194 的活跃叶缺件、R200 的激活回执门禁沿用各轮原件。本轮验证已经有正式激活历史时，缺失 `tls-runtime-active.json` 的启动、观察和维护行为。[既有 TLS 证据](../console-tls-receipt-r200/README.md)

## 失败与修复

原正式 ARM64 镜像 `sha256:76758d6f3aee03519695fe02760ddeef46ff727f5e82c44ee5118d78d2c51af9` 来自 `bb9f3c6ba3b04b5b59abc79798a60977e1c17afa`。入场提交 `924870dfba0c6b489132151d22d100179acf60ab` 的生产构建输入与其一致。正式 React 在新安装号下完成一次 pair→operations，经外部测试 CA 签发 CSR 后继并激活。[原镜像源流](image-lineage.tsv) · [实际载荷](runtime.txt) · [原始成功链](verified.json)

在同一独占 Root `39:12611440` 正常停机，只将原选择器按原 inode `39:12613061` 移入保留目录。旧正式中心实际重新启动并生成替代选择器，HTTPS 和 gRPC ALPN h2 回退至首装证书。原激活 `ed80f042-9034-4629-a6de-519032e36fc0` 仍有 `APPLIED` 回执，`observedActive=false`，维护检查返回 0。全新浏览器实际读回这些状态。原激活及 CSR 文件保持，复现后原选择器已按原 inode 和摘要归位。[替代选择器](recreated-selector.json) · [浏览器](browser-rollback.json) · [界面](browser-rollback.png) · [旧维护结果](old-maintenance-check.txt) · [归位](old-restored.tsv)

修复提交 `fd1f9063b59f96f3baedf08ea8475eaa8f3db881` 将读取选择器的检查用于正常启动、就绪指纹观察、维护 HTTPS 和正式维护检查。已有激活 intent 或 receipt 时，选择器缺失会返回错误。首次尚无激活历史的启动继续经过原初始化入口。针对缺失回执或意图的单侧历史，回归也验证读失败和原件归位后的原代恢复。[修复前回归](selector-regression-before.log) · [修复后完整 console 单元回归](console-unit-after.log)

## 正式 ARM64 制品

从修复 Git 提交的归档输入和仓库 Dockerfile 正式构建，未使用工作树输出。发行工具再次读取归档核对镜像和二进制。已安装中心实际 UID 999，ELF 与新发行回执匹配，三份 React 文件逐件保持原摘要。[构建](formal-build-history.txt) · [运行载荷](fixed-runtime.txt) · [发行回执](formal-image-receipt.json)

| 制品 | SHA-256 |
| --- | --- |
| ARM64 镜像 ID | `1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` |
| 正式离线归档 | `69162715e180ad788f78b44fe9bc58a08df58dce121ee1d6c28f4e8dd5177b7e` |
| 实装 Rust ELF | `2f0d37f79cafb00e0000c509c7ccaf4f598c73536518b082afba516291675ed2` |

正式归档和原始发行回执保留于工作空间 `.management-restart-20261201/console-tls-selector-r201/artifacts/`。归档实际大小为 61,632,430 bytes。未进行 amd64 构建。

## 本轮通过的条件

| 条件 | 实测结果 |
| --- | --- |
| 新正式镜像消费原 Root | 原旧容器停机后，由新镜像独占挂入同一个中心卷，PostgreSQL 和原公开地址保持。新镜像在故障前正常 READY，维护检查返回 0，原全部文件与旧基线一致。 [新进程](fixed-before-process.tsv) · [文件](fixed-before-stamps.tsv) |
| 原选择器缺失 | 新正式中心退出 1、PID 0、OOM=false，报告需恢复原选择器，HTTPS 握手失败。用只读卷运行正式 `installation-maintenance-check` 同样退出 1。原选择器未重建，激活 intent、receipt、CSR、配置及私钥逐件保持原 inode 和 SHA-256，数据库保持。 [进程状态](fixed-fault-state.tsv) · [正式拒绝](fixed-fault-native.log) · [维护拒绝](fixed-fault-maintenance.log) · [文件](fixed-fault-stamps.tsv) |
| 原件归位后同 Root 恢复 | 原选择器按 inode `39:12613061` 和摘要归位，新镜像冷启 READY。正式维护返回 0，新 Chrome 读原激活为 `APPLIED` 且 `observedActive=true`、原号阻塞为空。两端呈现原后继证书 `764e3913363e20853b5302eee1116fbf90ca9edc40ac6465a024abdc7b9945a6`。原 CSR `ee95abbb-5a8e-45a1-bffb-cb5ada3cd2e2` 保持 `STAGED`，原上传和原首次配置保持 `APPLIED`。界面没有发送 Settings 写调用。 [原件归位](fixed-restored.tsv) · [浏览器](browser-cold.json) · [截图](cold-original-activation.png) · [最终文件](fixed-restored-stamps.tsv) · [数据库](fixed-restored-db.txt) |

console 单元回归 129 项通过、53 项按既有条件跳过。修复前定向回归实际运行 1 项并退出 101。最初带 `--exact` 的短名称过滤没有匹配测试，随后已去掉该过滤并取得失败原件。停放时初次进程命令校验误用了绝对路径而退出 1，按相同 PID 的实际相对路径核对后正常停机。正式启动与维护检查的预期拒绝均按退出码 1 记录，HTTPS 不可用的 curl 为 35。[全部退出码](exit-codes.tsv)

## #7 条件与缺口

已增加“已配置中心活跃 TLS 选择器缺失”的正式失败修复与同 Root 原件恢复证据。R193、R194、R200 的各项成功继续沿用原件。本轮 gRPC 验证证书和 HTTP/2 协商。

剩余现场核证包括活跃选择器内容损坏、所选后继私钥或客户端 CA 缺失等配置材料错误，以及主机、具名实例、容器其余部署故障。早于 R55 的首次 TLS 原现场资料继续记为缺失。R195、旧 R197、R199 的未决原号需在各自原 Root 和原围栏核定。完整闭环仍为 **3/12**。[原始 #7 条件与当前台账](../current-parent-audit.md)

## 停放与空间

旧中心、新中心、PostgreSQL 均正常退出 0，两个中心卷消费者均已停机。中心状态卷、数据库卷、独占网络、旧替代选择器和原回执均保留。R190 的 Root `246:12555351`、PID 与启动时间，以及唯一运行测试 VM R21 的 Root `96:257` 和原 boot 前后一致。[停放](parked.tsv) · [原现场](protected-after.txt) · [测试 VM](after-orb-running.tsv)

只清理本轮构建已结束且可回收、非共享的 Rust BuildKit 缓存 `pkvmboq8sje1mhg0m0q35y653`，引擎计量 1.197 GB。工作区目录减少 0 KiB，清理窗口宿主可用空间净减少 300 KiB，整轮宿主可用空间净减少 1,863,084 KiB。现场目录最终计量 61,896 KiB，包含保留的发行归档。[精确清理目标](cache-selection.json) · [清理返回](cache-prune.log) · [窗口计量](cache-space.json) · [全轮计量](space.tsv)

执行 `python3 verify.py` 可核对原号、TLS 指纹、文件 inode、数据库和现场连续性，`shasum -a 256 -c SHA256SUMS` 可校验去敏原件。去敏日志已去掉行末空白，原始日志保留在现场。control 留存本轮现场脚本，路径及固定标识对应本轮独占现场。
