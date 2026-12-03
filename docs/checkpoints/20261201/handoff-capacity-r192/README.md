# R192 · 正式包交接满额、归档及补位

父项 #7，关联 #1、#12。现行 Core/GWT 正式包的固定交接容量条件通过。独立 Debian 13.7 ARM64 systemd 容器 `7b6ac3aa62a1680f8e60b9bf7a3f2ac6b1459ea35f493a3eee7dc273447db66f`，Root `1048610:12573206`。使用新 machine-id、独立 Root、network none 和 private cgroup，无宿主挂载。R190 的原现场和未决原号保留。[现场身份](scene.log)

Core `5a188710ed98fdb112dc5547cd6f1fd181eb802c`，SHA-256 `0f932fe079d8b38bda750c4dda778cdfd83129e8c012ea95efe1bc61e2c92c4c`。GWT `8899f7d7bb14f1341a0330d4e3a621aea3852f7b`，SHA-256 `4830e152108fbab15edc8c33cc12db2b33ac4ebcac94c2d490d8e6b5c035f72f`。JDK 21。正式顺序先装 Agent，再装 Core、Networking、GWT、Deployment、Wires、Cloud，逐件核对 273 件已装载荷和两份 API2 JAR。构建、Debian 顺序和源码字节对照沿 R191 原件核证。[先前正式构建](../handoff-capacity-r191/README.md) · [包版本源流与 SHA-256](package-inputs.tsv) · [实装载荷](installed-payload.tsv)

| 验收条件 | 实际结果 |
| --- | --- |
| 真实满额 | 同一 GWT 准备和核验下真实签发 32 份不同授权。独立 HTTPS 逐份按原号撤销并确认发布、启动均未发生。浏览器最近历史已满 32 条。 [原号及派发](browser-fill.json) · [满额 Root](full-native.json) |
| 第 33 份原号的明确拒绝 | `1a798ca5-674f-44ff-81dd-a18997c74691` 的 Root 签名预约 `aecef768-cc0a-4a56-b768-76e6034b1093` 为 `NOT_ADMITTED`。GWT 原号回执为 `NOT_DISPATCHED`，界面明确提示原步骤未发送。Root 原号无交接、发布和启动记录。 [原号核对](refused-original.json) · [实际提示](capacity-refused.png) |
| 归档释放一个名额 | 独立 HTTPS 归档原撤销号 `06daa121-1b77-4c69-8e11-a6867105f6db`，归档号 `23986bee-2bd0-472d-827c-9439d5439b73`。活动名额从 32 降至 31，32 份原物理授权及撤销记录保持。授权 GWT 管理员采纳同一归档证明。 [归档](browser-archive.json) · [GWT 证明](browser-adopt-local.json) · [容量读回](archived-native.json) |
| 新号补位 | 在同一准备和核验下，浏览器先读回第 33 份原号的未发送回执，再经显式操作发放新号 `86bf1502-6ad5-4b26-b648-f9a998e1ba77`。新凭据经独立 HTTPS 撤销。活动名额恢复至 32，物理授权及撤销回执各 33 份，近期历史保持 32 条。 [补位](browser-readmit.json) · [新终态](readmitted-native.json) |
| 同 Root Main 重启 | Main PID 从 3046 变为 15444，写租约 inode 578 不变。新浏览器查得原撤销和同一归档号。两端按第 33 份原号重新读取拒绝，结果与重启前一致。原密钥、配置源、Agent invocation 和全部原授权、撤销文件保持。 [冷原号核对](refused-original-cold.json) · [冷 Root](cold-native.json) · [实际界面](post-restart-original-archive.png) |

上述 32 份满额、拒绝、归档、补位及冷读的正式运行命令均退出 0。沿用 R190、R191 的失败原件以供对照。R192 两个准备类 ROOT 业务回执原样，未派发发布或启动。原 R190 UNKNOWN 继续留在原 Root。[全部退出码](exit-codes.tsv) · [时序与原号](steps.jsonl) · [浏览器入口](browser-acceptance.mjs) · [正式联验脚本](finish-capacity.sh)

确认宿主原件摘要及来宾无打开消费者后，清理 R192 的 9 份来宾包传输副本。来宾暂存目录减少 255,372 KiB，清理窗口宿主可用空间变化为 −16 KiB。R192 正常关机退出 0。R190b 原现场继续运行，R21 是唯一运行中的测试 VM。此前包级核证的宿主临时目录回收见 API2/R017 同轮记录。[来宾清理](guest-cleanup.log) · [宿主计量](guest-cleanup-space.tsv) · [停机](park.log) · [API2 与 R017](../api2-and-r017-r192/README.md)

完整签收仍为 **3/12**。#7 的固定交接容量链已结算。其余生成代和独立未派发历史容量、历史首次 TLS 与已发布半凭据及部署故障范围继续按原台账核证。
