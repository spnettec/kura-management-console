# 现行 SystemUpdate 成对 HTTP 下载与单一失败终态

## 已装业务链及发现

R32 在两个新建 Debian 13 ARM64 隔离容器完成。基线 Root 为 `1048640:11061479`，后继 Root 为 `1048640:11062816`，有独立的机器身份和作业。两处仅有 loopback，无宿主目录绑定，systemd 为 PID 1。基线正式安装 R24 Core `6abcb4f9bd` 和 Deployment `be44884fcc`。JDK 21 测试 bundle 在合法 Main 内从已装 OSGi bundle 加载正式 `DownloadImpl`，实际发出本机 HTTP 请求。使用已装 `InstallImpl`、Root 审批和 `CloudDeploymentHandlerV2.publishMessage` 的原入口。通知接收端为本地观察器，可核对 `KuraMessage` 的作业、请求者和状态。 [基线身份](system-update-r32/baseline/native-initial-root.txt) · [制品](system-update-r32/baseline/two-candidate.sha256) · [探针](system-update-r32/SystemUpdateDownloadCheck.java)

HTTP 返回更新 200、Verifier 404 的基线作业 `32594953138500`，未发布两份载荷、原发布回执或临时残留，也未发送下载完成。实测同一作业、传输序号 1 交付两条 `FAILED`。成对成功对照作业 `32594953138499` 在原发布 `COMMITTED` 后收到两条对应不同传输序号的下载完成消息。停掉来源后完成 Root 审批与安装。错误 publisher 身份不能触发 Verifier。原身份执行 Verifier 一次，经原通知入口交付一条安装完成消息。两份脚本各执行一次，实际 PPid 为 Main、UID 996、有效 capability 为零、NNP 为 1。 [HTTP](system-update-r32/baseline/http-access.log) · [消息](system-update-r32/baseline/notices.log)

## 修复及真实后继复验

实际 HTTP 传输发布 `FAILED` 后抛出错误，外层下载器原本再发布一次通用 `FAILED`。现行修复保留传输层失败内容，在下载任务退出时只发一次终态。无传输诊断的失败仍使用既有通用消息。首次修复的 reactor 显示两项 TLS 主机名拒绝测例丢失诊断，调整后保留该内容。增加的真实 TLS 回归在前代看到两条失败，在候选验证一条。初次归档目录打包缺少正式 Git HEAD，转用从最终提交注册的独立 worktree。JDK 21、Maven 3.10.2、隔离缓存离线正式打包，Deployment reactor 共通过 262 项。 [回归与构建](system-update-r32/build/regression-summary.log) · [源提交](system-update-r32/build/final-deployment-head.txt) · [退出码](system-update-r32/exit-codes.tsv)

最终 Deployment `a880ba4e`，候选版本 `2.0.0+api2~git20261201140856.a880ba4-1`，SHA-256 `5cc8a0a59dee3e6091729b753ec98588fc477e11b74d6d1bfc8c2846e2bf6d88`。后继现场先正式装旧包，停 Main 后校验 Debian 版本顺序和 API2，再用 `dpkg --unpack`、`--configure` 升级。候选实际嵌入的 Deployment JAR 与本次 reactor 产物精确，核对实装载荷、两份 Core API JAR 和原 Core READY。 [后继身份](system-update-r32/candidate/native-initial-root.txt) · [候选包摘要](system-update-r32/candidate/candidate-deb.sha256) · [实际升级](system-update-r32/candidate/upgrade.log)

同一后继 Root 上为新作业 `32562548635815` 重做 Verifier 404，实际只产生一条 `FAILED`，仍维持零发布。另一笔新作业 `32562548635814` 经真实 HTTP 成对提交后产生两条各自传输序号的下载完成消息。来源停机后同一原号审批、安装和 Verifier 完成，原发布 UUID `bc691682-1a42-410f-97d6-87c76700b69c` 关联四份领取及成功记录。错误 publisher 拒绝执行，原 publisher 重复确认累计只交付一条安装完成。最终 Core READY 保持且恢复 HTTPS 200，两处容器正常停放并保留原数据。 [后继通知](system-update-r32/candidate/notices.log) · [下载和发布](system-update-r32/candidate/setup.log) · [安装与回执](system-update-r32/candidate/approve-install.log) · [停放](system-update-r32/candidate/native-final-state.txt)

## 父项与余项

补父项 #3、#9、#12 的实装下载、正式后继换版、成对发布和消息关联。完整父项 **1/12**。R24 的四网关 **4/4** 是之前候选的部署实证。本提交的候选还需进入下一轮整组发行验收。云 transport 的实际接收和端到端路由、GUI 及其他版本和平台继续待验。三项外部延期为真实 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。

仅清理可从保留的 R24 缓存重建的隔离 Maven 副本和本轮临时 class。Maven 副本目录计量减少 17,335,344 KiB，宿主可用空间采样增加 27,508 KiB。class 减少 12 KiB，宿主相应采样不变。保留实际候选 deb、源 worktree、运行日志和测试报告。 [缓存计量](system-update-r32/build/cache-cleanup.tsv) · [class 计量](system-update-r32/build/disk-accounting.tsv)
