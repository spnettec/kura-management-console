# R297 · 受托网关的 DHCP/DNS 服务归 Core（用户方案 A）：冷启后 LAN 服务恢复

父项 #6（DHCP/DNS 的受托组合、受托报文），关联 #3/#5。用户核定方案 A：**受托模式下 DHCP/DNS 守护进程归 Core，照常恢复；NM/防火墙写入仍归 Agent**。据此修复 kura-networking 并在真实 OrbStack 来宾的受托冷启上验证：DHCP 租约、双栈 UDP/TCP DNS 全部恢复。

## 根因与修复（kura-networking `12194cb` → `c825c8c` → `39c4b0c`）

- 根因（R292 续二）：受托模式把 `NMConfigurationServiceImpl.update()` 与 DHCP/DNS 监视器随 `NetworkOwnership.runLegacy` 一并抑制，Agent 又不管 DHCP/DNS → 冷启后无人恢复。
- 第一次尝试（`12194cb`，读 Config Admin 的 `receivedProperties`）在实机上**把 LAN 服务停掉了**：受托模式下网络 PID 是 external PID，Config Admin 视图只是镜像，读出的是空模型（[尝试 1](evidence/attempt-1-empty-mirror/handover.log)：接管 COMMITTED 但监听者 PID 变了）。单元测试看不出这一点，实机拦住了。
- 第二次（`c825c8c`）：改经 `ConfigurationRevisionService.readExternalConfirmedConfiguration()` 读 Agent 确认的配置；读不到时**不动服务**。但监视器未启动就没有重试，冷启后既不停也不恢复（[尝试 2](evidence/attempt-2-no-retry/owned-services-state.log)）。
- 第三次（`39c4b0c`）：读不到时只启动监视器，由其周期 tick 重试。正式构建：三份定向单测随包回归 **2293 项 0 失败**，正式包 `networking-r297.deb`（`dcfd6a22…`）。[构建](evidence/build/third-build.out) · [测试汇总](evidence/build/formal-tests-summary.tsv) · [lineage](evidence/build/lineage)

单元回归：`NMConfigurationServiceImplTest` 两条受托用例——镜像不可读时不写 NM、不停/不清监视器、不改缓存；可读时只按确认配置重启 DHCP/DNS 监视器、NM 永不写、不发网络变更事件、未变化的确认配置不重复应用（bundle 1537 项通过）。

## 实机结果（VM `yofc-nm-owned-r297-20261205`，Root `1048752:257`，当前候选 + 修复后的 Networking）

| 阶段 | 结果 |
| --- | --- |
| 首装与接管 | 七包首装、基线 DHCP/DNS 监听模型通过；接管 COMMITTED `7f92aac6…`，**LAN 监听者 PID 跨接管保持**（修复不改变接管的 drain 语义）[接管](evidence/vm/handover.log) |
| 未准备 boot | 被门禁正确拒绝（1 次），`prepare-cold` 启用 companion [准备](evidence/vm/unprepared-boot.log) |
| 受托冷启 `a9dd4a53…` | REBOUND、Main 合法、拒绝 0；Main 启动时确认配置暂不可读（不动服务），**1.4 s 后第一个 tick 读到确认配置**并按它恢复服务；约 63 s 后 `kura-dhcp` active（完整模型 `192.0.2.110–115`、路由/DNS `192.0.2.1`）、named 以 Kura 配置监听 `192.0.2.1:53` 与 `[2001:db8:235::1]:53` [时间线](evidence/vm/owned-services-timeline.log) · [状态](evidence/vm/owned-services-state.log) |
| 受托报文 | `service-packets.sh` 通过：客户端经 DHCP 拿到 `192.0.2.114`；v4/v6 × UDP/TCP 四条 DNS 查询经 named 转发到夹具上游并得到正确答案，上游实见 4 条来自 `198.51.100.1` 的查询；三个 VLAN 标签与 resolv.conf 核对通过 [报文](evidence/vm/service-packets.log) |

对照：R292 续二（修复前）同一场景冷启后 `kura-dhcp` inactive、named 发行版默认配置、SERVFAIL。

## 夹具记录

- OrbStack 的 `/etc/resolv.conf` 是指向 macOS 解析器（`0.250.250.200`）的只读软链，NetworkManager 无法提交 DNS；named 按产品设计转发到系统解析器，所以夹具上游的测试域名最初 SERVFAIL。把软链换成可写文件、pin 到 `198.51.100.2` 后 NM 提交、named 的 forwarder 随 tick 更新为 `198.51.100.2`，端到端通过（[记录](evidence/vm/resolver-fixture.log)）。这不是产品缺陷；Parallels 基线（R236）没有这个问题。
- 其余失败重跑：`baseline-history` 撞上进行中的 DHCP 事务（夹具竞态，R292 同样出现）；`udhcpc -s` 脚本用 `cat` 推送后不可执行（`chmod 0755`）；`service-packets.sh` 的 DHCP 范围参数应为 `11`、上游查询改为按时间戳过滤（重跑会累计）；`prepare-cold` 需在接管后的下一次 boot 执行；`relink-boot.sh` 的 dnsmasq mask 改为无条件（`is-enabled || mask` 逻辑反了）。退出码见 [表](evidence/vm/exit-codes.tsv)。
- 服务恢复约 63 s：第一个 tick 读到配置后，托管 DHCP 的正式 apply 在 broker 内等待/重试后才启动守护进程；未进一步定位，登记为观察项。

VM 已停放，R21 仍唯一运行 VM。完整父项仍 **4/12**；#6 的 DHCP/DNS 受托组合与受托报文格子闭合。
