# ARM64 中心 CSR 首装与原上传回执

R57 为父项 #7、#9、#12 补证。复用与现行生产源码一致的正式 Rust/React ARM64 镜像 `sha256:55b40d1396e6e43b1a4ff1fdf541b23ad74c088bf963f001632f3922ea2bdd50`，构建提交 `80897d59f7d317b9b3b4549f010563798b75386d`。新建中心、PostgreSQL、独立各卷及网络。中心卷 Root `39:11193333`，运行 ELF SHA-256 为 `c0541175e136f24d4d5ef8924f0f5c2eee57aaee2c5d82dbe16135adf8d5ab3d`。 [制品与 Git](server-csr-origin-r57/image-lineage.txt) · [容器和卷](server-csr-origin-r57/service-identity.txt) · [状态卷身份](server-csr-origin-r57/root.txt)

真实 Chrome 用安装凭据配对后生成中心 CSR `203ad104-a2b5-4349-8c5d-3cc8bb900620`。公开下载与服务端 `request.csr` SHA-256 一致。中心私钥由 UID 999 持有、权限 0600。独立签发端验证 CSR 并签出同 CA、同 DNS SAN、不同 SPKI 的两张叶证书。私钥与 CSR 匹配的叶证书和另一张错误公钥对照均通过独立的 CA 与主机名验证。 [请求和下载](server-csr-origin-r57/browser-request-one.json) · [私钥元数据和公开摘要](server-csr-origin-r57/native-original-request.log) · [外部签发校验](server-csr-origin-r57/offline-external-sign.log)

| 原号与场景 | 实际结果 |
| --- | --- |
| 错误公钥 `c5b78c2a-a8ff-453e-869d-a467be066b5f` | 浏览器已保存原号和证书摘要。测试从真实 HTTPS 保留服务端回应并中断交付给浏览器。界面先显示 UNKNOWN，刷新只 GET 原上传，取得 REJECTED 并恢复同一 CSR 的更正入口。 |
| 正确签回 `7fd2d70c-ca96-4675-8352-a430d8598e28` | 同样只派发一次实际 PUT，浏览器收不到响应。刷新只读原上传 APPLIED，界面恢复 SIGNED。 |
| 首次配置 `8525ae7d-ecc7-4c63-b2d0-859c5ce1d6d6` | 正式一次提交引用原 CSR，私钥字段为空。中心原号 APPLIED，CSR 变为 INSTALLED。原申请与安装代的私钥和证书逐字节一致。实际公开 HTTPS 证书由外部 CA 验证通过。 |
| 原卷重启与新续期 | 中心正常重启，PostgreSQL 保持同一进程。原 CSR、两笔上传、首次配置回执和实际 TLS 摘要一致。新浏览器读回旧 CSR INSTALLED 和原上传 APPLIED 后，生成独立续期 CSR `eaf68194-207a-44bf-9dd8-348ef02589a8`。 |
| 旧格式上传兼容 | 在 R57 自己的续期申请上，使用旧格式一次 PUT，仅提交公开证书。服务器返回 SIGNED，保留三个旧签回字段，没有独立上传回执。对照恢复旧浏览器只保存 CSR 编号的 IMPORT 形态，当前界面只读原 CSR，状态保持 UNKNOWN，新的生成和暂存操作不可用。 |

[真实上传、丢响应与回读](server-csr-origin-r57/browser-finish-one.json) · [冷启读回](server-csr-origin-r57/native-installed-csr-after-restart.log) · [旧格式证据](server-csr-origin-r57/browser-legacy-one.json) · [首次配置截图](server-csr-origin-r57/r57-csr-installation-applied.png) · [旧格式原号界面](server-csr-origin-r57/r57-legacy-original-pending.png)

本轮实际 PostgreSQL 记录首次配置 COMMITTED 一次、独立续期 CSR 的旧格式上传 REQUESTED 一次、TLS 生效派发零次。原实际 TLS 叶证书在旧格式上传后保持。历史现场中的 CSR `fb93d088-9177-4288-bb99-de564b6fb20d` 及其上传 `4fd0f851-1c20-4c0b-9a51-0b6b745277f0` 按历史台账保留，登记的原现场路径当前缺失。R57 使用独立编号与状态，历史原件核定继续保留缺口。首次只读观察把公开文件误写成 `request.pem`，确认原目录后按实际 `request.csr` 复核，生成动作只有一次。 [数据库和原 TLS](server-csr-origin-r57/native-legacy-no-receipt-and-active-tls.log) · [历史原件缺口](server-csr-origin-r57/historical-original-gap.txt) · [历史登记](../../reviews/console-csr-import-receipts-review-20261114.md) · [退出码](server-csr-origin-r57/exit-codes.tsv)

中心和 PostgreSQL 正常停止，卷、私有签发材料和本轮原件保留。目录清理为零，宿主采样独立记录。完整通过 **3/12**。已配置地址迁移、实际续期生效、历史原件及各平台 GUI 维护仍按冻结合同核证。 [停放](server-csr-origin-r57/parked-services.txt) · [磁盘计量](server-csr-origin-r57/disk-accounting.tsv) · [12 父项台账](current-parent-audit.md) · [本机原件](../../../../.management-restart-20261201/server-csr-origin-r57/)
