# 实装 GWT 达到 64 份备份后的归档与准入

2026-12-02。父项 #7 的备份容量、实际分页、归档后新号准入和同 Root 冷读通过。父项 #1 增补满额原预约的正式关闭和未派发凭据。完整父项累计 **3/12**。

R58 已停机后新建 Debian 13 ARM64 OrbStack `01M8SPXBPSPVFS054GD51TNVJ4`，Root `147:257`。Core `9b76757599686fa0df44b071feadb37e0a1a6323`、GWT `c2e6320bfae34ddc8161d0835df8703a3e82ea30` 使用 R58 逐项复核过的配对制品。两份 DEB 在宿主和来宾的摘要一致。正式安装后核到两份 API JAR 和实际 GWT JAR，OpenJDK 21 Main 为 PID 9763、UID 995、NNP 1、有效 capability 0x400，持 FD 9 写租约。NetworkManager 正常，Root UDS 可用。 [现场身份](gwt-capacity-r59/native-identity.log) · [制品 SHA-256](gwt-capacity-r59/input.sha256) · [安装与 Main](gwt-capacity-r59/installed-runtime.txt)

| 阶段 | 已核到的结果 |
| --- | --- |
| 从空历史到满额 | 管理员从正式 HTTPS GWT 顺序创建 64 份备份。64 个不同原号各发送一次，GWT 私有记录与 Root 的 64 份成功回执匹配。 |
| 第 65 次 | 新号 `cc67a014-b5b3-4612-9a80-ee485101ea1a` 返回 UNKNOWN。原号查询也未取得成功回执。GWT 与 Root 业务记录均保持 64 份，另有一份发送预约。 |
| 元数据归档 | 浏览器按 20、20、20、20、20、20、9 分页读到 129 份互异物理历史，含发送预约及备份记录。预览并确认首份备份 `185fff63-42ac-475a-874d-dfb0081cc926`，Root 归档号为 `5a15331f-27fe-4a1f-aaa7-9fe9f7532248`，已保存私有标记、Root 意图和回执。 |
| 关闭预约与新号准入 | 浏览器对第 65 次的原预约显式执行「确认未受理并关闭」，Root 原预约为 NOT_ADMITTED。随后使用新号 `de29896e-b589-4874-ac94-633b90f81c63` 正式创建成功并下载。实有 65 份备份，1 份归档，64 份占用活动配额。 |
| 同 Root 冷启动 | 完全关机后新 boot 为 `ff9d11db-574e-4778-9439-ff55e9eb5878`。新会话首次查询未能确认归档，盘点同 Root 回执和 65 份业务原件后，等待页面并发历史读取结束，按同一原号只读查得原归档号及首份成功记录。 |
| 未派发凭据 | 冷启动后，对第 65 次的未派发记录另行归档，Root 归档号为 `b5f6f3ad-78c7-4f23-820f-3ec042689e97`。观察脚本在归档成功后遇到重复的身份标签。核实已发出一次归档后，仅按原号查询。GWT 确认 NOT_DISPATCHED，Root 原预约保持 NOT_ADMITTED。 |

64 份原备份逐一核对了请求、结果、提交标记及 Root 业务回执的 inode 与 SHA-256。归档、放行新号及冷启动后，这些原件、数据密钥、provisioning 和启动回执均保持一致。第 65 次的编号始终没有对应的密钥业务操作。 [逐次请求](gwt-capacity-r59/dispatches.tsv) · [各阶段可执行校验](gwt-capacity-r59/verify-capacity.py) · [校验结果](gwt-capacity-r59/capacity-verification.json) · [原预约回执](gwt-capacity-r59/closed-original-native.json) · [正式关闭截图](gwt-capacity-r59/capacity-original-reservation-closed.png) · [未派发归档截图](gwt-capacity-r59/archive-closed-original.png) · [冷读结果](gwt-capacity-r59/browser-cold-2.json)

R59 正常停机，验收隧道退出。清理只涉及两份已核 SHA-256、无打开消费者的来宾安装中转副本。来宾目录减少 233,864 KiB，同段宿主可用空间减少 20 KiB。R21 原 boot 和 R35 三个容器继续保留。 [停机回执](gwt-capacity-r59/parked.txt) · [空间计量](gwt-capacity-r59/cleanup-space.txt) · [命令退出码](gwt-capacity-r59/exit-codes.tsv) · [本机原件](../../../../.management-restart-20261201/gwt-capacity-r59/)

待核范围包括独立未派发凭据的活动容量、生成代与交接历史的实装边界，以及页面仍在读取较长历史时首次预览提示未确认的原因。R58 原 UNKNOWN 继续单独保留。
