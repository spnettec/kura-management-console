# R308 · 诊断尝试：带拒绝原因日志的管理桥被 Agent 配对守卫拒绝（`INTERNAL`），Core 侧原因仍未取到

父项 #6（受托接管）。R303–R307 的 `handover review` 在三台发行集网关稳态 `UNSUPPORTED`，Core 桥对拒绝分支不记日志。本轮在 `kura-networking 729c661` 的分离工作树里给 `ManagementBridge` 的 roles/source/origin 三个处理器的每个 `UNSUPPORTED` 出口与 `Rejected`/`IllegalArgumentException`/`UnsupportedOperationException` 捕获加 `LOG.warn("R308-DIAG …")`，只构建该 bundle（`mvn -o -f bundles/org.eclipse.kura.management.bridge/pom.xml package`，jar `f7e7ebcc…`，154162 字节），装到 `yofc-gw-3` 并同步 `java-bridge.json` 的 sha256。**结果：Kura 起来、桥连接，但 `review` 变为 `INTERNAL`（Agent 拒绝了配对身份不符的桥），没有任何 `R308-DIAG` 行；已恢复原 jar（`55d18528…`），评审回到 `UNSUPPORTED`。** 结论：管理桥与 Agent 的配对是产品安全属性，不能靠替换桥做黑盒诊断；Core 侧原因需要从 Agent 侧（调试日志级别或桥响应的可观测面）取。本工作树改动未进入任何仓库。

## 证据

[工作树](evidence/worktree.log) · [构建](evidence/build3.log) · [补丁说明](evidence/bridge-diag.patch) · [替换与结果](evidence/swap.log) · [INTERNAL 与读回](evidence/diag.log) · [REST pid 列表](evidence/rest-pids.log) · [恢复](evidence/restore-bridge.log)

## 现状与需要核定

- #6 受托接管在发行集网关上已连续多轮（R303–R308）拿不到正面评审；仅 R292/R297 的原脚本链通过。剩余可做：(a) 新建 VM 严格按 R297 顺序重做对照（约一轮）；(b) 给 Agent 加调试日志的本地诊断构建（Agent 自身可替换，走 R231 保留换版路径）；(c) 先把“发行集网关上受托接管评审稳态 `UNSUPPORTED`”登记为产品缺口，转去推进其他父项（#1/#3/#4/#7/#8/#9 的剩余格子）。
- gw-3 已恢复原桥并停放；gw-1/gw-2 停放；R21 仍唯一运行 VM。完整 5/12。
