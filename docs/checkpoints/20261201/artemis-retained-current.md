# Artemis XML MQTT 持久化与独立 purge 冷续装

2026-12-02。补父项 #3、#4、#12。R40 在新建 Debian 13 ARM64 OrbStack `yofc-artemis-retained-r40-20261202`、ID `01M8S6E5741CTPBN5N6K37115C` 实装。独立 Root `142:257`，限 2 CPU 和 3 GiB。测试端口限制来宾回环，管理 Agent 常驻，远程关闭。历史 Root、原 UNKNOWN 和个人服务未用于复验。 [现场身份](artemis-retained-r40/guest-initial.txt)

## 制品和首装

Core `8c063090c3443b22e37d18b83411f360de426d62` 用 R38 已登记制品，提供 API2。Artemis `29af8b9e2c0cfcc2b75ff647c2c7ccfff39c0bca` 使用 R37 全量构建的归档，reactor 和隔离 Maven 缓存中的 deb 逐字节相同。Artemis 包版本 `1.0.0~git20261201150019.29af8b9-1`，经 `dpkg --compare-versions` 核对高于历史记录的 `1.0.0~git202611250526.1bcdc5d-1`。按原入口先安装 Agent，再安装 Core、Networking、GWT、Deployment、Wires 和 Artemis。JDK 21 的预取件经来宾签名 APT 索引检查。首次严格预检停在 Wires 工作树的未跟踪 `.DS_Store`。复核已跟踪文件和登记提交后继续，保留该本地文件。 [Git](artemis-retained-r40/package-lineage.tsv) · [七包 SHA-256](artemis-retained-r40/seven-packages.sha256) · [Debian 合同](artemis-retained-r40/candidate-control-fields.txt) · [JDK 摘要核对](artemis-retained-r40/jdk-signed-index-check.txt)

用实际配置 REST 更新 `org.eclipse.kura.broker.artemis.xml.BrokerInstance`。第一次 HTTP 200 后，Artemis 创建了日志目录，但接收器无法读取放在 `/etc/kura` 下的测试 PKCS12。原 Main 挂载视图内按 `kurad` 检查读权限，确认根因是父目录 `0700 root:root`。保留原配置、原失败证据和原权限。将同一份测试 PKCS12 复制到 `/usr/local/share/yofc-r40-artemis`，仅授权 Main 使用所属组读取，同一 PID 实测可读且不可写。以新请求只修正测试证书路径，原用户、角色、证书和数据目录继续使用。OrbStack 的现行全局覆盖令 `ProtectSystem=no`、`ReadOnlyPaths` 为空，本轮证明的是实际 DAC 可读不可写、Main UID/capability/租约及包生命周期。 [首轮监听错误](artemis-retained-r40/initial-broker-acceptor-error.log) · [访问检查](artemis-retained-r40/first-start-store-access.log) · [路径复验](artemis-retained-r40/store-path-repair.log) · [实际沙箱值](artemis-retained-r40/main-platform-sandbox.log)

在原 Main PID `13902` 上以实际 Mosquitto 客户端在 `127.0.0.1:28983` 通过 TLS 1.2 双向鉴权。无客户端证书退出 14，使用合格证书加错误 MQTT 口令退出 5。只写入一次 QoS 1 保留消息，收到确认并订阅读回 `retained=1`、`QoS=1`。归档只有公开证书指纹、消息摘要和明确的退出码，测试密钥和口令留在隔离来宾。 [原配置与快照](artemis-retained-r40/baseline-rest.json) · [原消息](artemis-retained-r40/mqtt-seed.log)

## 独立移除、purge 和故障后续配

| 阶段 | 实测 |
| --- | --- |
| `dpkg --remove kura-artemis` | 返回 0，到 `rc`；Artemis 载荷及注册行撤回，其余注册顺序保持。 |
| `dpkg --purge kura-artemis` | 单独执行，返回 0，到 `un`。旧快照、Core 原钥和预配回执、PKCS12 及七份 Artemis 日志文件逐项一致，应用数据目录 inode 和属主保持。此时真实 Main 仍可用原 HTTPS 身份登录，Artemis 监听和包载荷缺席。 |
| `dpkg --unpack kura-artemis.deb` | 使用原归档退出 0，进入 `iU`。Main 停止，正式注册还未发布。正常关机后，同一 VM ID、Root、机器身份再启动，boot 从 `dbfb1c55-691d-437e-bcc3-4dbc889dbd03` 变为 `66574fe2-8d2c-432e-a10d-91557609e1fe`。 |
| 第一次 `dpkg --configure kura-artemis` | 在本夹具占用原注册表文件锁，实测 postinst 的 flock 等待。命令退出 1，实际状态为 `iF`，旧数据摘要、注册表和停机状态保持。 |
| 释放锁后原包续配 | 正式配置返回 0，进入 `ii`，`dpkg --audit` 空。其余注册项相对顺序保持，Artemis 在末尾登记一次。七份实际安装 JAR 与原归档逐项匹配。 |

[移除](artemis-retained-r40/remove.log) · [独立 purge](artemis-retained-r40/purge.log) · [缺包时 Core](artemis-retained-r40/missing-rest.json) · [冷启原状态](artemis-retained-r40/cold-read.log) · [锁竞争](artemis-retained-r40/registry-contention.log) · [正式续配](artemis-retained-r40/configure.log) · [完整退出码](artemis-retained-r40/exit-codes.tsv)

原 Core READY 回执在同 Root 验证 HMAC、维护 ID 和包清单摘要。合法 Java Main 重新启动为 PID `1301`，UID 995、`CapEff=0x400`、`NoNewPrivs=1`，FD 9 持写租约。REST 读到原快照和配置摘要，原 GWT HTTPS 叶证书一致。MQTT 用原证书与身份读回维护前的保留消息，两次得到相同的消息 SHA-256，恢复阶段只订阅读取。NetworkManager、Agent 和恢复服务均活动，Agent UID 500 和有效 capability 为零，恢复 HTTPS 200。 [READY](artemis-retained-r40/core-ready.log) · [恢复 REST](artemis-retained-r40/restored-rest.json) · [原消息读回](artemis-retained-r40/mqtt-restored.log) · [实装状态](artemis-retained-r40/final-package-read.log)

R40 已正常停放，保留完整 VM、包和现场数据。宿主仅清理两份确认可重建、没有打开消费者的观察器字节码，目录减少 32 KiB，同期宿主可用磁盘增加 20 KiB。本轮覆盖 Artemis XML MQTT 的当前制品独立保留式重装和注册锁失败。后续须补跨版本 Artemis 和其他 typed broker、launcher 的组合验收。完整父项累计 **2/12**。 [停放身份](artemis-retained-r40/final-stopped.tsv) · [独立磁盘计量](artemis-retained-r40/disk-accounting.tsv) · [证据 SHA-256](artemis-retained-r40/evidence.sha256)
