# R193 · 已发布半凭据拒绝与原服务器 CSR 续接

父项 #7，关联 #8、#12。本轮覆盖已发布的引导证书缺失、同一私钥的不同证书替换、原件归位和真实界面继续初始化。此前 R56 已验收的发布前准备目录续接沿用原件。[R56](../console-bootstrap-recovery-current.md)

## 正式制品与现场

复用正式 ARM64 中心镜像 `sha256:76758d6f3aee03519695fe02760ddeef46ff727f5e82c44ee5118d78d2c51af9`，构建源 `bb9f3c6ba3b04b5b59abc79798a60977e1c17afa`。从该提交到入场 HEAD 的 Docker 构建输入目录无变更。实装 ELF 与三份 React 载荷与原发行 SHA-256 一致，PID 1 为 UID 999。新独占中心卷 Root `39:12577335`，独立 PostgreSQL 及内部专用网络。本机浏览器经只绑定回环的测试转发访问固定中心，按实际证书公钥核验。未新增测试 VM。[镜像源流](image-lineage.tsv) · [现场](scene.tsv) · [实载摘要](runtime.txt)

## 验收结果

| 条件 | 实际结果 |
| --- | --- |
| 留存待续接的真实原 CSR | 浏览器使用安装 ID `a5154e81-4e9f-4c26-8a80-a85e335bfc38` 配对，中心生成原 CSR `7c1f08f5-23cd-4ebf-af40-9588215321ce`。在宿主隔离目录外签后，浏览器仅上传公开服务器证书一次，原上传号 `ef42c60a-7d1a-4b27-9c86-15e619983537` 为 `APPLIED`，CSR 为 `SIGNED`。此时数据库 public 表数为零。 [浏览器](browser-prepare.json) · [原始文件指纹和 inode](bootstrap-before.tsv) |
| 已发布目录缺失证书 | 停止同一容器后，将该隔离卷的 `setup/bootstrap.pem` 移入同 Root 私有保全目录。正式凭据读取和容器启动均退出 1，HTTPS 未就绪，原 CSR、私钥和安装凭据的文件摘要及 inode 保持。 [读取拒绝](missing-published-installer.log) · [启动拒绝](missing-published-server.log) · [拒绝后原件](missing-after-start.tsv) |
| 替换成同钥不同证书 | 用同一引导私钥在该隔离卷生成测试叶证书。原证书和对照证书公钥摘要一致，DER 指纹不同。正式入口拒绝读取安装凭据，启动退出 1 并报告 `bootstrap identity changed`。对照文件在本轮私有目录保留，原材料和数据库保持。 [公钥与证书摘要](replacement-public-comparison.tsv) · [读取拒绝](substitute-published-installer.log) · [启动拒绝](substitute-published-server.log) |
| 同 Root 原材料归位 | 测试夹具将原 `bootstrap.pem` 按原 inode 归回。原 Root、引导文件和 CSR 材料逐项匹配，导出的安装凭据与原字节相同。用正式 Docker 入口启动，实际临时 HTTPS 恢复。新浏览器配对后自动发现已签回的原 CSR，并按原号读取同一上传回执。 [原件对照](bootstrap-restored.tsv) · [原 Root](root-restored.txt) · [界面读回](r193-recovered-original-csr.png) |
| 原 CSR 正式续接与冷读 | 浏览器仅提交一次初始化 `e5c95251-21ac-4575-946e-bdf28c4dfb71`，指定原 CSR，未上传中心私钥。PostgreSQL 只有一笔安装记录与一个组织管理员。实际 HTTPS 使用原外签叶证书，安装凭据已退休。原中心容器及双卷保持，同 Root 重启后的新浏览器只重新登录与读取。原初始化 `APPLIED`、原 CSR `INSTALLED`、原上传仍为 `APPLIED`。 [一次派发](browser-complete.json) · [冷浏览器](browser-original-cold.json) · [PostgreSQL](configured-after-restart-db.txt) · [最终界面](r193-original-csr-initialized.png) |

首次 Docker 自动地址池分配失败，按已核空闲子网创建专用内部网络。当前 Docker 内部网络未发布宿主端口，改用本次回环转发。初始化浏览器脚本在等自动进入登录页时退出 1。Root、独立 PostgreSQL 和实际 HTTPS 已出现原号结果，改用新会话按原号核对，未重发。首次文件对照把新配对生成的 session 当作静态材料，修正后核对原凭据和原 CSR 文件，完整配置与新 session 又在冷读前后逐项一致。[失败与退出码](exit-codes.tsv) · [会话差异](pair-session-delta.txt)

## #7 仍待的条件

R193 结算有原证书可精确归位时的已发布引导半凭据恢复。已配置中心的其他部分缺件和续期故障、早于 R55 的首次 TLS 原现场、其余生成代和独立未派发历史容量，以及主机、实例与容器的其余部署故障状态继续按原台账核证。完整签收仍为 **3/12**。

中心和 PostgreSQL 正常关机退出 0，卷和证据保留。该轮目录清理减少 0 KiB，宿主可用空间净减少 116,900 KiB。R190 继续保留在原 Root，R21 仍是唯一运行测试 VM。[停放](parked.tsv) · [R190](r190-preserved.txt) · [运行 VM](before-orb-running.tsv) · [空间](space.tsv)
