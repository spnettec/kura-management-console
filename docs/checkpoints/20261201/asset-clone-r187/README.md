# R187 · Asset 通道 CSV 克隆持久化

父项 #4 原第 3、4、5 组，关联 #12。使用两个实际 OPC UA 服务端和两个各自绑定 Driver 的 Asset。源导出含可读写的 sample187 和只读的 readonly187。目标起初将同名 sample187 绑定到不同节点，另有目标独有的 local187。源 CSV 从实际 GWT 下载，原样交给目标界面。

## 旧包对照

正式 GWT `36a860c` 的英文合并更新同名通道，保留 local187，并从目标实际端点读到 18733。中文替换在草稿里移除 local187，旧保存 RPC 返回 200/OK。随后正式导出、最新快照和另一个会话均显示 local187 仍在。数据写入检查在派发前终止，两个服务端值保持。源 Asset 的配置回读一致。[源导出](source-channels.csv) · [目标初值](target-channels.csv) · [合并后](merged-target.csv) · [旧替换后](replaced-target.csv) · [旧快照](history-after-replace-first.json)

## 修复

GWT `666243f` 以已接受的通道列表计算删除集，同一个带预期版本的配置更新明确删除原通道属性。普通 Driver 和无删除的 Asset 写入沿用原有 RPC。服务端核对目标是实际 Asset，并对请求同时删除和提交同一通道字段、已缺席的通道等情况拒绝写入。首次正式构建的三条新增回归均通过。既有密码占位测试通过反射调用改签名的私有方法，首轮退出 1。后续 `8b28a4b` 修复测试调用，保留既有密码覆盖。[提交与首轮失败](gwt-lineage.txt) · [命令退出码](exit-codes.tsv)

JDK 21、Maven 3.10.2 正式 reactor 共 558 项通过。七个直接 Core 依赖从已核验的发行缓存定点复制并校验。后继包为 `3.0.0+api2~git20261203014420.8b28a4b-1_all.deb`，SHA-256 `bf76fb3c772d5db8767ff7e59a45bbc0b61a260e94ce74f799cce085acb059f7`。关停 Main 后正式解包和配置，dpkg 核对升序、API2 前置依赖和安装状态，退出 0。[依赖配对](build-core-dependencies.tsv) · [测试](test-summary.txt) · [摘要](successor-sha256.txt) · [dpkg](upgrade.log)

## 隔离现场

Debian 13.7 ARM64 systemd Docker 容器完整 ID 为 `d7bd11beff57f3cd36f4c231e880c7829c39edbf335255ae487a69a76bf344f0`，Root `240:12215993`。无宿主挂载和外部网络。先装 Agent，再装 Core 及扩展，共八个正式包。独立测试容器在相同隔离网络命名空间提供两个回环 OPC UA 端点。安装、换版和复验沿同一持久 Root，原 Agent 进程代保持。复验期间 R21 为唯一运行的测试 VM。[测试现场](scene.log) · [原包与提交](package-inputs.tsv)

## 正式复验

- 同一份源 CSV 在正式中文 GWT 替换后只剩源的两个通道，源再次导出逐行一致。新会话使用目标 Asset 写入一次 18777。独立客户端核对目标的 sample 从 18731 变成 18777，源的 sample 保持 18711，另四个节点值保持。[新替换回执](replace-target-zh-retry1.json) · [目标导出](fixed-replaced-target.csv) · [源导出](fixed-source-after-clone.csv) · [写入回执](write-target-retry1.json) · [实际端点](peer-after.json)
- 首次快照检查把十份保留窗口误写为无限增长，退出 1。按现行窗口校正后，种子文件摘要保持，八份旧业务快照逐项一致，最旧业务快照按产品策略轮转。新快照仍包含空值删除标记，目标独有通道的节点值已清除。同 Root 重启后 Main PID 与启动代变化，FD 9 写租约、Agent 进程代、快照与端点读数保持。两个新中文会话分别读回 18711 和 18777，两个只读通道均不可写。八包共 279 件实装载荷与正式归档匹配。[Main](main-continuity.txt) · [快照](history-after-restart.json) · [源回读](read-source-zh.json) · [目标回读](read-target-zh.json) · [载荷](selected-installed-payload.txt)

## 停放

本轮网关和测试端点容器各自正常退出 0。核对路径和消费者后，移除隔离 tmpfs 的六份重复包，目录减少 251,060 KiB，宿主该窗口可用减少 16 KiB。随后移除三个可重建的 GWT target，目录减少 409,052 KiB，宿主该窗口实增 215,980 KiB。整轮宿主可用净减少 1,020,844 KiB。保留同 Root、输入与后继正式包、全部工作回执。[停放](park.log) · [目录](cleanup.tsv) · [宿主前后](generated-storage.txt) · [tmpfs](cleanup.log)

#4 的 OPC UA Asset CSV 合并、替换和实际端点隔离已核证。其余 provider 的专用编辑与恢复沿原 14 组继续验收。#12 增加正式 GWT 后继、原数据和已装载荷的证据。完整父项仍为 3/12。原件与控制脚本位于 `.management-restart-20261201/asset-clone-r187/`。归档 CSV 统一行尾。去敏归档可用 `python3 -B verify.py` 与 `shasum -a 256 -c SHA256SUMS` 复核。
