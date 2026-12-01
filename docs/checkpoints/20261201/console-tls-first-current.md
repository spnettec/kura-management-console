# ARM64 中心首次配置与 TLS 原号核验

R55 为父项 #7、#8、#12 补证。使用当前生产源码与 R37 已登记内容逐字节相同的 Linux ARM64 Docker 中心。实际镜像 `sha256:484d082c46c5f4936d5eb8239398ddedd0568f6905ad77b41e83ede0b7b68cb4`，构建提交 `f1f959f14952a7f3e320f1d53b4fbfc2d7e7ba82`。正式 ELF、入口、三份 React 文件及 OpenAPI 构建输入均复核。独立 PostgreSQL、中心与数据库各自的卷和网络已核对。宿主仅回环发布 HTTPS，配置状态卷 Root 为 `39:11166385`。两个测试服务分别限制 480 MiB 和 384 MiB。 [镜像](console-tls-first-r55/image-lineage.tsv) · [实际载荷](console-tls-first-r55/stopped-container-payload.log) · [容器与卷](console-tls-first-r55/native-container-lineage.txt)

## 首次配置与发布地址

真实 Chrome 用可信安装凭据核对实际临时 HTTPS 证书，先 `pair` 再 `operations`。初次提交的发布地址与新服务器证书 SAN 不匹配。中心保留原编号 `dcd5247e-fd19-4112-b377-b18c82b04d20` 的 `REJECTED`，当时 PostgreSQL public schema 有 0 张表，未发布配置指针或初始化意图。宿主观察器改用浏览器内经过指纹核验的 HTTPS 读取原拒绝，同号未重派。随后明确按有效地址 `https://localhost:22443` 提交一次，原号 `b231d780-7591-45d8-85f4-4d2e25499d2c` 得到 `APPLIED`。新管理员登录后刷新有效回执，数据库只有一笔已提交初始化和一个用户。 [原拒绝与库状态](console-tls-first-r55/native-first-reject.log) · [界面校验和两笔原号](console-tls-first-r55/browser-setup-resume-corrected.json) · [实际回执截图](console-tls-first-r55/r55-setup-applied.png)

## 首次 TLS 生效时缺少回执

真实 Settings 页面校验、暂存第二张服务器证书，沿用原客户端信任 CA。本轮外部签发目录保留 CA 私钥。故障仅注入 R55 新卷，浏览器生成并持久保存原号后、正式 POST 发出前，由测试在该号回执路径创建专用空目录，以阻断原子回执发布。Rust 程序实际发布 TLS 配置并切换运行代际，未能发布正式回执。原号 `593c9ab8-f9e2-4158-bff4-d547694582a0` 的结果为 `UNKNOWN`，`observedActive=true`。OpenSSL 以真实测试 CA 验证 localhost，确认对外实际呈现第二张证书。PostgreSQL 中该号只有一次 REQUESTED 及零次 APPLIED。 [故障落点](console-tls-first-r55/receipt-publication-fault.log) · [唯一实际派发](console-tls-first-r55/browser-tls-first-durable.json) · [原意图、指针、审计和真实 HTTPS](console-tls-first-r55/tls-native-before-restart.log)

新浏览器从服务器恢复原号，只读查询也显示 `UNKNOWN`；界面区分“当前已使用新配置”与“原结果未核定”，生效按钮禁用。用 SIGINT 正常停中心后，原容器、原卷及 PostgreSQL 不变，重启中心得到新进程。原意图、原配置指针、两份初始配置记录和故障目录均保持，实际新证书继续可验证。重启后的新浏览器再次只读原号，写请求数为零。 [首次新浏览器](console-tls-first-r55/browser-tls-observe-fresh.json) · [重启只读](console-tls-first-r55/browser-tls-observe-cold.json) · [界面截图](console-tls-first-r55/r55-original-tls-unknown-cold.png) · [重启后的原生核对](console-tls-first-r55/tls-native-after-cold-browser.log)

历史文档记有首次 TLS UNKNOWN 的只读核定结论。已有登记路径缺失，本轮未找到同时可证明历史原安装、原号与原围栏的材料。历史 CSR 上传 UNKNOWN 使用另一个原号和夹具。两类历史记录均保留各自口径。R55 是独立现行实装，原号保持 UNKNOWN，故障路径和私有原件留存。中心及 PostgreSQL 正常退出 0，卷保留。 [历史原件盘点](console-tls-first-r55/historical-evidence-inventory.tsv) · [历史方案台账](../../provisioning-ui-design-v1.md) · [历史 CSR 说明](../../reviews/console-csr-import-receipts-review-20261114.md) · [停放](console-tls-first-r55/native-final-park.txt) · [磁盘采样](console-tls-first-r55/disk-accounting.tsv) · [退出码](console-tls-first-r55/exit-codes.tsv)

首次测试用 Playwright 的独立请求客户端读取临时 TLS，该客户端没有继承浏览器的精确 SPKI 信任，原申请已完成拒绝。以正式浏览器会话只读原拒绝后提交有效地址，通过复验。去敏记录保留这次观察失败。已配置中心的发布地址维护、历史原 TLS 完整现场、无对照证明的半凭据恢复和各平台完整 GUI 操作仍按冻结合同核证，完整累计 **3/12**。 [首次观察失败](console-tls-first-r55/browser-setup-first.json) · [12 父项台账](current-parent-audit.md) · [本机原件](../../../../.management-restart-20261201/console-tls-first-r55/)
