# R297 · 受托网关的 DHCP/DNS 服务归 Core（用户方案 A）：冷启后 LAN 服务约 10 s 恢复

父项 #6（DHCP/DNS 的受托组合、受托报文），关联 #3/#5。用户核定方案 A：**受托模式下 DHCP/DNS 守护进程归 Core，照常恢复；NM/防火墙写入仍归 Agent**。据此修复 kura-networking（4 个提交）并在真实 OrbStack 来宾的受托冷启上验证：接管语义不变，冷启后 DHCP 租约、双栈 UDP/TCP DNS 全部恢复。

## 修复（kura-networking `12194cb` → `c825c8c` → `39c4b0c` → `729c661`，每步都由实机逼出）

| 尝试 | 问题 | 证据 |
| --- | --- | --- |
| `12194cb`：受托模式 `update()` 走专用路径，按收到的属性恢复服务 | 受托模式的网络 PID 是 external PID，Config Admin 视图只是镜像 → 算出**空模型**，经正式 broker 把 `kura-dhcp` 与 `named` **停掉**（接管 COMMITTED 但 LAN 监听者 PID 变了）；单元测试看不出 | [尝试 1](evidence/attempt-1-empty-mirror/handover.log) |
| `c825c8c`：改经 `ConfigurationRevisionService.readExternalConfirmedConfiguration()` 读 Agent 确认配置，读不到时不动服务 | Main 启动瞬间确认配置尚不可读（`NM_CONFIRMED_MIRROR_UNAVAILABLE`），监视器没启动就没有重试 → 冷启后既不停也不恢复 | [尝试 2](evidence/attempt-2-no-retry/owned-services-state.log) |
| `39c4b0c`：读不到时只启动监视器，由周期 tick 重试 | 服务恢复成功，但**约 63 s**：持锁的更新线程 stop() 监视器，而正等待同一把锁的 tick 让 `awaitTermination` 等满 60 s | [尝试 3](evidence/attempt-3-60s-latency/restore-latency-detail.log) |
| `729c661`：监视器不再 stop/start，改为接收配置后在各自线程重算（`reconcileSoon`/`refreshSoon`） | **本次通过**：更新 29 ms 完成，`kura-dhcp` 在 Main 启动后约 10 s active | [时延](evidence/vm/boot2-restore-latency.log) |

最终：`NMConfigurationServiceImpl.update()` 受托路径读 Agent 确认配置，只重建 DHCP/DNS 服务；NM 写入与网络变更事件保持拒绝；确认配置不可读时只启动监视器、不动服务；DHCP/DNS 监视器的 legacy 抑制改为“受托下仅托管（typed broker）DHCP 恢复，legacy 文件写入仍抑制”。DS 新增 `ConfigurationRevisionService`（0..1 dynamic）。单元回归：`NMConfigurationServiceImplTest` 两条受托用例（镜像不可读：不写 NM、不停/清监视器、不改缓存；可读：只按确认配置喂监视器、NM 永不写、不发事件、未变化不重复），bundle 1537 项通过；正式构建 **2293 项 0 失败**，正式包 `networking-r297.deb`（`ba1e18b5…`）。[构建](evidence/build/fourth-build.out) · [测试汇总](evidence/build/formal-tests-summary.tsv) · [lineage](evidence/build/lineage)

## 实机结果（VM `yofc-nm-owned-r297-20261205`，Root `1048752:257`，当前候选 + `729c661`）

| 阶段 | 结果 |
| --- | --- |
| 首装与接管 | 七包首装、基线 DHCP/DNS 监听模型通过；接管 COMMITTED `d5499e1f…`，**LAN 监听者 PID 跨接管保持** [接管](evidence/vm/handover.log) |
| 未准备 boot `cd8a4aac…` | 被门禁正确拒绝（1 次），`prepare-cold` 启用 companion [记录](evidence/vm/unprepared-boot.log) |
| 受托冷启（共 3 次） | 每次 REBOUND、Main 合法、拒绝 0。第 1 次 `32f4c478…` 上 `service-packets` 在 named forwarder 更新前探测（SERVFAIL，[记录](evidence/vm/service-packets-first-run-before-forwarder-tick.log)）；第 2 次 `f84d3da8…` 探测过早即停放；第 3 次 `802bccc2…` 完整通过 [观察](evidence/vm/cold-observe.log) |
| 恢复时延 | Main 启动 18:29:49.8 → 确认配置可读、更新 29 ms 完成 18:29:58.3 → `kura-dhcp` active **18:30:00**（≈10 s；修复前 ≈63 s）[时延](evidence/vm/boot2-restore-latency.log) |
| 受托报文 | `service-packets.sh` 通过：客户端经 DHCP 拿到 `192.0.2.115`；v4/v6 × UDP/TCP 四条 DNS 查询经 named 转发到夹具上游并得到正确答案，上游实见 4 条来自 `198.51.100.1` 的查询；三个 VLAN 标签与 resolv.conf 核对通过 [报文](evidence/vm/service-packets.log) · [状态](evidence/vm/owned-services-state.log) |

对照：R292 续二（修复前）同一场景冷启后 `kura-dhcp` inactive、named 发行版默认配置、SERVFAIL。

## 夹具记录

- OrbStack 的 `/etc/resolv.conf` 是指向 macOS 解析器（`0.250.250.200`）的**只读软链，且每次 boot 重建**，NetworkManager 无法提交 DNS；named 按产品设计转发到系统解析器，所以夹具上游的测试域名 SERVFAIL。每次 boot 把软链换成可写文件并 pin 到 `198.51.100.2`（[脚本](evidence/control/resolver-fixture.sh)），NM 提交后 named 的 forwarder 在下一个 DNS tick 更新。非产品缺陷；Parallels 基线（R236）无此问题。
- 其余失败重跑：`baseline-history` 撞上进行中的 DHCP 事务（夹具竞态，等 5 s 重跑）；`udhcpc -s` 脚本用 `cat` 推送后不可执行（`chmod 0755`）；`service-packets.sh` 的范围参数为 `11`、上游查询按时间戳过滤；`prepare-cold` 须在接管后的下一次 boot 执行；`relink-boot.sh` 的 dnsmasq mask 改为无条件。退出码见 [表](evidence/vm/exit-codes.tsv)（`install`/`prepare-cold` 的 rc=1 为脚本尾部已知问题，产品步骤成功）。

VM 已停放，R21 仍唯一运行 VM。完整父项仍 **4/12**；#6 的 DHCP/DNS 受托组合与受托报文格子闭合。
