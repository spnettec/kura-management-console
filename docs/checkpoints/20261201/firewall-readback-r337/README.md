# R337 · v4 防火墙读回在 PUT 之后约 0.5–1 秒内仍是旧规则：窗口内写回会把刚提交的规则回退（已复现并量测；试过的组件侧修复无效已撤回）

父项 #4（原第 10 组“NM、NAT 及其他 writer”），承接 [R336 更正](rest-roundtrip-r336/README.md)。v4 防火墙（`org.eclipse.kura.net.admin.FirewallConfigurationService`，SelfConfiguringComponent）的读回取自组件自己的 `getConfiguration()`，而 Core 的 PUT 只是把新配置写进 Config Admin，由 DS 异步交给组件。本轮把窗口量清楚，并检验了一个修复方向。完整父项仍 **6/12**。

## 现象（`yofc-gw-12`，发行集 Core `a04b2f5` / Networking `729c661` / Agent `b3dc4b7`）

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 PUT（67/53 + 显式 NAT）之后，由**同一会话紧接着**发的 GET | v4 开放端口只有默认 22/443、`firewall.nat` 为空（应用前的状态） | [读回汇总](evidence/r337-read-backs.log)（`read-before.json`：2 条、无 5353） |
| 稳定后的 GET 与快照 | 规则齐全；PUT 带走的快照含已提交的规则（Core 把提交值叠加进快照，R216 的修复对 v4 防火墙同样成立） | [稳定态](evidence/r337-settled.log) · [快照清单](evidence/r337-snapshots-before-big.log) |
| 真实 reboot（规则已应用后） | 规则、legacy 规则文件、GET 全部保持 | [重启后](evidence/r337-after-reboot.log) |
| **PUT 新增端口 8082 → 紧接着的 GET（旧规则，无 8082）→ 原样写回（去掉 8 个 `-1` 前缀哨兵以便被接受）** | 写回 **200**；12 秒后内核里没有 8082——刚提交的改动被自己的读改写回退 | [日志](evidence/r337-revert-writeback.log) |

## 窗口有多大

同一登录会话里 PUT 之后连续 GET（每次 GET 约 0.5 s 才返回）[脚本在来宾存档内]：

| 构建 | PUT | 第一个显示新端口的 GET |
| --- | --- | --- |
| 发行集 `729c661` | g（新增 8084） | +1.086 s（第 2 次；第 1 次仍是旧值）[日志](evidence/r337-release-measure.log) |
| 试验构建 `b915faf` | h（新增 8085） | +0.804 s（第 2 次；第 1 次仍是旧值）[日志](evidence/r337-fixed-measure.log) |
| 试验构建 `b915faf`（另两次） | d、f | +0.518 s（第 1 次）、+0.727 s（第 2 次）[d](evidence/r337-window-measure-d.log) · [f](evidence/r337-window-measure-f.log) |

结论：窗口约 0.5–1 秒，取决于 Config Admin → DS 的异步投递，与内核应用快慢关系不大（60 条新规则也一样在 1 秒内可见）。

## 试过并撤回的修复

- kura-networking 试验提交 `b915faf`（[补丁](evidence/r337-tried-commit-b915faf.patch)）：让两个防火墙服务的 `getConfiguration()` 返回最近一次 `updated()` 拿到的配置，而不是实时规则。单元测试 12 项通过（去掉修复时两项按预期失败）[带修复](evidence/r337-bundle-tests.log) · [不带修复](evidence/r337-bundle-tests-without-fix.log)；正式构建 165 类 2,300 项 0 失败；包 `3.0.0~git20261206090114.b915faf-337` [SHA-256](evidence/r337-deb-sha256.txt)。
- 实机同 Root 换到该包后，同会话紧接着的 GET 仍是旧值、写回被接受（200）（[日志](evidence/r337-fixed-revert-writeback.log)；那一次的内核读数没有跟踪 8083，是否回退不据此下结论）。决定性证据是同一脚本在两个包上的 A/B 量测：窗口都在 0.5–1 秒量级，没有可辨差别。原因：窗口的主体是 DS 投递之前的那段时间，组件侧无从知道“已提交未投递”的配置。
- **该提交已撤回**（从未推送），kura-networking 仍在 `3b05b49`。试验包只作为本轮制品保留，不用于发行。

## 处置建议（待核定）

现象需要“写入后约 1 秒内读回并写回”的客户端才会触发；管理台不使用这条路由，GWT 走防火墙事务服务。可选方向：

- **(a) 现场规则**（零改动）：读改写之前等配置事件或至少 1–2 秒，不把写入后立刻读到的值写回。
- **(b) Core 侧**：`getSelfConfiguringComponentConfiguration` 把 Config Admin 里该 pid 的属性与组件读回逐键比较，不一致的键先回报 Config Admin 的值（已提交即所见）。这改的是 Core，需要重出 Core 包并复验 Agent 侧对 Core 的摘要配对。

## 现场

`yofc-gw-12` 用后删除，只留 R21（[清单](evidence/r337-vm-inventory.log)）；来宾读回体、请求、应答与脚本已打包（[gw-12](evidence/r337-gw12-guest-records.tgz)）。构建产生的 `target` 目录已删除。
