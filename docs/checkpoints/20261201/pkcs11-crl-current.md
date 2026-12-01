# 父项 #1、#11、#12 现行 PKCS#11 撤销列表与离线冷启

2026-12-01 实装当前 Core，与 [FILE Provider 核证](crl-lifecycle-current.md) 配对补证。父项累计 **1/12**。

## 正式制品和现场

Core `fb6cf875e9713cf453ae9dd0595aa9be4fbeb197`，Debian ARM64 `6.0.0+api2~git20261201081239.fb6cf87-1`，包 SHA-256 `298d0e7b9a6f33bad516b6e7e861ededb06fe57a69674466de84a73a5f759ebf`。包内和实装 Keystore JAR SHA-256 均为 `7f84a59f6730547befb701a1b1d6452c94b665a6cb483b5d54c8dc6787c75df9`。沿用 [JDK 21、Maven 与独立缓存的登记构建](upstream-r14/lineage.txt)。正式 APT 装机后 `dpkg --audit` 为空。 [摘要](pkcs11-r15/candidate.sha256) · [安装读回](pkcs11-r15/installed-before-cold.txt)

独立 Debian 13 ARM64 OrbStack VM `yofc-pkcs11-r15-20261201`，ID `01M8RB3A7B40XV3H3B508V1M8A`，Root `83:257`，machine-id SHA-256 `327691a2ece0d8ecc41136545673364649b580519a1bd9b52ed44c6c65cc33d8`。SoftHSM2 `2.6.1-3` 使用新槽位 `760465302` 和独立对象目录。服务端密钥在 token 中生成，JDK 实测不可导出，随机挑战签名通过。安全官使用令牌接口登记公开客户端 CA，JDK 读为受信条目。CA 私钥留在测试网关外。 [现场身份](pkcs11-r15/native-preflight.txt) · [签名读回](pkcs11-r15/token-signature.txt)

## 核证结果

| 阶段 | 实际结果 |
| --- | --- |
| Provider 创建及在线切换 | 正式 HTTPS Configuration API 创建 `PKCSR15Keystore`，正式 Keystore API 读到服务端别名和受信 CA。Jetty 改用此 Provider 后，HTTPS 服务端叶证书 DER 指纹与 token 一致，与原 FILE 证书不同。Java Main 的 PID、启动时钟和 InvocationID 保持。 |
| 初始 CRL `0x1000` | Jetty 使用默认验签合同并显式启用 `verify.crl`，同时开启 `CRL_ONLY` 和 `softFail=false`。TLS 1.2 和 1.3 均接受两个受信客户端，拒绝第三个未受信客户端及无证书连接。 |
| 在线更新至 `0x1001` | 同 Main 以 TLS 1.2/1.3 接受仍有效的客户端，拒绝被撤销、未受信以及无证书的客户端。真实缓存索引和新版 DER 已落盘。 |
| 签名旧件回退 | 发布端实际再次交付 `0x1000`，Core 记录旧 CRL 被拒绝。缓存索引和新版 DER 保持。 |
| 同 Root 离线冷启 | 发布端停机。正常关机并冷启同 VM 后，boot 和 Java Main InvocationID 更新，Main UID 995、`NoNewPrivs=1`、有效 capability `0x400`。TLS 1.2/1.3 四类握手保持。三个 token 对象、用于选择 Provider 的加密快照、CRL 索引和 DER 均逐字节保持。Main 无法读取夹具的输入 PIN 文件，冷启用正常保存的配置。VM 已停放。 |

[五阶段联合回执](pkcs11-r15/pkcs11-live.json) · [冷启安装与原文件核对](pkcs11-r15/installed-after-cold.txt) · [停放身份](pkcs11-r15/vm-parked.json)

## 失败、清理和剩余范围

- 令牌初始化后探针类属于 root 且模式为 600，非 root 观察器加载失败。仅修正探针类权限，在同一已初始化槽位完成签名。正式 factory 创建已响应 200，首次紧接的 Keystore 查询早于 DS 注册而返回 404，按实际配置和注册日志只读核对后通过。Jetty 重新绑定 connector 时原 PUT 的 curl 为 52，凭实际设置、服务端叶证书和冷启动核定成功，未重发 PUT。初次观察器把 keytool 的 CRLF PEM 与 OpenSSL 的 LF PEM 比较，改为比较 DER 后通过。 [退出码](pkcs11-r15/exit-codes.tsv)
- 仅清理可重建、无打开文件的本轮 Python 字节码缓存。工作目录计量减少 84 KiB，宿主同次 `df -k` 可用量变化为 0 KiB。保留正式包、签发原件、脚本和本轮 VM。 [测量](pkcs11-r15/disk-cleanup.tsv) · [私有原件](../../../../.management-restart-20261201/pkcs11-r15/)
- 继续补现行 provider 全量盘点与原子重加密、PKCS#11 运行期令牌缺席和替换、其他 launcher 及整组发行。Jetty 连接器切换响应已在[当前候选](jetty-reload-response-current.md)实装复验。按原台账逐项核证。
