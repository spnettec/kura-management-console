# R334 · #6 收敛窗口的可诊断化（用户核定的 (a)+(d)）：评审拒绝现在说明失败在哪一步与重试规则；现场规则记录

父项 #6，按用户核定登记为产品缺口并修复可诊断性。承接 R315（根因）与 R322（修正为约 2 分钟内自愈）。完整父项仍 **5/12**（签收核对另做）。

## 改动

| 仓库/提交 | 内容 | 现场验证 |
| --- | --- | --- |
| Agent `13627be` | native 侧 `worker` 把完整原因写进自己的 Root 日志，并把**作者化**的领域消息随错误码回传（`INTERNAL` 的底层原因不回传，策略不变）；Agent 的拒绝信息带该消息，`commission()` 总是记录完整链并指出被隐瞒原因所在的日志；`RegisteredSource::read` 说明失败在哪一步并保留校验文本 | ✅ 本轮（下表） |
| Agent `b3dc4b7` | Kura 源读取得到 `KURA_UNAVAILABLE` 时，说明这是“晚到设备后的收敛窗口，重试不超过两分钟，原因在 Kura 日志”；管理桥未连接与 Kura 答复未映射两种情况分开 | ✅ 本轮（下表） |
| kura-networking `f8ee022` | bridge 的 5 处 catch-all 在返回 `KURA_UNAVAILABLE` 前把异常写入 Kura 日志 | ⚠️ **未实机**：bridge jar 随 Agent 包内嵌、摘要被配对锁定（`java-bridge.json` 的 `javaBridgeMetadataSha256`/`coreLoaderSha256`），更换要走正式 loader 过渡，留待下一次 Agent/bridge 配对发行 |

Agent 侧单测：`refusal_tests`（作者化消息保留、`INTERNAL` 不回传不重复）、`local::refusal_tests`（settle 提示与码）；Linux 容器全量 856 通过（首轮 `ordinary_boot::cancelled_followup…` 在并行负载下失败一次，重跑全量通过）。

## 现场（全新 `yofc-gw-8`：发行集 Core `a04b2f5`、Networking `729c661`、Agent `0.1.0~r334.b3dc4b7-1`，普通模式、LAN/WAN 已配、observer + writer root 已建、无围栏）

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 评审（设备齐全） | 通过 | [日志](evidence/review-before.log) |
| reboot：Kura 先于设备启动 | 开机时 0 个 y289 链路，Kura 启动日志 `Could not obtain device for y289…` | [日志](evidence/settle-boot.log) |
| 空转 75 秒后 relink | 设备回来 | [日志](evidence/settle-relink.log) |
| **收敛窗口** | 评审 `UNSUPPORTED` ×9（约 95 秒）；Agent 日志 18 条拒绝，**每条都是** `UNSUPPORTED: registered Kura handover source unavailable (Kura firewall origin: KURA_UNAVAILABLE (Kura answered this read with an error the Agent does not map, or its management bridge closed; when NM devices appeared after Kura started this is the settle window: retry for up to two minutes, the cause is in Kura's log))` | [轮询](evidence/settle-poll.log) · [journal](evidence/settle-journal.log) |
| 自愈 | Kura 逐个重新处理接口（`Settings iface` 11:30:49 / 11:31:19 / 11:31:49 / 11:32:19），**最后一个处理完 6 秒后评审通过**（11:32:25），无需任何重启 | 同上 · [终态](evidence/final-state.log) |

首次通过（Agent `13627be`，同一现场的上一台 VM）已能说出步骤（`Kura firewall origin: KURA_UNAVAILABLE`），18 条拒绝一致：[首轮](evidence/first-pass/settle2-journal.log)。那次还确认了拒绝码的来源：bridge 的 `kura.firewall.origin` 处理器 catch-all 返回 `KURA_UNAVAILABLE`（[代码位置](../../../../kura-networking/bundles/org.eclipse.kura.management.bridge/src/main/java/org/eclipse/kura/management/bridge/ManagementBridge.java)），Agent 把读调用上未映射的 Kura 答复归为 `KURA_UNAVAILABLE`。

## (d) 现场规则（记入台账）

**reboot/relink 之后重试评审直到通过，实测不超过 2 分钟；不需要重启 Kura。** 拒绝信息本身现在写明这条规则。

## 未覆盖

- R322 里在“已围栏、已 initialize”现场看到的 `INTERNAL`×8 → 瞬态 `CONFLICT` 这条路径，本轮没有重现：同一状态的 VM 冷启被 Core 门禁拒绝（`CONFLICT: missing or incomplete Core boot observation`，[首个 VM 的 commission](evidence/fenced-first-vm/commission.log)），R322 当时的现场条件未复现。该路径的 `INTERNAL` 原因现在会出现在 native writer 自己的日志里（`Native NM writer request refused: <完整链>`），但没有实机记录。
- Kura 侧日志（`f8ee022`）未实机，见上。

[退出码](evidence/exit-codes.tsv)（`install` 的 rc=1 是 `install.sh` 末尾已知的 `Version: unbound variable`，安装在它之前已完成）· [输入](evidence/control/input-pins.tsv)

VM `yofc-gw-8` 停放后删除（按用户清理要求，不留多余 VM）。R21 仍常驻。
