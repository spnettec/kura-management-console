# R376 · 六组件矩阵·第三阶段：逐包 purge → 包缺席冷启 → 保留重装，33 个组合 83 个包步骤

接 [R376 的定义](../20261201/six-component-matrix-r376.md)。每个组合一台全新发行集环境的容器；子集里**每个包单独清掉**（其余包留着）、在没有它的那次冷启后读一次、再把发行包装回去读一次；Core 只在没有 addon 依赖它的组合里清（每清一个包就立刻装回，带 addon 时清不到 Core）；最后一次全量冷启。原件与核对在 [evidence](evidence)（`python3 -B verify.py` 退出 0；逐格读数 [phase3-analysis.md](evidence/phase3-analysis.md)）。

## 结果

- **33 个组合、83 个包步骤：purge 退出 0 共 83 次，重装退出 0 共 83 次**；包缺席的读数里剩下的集合照常工作（Kura 在则起、合法 Main、剩余 sibling 的 bundle 与 REST 入口正常、被清的包文件与配置不在、`dpkg --audit` 空）；装回后回到首装状态；最后一次冷启的 97 次读数全部 PASS。
- **166 次读数里 158 次 PASS，另外 8 次是同一个已知缺口**：同时有 Agent 和 Networking 的 8 个组合，清掉 Networking 后的那次冷启里 **Agent 起不来**——以 `Error: No such file or directory (os error 2)` 退出、每 3 秒重启（或在预启动检查里循环）。这就是台账 R238 登记过的“Agent 在 Networking 完全缺席时冷启拒绝原 peer，重装后自行恢复；常驻缺口保留”。Networking 装回后 8 次读数都是 Agent active。源码上的对应：Agent 启动时核验对端授权里记下的 Core Networking drop-in（`/usr/lib/systemd/system/kura.service.d/kura-networking.conf`），purge 把它删了，代码走到对这个缺失文件求摘要，抛出的是没有说明的 ENOENT——**应该报出有名目的拒绝**（[R382](../20261201/agent-without-networking-r382/README.md)）。
- **R374 的环境条件贯穿全程**：包操作前要等根设备号回到安装启动那一次的值（Networking 的包维护在别的作用域下被拒）。83 个步骤里 78 个不用等、4 个等 1 次冷启、1 个等 3 次；最后一次冷启因设备号变化多做了 64 次。

## 如实登记

- 驱动试跑了四轮才对，原记录都在证据的 `attempts-*` 里：Agent 的 purge 要先走保留移除（`prepare-retained-*-removal`，要求停用 Agent 与两个 socket，有 Kura 时还要停 Kura）；只有 Agent 的组合重装时不能去停 Kura；不读 Core 的读数接受 Agent 处于 `activating`（没有 Core 时它反复重试对端，这是它的常态）；宿主有负载（第二阶段重跑三台并行）时设备号回不去，驱动把不需要等设备号的组合（没有 Networking 和 Deployment）改为不等。
- 清掉 Core 之后（`AC`、`ACN…` 里不会发生，只有 `AC` 这一格）Agent 以 `Configured Core required for local peer authorization` 拒绝启动并重启，同样在 Networking 装回/ Core 装回后恢复——与“已初始化的 Agent 没有 Kura 就不运行”的既有设计一致。
