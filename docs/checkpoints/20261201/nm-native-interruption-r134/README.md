# R134 退役逆向已记录派发、内核尚未接受时的进程中断

2026-12-02。增补父项 #3、#5、#6、#12，原 12 个父项完整通过 3 个（#2、#10、#11）。R133 已验证批准后派发前、内核生效后回执前的中断。本轮在新的隔离网关捕获两者之间的窗口。内核仍为审查时的代际 3，安装版沿原号拒绝重复派发。原事务保留为 **OUTCOME_UNKNOWN**。[原号状态](original-unknown.json) · [R133 两次中断](../nm-native-interruption-r133/README.md)

## 现场与输入

只启动一台新 Ubuntu 26.04.1 ARM64 Parallels VM。按身份检查 R37 源 VM 和关机快照，在新克隆完全关机后核对并还原其未配置快照，生成独立机器 ID、SSH 密钥、初始化号和接管号。VM UUID 为 `6eefda3c-f6ff-4fdc-add3-af54fd71aef9`，writer Root 为 `2050:2884937`，接管号为 `cdeb6471-d885-40a1-bbd4-2135c35c3171`。[机器、快照与 Root](case.json) · [克隆原件](clone-after-restore.log)

复用 R132 发行提交 `3a33c9b5cfb52a618d7f54d4ffc848252f1b680a` 的正式 ARM64 Agent 和配对 observer，版本 `0.1.0~r132.1.3a33c9b-1`，profile 为 `native-nonroot-v1`。核对四包 SHA-256，先装 Agent，再装配对 API2 Core 和 Networking。中断工具在运行前核对已装 ELF 的 SHA-256。R133 修正的 IPv6 状态组合用于首次配置，Kura 创建了三个活动 NM profile。非 root Agent 完成一 LAN 双 WAN 的真实更新、确认与归档。另一次真实 WAIT_CONFIRM 阻止退役，原号回滚并归档后获准退役。[四包与源码](artifacts.tsv) · [包校验](paired-release.log) · [真实角色](guest-establish-roles.log) · [业务确认](guest-matrix-confirm.log) · [退役](retire.log)

## 原启动代的实测

1. 在测试自己的目录校验 Linux 目录事件。随后监听正式 firewall 目录，观察到属于本次启动代的派发文件发布、临时链接移除和目录关闭。用 pidfd 暂停测试自己创建的安装版 CLI。在暂停点，派发文件单链接、完整回执缺席。独立 nft 读取的整个规则集规范摘要与发起前相同。终止该进程，实收 SIGKILL，子进程退出状态为 -9。
2. 同 Root、同接管号、同启动代与命名空间查询，得到 OUTCOME_UNKNOWN。重新走只读审查取得与最初完全相同的报告，内核代际仍为 3。用原摘要调用正式 apply，因缺少紧接的下一代回读而退出 1。派发记录设备号、inode 和摘要、六份原件、整个 nft 摘要均保持，完成回执缺席。
3. 查询真实 Agent 的本机 socket 并核对 peer PID 与 UID。Agent 以 UID 995 常驻，有效能力为 0，NoNewPrivileges 为 1，writer review 返回 FORBIDDEN。Core 为 PID 0，NetworkManager 活跃，实际检查点数为 0。

[中断记录、摘要及拒绝原因](interruption.log) · [完整执行脚本](interrupt-issued.py) · [退出码](exit-codes.tsv)

## 同 Root 冷启

完全关机后再启动，Networking 共享基线和已确认防火墙、双 WAN NAT、三份原活动 profile 及管理路由均恢复。新代际为 3，重复执行启动恢复返回 ALREADY_REBOUND，已确认启动回执的 inode 与字节保持。原号仍指向中断时的启动代和原派发文件。旧代没有完成回执，新启动代没有逆向派发记录。再次完全关机后核对其他 VM 和运行容器身份。[冷启服务](unknown-cold-services.log) · [原号和新启动代](unknown-cold-proof.log) · [核查脚本](cold-unresolved.py) · [最终关机](final-park.log)

R134 保留未决原件，R102 原 UNKNOWN 和 R133 的成功回执也保留。向 Core 正式交还写入权与再次接管仍待沿成功退役逆向的现场实施。Agent 操作说明已据实补充，文档提交 `645d091`。清理四份无消费者的 APFS 克隆输入，正式包仍能按摘要取得。目录减少 217,032 KiB，同期宿主可用空间减少 32 KiB。[空间计量](cleanup.tsv)
