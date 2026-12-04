# R274 · 普通模式双栈多 WAN 跨真实 Linux boot：链路与配置恢复，内核策略未恢复

推进父项 #6（冻结台账 "boot/netns/handle 重建后的合法 restore"），关联 #3、#12。解除"不增开测试 VM"后，在新 OrbStack Debian 13 ARM64 虚拟机上走正式 `vm-install.sh` 装当前六包，配置双栈双 WAN 并实测主用、切备、恢复共 6 次两族 UDP 回显；随后对虚拟机做**真实重启**（boot_id 变化）。重启后 Kura、Agent、NetworkManager 与合法 Main 全部恢复，原快照不变，重建链路后三个原 UUID 的 NM profile 自动激活并带回探测路由，REST 可登录——但**内核 NAT/转发策略没有恢复**：root 侧发布 helper 以 `CONFLICT: managed rule 1 missing or out of order (ipv4/filter/INPUT)` 拒绝所有发布，普通模式下没有任何单元在启动时重放已记录的基线，操作员经正式 REST 重新应用也被同样拒绝，IPv6 转发保持 0，INPUT 为默认 ACCEPT。本轮**记录为缺陷候选，不作通过**；修复需在 Core/Networking 的启动恢复路径上做设计决定。完整父项仍为 **3/12**。[R265 容器内双 WAN](../nm-dual-wan-r265/README.md) · [R118 受托模式 boot 恢复](../nm-native-cold-r118/README.md)

## 现场与正式安装

新隔离 VM `yofc-nm-vm-boot-r274-20261205`（ID `01M91F66NFXE740R23424V3F7W`，3 GiB/2 CPU，`debian:trixie` arm64）。六包经 stdin 送入并逐一校验 SHA-256 后，以 R37/R86 的正式 `vm-install.sh` 安装（本地 httpd 提供包），Core `b72be74ee2`（`8a029dc6…`）、Agent `45cedea`（`7730505c…`）配对，载荷校验 Core 233、Networking 10、GWT 2、Deployment 4、Wires 13，Agent 初始化与三项本地授权 APPLIED/READY，远程关闭，开机自启。[VM](evidence/r274-gateway-id.txt) · [安装](evidence/r274-install-5.log) · [输入清单](evidence/input-pins.tsv)

夹具在 VM 内建立三个 veth 与三个网络命名空间对端（一 LAN、两 WAN），NetworkManager 管理三口；经正式 REST 写入双栈双 WAN 与两族 NAT（`takeSnapshot`），合法 Main 为 kurad 写租约进程。[夹具](evidence/r274-fixture-4.log) · [REST](evidence/r274-rest-before.log) · [策略](evidence/r274-policy-before-4.log) · [Main](evidence/r274-main-before.log)

## 重启前实测

| 路径 | IPv4 对端实见源 | IPv6 对端实见源 | 原件 |
| --- | --- | --- | --- |
| 主 WAN | `198.51.100.1` | `2001:db8:274:2::1` | [主用](evidence/r274-probe-primary-2.log) |
| 断开主口后备用 WAN | `198.51.100.65` | `2001:db8:274:3::1` | [切备](evidence/r274-probe-backup-3.log) |
| 主 WAN 恢复 | `198.51.100.1` | `2001:db8:274:2::1` | [恢复](evidence/r274-probe-recovered-4.log) |

六次回显的负载 SHA-256 一致，另一 WAN 实收零包；两族 NAT 各两条 MASQUERADE。[策略](evidence/r274-policy-before-4.log)

## 真实重启

`orbctl stop` → `orbctl start`：boot_id `9262fa2c-11c1-47bd-8113-855aea577fba` → `4a6acc73-0335-405b-bf2c-a5de6a725f06`，Kura/Agent/NM 全部 active，合法 Main（PID 1017、写租约、恢复 HTTPS 200），三份快照不变，三个 Kura NM profile 以原 UUID 持久但无设备，veth 不跨 boot。[重启后](evidence/r274-boot-after.log) · [Main](evidence/r274-main-after.log)

重建 veth/命名空间并交 NM 管理后，三个原 UUID 的 profile 自动激活并恢复地址与探测路由。[重建](evidence/r274-relinks-2.log) · [自动激活](evidence/r274-nm-manage.log)

## 缺陷候选：内核策略未恢复且发布被拒

- 内核 `iptables -t nat -S postrouting-kura-ipf` 报 `No chain/target/match by that name`，`iptables -S` 无任何 kura 链，`-P INPUT ACCEPT`，`ipv6.conf.all.forwarding=0`；对端实见 LAN 源地址 `192.0.2.10` 而非 NAT 后地址（三次跨 boot 探针均失败）。[重启后策略](evidence/r274-policy-after-boot.log) · [探针](evidence/r274-probe-boot-primary.log)
- Kura 日志：`AbstractLinuxFirewall.publishRules` → `ManagedFirewallPublication.publish` → `EOFException: Incomplete firewall publication response`；`FloodingProtectionConfigurator` 与 `FirewallNatConfigWriter` 均在启动早期命中。
- 发布套接字 `kura-firewall-publish.socket`（Core 包，`Accept=yes`）在 Kura 启动前已监听；其实例 `kura-firewall-publish@1-1017-999.service` 在 `05:31:41` 以 `status=1` 退出，journal 记录 `Firewall publication failed: CONFLICT: managed rule 1 missing or out of order (ipv4/filter/INPUT)` 与 `Kura firewall publication refused: NO_FIREWALL_RESULT`；此后 `@3`、`@5`、`@7`、`@9`、`@11` 与操作员重新应用触发的 `@13`、`@15`、`@17` 全部同样退出。
- helper 要求内核中存在上次发布的受管基线规则；记录的基线 `/var/lib/kura-legacy-firewall/rules/iptables` 完整（`INPUT DROP`、`input-kura`、`forward-kura*` 链），而新 boot 的内核为空；`boot-restore/<uuid>.json` 绑定旧 bootId。普通模式下**没有任何单元运行 `kura_firewall_boot.py`**（`kura-networking-shared-firewall-boot.service` 以受托标记 `/etc/kura/*-owner-agent` 为条件，`kura-management-nm-firewall-boot.service` 属于 agent companion 包，在本模式 not-found）。[诊断](evidence/r274-conflict-diagnosis.log)
- 操作员经正式 REST 重新提交同一配置返回 200，但内核策略仍缺失，发布实例同样被拒。[重新应用](evidence/r274-rest-reapply.log) · [策略](evidence/r274-policy-after-reapply.log)

另：跨 boot 后 REST 配置读回与重启前在第 27685 字节起不同（`cmp` 失败，原件保留，差异内容待逐项核对）。[读回比对](evidence/r274-readback-cmp.log)

## 记录分类

退出码非零的记录分两类：**夹具/脚本错误**（`stage`/`install` 系列的 `-i` 旗标与文件缺失、`fixture` 系列的主机名/断言、`routes-primary` 的 uuid 文件、`probe-primary` 的路由缺失、`relinks`/`profiles-auto` 的拼装错误等，均在修正后以独立标签通过，不涉及产品判断）与**产品观察**（`policy-after-boot`、`policy-restored-3`、`routes-after-boot-2`、三次 `probe-boot-*`、`readback-cmp`、`policy-after-reapply`）。[退出码](evidence/r274-exit-codes.tsv)

VM 已 `orbctl stop` 停放并保留供复核（启动后 `journalctl -b -1 -u 'kura-firewall-publish@*'` 可冷读 helper 拒绝记录）。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot `f7c94e53-…` 保持；R21 仍是唯一运行 VM。探测 `orbctl run` 的 stdin 转发时曾在 R21 的 `/tmp` 写入并即刻删除一个 17 字节临时文件，R21 的 Root 与 boot 未受影响，如实披露。[停放](evidence/r274-final-state.log) · [保护点](evidence/r274-protected-after.log) · [测试 VM](evidence/r274-only-running-test-vm)

## 剩余验收

修复方向待定：普通模式需要开机重放已记录基线（类似受托模式的 `shared-firewall-boot`），或让 helper 把"内核为空 + 基线已记录"视为恢复而非 CONFLICT，并定义操作员恢复入口；修复后以同一 VM 流程复验跨 boot 策略与流量。受托双栈多 WAN、其余矩阵仍按冻结台账核证。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-vm-boot-r274/`。
