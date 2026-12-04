# R273 · 中心状态卷丢失后对已初始化数据库的重新首设被写库前拒绝

推进父项 #7，关联 #8、#12。复用 R272 的中心 + 独立 PostgreSQL 夹具（当前正式中心镜像 `fd1f9063b59f…`，源码与 HEAD 一致）。主中心经真实浏览器完成首次配置后，另起一个**空状态卷**的第二中心接入同一数据库：它以全新安装标识进入首设态（`/health/live` 200、`/health/ready` 503、`configured=false`），经真实浏览器提交与主中心相同的数据库凭据重新首设时，产品**在写库前拒绝**，界面提示 "This configuration was rejected before database writes. The original record is retained."，`configured` 保持 false、就绪保持 503、public 业务表仍为 22 张，主中心的就绪体与基线逐字节相同。完整父项仍为 **3/12**。[R272](../console-pg-outage-r272/README.md) · [R55 首次配置与数据库](../console-tls-first-current.md)

## 现场与制品

网络 `10.246.73.0/28`，主中心容器与卷 `…-state`、PostgreSQL 容器与卷 `…-db`（`--restart no`）。材料同 R272：本轮 CA 签发的 `localhost` 服务器证书、安装凭据、`pg.env`、管理员密码。主中心首设经真实浏览器完成，`pair` 与 `operations` 各派发一次，就绪 200，public 业务表 22 张。[镜像谱系](evidence/r273-image-lineage.tsv) · [场景](evidence/r273-scene.tsv) · [首设回执](evidence/r273-browser-recovered-setup.json) · [基线就绪](evidence/r273-before-ready.json) · [基线表数](evidence/r273-before-public-tables.txt)

## 空状态卷的第二中心

新卷 `yofc-r273-volume-loss-state-blank` 与新容器 `yofc-r273-volume-loss-center-blank`（同镜像、同网络、同数据库），模拟状态卷（密钥、TLS、首设回执）整体丢失。[场景](evidence/r273-blank-scene.tsv)

| 观察 | 结果 |
| --- | --- |
| 启动后健康 | `/health/live` 200，`/health/ready` 503 |
| 首设状态 | `configured=false`，安装标识 `c26f998d-…` 与主中心的安装标识**不同**（空卷生成全新身份），`authenticated=false`，`maintenance=false` |
| 经浏览器重新首设（同一数据库） | `pair` 与 `operations` 各派发一次，初始化 HTTP 200、操作 `PENDING`；界面随即提示 **"This configuration was rejected before database writes. The original record is retained. Review the database, certificates and account before editing."** |
| 之后 | `configured=false`，`/health/ready` 503，public 业务表仍 22 张；主中心重新启动后就绪体与基线逐字节相同 |

[空卷健康](evidence/r273-blank-health-before.txt) · [空卷首设状态](evidence/r273-blank-setup-status-before.json) · [浏览器尝试](evidence/r273-browser-blank-setup-attempt.json) · [之后首设状态](evidence/r273-blank-setup-status-after.json) · [表数](evidence/r273-after-public-tables.txt) · [主中心就绪](evidence/r273-primary-ready-final.json)

命令行用 `username/password` 直接登录主中心返回 403（产品登录经浏览器会话建立流程，R200 同样以真实浏览器登录），该探针不属本题；操作记录的 API 终态需首设会话认证，未在未认证下读取，以界面提示与状态接口为准。

## 停放与保护点

主中心优雅退出 0，PostgreSQL 退出 0；空卷中心在首设态下收到 SIGTERM 以退出码 1 结束（记录，不作判定）。中继全部停止。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot 保持；R21 仍为唯一运行测试 VM。[停放](evidence/r273-park.txt) · [保护点](evidence/r273-protected-after.log) · [测试 VM](evidence/r273-only-running-test-vm)

## 剩余验收

卷权限错误、镜像换版中断等其余部署故障沿原台账核证；状态卷丢失后用**备份恢复**（R58/R173 的备份归档）重新接续原数据库是另一格，待验。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/console-volume-loss-r273/`。
