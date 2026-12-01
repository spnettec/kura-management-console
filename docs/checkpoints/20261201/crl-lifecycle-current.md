# 父项 #1、#11、#12 现行 Core 撤销列表实证

2026-12-01 的 Debian 13 ARM64 正式 Core 包通过文件型 Keystore 的双向 TLS 在线吊销、旧签名列表拒绝和同 Root 离线冷续接。本轮补充密钥生命周期、上游逻辑同步和发行门禁证据。父项累计仍为 **1/12**。

## 源码和制品

Core `fb6cf875e9713cf453ae9dd0595aa9be4fbeb197` 从 `e7ed828cdf15253cb8cac8b9c79df82a528bb07d` 适配 Eclipse Kura `9a2e30bfed7fd7416b2d0e1ab271e3c8d4208d00`。保留 YOFC FILE 密码持久化、PKCS11 接管和默认下载验签。更新限制下载并发至 4，匹配受信任签发人，检查 CRL 编号和更新时间。关闭时保存待写缓存。原有 TLS CertStore 随活动 Keystore 更新。过期 CRL 的严格拒绝为显式选项 `crl.reject.expired`，默认继续沿用原有兼容行为。

JDK 21.0.13.1、Maven 3.10.2，隔离 Maven 缓存。按现行构建顺序在登记过的同一个干净 Git checkout 完成 build-support、Core reactor 和正式 ARM64 distrib。Debian 版本 `6.0.0+api2~git20261201081239.fb6cf87-1` 大于上轮 `6.0.0+api2~git20261201075653.e7ed828-1`。正式 deb 的 SHA-256 为 `298d0e7b9a6f33bad516b6e7e861ededb06fe57a69674466de84a73a5f759ebf`。源码 JAR、隔离 Maven 缓存 JAR、deb 内载荷、首次安装和冷启读回的 keystore JAR SHA-256 均为 `7f84a59f6730547befb701a1b1d6452c94b665a6cb483b5d54c8dc6787c75df9`。 [Git、版本和工具链](upstream-r14/lineage.txt) · [制品摘要](upstream-r14/candidate.sha256)

## 当前实装

- 新 OrbStack 隔离 VM `yofc-crl-r14-20261201`，ID `01M8RADTER8CVRWVM80NSQFYRY`，Root `79:257`，machine-id SHA-256 `5ae8f207ceb05a4ddff33245ad05549b5eaae71584ab73bfe38f13dd978898ba`。正式 APT 安装后 Core 为 `ii`，`dpkg --audit` 为空。通过 systemd 正常启动独立 Kura。实测 `HttpsKeystore` 绑定 `FilesystemKeystoreServiceImpl`。测试 CA 私钥在网关外，只有公开根、公开签名 CRL 和测试客户端自己的凭据进入隔离 VM。 [VM 身份](upstream-r14/vm-identification.json) · [实装回读](upstream-r14/native-final-installed.txt)
- 通过实际 HTTPS Keystore 和 Configuration REST 入口使用 `CRL_ONLY`、`softFail=false`。签名 CRL `0x1000` 使两张有效客户端证书都能完成握手，无客户端证书时拒绝。在线换到 `0x1001` 后，TLS 1.2 和 1.3 均接受仍有效的客户端，拒绝已撤销及未提供证书的客户端。Java Main 的 PID、起始时钟、InvocationID 全程保持。重新发布签名仍有效的 `0x1000`，源实际收到下载请求，Core 记录旧列表拒绝，索引和新版 CRL 正文逐字节保持。 [在线握手和缓存回读](upstream-r14/live-crl.json) · [拒绝旧列表日志](upstream-r14/native-pre-cold.log)
- 正常停止发布端与 Kura，确认同一 VM 停机后冷启。发布端保持离线。Root 与机器身份一致，boot ID 和 Java Main InvocationID 改变，新的 Main 为 UID 995、`NoNewPrivs=1`、有效 capability `0x400`。缓存已从磁盘读回，全部 SHA-256 与在线换版后相同。TLS 1.2 和 1.3 的三类握手保持原结果。该 VM 已正常停放。 [离线冷启回读](upstream-r14/live-crl.json) · [停放身份](upstream-r14/native-parked.json)

## 复验、未决与清理

- JDK keystore 115 项全部通过，含回环 CRL 集成 14 项。新增用例核对重载前待写缓存被持久化、已分发的 CertStore 立即遵循选项、切回兼容策略仍能读原件。原测试夹具改为断言实际 CRL 执行器已由服务停掉。PKCS11 本轮通过源码测试，实装只覆盖 FILE Provider。 [测试汇总](upstream-r14/keystore-test-summary.txt)
- 首次传输留下 macOS 文件元数据，按七个实际文件核验后补装缺少的 Python。Jetty 修改配置时重建正在响应的 HTTPS connector，原 PUT 的 curl 为 52。随后在原 Main 上只读核对实际配置及缓存，通过冷启动核证持久化。观察器按 Python 3.13 严格 CA 模式验证产品自签名叶时失败，改为校验并逐字节固定该叶证书。首份输出还因 JSON 同时使用字符串和空键而截断，保留原件后修正输出。最终未重放 Jetty 配置 PUT。 [命令退出码](upstream-r14/exit-codes.tsv)
- 仅删除可从同次发行 ZIP 重建、无打开文件的解包暂存目录。工作目录计量减少 212,940 KiB，宿主同次 `df -k` 可用量变化为 0 KiB。保留正式包、签发原件、候选源码、缓存、日志和本轮 VM。 [清理测量](upstream-r14/disk-cleanup.tsv)
- 当前版本的 PKCS#11 已完成[独立实装](pkcs11-crl-current.md)。Jetty 配置响应已在[当前候选](jetty-reload-response-current.md)实装复验。继续核对 Camel 后续逻辑移植和整组发行门禁。 [同机私有原件](../../../../.management-restart-20261201/crl-r14/)
