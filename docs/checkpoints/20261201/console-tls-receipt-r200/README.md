# R200 已配置中心的 TLS 激活回执门禁与原件恢复

核证父项 #7，关联 #8、#12。R193 的已发布引导半凭据和原 CSR 首装续接、R194 的活跃后继叶证书缺件分别沿用原回执。本轮补验活跃后继证书与选择器完好时，原激活回执缺失或内容不符的处理。[R193](../console-published-identity-r193/README.md) · [R194](../console-active-tls-r194/README.md)

## 制品与现场

使用正式 ARM64 镜像 `sha256:76758d6f3aee03519695fe02760ddeef46ff727f5e82c44ee5118d78d2c51af9`，源提交 `bb9f3c6ba3b04b5b59abc79798a60977e1c17afa`。镜像输入和入场提交 `a4d37252f3e280eea943e2dc6e5f5de19cf63805` 一致，实际 PID 1 为 UID 999。独占中心 Root 为 `39:12608885`，独立 ARM64 PostgreSQL，内网和卷均有 R200 归属标签。只经本机回环验证实际 HTTPS 和 gRPC TLS，测试 CA 独立于中心。[源流](image-lineage.tsv) · [实际载荷 SHA-256](runtime.txt) · [容器和内网 ID](scene.tsv) · [Root](root-baseline.txt)

浏览器以正常 React 首装入口派发一组 pair 和 operations，生成独立后继 CSR `2e24c7ae-8946-474f-a607-93bd2d50a14a`。由现场外部测试 CA 签发，再经 React 上传和激活一次。后继证书 DER SHA-256 为 `bcc995a9776ac59c1fc33d11e62d1b96615cdcfe0259cf3107b7b2963e0ffda0`，HTTPS 和 gRPC ALPN h2 均实测。[派发与回读](verified.json) · [公开 CSR](successor-public.csr) · [公开签回](successor-public.pem)

## 本轮通过的条件

| 现场条件 | 实测行为 |
| --- | --- |
| 原激活回执缺失 | 正常停机后，同卷移入保留目录，原 inode 与 SHA-256 保持。原容器冷启为 READY，HTTPS 和 gRPC 双端仍出示活跃后继证书。全新 Chrome 自动找回原激活号 `361f3850-e99d-4bd8-8711-21934a68dd51`，界面和 API 均为 `UNKNOWN`、`observedActive=true`，激活按钮禁用。正式 `installation-maintenance-check` 退出 1，回执路径仍为空。[浏览器记录](browser-missing.json) · [界面](browser-missing.png) · [维护结果](missing-maintenance.log) · [文件清单](missing-stamps.tsv) |
| 同号有效 JSON 的请求内容不符 | 在同一卷停机时放入一份 mode 0600、原 operation ID、不同 `expectedGeneration` 的回执。正式进程仍 READY，两端仍出示后继证书。全新 Chrome 仍恢复原 ID 并显示原请求为 `UNKNOWN`。维护检查退出 1 并指出回执无效，故障记录保持原摘要。[浏览器记录](browser-mismatch.json) · [界面](browser-mismatch.png) · [维护结果](mismatch-maintenance.log) · [故障记录](nonmatching-activation-receipt.json) |
| 原回执同 Root 归位 | 保留不符原件，恢复原回执路径、inode 和 SHA-256。原容器冷启 READY，维护检查返回 0。新浏览器读原激活 `APPLIED`、`observedActive=true`，解除原号阻塞。原上传为 `APPLIED`、原 CSR 保持 `STAGED`、原首装为 `APPLIED`。初始与最终系统文件清单及 PostgreSQL 安装号、唯一管理员、系统标识逐项一致。[归位原件](restored-receipt.tsv) · [浏览器记录](browser-cold.json) · [界面](cold-original-activation.png) · [文件清单](restored-after-start-stamps.tsv) · [数据库](restored-db.txt) |

两次故障和最终冷读的浏览器合计零次 Settings 写调用。故障期使用故障前已签发并激活的 TLS，维护门禁拒绝验收包维护。gRPC 实测为证书及 HTTP/2 协商。两个退出码 1 均为指定拒绝，其余检查为 0。[命令退出码](exit-codes.tsv)

## #7 剩余范围和资源

继续核证已配置中心的其他缺件和续期故障、早于 R55 的首次 TLS 原现场，以及主机、原生实例和容器其余部署故障状态。R195、旧 R197 与 R199 未决操作的正面原件仍需各自原 Root、原 ID、原围栏。先按原条件对齐中心冷启缺件矩阵与发布回执，复用已验场景。完整闭环 **3/12**，#7 新增两类活跃 TLS 回执故障及一条原件恢复证据。[当前父项台账](../current-parent-audit.md)

R200 中心和 PostgreSQL 均正常停机，卷、对应独占网络和去敏证据保留。R190 容器原 Root `246:12555351`、PID 与启动时间一致，R21 原 Root 和 boot 一致，运行测试 VM 仍为 R21。工作区清理减少 0 KiB，测试期宿主可用空间净减少 39,724 KiB。[关机](parked.tsv) · [R190 原 Root](r190-root-readback.txt) · [既有现场](protected-after.txt) · [运行测试 VM](after-orb-running.tsv) · [宿主计量](space.tsv)

`shasum -a 256 -c SHA256SUMS` 可校验证据文件。运行 `python3 verify.py` 核对原号阻塞、终态、证书、原件与数据库。control 保留现场执行脚本，固定 ID 和卷标签只对应本轮。
