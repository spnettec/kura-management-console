# R196 修复独立未派发历史满额后的原号终态

父项 #7，关联 #1、#12。R195 已验证独立回执簿的 64 条容量和归档释放，也留下旧版第 65 号 `0c299df2-1aa1-4f20-982c-2c66dceedc7d` 无明确终态。该原场景继续关机保留。本轮修复并验证独立新 Root 的后继制品。 [R195](../no-dispatch-capacity-r195/README.md)

## 修复与正式制品

GWT `e03c80742607d65e2ee4d8eec08873defb81d1e2` 使用现有 Root 预约记录保存本次新请求的拒绝。本地未派发回执簿已满、且业务调用尚未派发时，若还没有 Root 拒绝，则仅预约和关闭本次新号。Root 已明确拒绝时，沿用同一预约。GWT 只有在原请求、Root 终态、本地不存在业务意图及原关联材料能核定时才返回 `NOT_ADMITTED / ROOT_ADMISSION_CLOSED`。新的拒绝证据使用原有可归档的预约记录。Root 应答丢失仍保持未决，只能查原号或进入现有的管理员显式关闭流程。

旧版在三条新增回归中复现失败。修复后 50 项相关回归通过，JDK 21 正式 reactor 561 项通过。候选 Debian 包 `kura-management-ui_3.0.0+api2~git20261203075433.e03c807-1_all.deb`，SHA-256 `6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176`。Core 保持 `5a188710ed98fdb112dc5547cd6f1fd181eb802c`。隔离容器正式将 GWT 从 `3.0.0+api2~git20261203024238.8899f7d-1` 换到新包，Debian 版本升序、触发器、安装后审核和七包 273 件实装检查通过。 [旧版回归](baseline-report.txt) · [相关回归](targeted-tests.txt) · [正式测试](candidate-tests.txt) · [配对与摘要](gwt-sha256.txt) · [正式换版](gwt-upgrade.log) · [已安装载荷](final-installed-payload.tsv)

## 新 Root 实装验收

新建独占 Debian 13.7 ARM64 systemd 容器 `dfd06f6069068c9f3617c3a809fc9f19af96585e3312694e5831da7ac671c7e9`。系统 Root `1048610:12593469`，GWT 数据 Root `1048610:12594502`，无外部网络和挂载。为复现故障，在本轮同一 Root 构造 64 条新测试回执和一份生成代中断意图，避免重复 R195 的正式填充。换版前后这些夹具与原密钥配置一致。 [现场](scene.log) · [测试夹具](full-fixture.json) · [换版前](before-upgrade-native.json) · [换版后](after-upgrade-native.json)

| 条件 | 结果 |
| --- | --- |
| 首次满额请求返回终态 | 真实 GWT 仅派发一次备份请求 `3aae93de-53fe-4453-b9f4-e2ea0810f8e8`。HTTP 200 返回 `NOT_ADMITTED`，Root 预约 `2ba2edb5-22b4-4705-a97d-08c0e0b7d875` 同号关闭。本地和 Root 均没有对应备份业务或拥有意图，满额回执簿仍为 64 条。 [真实首响应](first-dispatch.json) · [Root 与原件](confirmed-terminal-native.json) |
| 原号与独立归档 | 新浏览器按原号读到 Root 确认，显式归档原预约，归档号 `7c292f71-c0f8-4511-933d-01230cb12e67`。原预约活动数由 1 降到 0，仍可读取原件，64 条原回执无变动。 [浏览器](browser-archive.json) · [归档界面](confirmed-overflow-archive.png) · [归档后原件](archived-native.json) |
| 同 Root 冷读 | Kura Main 由 3051 重启到 4454，原 boot、Root、FD 9 写租约 inode、Agent invocation、密钥与原回执均保持。新浏览器只读查询原拒绝与归档号，未再次派发。 [新浏览器](browser-cold.json) · [冷读界面](cold-original-terminal.png) · [原件](cold-native.json) |

实装首轮浏览器收到明确终态后，旧提示文案断言超时退出 1。保留首个 HTTP 响应和截图，对实际 Root 回执核证后，用新会话按原号只读，之后显式归档了同一预约。未重发备份。 [当次截图](failure-seed.png) · [逐阶段退出码](exit-codes.tsv)

## 剩余范围与现场

R196 覆盖本地未派发簿已满而 Root 能保存并确认拒绝的情况。两处容量同时用尽、Root 不可用或缺少正面证明仍按原未决规则处理。R195 历史原号继续保留。生成代业务历史的独立容量、其他已配置中心证书故障、R55 前首次 TLS 原现场及其余部署故障尚待核证。完整父项 **3/12**。 [台账](../current-parent-audit.md)

R196 正常关机，原容器保留。R195 原容器、R190 原进程和 Root、R21 原 boot 逐项匹配，未新增 VM。仅清理可重建且无消费者的本轮中间产物。来宾中转目录减少 288,720 KiB，宿主在该测量窗口可用空间变化 −20 KiB。宿主独立构建目录减少 587,572 KiB，对应宿主可用空间增加 369,132 KiB，本轮宿主可用净变化 −609,448 KiB。正式包和全部回执保留。 [关机](park.log) · [其他容器](preserved-after.txt) · [R21](r21-after.txt) · [清理](guest-staging-cleanup.tsv) · [计量](space-deltas.tsv)

用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 复核证据。
