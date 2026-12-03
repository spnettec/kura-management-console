# R186 · GWT 多字段编辑状态与正式包续配

父项 #4 原第 1、3、4、5 组，关联 #12。R185 在正式 MQTT Transport 表单留下可复核反例。改 broker 地址，再还原另一个字段，原地址改动还在编辑器里，Apply 已禁用。这一反例的正式写入次数为零。[R185 原反例](../cloud-stack-r185/transport-dirty.json)

## 修复及构建

GWT 本地提交 `dd7a52e` 将文本、选项、布尔及服务目标字段与各自已接受的值配对。表单只有在全部受跟踪字段恢复且无模型变更时退出待保存状态。密码编辑和列表结构变更继续走现有表单变更路径。收到正式读回或显式重置后，编辑器以当前已确认值作为下一轮基线。实现沿用现有的表单写入和条件回执流程。

测试从 GWT-only 源直接编译，用例覆盖撤回一个字段保留其他编辑、接受新值后的下一次差异比较，以及重建控件后保留模型变更。早期两个测试编译尝试退出 1，查到 Maven Java 编译与运行 JAR 均没有该 GWT 客户端类，最终按现有客户端测试方法修正。JDK 21 和 Maven 3.10.2 正式 reactor 最终 44 加 511 项均通过，GWT 英文、中文和日文编译完成。[提交](gwt-lineage.txt) · [测试](test-summary.txt)

正式候选 `3.0.0+api2~git20261203013133.36a860c-1_all.deb`，SHA-256 `1074994b2c47bc30ca6945ca4295e75f42f99935a212ea1ad3e2086babd79706`。包由本地 `36a860c` 构建，七个直接 Core Maven 依赖以已匹配 R177 正式包的字节为准。上一代 `d18b904` 和其他六件配对归档沿 R185 的既有发行回执。dpkg 确认 Debian 版本顺序升高及 `Pre-Depends: kura-core-osgi-api2`。[正式包摘要](successor-sha256.txt) · [构建依赖](build-core-dependencies.tsv) · [前代配对](../cloud-stack-r185/package-inputs.tsv) · [换版](upgrade.log)

## 原现场

沿用完整 Docker ID `98410c70a760c83e06ba35838e4af42aa6e6d4d82a35d3203188c957bc1d8002` 的已停 R185 Debian 13.7 ARM64 容器。无外网、无宿主挂载。重启容器后 inode `12212145` 保持，overlay 设备号由 245 变为 240，因此首次整对设备检查退出 1。后续结合原容器 ID、创建时间、机器身份文件摘要和原七份快照逐一确认同一持久 Root。旧包浏览器只读时 keep-alive 为 31。停 Main 到 PID 0，再解包与配置后继，合法 Main、原 Agent InvocationID 和七份快照均通过检查。[现场核对](resume-scene.txt) · [旧包只读](inspect.json) · [Main 与快照](main-continuity.txt)

## 正式界面结果

1. 英文页面修改并撤回单字段，Apply 随之禁用。改变 broker 和客户端 ID 后只撤回客户端 ID，Apply 保持可用。随后交叉修改布尔 Clean-session 和 MQTT 协议选项，逐一撤回文本和选项仍保留其他编辑。全部撤回才禁用 Apply。[12 个实际状态断言](aggregate.json) · [其他编辑仍可保存](other-edit-remains-eligible.png)
2. 将 keep-alive 从 31 改成 37，再撤回额外的客户端 ID 改动。实际确认仅派发一次 `updateStackComponentConfiguration`，服务返回成功。配对读回后 Apply 禁用。再次编辑后通过 Reset 恢复本次确认值 37。磁盘上原七份快照逐项保持，只增加一份快照，选定传输配置中仅 keep-alive 改变。Core 的两份 API2、GWT 与同装七包共 273 件已装载荷匹配正式归档。[一次确认轨迹](browser-dispatch.jsonl) · [重启后快照](history-after-restart.json) · [实装载荷](selected-installed-payload.txt)
3. 同 Root 重启 Main，通过新的中文会话读回 37。另一中文会话在受限 SSL 表单改变并撤回吊销模式，按钮响应正确，正式模式 `CRL_ONLY` 保持，两轮只有读取。Main PID 和 InvocationID 均变化，写租约、原 Agent 进程代与最后快照保持。[云回读](cold-zh.json) · [SSL 回读](ssl-revert-zh.json) · [中文 SSL 截图](ssl-choice-reverted-zh.png)

## 停放与复核

同一隔离容器正常退出 0。R185 的 broker 和原卷保持停放，R21 仍是唯一运行的测试 VM。只移除本轮无打开者、无运行挂载且可从源码和保留正式包重建的三个 target 目录。目录计量减少 409,000 KiB，清理窗口宿主可用增加 215,884 KiB。整轮保留正式包、原件和现场后，宿主可用净减少 191,132 KiB。[停放](park.txt) · [退出码](exit-codes.tsv) · [目录](cleanup.tsv) · [宿主空间](storage.txt)

完整父项仍为 3/12。R185 的跨字段缺陷在当前正式包完成复验。#4 继续处理其余云工厂、专用编辑及原 14 组不足的恢复和 provider 证据。原件、控制脚本和正式包在 `.management-restart-20261201/gwt-dirty-r186/`。去敏目录可用 `python3 -B verify.py` 与 `shasum -a 256 -c SHA256SUMS` 复核。
