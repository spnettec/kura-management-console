# R240 · firewall-only 双栈冷启动及返回 Networking

父项 #3、#6、#12 的当前制品维护证据。Debian 13.7 ARM64 独占 systemd 容器 `80292debefd311424259afc9e30859b7c7c856e572d3e4a797f2992097f35e9a`，原 Root `1048735:13143185`，独立网络命名空间，无外接网络与卷。R208 原热升级继续沿既有证据计入。完整父项 **3/12**，已核证 #2、#10、#11。[现场身份](create.log) · [R208](../abplc-hot-upgrade-r208/README.md)

## 中断与故障定位

移除完整 Networking 并解包旧 firewall-only 时，同启动代的 NetworkManager、Agent、原规则及两条独立链保持。只在新夹具的 dpkg 子进程即将原子发布 sibling 登记表时终止发布者。dpkg 退出 1，维护脚本退出 137，登记表保持原序，包进入 `half-configured`。正常停机冷核 17 件原件。同 Root 启动的新 D-Bus 代保留两个 Root 能力回执。Agent 在这一阶段以零自动重启进入 UDS，Main 为 0。正式 `dpkg --configure kura-firewall-only` 退出 0，仅加入 firewall 登记行。[中断](interrupt-variant-configure.log) · [同 Root 冷读](poweroff-interrupted.log) · [Agent 与 Main 门禁](cold-agent-and-main-gate.log)

旧 firewall-only 的单元退出成功，IPv4 和 IPv6 的 INPUT 实际均为 ACCEPT，原 Kura 规则未装入内核。两个 OSGi 服务已注册，正式发布器在两个地址族均报告 INPUT 缺少原管理规则。来宾没有站点规则文件或 Agent 接管标志，Root 日志能读出两份已确认的模型摘要，分别匹配原保存文件。启动器只在完整 Networking 分支考虑这些模型。失败现场正常停机并复核 17 件原件。[内核](variant-kernel-observed.log) · [发布拒绝](variant-publisher-rejection.log) · [原模型](original-model-cold-observed.log) · [失败停机](poweroff-cold-failure.log)

## 修复与正式复验

Networking `64909a7` 增加 firewall-only 从原确认模型启动的路径。只为有确认记录且由当前变体负责的地址族建立所需链与策略，之后通过原带围栏的发布器将已确认模型装入内核。配对的 Rust worker 由 Agent 子仓 `4927ed1` 发布锁定源件，Core `3014285b73` 将它编入 ARM64 发行包。旧 worker 在能力探测处拒绝进入这条启动路径。站点文件、Agent 所有权与同 Root/同 boot/同 netns 的现有检查继续适用。[核心提交](fixed-core-lineage.txt) · [Networking 提交](fixed-networking-lineage.txt) · [worker 提交](fixed-worker-lineage.txt)

同一 Root 使用正式 dpkg 升序更新 Core 和 firewall-only，维护、修复版 `firewall.service`、purge 与返回 Networking 均退出 0。Main 停止时实际 IPv4 和 IPv6 规则已恢复，两笔新 native 回执均为 `APPLIED`，原 17 件防火墙历史记录逐字节一致。修复包启动了合法 Main，两个实际 OSGi 服务来自已装 firewall-only JAR。返回完整 Networking 后服务由其对应 JAR 提供。Agent 恢复后的 PID 2303 和 InvocationID 跨变体 purge 与完整包回装一致，最终 Agent、Kura 均可用。[正式启动与两笔回执](formal-paired-firewall-only-launcher.log) · [实际 firewall-only provider](fixed-variant-actual-provider.log) · [正式 purge](fixed-variant-purge.log) · [完整 Networking provider](actual-returned-networking-provider.log) · [Agent 身份](agent-unchanged-across-return.log)

两种变体均用原 UUID 和 VLAN 240 完成带标签的 IPv4/IPv6 UDP 实际往返。第一次 IPv6 ping 捕获到回包，但 `mangle` 的原 echo-reply DROP 拦截。后续用允许的 UDP 检查业务连续，同时核对该拒绝规则。正式 HTTPS 使用原证书，GWT 返回 302，登录、XSRF 及配置读取为 200，11 个原 VLAN 字段一致。原快照三件的 inode 在 Core 换版后变化，文件内容、属主、权限、长度和修改时间匹配。最终停机冷读 17 件保留文件及 22 件防火墙记录。[变体流量](fixed-variant-tagged-policy-udp.log) · [完整包流量](returned-networking-policy-and-vlan-udp.log) · [配置读取](same-root-original-config-read.log) · [快照元数据](final-file-differences.log) · [冷读](final-poweroff-and-cold-read.log)

## 出品与剩余项

| 出品 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| 修复 Core ARM64 | `6.0.0+api2~git20261203195107.3014285-1` | `4a746e79fb19b21794e9df1ba21d20ad30fdc506300dff4687f44a5d7a1fdc1d` |
| 修复 firewall-only | `3.0.0~git20261203195124.64909a7-241` | `ba31844991b6afdddf90c5290b7353991835f2bd2cbd05b454f544af1bea5f3a` |
| 修复 Networking | `3.0.0~git20261203195124.64909a7-241` | `114c3b5355fea218d6a18f2aebb1fa47cbe3b4492b13bd39dd13a34dc7cd466e` |
| 故障对照 firewall-only | `3.0.0~git20261203194054.d8c651b-240` | `6c94b027931b2e4be7fe0c256b285eb389fd1d5fe03bf1ddd68d4b76f406ffdb` |
| 保留正式 Agent ARM64 | `0.1.0~r239.4a2a099-1` | `941726b5b87366ac76a6678fd464105fcbf572b40555fb5820f169fe0151066d` |

JDK 21 的 Networking reactor 为 2,261 项通过，防火墙 Python 回归 26 项通过。Core 经正式发行 reactor 出 ARM64，Maven 新隔离缓存产出的 API JAR 与 Debian 中 Main、恢复服务的两份载荷、来宾实际路径相符。最终六包 265 件运行载荷和 native worker 均与归档逐件相符。首次源件包装参数、测试脚本的单 API JAR 假设、直接比较快照 inode 及捕获 VLAN offload 的两次探针错误见退出码。本轮修正了历史回归中对公共维护脚本未计入下游附加门禁的断言。[构建](build-summary.log) · [配对输入](input-pins.tsv) · [API](final-api-pairing) · [已装载荷](final-paired-payload-all-api-copies.log) · [退出码](exit-codes.tsv)

当旧 Agent 在 Core 正式冷换版尚未配置时被 PID 1 抢先启动，原 peer 校验拒绝并发生六次自动重启，Core 配置结束后自行恢复。该并发窗口仍是 #3 的内部常驻缺口。#6 后续需核证混合站点文件及确认模型的现场组合。#12 仍需完整发行矩阵和四台网关终验。设备真实交接、amd64、磁盘满或硬断电仍按原三类外部延期。[Agent 启动原记](fixed-variant-agent-state.log)

R240 正常关机，退出 130、PID 0、无 OOM。R208 停放，R190 原 Root/PID、R21 原 boot、R229 原进程身份核证相同。唯一运行测试 VM 为 R21。宿主清理 94 个已核证可重建 target，目录减少 1,515,936 KiB，清理窗口宿主实际可用增加 304,212 KiB。来宾发行暂存副本减少 251,804 KiB，该窗口宿主实际可用变化 −280 KiB。原记录和全部出品位于工作空间 `.management-restart-20261201/firewall-provider-switch-r240/`。[保留现场](retained-scenes-inventory.log) · [宿主清理](cleanup-verified-host-targets.log) · [来宾暂存](cleanup-verified-package-stage.log)
