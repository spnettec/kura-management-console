# R106 五种 NetworkManager 动作绑定原事务

2026-12-02。父项 #3、#6、#12 补证，完整验收 **3/12**。

Agent 源码 `a7490505dbcfb710590805075f546c21570e023d` 使用 Rust 1.95 和已发布的协议 crate，由 Git 归档构建正式 `native-nonroot-v1` ARM64 Agent 及同版本观察配套包 `0.1.0~r106.1.a749050-1`。与 R105 核对 Debian 版本顺序。校验包内 ELF、原 Java bridge 和已装 writer 单元。首次打包器发现已预建的输出目录，退出 1。原日志保留，实际 VM 中当时无候选 Agent、Core 或事务。使用空闲的新输出路径正式重跑通过。[源码与产物](artifacts.tsv) · [首次拒绝](agent-package-first.log) · [失败时现场](first-build-guest.log) · [退出码](exit-codes.tsv)

独立 Ubuntu 26.04.1 ARM64 Parallels `2ab3bcd7-79d4-4ab5-8082-aadb57c53951`，2 GiB，系统 Root `2050:2`，boot `da499374-85f4-4820-b1df-e929d44b0a4d`，夹具目录 `/srv/yofc-r106`。原 R37 的关机快照仅作克隆来源。验过新 VM 自己的关机快照并更换来宾与 SSH 身份后，才使用该 VM。首个包装命令完成身份核验后，SSH 读取了宿主 heredoc，未进入 NetworkManager 安装。读回实际新 VM 和未配置目录，断开 SSH 输入后执行安装。[原与新现场](new-identity.txt) · [还原核对](parallels-clone-after-restore.json) · [原快照前](parallels-source-before.json) · [原快照后](parallels-source-final.json)

协调器的副作用入口现接收原事务号与五种动作之一，并由已验证的原记录重建 D-Bus 参数。创建检查点重读作用设备和超时，持久更新读取当前版本并验证原配置摘要，应用配置使用原设备及版本，确认与回滚要求对应持久阶段及派发标记。重建参数前和派发前各核验一次原锁，期间重新核对实际 NetworkManager 会话。读取实例和证据时不接受调用者选择的路径或 D-Bus 目的端。

实装普通 Agent 后，正式写入审查经 PID 1 socket 返回无已提交接管记录，保留 `writeEnabled=false`，实际 `network.nm.prepare` 仍为 `UNSUPPORTED`。实机副作用验证器使用真实 NetworkManager，Kura 所有权和 NAT 使用测试夹具。[正式入口](guest-writer.log) · [实装权限和 ELF](installed-elf.txt)

- ARM64 协调器、准入和 broker 回归共 **141 项通过、5 项忽略**。新增回归拒绝不同原号、错误持久阶段及被修改的动作记录，实际调用计数保持为零。来宾串行锁回归 **8 项通过**。[定向回归](linux-tests.log) · [来宾与锁回归](guest-live.log)
- 在独立副网卡和新测试 Root 上，实机创建检查点，持久更新连接并实际应用。回滚原号 `9622d2da-c37e-4256-8667-1c0fe8a478e0` 恢复原已存和已应用 `192.0.2.10/24`。确认原号 `43c0e82f-cfc3-49e9-81f0-a62ced6e381d` 保留新已存和已应用 `192.0.2.30/24`。两个终态回执均与原意图和日志摘要相符。实际 NetworkManager 未遗留检查点，主路由一致。[回滚](9622d2da-c37e-4256-8667-1c0fe8a478e0.receipt.json) · [确认](43c0e82f-cfc3-49e9-81f0-a62ced6e381d.receipt.json) · [核证命令](collect-proof.sh)
- 在另一个新测试 Root 与连接中替换已持原锁后，真实接口和检查点列表保持。原号 `2ae8f66b-5453-4727-9e14-4b614418409b` 留在 `CHECKPOINT_INTENT`，两份锁 inode 均保留，没有终态回执。旧 R102 原号和现场保持。[新夹具未决证据](preserved-intent.json) · [复验入口](guest-live.sh)

本轮唯一启动的测试 VM 已正常关机。R37 原快照、其余原 VM 状态、R21 和 R35 运行集均复核。正式包、源码、验证器及原件均保留。仅清理本轮两个无消费者、可重建的目录，目录计量和宿主可用空间分别记录。[关机](parked.txt) · [末次载荷](final-installed.log) · [空间](cleanup.tsv)

下一步在现行 Native 安装边界接通正式接管租约和受托派发。Root worker 需要沿原号的一次性派发门禁重建参数，再以正式非 root Agent 实证确认、回滚、NAT 和 R017 停机门禁。
