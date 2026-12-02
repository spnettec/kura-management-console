# R88 中心叶证书热切换时已登记网关自动重连

2026-12-02。R017（父项 #9）、#7 和 #12 增量。完整父项仍为 **3/12**。本轮在新的 Debian 13.8 ARM64 OrbStack 和独立 Docker 中心、PostgreSQL 上核证热切换前、暂存、热切换后与中心重启四个阶段。

## 现场、版本与制品

网关 `r88-gateway`，OrbStack `01M8T5EPK91QZRZTGV773WECRS`，Root `215:257`。七件包按 Agent、Core、Networking、GWT、Deployment、Wires、Cloud 实装。Core `4322e80`、GWT `789e6f9`，其余 Java 包沿用 R85 相同摘要。Agent `f57648b` 从当前 Git 归档正式打包，版本 `0.1.0~r88.1.f57648b-1`，`native-nonroot-v1`，SHA-256 `df5255d51b869dbf8c4545b2f38d997a19e9d97a15edf013ae18617c182c5034`。源码变更仅在打包目录，复用 R85 已核证的同源 Rust ELF 与 Networking 桥，逐字节核内嵌载荷，验证 Debian 版本高于 R85。来宾 JDK 21.0.13.1、NetworkManager active，已安装的 API2、Core loader、桥、Agent ELF、GWT、Deployment 与 Cloud provider 摘要均核对通过。[十八仓提交](lineage.tsv) · [包与载荷](package.log) · [七包摘要](seven-candidate.sha256) · [实装](installed.txt)

中心使用源对应 `80897d59` 的镜像 `sha256:55b40d1396e6e43b1a4ff1fdf541b23ad74c088bf963f001632f3922ea2bdd50`。中心与 PostgreSQL 各有独立卷，仅宿主回环发布 HTTPS 28843、gRPC 28844。中心先 `setup pair`，再提交 `operations`。网关由实装 GWT 生成新私钥和原 CSR `52317041-d4f4-4ea4-b5a8-76524292ea8f`，外部签回后先将公开叶证书登记到中心，再由 GWT 暂存并绑定，完成后开启远程连接。原第 1 代绑定经中心和独立库交叉核证。[中心身份](center-identity.txt) · [GWT 原绑定回执](gwt-scheme-a-bind-receipt.txt)

## 热切换与重启

1. 原连接提供真实的 `agent.status` 查询。React 操作员生成中心 CSR、下载公开申请、拿到外部签发的公开叶证书，再上传与暂存。独立 TLS 探针在 HTTPS 和 gRPC 端都验证证书及 localhost，暂存期间两端仍用旧叶证书。网关 Agent 套接字 inode、PostgreSQL 连接纪元和心跳记录一致。[暂存截图](staged.png) · [暂存网关](staged-guest.txt)
2. React 确认并发送一次生效请求 `2e27e7d2-2fc8-45cf-bc55-2a38d9fa67a9`，两个监听端均开始使用新证书。刷新后的新浏览器按同一原操作查询到 APPLIED。真网关旧连接被关闭，同一 Agent PID 自动建立新 mTLS 连接，套接字 inode 和数据库连接纪元均改变。生效请求发出后 1,269 毫秒的首次新纪元采样已显示在线和 Kura 可用。中心与 PostgreSQL 当时的容器 ID、镜像、卷和启动时间均一致。网关 Main 保持写租约，原绑定第 1 代和远程决策未改变。新通道上实际 `agent.status` 成功。[生效截图](applied.png) · [浏览器原回执](verified.json) · [采样](connection-watch.tsv)
3. 显式只重启同一中心容器，独立 PostgreSQL 保持运行。中心状态 Root、active 指针、原意图、原回执、原 CSR、活动叶证书摘要全部一致。私钥核对只记录一致性和文件权限。两个端口仍使用新叶证书；同一网关进程再次自动连入并成功处理第三次 `agent.status`。三个任务的数据库 dispatch_epoch 分别匹配对应阶段连接。[三条任务](tasks-pg.csv) · [重启后端口](cold-peers.txt) · [冷读](after-center-restart.txt) · [可复核断言](verify.py)

## 失败、停放和剩余范围

第一次 GWT 暂存时自动化在原请求下拉框尚未启用时跳过选择，超时退出 1。读回确认已有原 CSR、已登记而尚无暂存和绑定；等待控件启用后选择原请求，通过同一入口续完。第一次在线 API 观察因测试工具缺登录环境项失败，修正后只执行读回。首次容器重启预查将 TLS 激活操作号误用为暂存证书目录号；检查持久指针并按实际目录调整，随后才执行唯一一次中心重启。[故障与退出码](corrections.txt) · [命令退出码](exit-codes.tsv)

用 GWT 关闭远程通道，正常关闭测试网关。按 ID、镜像、启动时间和卷核对后停止本轮中心及 PostgreSQL。保留所有本轮现场和旧现场，R21 与 R35 三个容器及 Parallels 状态比对一致。本轮目录删除 0 KiB，停放中心与数据库前后宿主可用量增加 552 KiB。[资源度量](cleanup.txt)

冻结台账及 [R80](../gwt-receipt-r80/README.md) 记录的旧批次仍缺原 PostgreSQL 与对应网关 Root／围栏。原历史工作目录缺失，按本地匹配的 Git 文件、VM、容器和卷复核，现有 R4 匹配是独立单网关范围。未以旧号码读写新现场。后续用正式历史版本和独立新 Root 补当前版对授权只读与原公开回执的兼容证据，保留旧原件缺口。[历史本地核对](historical-identity-check.txt) · [冻结验收台账](../../20261116/OPEN-TASKS.md)
