# R194 已配置中心的活跃 TLS 叶证书拒绝与同 Root 复机

父项 #7，关联 #8、#12。[R193](../console-published-identity-r193/README.md) 已覆盖已发布的引导半凭据和首次配置的原 CSR 续接。本轮在新中心验证已配置、已激活后继证书的边界。已有 R193 和 R88 场景沿用原回执。

## 正式制品与独占现场

现行 ARM64 镜像 `sha256:76758d6f3aee03519695fe02760ddeef46ff727f5e82c44ee5118d78d2c51af9`，构建提交 `bb9f3c6ba3b04b5b59abc79798a60977e1c17afa`。镜像构建输入与入场提交 `64b9836` 一致。实装 ELF 与三份 React 载荷的 SHA-256 与 R173 一致，实际 PID 1 使用 UID 999。中心卷 Root `39:12588371`，PostgreSQL 数据卷和容器内部网络独占。固定容器的两个端口经本机回环转发，浏览器使用现场证书公钥验证。未启动新测试 VM。[镜像源流](image-lineage.tsv) · [实装载荷](runtime.txt) · [现场](scene.tsv) · [Root](root-baseline.txt)

## 本轮通过的条件

| 条件 | 实际结果 |
| --- | --- |
| 生成独立的已配置中心和后继 TLS | 独立首次配置 `30db7c98-8a8a-48e8-b8d4-59a8450e1ca3` 正式派发一次，PostgreSQL 一条安装和一位管理员。已配置 React Settings 生成 CSR `e47dc2b7-ae1e-48f4-87c0-64a40d345ca8`，外部隔离 CA 签发，上传 `91ab1207-6182-45e3-aed6-8a04cf26500d`，确认并激活 `264d8d12-db96-4758-917d-98a3706b7016`。暂存时两个监听端仍出示前证书，激活后 HTTPS 与 gRPC ALPN h2 出示同一张受本轮 CA 信任的后继叶证书。 [派发与实测](verified.json) · [公开 CSR](renewal-public.csr) · [公开证书](renewal-public.pem) · [浏览器](applied.png) |
| 首装证书完好时拒绝活跃后继代缺件 | 正常停机，在同一独占卷只挪出活跃 TLS 代 `5ee6d3a4-0f3b-4a3f-a47c-d553efeba813` 的 `server.pem`。正式 Docker 启动命令成功派发，中心进程退出 1，报告 `No such file or directory`，HTTPS 握手失败。原首装叶、活跃选择器及后继私钥、原 CSR、发布确认与 PostgreSQL 均在。没有退回首装 TLS 或引导服务。 [启动状态](fault-container-state.txt) · [原生日志](fault-native.log) · [HTTPS](fault-readiness.log) · [原件对照](fault-stamps.tsv) |
| 原材料归位后按原号冷读 | 原活跃叶证书在同 Root 按原 inode `39:12590024` 和原摘要归位。正常启动后 READY，HTTPS 与 gRPC 恢复原后继指纹 `73aa901dc4dd0b22c8c82cda51f4b14bad77a3379c0c3b92803b23da6b5db132`。新浏览器重新登录，仅观察原号。原激活为 `APPLIED` 且现场选中，原上传为 `APPLIED`，CSR 保留暂存回执 `STAGED`，原首次配置为 `APPLIED`。独立 PostgreSQL 的安装号、管理员和系统标识连续，中心文件 inode 与摘要复核通过。 [浏览器冷读](browser-cold.json) · [界面](cold-original-activation.png) · [归位](restored-leaf.tsv) · [材料](restored-after-start-stamps.tsv) · [数据库](restored-db.txt) |

首次配置浏览器脚本在等登录页时退出 1。已先通过实际 HTTPS、PostgreSQL 和正式 API 按原初始化号确认已完成，再继续后继 CSR。初始化未重发。故障注入采集以容器进程退出码作为启动结果，并另外记录 Docker 命令的退出码。[失败与退出码](exit-codes.tsv) · [一次派发](browser-recovered-setup.json)

## #7 剩余验收

固定交接满额及归档释放已由 R192 核证，已发布引导半凭据由 R193 核证，已配置中心活跃后继 TLS 叶证书缺失及原件恢复由 R194 核证。待核证范围仍含其他生成代和独立未派发历史容量，已配置中心的其余缺件或续期故障，早于 R55 的首次 TLS 原现场证据，以及主机、原生实例和容器尚未覆盖的部署故障状态。整体完整签收仍为 **3/12**。[当前父项台账](../current-parent-audit.md)

R194 两个容器正常关机，状态卷、数据库卷和现场证据保留。R190 原容器、原进程及 Root `246:12555351` 与核对前相同，R21 保持原 boot，仍是唯一运行的测试 VM。本轮目录清理减少 0 KiB，宿主可用空间净减少 80,872 KiB。[关机](parked.tsv) · [R190](after-r190.txt) · [R21](after-r21-boot.txt) · [运行 VM](after-orb-running.tsv) · [空间](space-delta.tsv)

公开证据可用 `shasum -a 256 -c SHA256SUMS` 校验，并用 `python3 verify.py` 核验原号、证书、Root 与 PostgreSQL 的实测证据。
