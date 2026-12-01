# 现行 DEPLOY-V2 TLS 入站与冷续接终态

## 实装与围栏

R35 补父项 #3、#9、#12。新 Debian 13 ARM64 systemd 容器 Root `1048640:11067328`，机器身份 SHA-256 `9e16cbb50e0697f2ba09402b388031d7a791fac1411bbc231e29fa616b70784b`。Core `6abcb4f9bd`、Cloud `0f42bd49`、Deployment `f2eb5fb` 经过正式安装，Deployment 版本 `2.0.0+api2~git20261201142330.f2eb5fb-1`，SHA-256 `932ac66e63ab1faa20fbcf213c749790acfadc977197480faf58b9eee9ea2aca`。Core API2 JAR、Deployment 与 FileMove provider JAR、Cloud provider 均与登记载荷匹配，原 READY 有可复核摘要。 [制品与 SHA-256](system-update-mqtt-inbound-r35/deb-inputs.sha256) · [源提交](system-update-mqtt-inbound-r35/lineage.tsv) · [正式安装](system-update-mqtt-inbound-r35/install.log)

网关、Mosquitto 2.1.2 和独立请求端分别持有内部网络地址 `192.168.171.2`、`.3`、`.4`，均无端口发布和宿主挂载。网关和请求端使用不同 MQTT 账户及明确 ACL，只访问本轮主题。两端都与独立 broker 实际协商 TLS 1.3。Kura 通过正式配置与 keystore 服务导入测试 CA 公共证书，配置主机名验证。单独的 TLS 传输对照验证正确主机通过、错误主机拒绝。CA 私钥保留在宿主本轮私有目录。JDK 21 探针只配置已装 OSGi 组件，所有业务请求从独立客户端发往真实 `DEPLOY-V2` 处理器。 [网络身份](system-update-mqtt-inbound-r35/network-identity.txt) · [容器与成员](system-update-mqtt-inbound-r35/container-identities.tsv) · [TLS 验证](system-update-mqtt-inbound-r35/wire-tls.log) · [主机名拒绝](system-update-mqtt-inbound-r35/wire-tls-hostname-rejected.log) · [MQTT ACL](system-update-mqtt-inbound-r35/access.acl) · [配置探针](system-update-mqtt-inbound-r35/MqttDeploymentConfiguration.java)

## 实际接收

| 请求 | 作业 | 应答 | 实际终态 |
|---|---:|---:|---|
| 简单 JSON 直接给整型参数 | 35671583533237 | 400 | 未进入下载 |
| 带类型的 JSON，Verifier 404 | 35671583533239 | 200 | 序号 1 一条 `FAILED`，仅含 HTTP 状态码 |
| 成对下载 | 35671583533234 | 200 | 序号 0、1 各一条 `COMPLETED` |
| 原作业正式安装 | 35671583533234 | 200 | 本机更新与 Verifier 完成，原请求者未收到安装终态 |

每条应答主题匹配原请求 ID，下载通知带原作业、网关身份和传输序号。404 没有提交更新、Verifier 或发布回执。成功对照的更新和 Verifier 实际与审批原件逐字节匹配。来源停止后，经正式 Root 入口为原发布 UUID `9eef32af-1f4d-4aa0-adbc-6f0ffbf3e087` 审批，再经 MQTT 提交同号安装。Main PID 3243 持写租约并执行更新一次，Verifier 在同 Root 的 Kura 服务重启前未执行。服务恢复后 Main PID 4343 持原 Root 写租约，Verifier 执行一次。两次 UID 996、有效 capability 为零、NNP 为 1，四份原号领取及成功回执、原 READY 与 HTTPS Recovery 200 均已核验。 [MQTT 投递](system-update-mqtt-inbound-r35/broker-wire.log) · [接收解析](system-update-mqtt-inbound-r35/receiver-results.tsv) · [原审批](system-update-mqtt-inbound-r35/approve.log) · [同 Root 重启](system-update-mqtt-inbound-r35/install-before-restart.log) · [原回执](system-update-mqtt-inbound-r35/original-receipts.log)

此次冷续接的安装通知验收未通过。原订阅端从 SUBACK 连续观察 100 秒，其中网关 TLS 重连后 86 秒，线上只收到安装应答 200。broker 没有收到该作业安装通知。Kura 启动记录表明安装终态进入 `$EDC` 前缀的本机队列，此轮实际 broker 控制主题用 `EDC`。默认 Cloud 实例和配置的 Cloud 实例均已启动。原单据保存的是两者共享的 publisher 服务 PID，缺少实例级指向，现有日志也没有记录写入队列的具体 Cloud 实例。修复须区分端点实例，并用新 Root 持久化目标配置后复验同号安装终态。保留原三容器、内部网络和未决数据，未重跑原安装或 Verifier。 [本机启动及排队](system-update-mqtt-inbound-r35/cold-publisher.log) · [安装接收](system-update-mqtt-inbound-r35/install-wire.log) · [观测时间](system-update-mqtt-inbound-r35/install-observer-timeout.txt) · [保留运行现场](system-update-mqtt-inbound-r35/preserved-runtime.tsv)

## 测试调整与余项

第一次 TLS 配置只绑定 Truststore，源码要求同一 SSL 服务还具备 Keystore 引用。修正隔离夹具后连接通过。第一次 Cloud 配置更新早于服务被跟踪，网关保留默认 `$EDC`，其 BIRTH 被测试 ACL 拒绝。等待正式配置跟踪并核对 broker 实际订阅主题后进入业务测试。首次订阅按固定数量提前结束，保留原始帧后用新作业等业务终态。JSON 裸整数经现行解码成为 Long，显式整型字段以 `{"int":1024}` 通过正式端口。归档日志统一终端换行和行尾空白。清理仅限已装入探针 JAR 且无文件消费者的 class，目录减少 12 KiB，宿主可用空间采样不变。 [退出码](system-update-mqtt-inbound-r35/exit-codes.tsv) · [首次 TLS 配置失败](system-update-mqtt-inbound-r35/prepare-attempt1.stack) · [配置顺序](system-update-mqtt-inbound-r35/prepare-attempt2-config.log) · [首次订阅](system-update-mqtt-inbound-r35/missing-first-wire.log) · [磁盘](system-update-mqtt-inbound-r35/disk-accounting.tsv)

完整父项仍为 **1/12**。R24 的四网关 4/4 属此前制品。本轮通过隔离网络远端 TLS 及正式入站下载链，同号安装的最终通知仍待修复与复验，当前候选四网关整组复验仍待完成。三项外部延期维持真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。 [证据摘要](system-update-mqtt-inbound-r35.sha256)
