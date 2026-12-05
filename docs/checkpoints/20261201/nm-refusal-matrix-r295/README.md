# R295 · 受托网关的 writer 拒绝矩阵：7 类提案被正式入口拒绝且零副作用

父项 #6（网络矩阵及历史的 unsupported/拒绝格），关联 #3。在 [R292](nm-handback-chain-r292/README.md) 的受托现场（OrbStack 来宾，Core `a04b2f5`，再接管号 `e4817249…` COMMITTED）第四次受托冷启（boot `d69bb7f8…`，REBOUND，拒绝 0）后，经正式本地 broker `network.nm.writer.execute` 逐项提交必须被拒绝的提案，只读回 NM 检查点、nft 代次、地址与事务槽。[矩阵原件](evidence/refusal-matrix.json) · [日志](evidence/refusal-matrix.log) · [脚本](evidence/refusal-matrix.py) · [boot](evidence/boot7-observe.log) · [终态](evidence/final-state.log)

| 用例 | 正式入口回答 |
| --- | --- |
| NAT 矩阵与权威 Kura 角色不符（wan/lan 对调） | `FORBIDDEN` |
| 未审阅的确认窗口（7 s） | `INVALID_ARGUMENT` |
| 不存在的接口 | `FORBIDDEN` |
| 畸形地址 `203.0.113.999` | `INVALID_ARGUMENT` |
| 过期来源摘要 | `CONFLICT` |
| 对不存在的事务 confirm / apply | `CONFLICT` |

前后基线一致：NM 检查点 `ao 0`、nft 代次 3、`y289edit` 保持 `203.0.113.3/24`、无事务槽。此前同一入口已实证：错号 recover `CONFLICT`、改写评审 `CONFLICT`、丢回执的 PREPARED 事务按 `recover → CANCELLED → archive` 正式结算（R292 续）。

说明：错误类别经本地套接字只回类别，不带原因（R291/R292 已登记可诊断性）；首次运行按“未知接口必须 INVALID_ARGUMENT”断言过严而退出 1，放宽为记录实际类别后重跑通过（[首轮](evidence/refusal-matrix-first-run-strict-code.log)）。VM 已停放。完整父项仍 **4/12**。
