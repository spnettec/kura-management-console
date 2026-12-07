# R382 · 矩阵第三阶段那 8 格的定性：清掉 Networking 后的那次启动，Agent 以一句没有说明的 ENOENT 退出

第三阶段里同时有 Agent 和 Networking 的 8 个组合，清掉 Networking 后的冷启读数都是 `FAIL agent activating`。这一轮用一台容器（Agent、Core、Networking、GWT，发行集）把它做成可控的，分两次跑；原件在 [evidence](evidence)，`python3 -B verify.py` 退出 0。

- **purge 之后不重启**：`dpkg --purge kura-networking` 退出 0，正在运行的 Agent 保持 active（`NRestarts=0`）。[first-run-no-boot](evidence/first-run-no-boot/unit-after-purge.log)
- **冷启之后**：Agent 以 `Error: No such file or directory (os error 2)` 退出，systemd 每 3 秒重启（`ActiveState=activating`、`SubState=auto-restart`）；Kura 照常 active。[unit-after-boot-without-networking](evidence/second-run-with-a-cold-boot/unit-after-boot-without-networking.log)
- **原因（读源码）**：`kura-management-agent/src/runtime_identity.rs` 在启动时核验对端授权里记下的 Core Networking drop-in（`/usr/lib/systemd/system/kura.service.d/kura-networking.conf`，授权时记了摘要）。purge 把这个文件删了；代码里有“Networking 已移除”的豁免分支（要 Root 在预启动阶段发布的证明，并带 `allow_removed_networking` 标志），这次 purge 没有走到它，于是落到对缺失文件求摘要的那一行，`?` 把原始的 I/O 错误直接抛出。Agent 的环境文件里登记的路径都在，缺的不是 Agent 自己的文件。[paths-after-boot](evidence/second-run-with-a-cold-boot/paths-after-boot.log)

这就是台账 R238 登记的“常驻缺口”：**已初始化的 Agent 在 Networking 完全缺席的那次启动上拒绝原 peer**，Networking 装回后自行恢复（矩阵里 8 次装回后的读数都是 active）。没有改产品。两点留给后续：这类拒绝应当报出有名目的原因，而不是一句 ENOENT；设计上 Agent 应当能在 Kura 的 Networking 损坏时继续可用（后续版本的方向）。

如实登记：想用 `RUST_BACKTRACE=1` 拿调用栈，给单元加 drop-in 后 Agent 的预启动检查以 `Effective non-Root agent profile differs from its reviewed unit` 拒绝启动（这本身是它的完整性检查在起作用），所以没有拿到调用栈；那一次冷启的根设备号变了（95），之后的 `dpkg -i` 被 R374 的门禁拒绝，重装恢复的证据取自矩阵第三阶段（配对之后 8/8 通过）。
