# Core JWT 刷新令牌族实装与父项 #11 核证

## 正式包、来源和身份

R52 补父项 #4、#11、#12。上游 `eb0c9a1eac40446fba13e178d2aae5a2bd52d6e5` 的 JWT 生产 Java 文件和现行 Core 对应文件逐字节一致。本地祖先 `ec8e7d8ae4b86188ae9a6d953853877a32aaeb55` 保留该行为。使用 R50 从 Core `9b76757599686fa0df44b071feadb37e0a1a6323` 和 JDK 21 构建的 ARM64 包，版本 `6.0.0+api2~git20261201191231.9b76757-1`，SHA-256 `919432caef31e3a5f64ddc55db6ef721fef99f2f6185e4e28815adeb1f1e15b4`。由实际 Debian 比较确认版本高于对应 R49 包。构建 reactor、DEB 载荷及两次实装的 REST、JWT 与身份三个 JAR 摘要一致。 [源码](jwt-family-r52/production-source-lineage.txt) · [制品摘要](jwt-family-r52/core-input.sha256) · [已装 JAR](jwt-family-r52/native-jwt-cold-installed-payload.log)

新建独立 Debian 13 ARM64 OrbStack `01M8SJ41B7ZRCJTXG1KJVBPX6E`，Root `70:257`。APT 正式装包，`dpkg --audit` 为空。实际 Kura KeystoreService 在隔离数据中生成专用 RSA 3072 签名密钥和证书，实际服务绑定 JWT 签发器、验签器和 REST 配置。两个合成身份只授予 inventory 读取权限。测试客户端在发送 HTTP 请求前逐连接核对回环 HTTPS 叶证书摘要。签名私钥、口令和实际令牌保留在专用 Root。 [新实例](jwt-family-r52/native-identity.log) · [已装包和发布入口](jwt-family-r52/native-apt-summary.log) · [实际签发与验签组件](jwt-family-r52/native-jwt-provider-ready-retry.log)

## 实际 REST 生命周期

| 场景 | 实测 |
| --- | --- |
| 签发与用途限制 | Basic 正式签发返回 200，响应头 `no-store`、`no-cache`，有效期分别为 access 180 秒、refresh 1,800 秒。Bearer 读取实际 inventory 返回 200，两种令牌在对方端点均为 401。 |
| 正常续期与旧代拒绝 | 同一族从代 0 到代 1，刷新内容中的族号不变。提交已使用的旧代返回 401，同族当前代随后也返回 401。独立的另一族正常续期。 |
| 真实改密 | 正常 REST 会话登录，领取 XSRF token 后改密返回 204。旧口令无法签发、原族刷新返回 401，新口令可签发新族。 |
| 删除与重建 | 通过实际 IdentityService 退役该夹具自己的身份，原 access 和 refresh 均被拒绝。随后用相同名称及口令重建，原刷新凭据仍被拒绝，新族可签发。 |
| 有界请求和并发 | 空刷新正文 400，超过 8 KiB 的正文 413。两路并发刷新均用本轮自发的同一个凭据，实际结果为 200 和 401。唯一成功响应的后继刷新凭据随后也返回 401。 |
| 同 Root 冷启 | 完全关机后 boot 改为 `01767754-e79e-474f-997e-7f89b4e6b111`，Root、身份资料及签名 PKCS12 摘要一致。已撤销和冷启前仍活跃的两张未到期 refresh 均返回 401。新 Main 可用改后的口令签发新族，再次读 inventory 和续期都为 200。 |

刷新族账本由当前 JVM 内存管理，进程退出后旧刷新凭据按未知族拒绝。签名证书和身份资料走各自的正常持久化合同。冷启后的 JDK 21 Main 以 UID 995、NNP 1、有效 capability `0x400` 持写租约，NetworkManager 在线。READY 和 configured 同号验签通过。审计实际记录了旧代重用、密码变化、未知族和身份缺席。 [启动前 REST 状态](jwt-family-r52/native-jwt-seed-matrix-audience.log) · [冷启身份和载荷](jwt-family-r52/native-jwt-cold-main.log) · [冷启 REST 状态](jwt-family-r52/native-jwt-public-rest-after-cold.log) · [并发状态](jwt-family-r52/native-jwt-concurrent.log) · [原生 READY 与审计](jwt-family-r52/native-jwt-final-readback.log)

首次准备在身份名校验处中止，切换前先检查原 PKCS12 和已写配置，改用产品允许的合成名字，显式沿原 Root 继续并打开原签名钥。首次 HTTP 在握手阶段中止，改用从已核对来宾取得的精确叶证书指纹并在发 HTTP 前核对。另一次正式签发成功后，观察器误把单项 JWT audience 当作数组。保留原尝试，读取实际表示为单字符串，用新签发的族重新验证两个预期 audience。正式安装与三组 REST 检查均有退出码。 [保留准备失败](jwt-family-r52/native-initial-identity-name-failure.log) · [握手失败](jwt-family-r52/native-jwt-seed-matrix.log) · [首次 audience 读取](jwt-family-r52/native-jwt-seed-matrix-pinned.log) · [退出码](jwt-family-r52/exit-codes.tsv)

## 原父项 #11 当前结论

按原冻结范围独立核定，**父项 #11 通过，完整父项累计 3/12**。18 个本地 HEAD、11 个官方 fork 的实际 `develop`、7 个 nonfork 实际来源和 CloudCat 的独立上游都已重查。11 个官方游标与 R42 的现行已审查游标吻合；CloudCat 独立游标仍为 `019199c19c4a6a6988e6203cb80094ba37b0fc7a`。常规 tracking refs 保持原值。保留 18 仓消费者分工，含非 fork 的 Cloud、Docker、Rust 协议和 YOFC 下游。GPIO、Command、Bluetooth、旧驱动及已移除的 Modbus bundle 确认未重新纳入。 [冻结合同](../20261116/OPEN-TASKS.md#冻结完整台账) · [18 仓及实际来源](jwt-family-r52/current-origin-cursors.tsv) · [独立 CloudCat 游标](jwt-family-r52/cloudcat-independent-origin.tsv) · [现行祖先与移除核对](jwt-family-r52/source-and-frozen-removals.tsv) · [非 fork 依赖](../../reviews/nonfork-upstream-relations-20261112.md)

旧 PLC4X 范围已有按行为分组的实际处置，覆盖 .NET S7 的 STRING/WSTRING、数组及轮询，shared SLMP 的 Java、Go、.NET 共同枚举、随机写和多块写，以及 Go/BACnet、Java 依赖和实际 YOFC 部署包的下游检查。现行 Core/GWT 跟进补齐消息 API2、Paho、watchdog、CloudCat、冻结 GWT 和 JWT。取样后的上游前移继续沿已有审查流程。当前候选的上传与下载 GUI 终验仍属父项 #7，完整配对源码、各安装维护组合及最终四网关发行属于 #12 等父项。 [S7 与源流](upstream-logical-sync-current.md) · [SLMP 正式制品](slmp-upstream-current.md) · [PLC4X 依赖和消费者](plc4x-dependency-bacnet-current.md) · [CloudCat](cloudcat-endpoint-current.md) · [现行 GWT](frozen-gwt-current.md) · [12 父项台账](current-parent-audit.md)

测试 VM 已正常关机，隔离数据、已装载荷和探针制品保持。本轮只清理两份已成功封入 JAR 且确认无消费者的临时 class 目录。目录减少 32 KiB，同次宿主可用空间增加 20 KiB。 [停放与磁盘](jwt-family-r52/native-jwt-stopped.json) · [磁盘采样](jwt-family-r52/disk-accounting.tsv) · [本机原件](../../../../.management-restart-20261201/jwt-family-r52/)
