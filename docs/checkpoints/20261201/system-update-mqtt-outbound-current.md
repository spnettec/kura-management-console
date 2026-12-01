# 现行 SystemUpdate MQTT 出站通知验收

## 实装与现场

R33 在新 Debian 13 ARM64 隔离容器正式安装 Core、Deployment 和 Cloud。systemd 为 PID 1，Root 为 `1048640:11064192`，机器身份和作业均独立。关联系统安装的三个源提交为 Core `6abcb4f9bdda497fdbfa30c4d39d7f2aafdf399e`、Deployment `a880ba4e0d4e03005c209485210c2bb145c5df47`、Cloud `0f42bd494a986dd4e76b4dbca4dcc058215a13a1`。安装后核对两份 Core API JAR、Deployment JAR 与 FileMove 载荷、Cloud base 和 Kapua MQTT provider。 [现场身份](system-update-mqtt-r33/native-initial-root.txt) · [源提交](system-update-mqtt-r33/current-lineage.tsv) · [正式安装](system-update-mqtt-r33/install.log)

| Debian 包 | 版本 | SHA-256 |
|---|---|---|
| Core | `6.0.0+api2~git20261201115417.6abcb4f-1` | `6f3f1f19e30c43ad9f32cfa5aca7e9a3b99dbf37ac3367b801055077ab60914e` |
| Deployment | `2.0.0+api2~git20261201140856.a880ba4-1` | `5cc8a0a59dee3e6091729b753ec98588fc477e11b74d6d1bfc8c2846e2bf6d88` |
| Cloud | `3.0.0+api2~git20261201114522.0f42bd4-1` | `b6994a7445140386cc9cb0fe43cc31f7f3fc853b38f05bc729335319472b10ac` |

独立 Mosquitto 2.1.2 容器共享该现场专属、只有 loopback 的网络命名空间，两容器均无宿主目录绑定。broker 使用本轮测试身份认证。首次启动对认证文件属主和访问模式发出警告，订阅前已设为 `mosquitto:mosquitto`、`0600`。测试口令只留在隔离现场。JDK 21 探针经实际 Config Admin 创建 Kapua MQTT service，在已装 Java Main 内调用已装 Deployment 下载与安装入口，通过实际通知 publisher 发布。独立订阅进程直接读取 broker 收到的 MQTT payload。 [网关围栏](system-update-mqtt-r33/native-container-config.txt) · [broker 围栏](system-update-mqtt-r33/broker-container-config.txt) · [访问模式](system-update-mqtt-r33/broker-password-mode.txt) · [探针](system-update-mqtt-r33/SystemUpdateDownloadCheck.java)

## 实际接收与执行

| 作业 | 下载进度 | 下载终态 | 安装终态 |
|---|---|---|---|
| `33262357769118` | 传输 0 一条 | Verifier 404，传输 1 恰好一条 `FAILED` | 无 |
| `33262357769117` | 传输 0、1 各一条 | 传输 0、1 各一条 `COMPLETED` | 恰好一条 `COMPLETED` |

broker 实际收到并由独立订阅端核对 7 条。主题匹配原请求者与网关名，payload 内 `job.id` 匹配对应作业，`client.id` 匹配目标。失败作业无原发布回执、更新与 Verifier 文件。成功作业保留同一 `COMMITTED` 发布 UUID `df3f472b-e5e2-46f2-a40d-dd12413349a3`，HTTP 来源停机后经 Root 审批安装。错误 publisher 身份不能触发 Verifier，原 publisher 重复确认累计只发送一条安装完成。更新和 Verifier 各执行一次，PPid 1880 为持写租约的合法 Main，UID 996、有效 capability 为零、NNP 为 1，保留各自领取及成功记录。 [接收原件](system-update-mqtt-r33/subscriber-wire.log) · [解析](system-update-mqtt-r33/subscriber-semantic.tsv) · [broker 日志](system-update-mqtt-r33/broker-transport.log) · [下载与发布](system-update-mqtt-r33/setup.log) · [执行回执](system-update-mqtt-r33/approve-install.log)

结束前 Main 仍在运行，原 Core READY 和已提交成对载荷摘要保持。最终检查第一次误查 Main HTTPS 端口，实测 404、退出 1。复核独立 Recovery 服务后，其 9443 实际返回 200，退出 0。两处容器正常停放，退出均为 0，保留原现场。归档安装和准备日志已统一终端换行和行尾空格，原日志留在隔离现场。只清理确认已逐字节入 JAR 且无文件消费者的临时 class，本轮目录减少 20 KiB、宿主可用空间采样增加 8 KiB。 [最终状态](system-update-mqtt-r33/final-runtime.log) · [首次检查](system-update-mqtt-r33/final-runtime-wrong-port.log) · [退出码](system-update-mqtt-r33/exit-codes.tsv) · [broker 停放](system-update-mqtt-r33/broker-final-state.txt) · [网关停放](system-update-mqtt-r33/native-final-state.txt) · [磁盘记录](system-update-mqtt-r33/disk-accounting.tsv)

## 父项与余项

补父项 #3、#9、#12 的已装 MQTT 出站证据。完整父项仍为 **1/12**。R24 四网关 **4/4** 属于之前候选。实际 MQTT 入站请求路由、远端 TLS broker、GUI 和候选四网关整组复验仍待核验。真实订阅结果还显示 Verifier 404 的 `dp.download.error.message` 带出完整测试来源 URL，本轮仅用了无凭据的本机地址。后续需收敛对外诊断并保留可定位的错误类型，再用新作业复验单一失败终态。三项外部延期维持真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。 [证据摘要清单](system-update-mqtt-r33.sha256)
