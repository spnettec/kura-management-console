# R198 GWT 生成代业务历史满额、归档和补位

父项 #7，关联 #1、#12。前置准备冲突已由 [R197](../generation-preflight-r197/README.md) 修复。本轮实际填满生成代业务历史，完成第 65 号核定、签名归档释放、新号补位与同 Root 冷读。独立未派发历史和固定交接容量分别沿用 [R195](../no-dispatch-capacity-r195/README.md)、[R196](../no-dispatch-terminal-r196/README.md) 和 [R192](../handoff-capacity-r192/README.md)。

## 制品与现场

新建独占 Debian 13.7 ARM64 systemd 容器 `e97eaeca5d616c0d8ba26b74117c417f2a5ab1551433fddbf34d1206ae4876c1`，Root `1048610:12601183`。网络为 `none`，无外部挂载，Chrome 通过固定容器的宿主回环中继访问正式 GWT。未新增 VM。采用当前正式配对制品，先安装 Agent、再安装 Core 与 sibling。两份实装 API2 JAR 摘要相同，七包 273 件载荷与发行包逐项配对。 [现场](scene.log) · [源流与版本](package-lineage.tsv) · [API2](api2-installed.tsv) · [载荷](installed-payload.tsv)

| 主要制品 | 源码提交 | SHA-256 |
| --- | --- | --- |
| Core ARM64 Debian | `e15d27c9aec5f07c1a75a77b963f01fcca53718e` | `9ef02780a165f1f7c2030e1cbc4123545a5d9f30ca39ffcca2bdcd2f5909dbeb` |
| GWT 正式 Debian | `e03c80742607d65e2ee4d8eec08873defb81d1e2` | `6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176` |

## 实测结果

| 条件 | 结果 |
| --- | --- |
| 正式填满 64 条 | 实际 GWT 顺序提交 64 个独立生成代准备，全为 `SUCCEEDED / ROOT_ORIGINAL`。每次用原准备号和原摘要通过正式 Root 预约与命令取消，避免尚未关闭的准备串扰。64 份准备、64 份取消、128 条有效 Root 业务记录均来自正式入口。活动密钥与 provisioning 保持。 [逐笔派发](preparation-dispatches.tsv) · [逐笔取消](cancellations.jsonl) · [满额快照](full-native.json) |
| 第 65 号满额回执 | 请求 `a5d9f453-b916-4fcf-bcee-4f0f9d4c73af` 在 GWT 显示 `UNKNOWN`，Root 原预约 `6ca2a45e-0587-4f6b-b1f2-6d236630f803` 保持 `RESERVED`，没有准备或其他原业务记录。管理员通过实际 GWT 按原预约明确确认未受理。Root 冷读为 `NOT_ADMITTED`，GWT 原生成代操作回读为 `NOT_DISPATCHED`。原号未重发。 [满额界面](generation-at-limit.png) · [关闭界面](generation-original-reservation-closed.png) · [原号关闭前](limit-native.json) · [关闭后](closed-native.json) |
| 归档释放并正式补位 | GWT 对首个准备 `e698033d-ee90-4d54-b6bd-6f3094c7fdf8` 确认签名归档，归档号 `766322b9-6292-4651-921e-8260b4c6f54c`。物理 64 份准备与取消记录保持，GWT 活动数降至 63。新准备 `76fa47ad-f6ef-44c6-a3a1-2c4b3198c7a5` 正式准入后也完成原号取消。最终 GWT 64 条活动历史，保留 65 份物理准备与 65 份物理取消，Root 业务记录为 130 份，其中 129 份计入活动配额。 [归档](generation-signed-archive.png) · [释放](archived-native.json) · [补位](readmitted-native.json) |
| 同 Root 冷读 | Kura Main 从 3103 重启为 17687。原 Root、同一 boot、FD 9 写租约、Agent invocation、65 组原件的逐文件摘要与 inode 保持。新浏览器仅查询首份准备和归档、第 65 号未派发结果及补位准备。 [浏览器](browser-cold.json) · [冷读界面](archived-generation-cold.png) · [原件](cold-native.json) |

首次中转时制品路径被误改成本轮目录，原制品仍在 R197b；核对 SHA-256 后在同一独占容器继续。首次 Chrome 登录前中继遇到连接复位，现场核对正式业务和预约为空后修复中继，随后开始首个准备。两次故障均保留退出码。 [包路径错误](stage-local-path-before-fix.log) · [连接错误](proxy-seed.log) · [首派前核对](seed-pre-dispatch-check.txt) · [退出码](exit-codes.tsv)

## 剩余范围、停机与空间

本轮结算 #7 的生成代业务历史满额、原号显式关闭、有效归档释放和补位。R195 与旧 R197 的历史证据缺口、两类资源同时耗尽、其余中心证书恢复及部署故障仍按原台账核证。完整父项仍为 **3/12**。 [父项台账](../current-parent-audit.md)

R198 正常关机，原容器与公开证据保留。R190 原进程与 Root、R21 原 boot，以及 R195、R196、R197 与 R197b 停机现场均核对保持。仅移除 9 份已核 SHA-256 且无消费者的来宾中转包，目录减少 255,376 KiB。清理窗口宿主实际可用空间变化 −36 KiB，全轮净变化 −601,876 KiB。 [关机](park.log) · [原容器](preserved-after.txt) · [原 VM boot](r21-after.txt) · [空间](space-deltas.tsv)

可用 `shasum -a 256 -c SHA256SUMS` 和 `python3 verify.py` 完整核对本轮证据。
