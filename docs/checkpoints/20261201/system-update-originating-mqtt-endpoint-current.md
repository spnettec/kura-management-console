# 现行 SystemUpdate 冷续接的原 MQTT 端点

## 源码和配对制品

R36 补父项 #3、#9、#12。R35 的原安装单据只记录了 Kapua publisher 的共享服务 PID。冷启动后 Verifier 执行，但安装终态只进入本机 `$EDC` 队列，原 `EDC` TLS 端点未收到。Cloud `b955d695d43a7040d7874480e020fc628ec182fe` 把稳定的配置实例 PID 同时交给请求处理上下文和 OSGi publisher 注册。Deployment `1e8ed21db62cc1ffd1560b7349e8d82432055aa3` 在审批后的安装记录保存原端点，在恢复执行前精确核对。普通云安装和卸载继续使用原回执键，现有回执仍可查。只有共享 PID 的旧 Kapua SystemUpdate 单据需要原端点证据，候选保留单据并停止本地 Verifier 接管。Deployment 测试提交 `411256d7804f9b9ed2c8963ba9c9a773dd86098e` 验证旧单据保留、另一个实例不接管、原实例执行并使用原服务发布。 [R35 缺口](system-update-mqtt-inbound-tls-current.md) · [构建和回归](system-update-endpoint-r36/build-and-regression.log)

旧 Cloud 的实例属性回归按预期失败。JDK 21、Maven 3.10.2 用同一份隔离 R24 缓存副本构建配对制品，Cloud 436 项、Deployment 264 项测试全过。构建前后 Core API JAR SHA-256 一致，仍为 `5e95306f762aff2d260069608a671b6a3ba3edc7759b4844d5c6d0a1fe9682c6`。 [工具链](system-update-endpoint-r36/toolchain.txt) · [API 构建前](system-update-endpoint-r36/api-before.sha256) · [API 构建后](system-update-endpoint-r36/api-after.sha256)

| 配对包 | Debian 版本 | SHA-256 |
|---|---|---|
| Cloud | `3.0.0+api2~git20261201144354.b955d69-1` | `d02d7f8a76f7f70c42fdc5bd50cfee17cbc17a91ff288e15772ce0ecc174ee7b` |
| Deployment | `2.0.0+api2~git20261201144651.411256d-1` | `ed16b375d39f017007d1b8595e7bd0edadd527704eb443d69f5e4dc07f3a52f1` |

新 Debian 13 ARM64 容器的 Root `1048693:11069130`，机器身份 SHA-256 `9ae602ab6851f1b845513bd98dff515706657eaa790e859c048f3a583fb39cd4`。先正式装 Core `6abcb4f9bd` 和 R35 使用的上代 Cloud、Deployment。逐包核对版本递增和 API2，停 Main 后共同解包和配置。实装两份 Cloud JAR、Deployment、FileMove provider 和 broker 载荷均与候选一致。两份 Core API JAR 和原 READY 摘要保持，独立 HTTPS Recovery 200。 [根身份](system-update-endpoint-r36/native-initial-root.txt) · [包摘要](system-update-endpoint-r36/deb-inputs.sha256) · [实际换版](system-update-endpoint-r36/joint-upgrade.log)

## 实际 TLS 和原作业续接

相互隔离的网关、broker 和请求端仅加入本轮 internal bridge，无端口发布、宿主目录绑定和已挂载 Docker 卷。公网终点无需参与。网关和原请求者分别通过测试 CA 验证 broker，broker 记录协商 TLS 1.3。Kura 配置服务生成快照 `1796136458071`。发送业务前在同 Root 重启，从真实快照重新装载 Cloud 前缀、JSON 编码、TLS 主机校验、目标 transport 和 Deployment 绑定。探针续接分支只验证加载结果和启用连接。默认 Cloud 和 `yofc-r36-cloud` 两个 publisher 实例都在场。 [网络](system-update-endpoint-r36/container-identities.tsv) · [TLS](system-update-endpoint-r36/wire-tls.log) · [错误主机拒绝](system-update-endpoint-r36/wire-tls-hostname-rejected.log) · [快照读回](system-update-endpoint-r36/prepare.log)

| 阶段 | 作业 | 线上结果 |
|---|---:|---|
| Verifier 404 | 36549823210983 | 请求应答 200，传输序号 1 恰好一条 `FAILED`，仅含 HTTP 404 |
| 成对下载 | 36549823210982 | 请求应答 200，传输序号 0、1 各一条 `COMPLETED` |
| 原号安装及重启 | 36549823210982 | 请求应答 200，原请求者在 TLS broker 实收一条安装 `COMPLETED` |

正式 Root 审批针对原发布 UUID `d7f15604-22b3-47c6-a67d-fa0f96ffa1da`。停下载来源后用真实 MQTT `EXEC/install` 提交一次。合法 Main PID 3004 执行更新，新 Main PID 3783 在同 Root 的服务重启后执行 Verifier。两次 UID 996、capability 为零、NNP 为 1。原元数据落盘时准确记录 `notification.publisher.endpoint=yofc-r36-cloud`，Kura 写入 `EDC` 并向 broker 发送终态。再重启到 Main PID 4435，所有原号回执、两个执行记录、快照和 READY 摘要均相同，broker 的安装请求与安装终态累计各一条。 [Root 审批](system-update-endpoint-r36/approve.log) · [原作业续接](system-update-endpoint-r36/install-restart.log) · [订阅端原件](system-update-endpoint-r36/install-wire.log) · [broker 及接收核对](system-update-endpoint-r36/broker-wire.log) · [重复重启](system-update-endpoint-r36/repeated-cold-observation.log)

## 失败调整与保留

首次多文件复制命令退出 1，检查 Core 仍未装，逐一复制后按正式 apt 入口通过。首次探针缺少 OSGi publisher 包导入，连接检查超时，保留栈和已保存的快照。补导入后从同一快照冷启。在第一个业务请求之前以 broker 订阅和独立身份核验配置确已加载。broker 的 ACL 文件启动告警来自权限模式，确认专属容器后设为 `mosquitto:mosquitto`、0600。R36 的网关和 broker 正常停止，进程退出 0。独立请求端完成采集后，由 SIGTERM 结束空闲进程，退出 143。R35 的原三容器 ID、启动时间和网络原样保留，原作业没有重新提交。 [首次探针](system-update-endpoint-r36/prepare-attempt1.stack) · [退出码](system-update-endpoint-r36/exit-codes.tsv) · [R36 停放](system-update-endpoint-r36/final-isolated-runtime.tsv) · [R35 保留](system-update-endpoint-r36/r35-preserved-runtime.tsv)

仅清理无消费者的隔离 Maven 副本和已装入探针 JAR 的临时 class。目录分别减少 17,335,344 KiB 和 16 KiB，宿主可用空间采样分别增加 28,244 KiB 和 4 KiB。归档统一日志换行和行尾空白，私钥、凭据、制品、原始日志和执行现场保留。 [磁盘记录](system-update-endpoint-r36/disk-accounting.tsv)

完整父项仍为 **1/12**。本轮补齐配对候选的安装终态交付和重复重启证明。R24 的四网关 4/4 属之前制品，当前配对仍待纳入联合发行和四网关终验。原三项外部延期保持真实 NM/cloud-init/物理交接、amd64、磁盘满或硬断电。 [证据摘要](system-update-endpoint-r36.sha256)
