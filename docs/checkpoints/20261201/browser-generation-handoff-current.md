# 父项 #1、#7、#12 双代固定交接的实际浏览器验收

2026-12-01 在独立 Debian 13 ARM64 OrbStack 从 GWT 签发双代固定交接，经独立恢复 HTTPS 发布、启动、回查和确认。随后正式升级 GWT，核对同 Root 冷启后的原回执和原 Wires 业务。完整父项累计 **1/12**，已通过 #2 单网关方案 A。 [源码与工具链](handoff-r20/lineage.txt)

## 当前配对包和现场

| 包 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| Core | `6.0.0+api2~git20261201092154.408fed3-1` | `0fce703b79ca66168f4585e34743cb39082eafc06a1a1a2f1c01ec88f6644047` |
| 起点 GWT | `3.0.0+api2~git20261201075752.65cc7de-1` | `eea5069f1950ae9b29211a29d9926aba9cef9875d01e08994423b92b8b44355b` |
| 后继 GWT | `3.0.0+api2~git20261201094426.6e78516-1` | `9ad69743b2cf766bbda0638b85832b86029b1b53575bca43d016ead851489847` |
| Wires | `3.0.0+api2~git20261201031850.78a8ddd-1` | `82d475032515ebaf8930d3ca4b2e8bf3325cab9f5f93c0fd4033c2b952363b7d` |

新测试机 `yofc-handoff-r20-20261201`，OrbStack ID `01M8RF2SQBJDP98PGCAH5FZDS4`，Root `95:257`。三包正式 APT 安装后均为 `ii`。Core 独立启动，原加密快照 `snapshot_1796117691879.xml` 的 Wires 图实际完成 Timer→Logger 投递。JDK 21 已由当前正式包配对。宿主直连超时后，使用 OrbStack SSH 及仅绑定宿主回环的代理连接该机 443 与 9443，同一真实浏览器分别限定两个已核对的证书公钥。 [来宾身份](handoff-r20/guest-id.txt) · [包摘要与实装](handoff-r20/live-payloads.txt) · [OrbStack SSH](https://docs.orbstack.dev/machines/ssh)

上一轮说明表格的 Core SHA-256 漏两位。首装阶段的校验也因这处转录产生格式警告。安装完成后、任何浏览器写操作前，从权威制品清单取回完整摘要，用严格模式在宿主和来宾重新核对三份原归档。另逐项核对实装版本和 Core/GWT 载荷。已纠正上一轮表格。 [宿主严格核对](handoff-r20/strict-host-sha256.txt) · [来宾严格核对](handoff-r20/strict-guest-sha256.txt) · [实装 GWT JAR](handoff-r20/gwt-installed-payload-match.txt)

## 实际交接、响应丢失和原数据

1. GWT 读当前密钥指纹、准备双代备份，下载后上传同一加密 JSON 完成核验。浏览器读回并比对独立恢复证书指纹。管理员显式授权后签发交接 `c1aab796-5551-4e0a-af52-836fe08783e5`。发起发布前对侧 Root 确有准备、核验、授权三份原件，发布和启动尚未入场，Main 保持运行。授权材料及口令留在本机私有目录，归档的浏览器工作流只有元数据。 [签发截图](handoff-r20/gwt-handoff-issued.png) · [五个原号](handoff-r20/gwt-fixed-ids.json) · [Root 初始只读](handoff-r20/root-before.json)
2. 独立 HTTPS 恢复页在确认前禁用启动，明确确认后只发送一次发布 `e5e7d683-b4cd-45b1-9b0e-456670dfcbae`。浏览器测试在服务端返回 HTTP 200 后截断交给页面的响应。页面显示结果未确认，发布按钮保持禁用。独立查明 Root 原号 `SUCCEEDED`，实际 Main PID 0，启动原号尚未入场。 [发布丢失响应](handoff-r20/publish-lost-response.json) · [浏览器待确认](handoff-r20/handoff-publish-unconfirmed.png) · [Root 停机和原回执](handoff-r20/root-published.json)
3. 新会话读取同一授权与原发布结果后，显式确认另号启动 `676277d3-3c6a-4295-a265-aa318cf49e51`。启动响应同样在服务端返回 HTTP 200 后截断，页面继续保持原号和禁用重复发送。原启动回执为 `SYSTEMD_JOB_ACCEPTED`。实际 Java Main UID 995、`CapEff=0x400`、`NoNewPrivs=1`，FD 9 持有写租约。Wires 读取原图并持续投递，原 HTTPS 证书和加密快照保持。 [启动丢失响应](handoff-r20/start-lost-response.json) · [浏览器待确认](handoff-r20/handoff-start-unconfirmed.png) · [实际 Main](handoff-r20/root-started.json) · [原 Wires 输出](handoff-r20/wires-after-start.log)
4. 再开新会话原号查回后，点击确认原回执，保存 Root 对应的完成原件。随后使用新的只读会话再次查到已完成。 [交接已确认截图](handoff-r20/handoff-completed-readonly.png) · [完成原件](handoff-r20/root-completed.json)

## GWT 组合查询修正及同 Root 续配

首次回到 GWT 自动加载归档历史时，组合查询的准备、核验及授权三次 RPC 都携带正确原号，但返回 `UNKNOWN/SENDER_INTENT`。归档历史读取结束后，单项授权及再次进行的组合查询都返回原结果，Root namespace 和数据目录身份一致。以已装包逐字节匹配的 GWT JAR 复跑受控并发，捕获 `BUSY` 导致 1 项测试失败。 [GWT 待确认截图](handoff-r20/failure-gwt-check.png) · [去敏 RPC 对照](handoff-r20/gwt-after-request-comparison.json) · [Native identity](handoff-r20/gwt-native-diagnosis.txt)

GWT `6e785167737ab19252f09f48c95bbb97055d57fc` 将原回执查询纳入现有的有界读取锁等待。写入门禁保持即时拒绝。JDK 21 和独立 Maven 缓存从干净 checkout 正式打包，45 项通过。当前 GWT DEB 排序更高，预依赖 API2，JAR 与隔离 Maven 和实际安装 SHA-256 逐项一致。 [对照试验](handoff-r20/gtest-summary.txt) · [候选包元数据](handoff-r20/gwt-candidate-control.txt) · [候选载荷](handoff-r20/gwt-candidate-payload.sha256)

同一 VM 停机解包至 `iU`，正常关机后从 boot `9c1941eb-e125-438e-b064-91fd7e5ec55e` 冷启至 `865a5497-4325-494f-a509-2dc963848bca`。确认 Main 仍为 0 后正式续配到 `ii`。实际 Java Main 再次投递同一 Wires 图。首次打开 GWT 的组合查询就确认了原工作流，Root 的四份原操作结果和完成回执摘要与换版前逐项一致。 [解包](handoff-r20/gwt-candidate-unpack.log) · [冷启](handoff-r20/cold-identity.txt) · [续配](handoff-r20/gwt-candidate-configure.log) · [候选首次浏览器查询](handoff-r20/gwt-original-workflow-after-start.png) · [同号原件对照](handoff-r20/same-originals-after-gwt-cold.txt)

## 退出码、留存和余项

首个浏览器探针因字段定位超时退出 1，只读确认无准备或交接受理后，按页面实际标签复验。全程保留原密钥、加密备份、临时浏览器私有材料和原操作回执。收尾关闭本轮回环代理，恢复原 Core 自启，正常停放 VM。清理已核对无消费者的可重建 GWT 编译缓存，目录减少 123,556 KiB，宿主同次可用空间变化 0 KiB。 [命令退出码](handoff-r20/exit-codes.tsv) · [停放](handoff-r20/native-park.log) · [磁盘](handoff-r20/disk-cleanup.tsv) · [本机原件](../../../../.management-restart-20261201/handoff-r20/)

本轮两次故障位于服务端回执返回后的浏览器响应阶段。继续验证部分文件已提交时的固定续接、授权过期与原号续期、撤销和当前四网关正式部署终验。
