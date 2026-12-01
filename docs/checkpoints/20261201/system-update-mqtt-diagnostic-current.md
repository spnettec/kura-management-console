# 现行 SystemUpdate MQTT 下载失败诊断

R34 补父项 #3、#9、#12。R33 的 Verifier 404 在已装 Deploy V2 经真实 MQTT 传输时把完整本地下载 URL 放进失败通知。使用无凭据的 HTTPS loopback 测例，Deployment `a880ba4e` 复现一条 `FAILED` 携带完整 URL。修复 `f2eb5fb2fededa14d63890dd0a7afa83ae8518c2` 用 HTTP 状态码或异常类型生成诊断，TLS 握手仍保留主机，异常原文也不会随 HTTP 传输失败进入 Kura 应用日志。本地 JDK 21、Maven 3.10.2 使用 R24 已核验缓存的独立副本执行离线 `clean package`。旧版回归退出 1，修复后聚焦的 5 项和正式 reactor 的 263 项均通过，包含匹配主机的 HTTPS 下载和不匹配主机的 TLS 拒绝。构建前后 API JAR SHA-256 均为 `5e95306f762aff2d260069608a671b6a3ba3edc7759b4844d5c6d0a1fe9682c6`。 [用例与构建统计](system-update-diagnostic-r34/test-results.log) · [JDK 和 Maven](system-update-diagnostic-r34/jdk-maven.txt) · [API2 构建后摘要](system-update-diagnostic-r34/api-after.sha256)

## 实际换版

新 Debian 13 ARM64 隔离 Root `1048640:11065787`，机器身份 SHA-256 `38994238e343763f34c34237eed5f7811d3059e17665892ab066bebee656e29d`。Core `6abcb4f9bd`、Cloud `0f42bd49` 和 Deployment `a880ba4e` 正式安装。候选 Debian 版本 `2.0.0+api2~git20261201142330.f2eb5fb-1`，SHA-256 `932ac66e63ab1faa20fbcf213c749790acfadc977197480faf58b9eee9ea2aca`。同 Root 校验 Debian 版本递增、候选 `Pre-Depends: kura-core-osgi-api2` 与已装 Core `Provides`。Main 停止后执行 `dpkg --unpack` 和 `dpkg --configure`。两个包内 JAR 分别与 Deployment reactor JAR 和 FileMove provider reactor JAR 相同，实装校验包含 Core API2、Deployment 和 FileMove 载荷及 Cloud provider。原 Core READY 和独立 Recovery HTTPS 200 保持。 [现场身份](system-update-diagnostic-r34/native-initial-root.txt) · [源提交](system-update-diagnostic-r34/lineage.tsv) · [Debian 输入](system-update-diagnostic-r34/deb-inputs.sha256) · [候选 SHA-256](system-update-diagnostic-r34/candidate-deb.sha256) · [实际换版](system-update-diagnostic-r34/upgrade.log)

## MQTT 实收

已装合法 Main PID 2201 持原 Root 写租约。探针调用 Deployment 正式下载、Root 审批与安装入口，通过实际 Kapua MQTT provider 发布。独立的认证 Mosquitto 2.1.2 和订阅进程共享仅有 loopback 的容器网络。broker 没有宿主目录绑定和端口发布。两份镜像声明的匿名卷各只归本轮 broker 使用。 [broker 身份](system-update-diagnostic-r34/broker-container-config.txt) · [卷归属](system-update-diagnostic-r34/broker-volumes.tsv) · [测试入口](system-update-diagnostic-r34/SystemUpdateDownloadCheck.java)

- 失败作业 `34109340133761` 的 Verifier 返回 HTTP 404。接收端只收到一条下载 `FAILED`，传输序号 1，错误内容为 `Download server returned HTTP 404`。通知和 Kura 应用日志无完整测试下载 URL，未生成更新、Verifier 或发布回执。
- 成功作业 `34109340133760` 收到两条下载完成和一条安装完成。正常停掉下载来源后，原发布 UUID `9f2fd3b9-1427-4e97-865e-f1510fa95f69` 走正式审批和安装。两脚本各执行一次，UID 996、有效 capability 为零、NNP 为 1，原关联领取和成功记录各一份。错误 publisher 被拒绝，重复确认没有第二条安装完成。broker 和独立订阅端核对共 7 条通知，作业号、传输序号、目标和请求者均匹配。 [订阅原件](system-update-diagnostic-r34/subscriber-wire.log) · [结构化结果](system-update-diagnostic-r34/subscriber-semantic.tsv) · [执行回执](system-update-diagnostic-r34/approve-install.log) · [最终日志](system-update-diagnostic-r34/final-runtime.log)

## 失败调整和保留

首次 apt 使用相对路径加 `--no-download`，退出 100。检查确认仅 SSH 依赖已安装且 dpkg 无待处理，改用绝对路径完成。换版前首次从 `Depends` 查接口依赖，断言退出 1。确认旧包仍为 installed 后，按实际 `Pre-Depends` 和 Core 的 `Provides` 核验。首次 broker 断言误设为零卷，退出 1。确认两个镜像匿名卷各只有本轮 broker 一个消费者后接受实情。最终日志首次只查 systemd journal 无匹配项，退出 1。按实际落盘位置读 `/var/log/kura.log` 得到状态码，并对该应用日志和 journal 核对本轮来源 URL 都未出现。两处容器正常停止，退出 0。保留容器、卷、原数据、候选 Debian 包和测试报告。归档日志统一终端换行和行尾空白，原件留在隔离目录。 [退出码](system-update-diagnostic-r34/exit-codes.tsv) · [网关停放](system-update-diagnostic-r34/native-final-state.txt) · [broker 停放](system-update-diagnostic-r34/broker-final-state.txt)

只清理无消费者的独立 Maven 副本和已装入测试 JAR 的临时 class。缓存目录减少 17,335,344 KiB，宿主可用空间采样增加 28,436 KiB。class 清理使目录减少 20 KiB，宿主采样不变。 [磁盘记录](system-update-diagnostic-r34/disk-accounting.tsv)

完整父项仍为 **1/12**。R24 四网关 4/4 属此前制品。本轮 HTTP 来源和 MQTT broker 走 loopback，仍需通过正式 MQTT 入站请求与远端 TLS broker 复验，候选仍需四网关整组发行复验。三项外部延期维持真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。 [证据摘要清单](system-update-diagnostic-r34.sha256)
