# R125 已确认的自动 NAT 表冷启缺口

2026-12-02。补父项 #3、#5、#6、#12。完整验收 **3/12**。

沿 R124 已完成并归档的原安装继续验证，未克隆或还原另一台 VM。VM `5b335c1a-196a-4cfe-94e9-6692020944a4`，系统 Root `2050:2`，writer Root `2050:2884875`。用 R124 的原四份包、原接管 `8bb43147-4c86-47ed-9205-ae7fcf3ca30d`、已确认 NAT `a5fb502d-13d2-4c91-a2b0-0eb362bce589`、此前回滚事务及原确认指针。逐次核对原 Root、机器摘要、历史回执和当前启动代，保留原文件。[包和身份](../nm-native-nat-r124/README.md) · [确认指针和回执](../nm-native-nat-r124/guest-nat-terminal-readback.log) · [各启动代](boots.tsv)

夹具最初只把两份精确 MAC 匹配规则纳入 initramfs，保留其余网络的通用早期 DHCP。首轮正式冷启，两份持久 NM profile 和实际地址均自动恢复。IPv4 forwarding 还是 0，Networking 发布器按系统所有者的转发要求拒绝，Agent 恢复器也拒绝缺失的基线，Core 启动门禁退出 1，未派发新的 JVM。已装 Agent 非 root 正常，远程关闭。只在此夹具的系统所有者配置中持久启用 `net.ipv4.ip_forward=1`，保持 staging 启动代的内核原值，到下一次冷启由 systemd-sysctl 生效。[initramfs 范围](guest-stage.log) · [首次冷启拒绝](guest-vendor-observe.log) · [转发设置](guest-stage-forwarding.log)

有明确系统转发设置的第一次冷启已观察到独立的 `PUBLISHED`、`RESTORED` / `REBOUND`、合法 JVM 与稳定的持久 profile。读 `iptables -t nat -S` 时工具报告与恢复后的原生规则不兼容，探针提前退出 1。后续新启动代 `a26951b2-b66c-4753-a230-3ee617ec857a` 改用 nft 直接读取，在两个恢复单元均成功、合法 Main 持 FD9、IPv4 forwarding 为 1 的状态下验证 6 表、58 链、160 条规则。原 `ip nat postrouting-kura` 的 MASQUERADE 恢复，已确认的独立 `inet yofc_nm` 缺席。持久 LAN `.12`、WAN `.10`、管理路由、原租约、确认指针和两份原回执保持。退出 25 专门标识冷态缺表。[首次恢复](guest-vendor-forwarding.log) · [直接内核复核](guest-vendor-netlink.log)

再用启动代 `18272ff6-b1a3-42ae-8663-2cda41870576` 等待合法 Main 1888 实际向 Agent 登记，`check-core` 仍为 `REBOUND`。正式 broker 的只读 Review 和 Source 都返回 `UNSUPPORTED`。探针原先断言错误码为 `CONFLICT`，实际代码差异保留，本次未提交后继 Prepare。观测前后确认为原地址、零 checkpoint、两份原回执和原确认指针一致，无新事务。尚未定位两个只读方法返回 `UNSUPPORTED` 的具体分支。[登记后正式入口](guest-vendor-registry.log) · [全部命令退出码](exit-codes.tsv)

下一轮为现行 boot 路径补齐受原确认回执约束的独立自动 NAT 恢复，并在同 Root 正式后继和新隔离现场核验。现行导入恢复映像使用原 legacy 防火墙谱系。其既有回执绑定准确的内核代际、独立基线和原批次。新增 NAT 恢复必须保留旧回执可核定性，并覆盖外来同名表、重入和派发未决的门禁。还需定位登记后只读入口的 `UNSUPPORTED`，核证后继业务及正常回滚。各次正常关机，原环境、原件和夹具 boot 备份保留。此轮无删除。[最后关机](vendor-registry-hypervisor-stop.log) · [空间](cleanup.tsv)
