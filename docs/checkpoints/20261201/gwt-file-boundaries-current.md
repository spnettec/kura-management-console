# 实装 GWT 部署包与快照下载

R53 补父项 #7 和 #12。新建独立 Debian 13 ARM64 OrbStack `yofc-gwt-file-boundaries-r53-20261202`，ID `01M8SJSS2VJZ6MTQY1FYX3KF89`，Root `71:257`。APT 正式安装 Core `9b76757599`、GWT `c2e6320`、Deployment `411256d` 和 Wires `78a8ddd`。四份 DEB 与登记的现行源码一致。两份 Core API JAR、GWT JAR、两份 Deployment JAR 和两份 Wires JAR 在隔离构建输出、DEB 和已装路径三处逐字节一致。停机前后的 Root、机器身份、已安装包和 HTTPS 叶证书保持。复机后以该夹具已有的改密结果重新登录，Chrome 启动前用实际叶证书公钥核对 TLS。 [源码、版本和 DEB SHA-256](gwt-file-boundaries-r53/r53-lineage.tsv) · [已装 JAR](gwt-file-boundaries-r53/native-installed-jar-readback.log) · [首次身份](gwt-file-boundaries-r53/native-identity.log) · [复机身份](gwt-file-boundaries-r53/native-resumed-identity.log)

| 正式入口 | 实测结果 |
| --- | --- |
| Packages 本地文件 | 实际浏览器提交合成 DP，HTTP 200，列表出现 `org.yofc.kura.r53.local`。 [浏览器状态](gwt-file-boundaries-r53/browser-local-resumed.json) |
| 文件超限 | 运行中限制 26,214,400 字节。提交 26,214,401 字节的文件返回 413，响应包含 `UPLOAD_SIZE_LIMIT_EXCEEDED`，界面显示具体限制。 [浏览器状态](gwt-file-boundaries-r53/browser-limit-resumed.json) · [截图](gwt-file-boundaries-r53/r53-upload-limit-resumed.png) |
| URL 与本地上传竞争 | 第一笔 URL 提交返回 200，实际 DeploymentAgent 已请求回环源但正文尚未发送。第二页本地提交返回 429 和 `UPLOAD_ALREADY_IN_PROGRESS`，界面提示等待，包未进入列表。随后源只发送一次 1,383 字节，首个 URL 包出现在界面。竞争退出后重新提交同一份本地 DP 返回 200。三个合成 DP 最终均为 OSGi ACTIVE。 [竞争观察](gwt-file-boundaries-r53/browser-concurrent-resumed.json) · [之后的上传](gwt-file-boundaries-r53/browser-after-resumed.json) · [ACTIVE 原件](gwt-file-boundaries-r53/native-wires-and-dp-active.log) · [包列表截图](gwt-file-boundaries-r53/r53-after-installed-resumed.png) |
| Wire Graph 下载 | GUI 实际下载 925 字节的 XML。仅在隔离夹具中切换真实 graph SCR 服务，其缺席时同一 GWT 和 servlet 的已认证下载端点返回 503 及 `SERVICE_NOT_ENABLED`。服务恢复后同页从 GUI 实际下载 505 字节 JSON，两份文件都有 graph PID。503 的证据来自端点，待验用户可见的缺席提示。 [HTTP、格式和摘要](gwt-file-boundaries-r53/browser-wires-resumed.json) · [服务状态](gwt-file-boundaries-r53/native-wires-and-dp-active.log) · [下载界面](gwt-file-boundaries-r53/r53-wires-download-resumed.png) |
| Settings 部分快照 | 选择已存在的快照 `1796155192441`，只勾选 `org.eclipse.kura.wire.graph.WireGraphService`。实际 POST 与导出的 XML 都只含该 PID；加密快照原文件的 SHA-256 保持。 [请求和下载摘要](gwt-file-boundaries-r53/browser-settings-resumed.json) · [原文件复核](gwt-file-boundaries-r53/native-settings-source-unchanged.log) |

上述浏览器检查运行在复机后的同一 JDK 21 Main，PID 936、UID 995、`NoNewPrivs=1`、有效 capability `0x400` 持写租约，NetworkManager 在线。Core 的 READY 和 configured 同号 HMAC 验证通过。探针仅观察本轮 OSGi 状态并切换本轮 Wires 服务。测试口令、会话和下载内容留在私有目录，台账保存摘要与界面证据。 [合法 Main、四包和回执](gwt-file-boundaries-r53/native-main-and-receipts.log) · [合成制品 SHA-256](gwt-file-boundaries-r53/r53-test-artifacts.sha256)

首次复制 DEB 的宿主参数被 zsh 解释成路径修饰符，来宾只有预置私有目录。检查尚未装包后以分开的源、目标参数复制并核对四份 SHA-256。首次证书读取早于 HTTPS 监听，浏览器初始化在本地解码处退出。等待实际 443 监听后核对精确叶证书并重新登录。首次上传测试停在按钮定位，来宾回环源无请求。复机后以正式 Packages 表和可见按钮文字定位，验证真实 POST。另一次复机观察的 shell 参数展开导致就绪检查超时，独立只读核对确认原服务已具备新 boot 的就绪记录，未重复启动。 [初次落点状态](gwt-file-boundaries-r53/native-stage-first-readback.log) · [首次按钮定位](gwt-file-boundaries-r53/browser-limit-ready.json) · [就绪复核](gwt-file-boundaries-r53/native-resumed-ready-readback.log) · [命令退出码](gwt-file-boundaries-r53/exit-codes.tsv)

R53 已正常停机，临时观测 JAR 已移出自动装入目录，原 Root、包和夹具数据保留，宿主测试隧道退出。只清理与归档逐字节匹配且无打开文件的两个重复 class，目录计量减少 16 KiB，同次宿主可用空间变化 −20 KiB。R21 保持原 boot，R35 三个容器保持原启动时刻。 [停机回执](gwt-file-boundaries-r53/native-final-services-stop.log) · [VM 状态](gwt-file-boundaries-r53/native-final-vm-stop.log) · [磁盘计量](gwt-file-boundaries-r53/r53-disk-accounting.tsv) · [本机原件](../../../../.management-restart-20261201/gwt-file-boundaries-r53/)

完整累计 **3/12**。父项 #7 继续按原台账补中心地址、历史 CSR、半凭据、首次 TLS UNKNOWN、容量与历史归档，以及完整主机、实例、容器的界面维护。父项 #12 继续按现行候选补联合生命周期和最终四网关发行门禁。 [逐项核证](current-parent-audit.md)
