# R184 · 正式 GWT 通道 CSV 错误与同 Root 续配

父项 #4 原第 3、4、5 组，关联 #12。按原 14 组重新对照本地原件。2026-11-22 的文档明确采用降低粒度的关闭口径。本轮沿用可核证的历史结论和实际证据，继续按照原条款补业务覆盖。[14 组逐项索引](../original-groups-current.md) · [历史关闭口径](../../20261116/parent-4-api-groups-closure.md)

## 变更与制品

- GWT 本地 `46b9da5c34270d6df0e5a7af6544a0afe3571de1` 接通 CSV 拒绝结果与界面。`d18b904108238a3a9c501c916bcd5466b14f1e08` 移除旧诊断拼串和逐行数字的共享字段。使用 CSV 记录序号，表头计为 1。无数据或结构不能解析时用文件级提示。英文、中文实装，日文资源完成 GWT 编译。
- JDK 21.0.13.1、Maven 3.10.2 运行正式 GWT 根 reactor。首次编译检出数值转换还引用旧字段，退出 1，修正后 44 加 508 项通过。私有 Maven 缓存中的七个直接 Core JAR 来自 R182 已与 R177 正式包匹配的字节。[编译配对](build-core-dependencies.tsv) · [测试原件](test-summary.txt)
- 上一代 GWT `69c518f` 的正式包 SHA-256 是 `2929a3d3da7b236e3fdfcf8f6463eee04606314049b2d4ef91f33c1df87724dd`。后继 `3.0.0+api2~git20261203010828.d18b904-1` SHA-256 是 `05d5c4fc469978a1ff32c478a27487dbe2f0774a8b883a15b73a4888d4903a60`。Debian 顺序升高，已装包保持 `Pre-Depends: kura-core-osgi-api2`。八包共 279 件载荷从原归档逐项核对，涵盖 Core 的两份 API2 JAR 和实际 OPC UA provider。[包的源码及摘要](package-inputs.tsv) · [换版](upgrade.log) · [载荷](selected-installed-payload.txt)

## 隔离实装

Debian 13.7 ARM64，系统容器 `yofc-asset-csv-r184-20261203`，完整 ID `7e300ae5a6794e1081ecb9b1de33329e2841aedd2121f6db9f75d516f4a579bc`，Root `240:12209169`。machine-id SHA-256 为 `6323d3f4ab98be6b0d1d9dae161fe6c5e2248efed5a994afbc1a79eddf933da0`。网关无宿主挂载，无外网。独立 asyncua 对端只监听其回环 18400，源目录只读挂载。Agent 先于 Core 安装。首次 Deployment 因夹具归档带入宿主 UID 501 被前置检查拒绝，退出 100。核对该包未安装、Main 与 Agent 均未启动、dpkg 审计为空。保留同一文件内容和 inode，将机器身份文件改为 root:root 0444，再从被拒处继续正式安装，退出 0。[拒绝现场](install-refusal-state.txt) · [同身份修正](machine-ownership-repair.txt)

1. 以已装旧 GWT 创建生产 OPC UA Driver、关联 Asset，导入两条通道。错误样本的第三条逻辑记录包含非法命名空间索引，HTTP 500。正式 GWT 显示通用警告，没有拉取暂存配置。[旧版响应](base-invalid.json)
2. 同 Root 停止 Main 到 PID 0，解包、配置后继版本，合法 Main 以 UID `kurad`、JDK 21 和 FD9 租约恢复，Agent 维持原 systemd InvocationID。旧快照摘要保持。新英文、中文会话分别上传相同错误类，各返回 HTTP 400 和 `INVALID_CHANNEL_CSV:3`。显示本地化的第 3 条记录提示，响应不含错误输入原值，也没有暂存读取或配置写入 RPC。两次拒绝前后 Main 和原快照回读一致。[英文响应](invalid-en.json) · [中文响应](invalid-zh.json) · [英文界面](invalid-en.png) · [中文界面](invalid-zh.png) · [Main 与快照](main-continuity.txt)
3. 用正确 CSV 增加一条只读通道，确认一次正式配置更新，导出三条通道。重新启动原 Root Main 后保留新快照，实际浏览器读到 `18411`、`18412`、`18412`，独立 OPC UA 客户端确认端点两项原值连续。[单次确认轨迹](browser-dispatch.jsonl) · [导出](corrected-channels.csv) · [重启后数据](post-cold-values.json) · [独立读回](peer-after.json)

## API2 与交接

将 R62 到当前 Core 的 channel、driver、comm、message 和 cloudconnection/message 源码逐路径对照，无变化。OPC UA、Position bundle 同一提交。Wires 的 manifest 变动只涉及迁移后的 Core 共用脚本接口，原 channel/driver 迁移保留。R62 的 21 个 bundle 与 26 条 OSGi 接线继续有效，在本轮正式 Main 又实测 GWT→OPC UA 业务。本轮未重跑 Position 设备业务或全体 API 消费者。[源码对照](api2-source-scope.tsv) · [R62 的实际接线](../api-wiring-r62/README.md)

停放前第一次挂载格式断言退出 1，核对实际容器身份和两个只读挂载后再关停。网关退出 0，独立对端在业务验收结束后收到显式 SIGINT，退出 130。原 Docker 运行清单一致，未增开 VM，R21 保持原现场。仅移除三份可从源码或正式 deb 重建、无打开者且无挂载的 target。目录减少 407,820 KiB，清理窗口宿主可用增加 214,852 KiB。全轮保留正式包、原件和隔离现场后，宿主可用净减少 1,021,516 KiB。[退出码](exit-codes.tsv) · [停放](park.txt) · [目录计量](cleanup.tsv) · [宿主可用空间](storage.txt)

去敏证据在本目录。本机完整原件、运行脚本和正式候选在 `.management-restart-20261201/asset-csv-r184/`。#4 仍待原组逐项验收，优先合并正式网关上的云三成员与受限服务、失败恢复及双语编辑。整体 12 个父项的完整签收仍为 3/12。
