# GWT 备份归档与同 Root 冷读

2026-12-02。父项 #7 的实装历史归档链通过。完整父项累计 **3/12**。第二次独立备份留下待核原号，本轮没有达到 64 条活动记录上限。

隔离 Debian 13 ARM64 网关 R58 的 Orb ID 为 `01M8SP9KGSMX756GFK6TCX4SQ6`，Root 为 `146:257`。从登记的 Core `9b76757599686fa0df44b071feadb37e0a1a6323`、GWT `c2e6320bfae34ddc8161d0835df8703a3e82ea30` 复用正式 Debian 制品。安装和审计通过，包内及实装的两份 API JAR 和 GWT JAR 逐一相符。OpenJDK 21 Main 以 UID 995 持有 FD 9 写租约，NetworkManager 正常。浏览器使用本机管理员登录并校验这台网关的 TLS 公钥。 [制品 SHA-256](gwt-archive-r58/input.sha256) · [载荷对照](gwt-archive-r58/installed-jar-readback.log) · [实装运行状态](gwt-archive-r58/native-main.log)

- 首份加密备份 `b4226f23-c736-4c82-a9b1-541267afae5f` 的 Root 回执为 `SUCCEEDED`。首次测试脚本遇到同名密码框和下载按钮，并误将请求中的另一标识当成业务编号。已按真实控件修正，通过浏览器保存的原号查询并下载这份备份。 [原号读回](gwt-archive-r58/browser-recover-seed-2.json) · [命令退出码](gwt-archive-r58/exit-codes.tsv)
- 第二次备份的原号 `d350c638-51a8-42a0-9e4a-c9d449329c2f` 在 GWT 返回后未取得成功回执。原号只读查询为 `UNKNOWN`。服务端实查只有首份备份的私有操作、Root 操作与发送预约。该请求没有重发。备份提交与页面查询争用的可能性仍待确认。 [归档前现场](gwt-archive-r58/history-second-failure.json)
- 选择首份已确认的备份，正式 GWT 预览后提交一次元数据归档。Root 归档号为 `a48ee9a3-a1d0-4842-b6e5-e6498795be0e`。网关同时保留 GWT 标记、Root 意图和回执。首份请求、提交标记、结果、Root 业务回执、数据密钥和 provisioning 的 inode 与字节摘要均保持一致。Main PID 9788，启动回执集合保持一致。 [确认窗口](gwt-archive-r58/archive-confirmation.png) · [浏览器响应](gwt-archive-r58/browser-archive-original-2.json) · [落盘比对](gwt-archive-r58/history-archive-confirmed.json)
- 同一 VM 完全停止后冷启，boot 从 `477e10b0-6a7b-465f-9994-20a2f5d4f368` 变为 `13b40b70-34ad-4794-8b24-b75b4fcb4898`，Main PID 633 重新取得写租约。新浏览器会话只读核到同一归档号，原备份再次下载的 SHA-256 相同，第二原号仍显示 `UNKNOWN`。 [冷读截图](gwt-archive-r58/cold-original-archive.png) · [下载及两个原号](gwt-archive-r58/browser-cold-original-1.json) · [冷读后原件](gwt-archive-r58/history-final.json)

R58 已正常停机。清理前核对宿主两份正式包、来宾两份中转副本及打开的文件。删除中转副本后，来宾目录计量减少 233,864 KiB，同一测量段宿主可用空间减少 24 KiB。原备份、密码与浏览器现场留在专用目录。R21 保持原 boot，R35 原三容器保持运行。下一轮在新 Root 上分别核实活动容量、归档释放和满额后的原号，保留 R58 待核证据。 [停机身份](gwt-archive-r58/parked.txt) · [空间计量](gwt-archive-r58/cleanup-space.txt) · [本机原件](../../../../.management-restart-20261201/gwt-archive-r58/)
