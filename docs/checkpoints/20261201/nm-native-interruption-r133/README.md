# R133 退役逆向进程中断与原号核定

2026-12-02。原父项 #3、#5、#6、#12 增补，完整通过 **3/12**（#2、#10、#11）。在独立 Ubuntu 26.04.1 ARM64 网关上，两次定点终止正式部署的逆向 CLI。首次确认内核未变，第二次确认内核已变。正式入口在同一 Root、接管号、启动代、网络命名空间和原排他锁下完成核定，随后又经过一次关机冷启。[实机输出](interruption.log) · [首次回执](original-receipt.json) · [冷启回执](cold-receipt.json)

## 现场与制品

源 VM 和快照身份均核对后，创建了一个名为 R133 的新链接克隆。在它完全关机时创建并还原其未配置快照，再生成新机器身份、SSH 密钥、初始化号和接管号。VM UUID 为 `90612c5a-f944-407b-9660-15e82d3d42d0`，writer Root 为 `2050:2883592`，原接管号为 `bb32c2de-d4fb-4cf6-8bc0-1d5b34fce233`。R102、R130 和 R132 原现场保留。[克隆验明](clone-after-restore.log) · [现场及启动身份](identity.json)

使用 R132 正式 Agent 与 observer，Agent 构建提交 `3a33c9b5cfb52a618d7f54d4ffc848252f1b680a`，Debian 版本 `0.1.0~r132.1.3a33c9b-1`，profile 为 `native-nonroot-v1`。重核四包摘要，先安装 Agent，再安装配对的 API2 Core 和 Networking。中断脚本在启动子进程前复核已安装 Agent ELF。产品代码沿用 R132。[正式包与源码](artifacts.tsv) · [本轮四包校验](paired-release.log)

## 中断位置与现场结果

| 已观察到的边界 | 终止后沿原号查询 | 正式续接与独立核对 |
| --- | --- | --- |
| 批准文件已发布，派发文件与完成回执均缺席。暂停本测试的 CLI 进程 2997 后，读取整个 nft 规则集，摘要等于执行前。 | SIGKILL 后返回 `RETIRED_INVERSE_PREPARED`。 | 同号同摘要可进入唯一一次派发。起始内核代际为 3。 |
| 派发文件已发布，独立 nft 读取已观察到规则变化。暂停本测试的 CLI 进程 3598 后，逐条核对恢复的 120 条原规则和保持身份的 45 条其他规则，完成回执仍缺席。 | SIGKILL 后返回 `OUTCOME_UNKNOWN`。只读查询前后完成回执均缺席。 | 同号 apply 使用实际内核回读补齐回执。内核代际为 4，派发记录的设备号、inode、SHA-256 保持。重复 apply 和原号查询得到相同回执，整个 nft 摘要及六份原件保持。 |

45 条其他规则包含 43 条共享规则和 2 条独立自动 NAT。两次操作均通过 pidfd 向本次刚创建的安装版 CLI 发送信号，两个子进程均实际以信号 9 退出。核验脚本和原始记录保留各时点的状态。[中断命令与断言](interrupt-original.py) · [命令退出码](exit-codes.tsv)

同一网关关机再启动后，沿原号仍能读到首次完成回执。旧摘要跨启动代申请执行被拒。新启动代生成自己的派发记录，内核摘要、规则数和代际均与此前一致，重复恢复保持两份新文件的 inode 和字节。NetworkManager、非 root Agent、原三份活动 profile 和管理路由均正常，Core 按退役围栏维持 PID 0。[冷启核对](reconciled-cold.log) · [服务及数据](reconciled-cold-services.log) · [冷验脚本](cold-original.py)

## 实机配置和失败记录

- 初次四包清单取错了 TSV 中的列。校验在创建 VM 前退出，改用实际 SHA-256 列后四包通过。
- 初次三口角色夹具将 IPv4 启用与 IPv6 Unmanaged 配对。快照已写入，配置回调在真实网口报错，内核转发保持 0，未出现预期 NAT。按 Networking 支持的组合将三口的 IPv6 设为 Disabled，等待配置服务读回。两条实际 MASQUERADE 规则和转发均恢复。Kura 创建并激活了三份自己的 NM profile。尝试选回初装时的 LAN profile 被中断后，核对实际连接的设备、UUID、地址与归属，最终使用 Kura 的三个活动 profile 接管，保留初装 profile 并关闭其自动连接。[首次故障](fixture-failures.log) · [首次现场](roles-after-callback.log) · [修正夹具](NatFixture.java) · [真实 profile](profiles-after-v2.log) · [最终绑定](roles-pin-active.log)
- 在上述实际 LAN profile 上，非 root Agent 通过正式 writer 将地址变更为 `192.0.2.12/24`，确认一 LAN 双 WAN 矩阵并归档。冷启后首次退役脚本读取 writer review 时完整所有者尚未核实。只读复检查明接管状态为 `CURRENT_CORE_VERIFIED`、NM 无待决事务和检查点，再从正式入口继续。后继事务处于 WAIT_CONFIRM 时退役被拒，同号回滚归档后退役成功。[真实写入与归档](guest-matrix-confirm.log) · [启动后核定](active-review-diagnosis.log) · [退役后冷启](retired-observe.log)

R132 已验证成功响应丢失，本轮增补上述两处实际进程中断。派发记录已落盘而内核尚未接受的窗口仍待单独核验；向 Core 正式交还写入权、再次接管及剩余父项继续开放。本轮没有改写 R102 的原 UNKNOWN。最后正常关机，核对其余 VM 和运行容器。清理四份可从保留的正式包重建的 APFS 克隆输入，目录减少 217,032 KiB，宿主可用空间同期减少 36 KiB。[最终关机](final-park.log) · [空间计量](cleanup.tsv)
