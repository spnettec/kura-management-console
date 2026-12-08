# R398 · 管理中心在发行集网关上能做什么、不能做什么（#4 第 11 组）

#4 第 11 组“中心加密防火墙与双语远程编辑”的冻结条件里，还差“当前候选的完整双语远程编辑与查询结算要在四机环境做”（R339 分诊）。本轮按 R391 的做法把**与标签完全相同的发行集**装成四网关并绑定到中心（12 步 12 OK、4/4 在线且 Kura 可用），然后从中心这一侧对 `yofc-gw-1` 逐项试。原件在 [evidence](evidence)（`python3 -B verify.py` 退出 0）。

## 结论：发行集安装出来的网关不向中心开放防火墙事务，也没有打包的开启方式

| 从中心发起 | 结果 | 证据 |
| --- | --- | --- |
| `agent.status`、`kura.configuration.list`（22 项）、`kura.snapshot.list`（2 项）、`network.inspect` | **SUCCEEDED** | [center-tasks](evidence/center-tasks.out) |
| `firewall.view`、`nm.view`、`service.status`、`ordinary.boot.status` | **HTTP 422 `UNSUPPORTED`**——网关没有宣告这些能力 | 同上 |
| `network.takeover.plan`、`firewall.imported.view`、`kura.configuration.update`、`kura.snapshot.save` | HTTP 400 `INVALID_ARGUMENT`（请求要带参数，没带）——不代表可用；后两项的能力网关没有宣告 | 同上 |
| 管理中心的网关面板（中、英各一张） | 只有 **Kura 配置浏览 / 有线网络管理 / 已接管防火墙 / 跨中心转移审批** 四块；**没有**“防火墙事务”“NM 事务”、启动策略、移交、服务重启、整机重启这些面板 | [zh](evidence/center-ui/gateway-zh.png) · [en](evidence/center-ui/gateway-en.png) · [面板清单](evidence/center-ui.out) |
| 网关宣告的能力（中心读到的） | `agent.status`、`task.reconcile.v1`、`task.network-outcome.v1`、`task.configuration-outcome.v1`、`kura.configuration.list`、`kura.configuration.get`、`kura.snapshot.list`、`network.inspect`、`network.transaction`、`network.takeover.plan`、`firewall.imported.original.v1` | [gateway-after-restore](evidence/center-tasks/gateway-after-restore.json) |
| Agent 的环境文件（安装器生成） | `AGENT_REMOTE_ENABLED=0`、`AGENT_FIREWALL_WRITE=0`、`AGENT_SYSTEM_CONTROL_REMOTE=0`；没有 `AGENT_FIREWALL_REMOTE`、`AGENT_NM_REMOTE` | [env 与 journal](evidence/scene/gw-1-agent-env-and-journal.log) |
| **手工开启**：往环境文件里加 `AGENT_FIREWALL_REMOTE=1` 再重启 Agent | **Agent 的预启动检查拒绝**：`Native agent setup refused: Current remote-switch authority differs from its original Root proof`，systemd 重启到第 4 次；把文件恢复成安装器的样子后立即 `Started`，中心重新读到在线 | 同上 |

读源码对上：Agent（`src/main.rs`）从环境读 `AGENT_FIREWALL_REMOTE` / `AGENT_NM_REMOTE`，缺省都是 0；`src/transport/capabilities.rs` 只有在授了权且防火墙/NM provider 在时才宣告 `firewall.remote.v1` / `nm.remote.v1`；**仓库里没有任何打包文件或 `runtime_setup.py` 动作设置这两个变量**。所以这条路径的产品代码在（早先几轮在各自的夹具里手工授权后验过），但在本版发行集上既没有开放，也没有给操作员的开启入口——手工改环境文件会被 Agent 自己的完整性检查挡住（授权绑定在 Root 的证明上）。

## 这对 #4 第 11 组意味着什么

“中心加密防火墙任务”在本版是**不开放**的功能；中心对发行集网关能做的是上表第一行和四个面板里的只读/接管类操作。这与你 12-06 的方向一致（网络管理按现状发，中心的复刻与 socket 是后续版本）。**需要你定**：#4 第 11 组按“本版不开放中心侧防火墙/NM 事务（产品代码在、无打包入口）”签收，还是要求本版补一个开启入口后再在四机环境做远程编辑。

## 如实登记

- 四网关环境是第三次在同一组制品上一次通过（R391、R397 用的是候选 Core，这次是标签原样）。
- 我先把防火墙事务脚本（`control/center-firewall.py`：准备一个多开一条入站端口的候选、重读、确认、读内核、再试一个会切断管理通道的候选、还原）写好了才去调，第一步 `firewall.view` 就得到 422——脚本留在 control 里作为“本来要验什么”的记录，没有跑到。
- 手工开启那次让 gw-1 的 Agent 重启失败了约 40 秒（18:40:08 → 18:40:21），期间中心读到的仍是上一次的在线状态；恢复后在线。
- 来宾、中心容器、数据卷、httpd 跑完后删除；R21 不变；宿主容器清单与入场时相同。入档前按口令值扫描，没有命中。
