# 父项 #6 网络矩阵及历史 · 按原冻结范围的签收核对（2026-12-06）

依据 2026-11-24 [冻结台账](../20261116/OPEN-TASKS.md#冻结完整台账) 第 6 条与 [R320 就绪核对](parent6-readiness-r320.md) 列出的签收前缺口，逐格核对当前证据。OrbStack 来宾为用户核定的可接受环境（R286）。**结论：#6 按原冻结范围签收，累计 6/12（#2、#5、#6、#10、#11、#12）。**

冻结原文：“ordinary/recovery、NetworkManager/CM/runtime、双族、NAT true/false、多WAN/modem/DHCP/DNS/Wi-Fi/VLAN/packet/fragment/unsupported；boot/netns/handle 重建后的合法 restore；初始化先退役再原 native inverse；子记录结算、退役、历史、重新接管。原 forward/confirm/inverse、observation、stopped/expiry 的实际完整接受不以模型/临时存储验证替代。初始 INTERNAL 生命周期根因和并行 maintenance-lock flake 保留。”

| 冻结格子 | 证据（检查点，均已从已提交树冷读 `SHA256SUMS` 与 `verify.py` 通过） | 状态 |
| --- | --- | --- |
| ordinary 模式 | R274/R275b/R277 首装、跨 boot 策略与流量；R302 发行集同 Root 升级后主备/恢复 | 有 |
| recovery / 受托链 | R292 整链（#5 签收）；R309、R317、R318→R321、R335 发行集全新 VM 复现 | 有 |
| NetworkManager / CM / runtime | R116 单接口持久配置、R124 角色绑定与自动 NAT、R238 半安装/缺包冷启动；受托下 Core 写入被拒（R301、R303） | 有 |
| 双族（v4/v6） | v4：R298 分片、R317 双 WAN；v6：R301（INPUT 分片）、R319（受托 NAT 转发分片） | 有 |
| NAT true / false | true：R124/R127/R128/R317/R319；false：R277 `mixed`、R301 受托 IPv6 无 NAT | 有 |
| 多 WAN | 普通模式 R265/R277；受托模式 R317（两对 NAT 矩阵、主用→切备→主用，回滚 0） | 有 |
| DHCP / DNS | 受托冷启恢复 R297/R298；R301/R317/R319 冷启后随 LAN 恢复；R297 修复后约 10 s | 有 |
| VLAN | 全部受托场景为 veth trunk 上的 VLAN（235–239），每次 boot 重建后原 UUID 激活、REBOUND（R309/R317/R319） | 有 |
| 普通以太网型接口 | **R335**：R306/R316 的 `CONFLICT` 定位为 veth（DeviceType 20）未被 Agent 采用，修复后以太网 LAN 进入受托接管整链（评审→commission→handover→受托冷启→类型化编辑 COMMITTED） | 有（本轮补） |
| packet / fragment | v4 分片 R298；v6 分片 R301（INPUT）与 R319（受托 NAT 转发） | 有 |
| unsupported / 拒绝可诊断性 | R295 拒绝矩阵（七类零副作用）；受托下 Core 改防火墙 `UNSUPPORTED`（R301）；R322/R334 收敛窗口自愈且拒绝写明失败步骤 | 有 |
| boot / netns / handle 重建后的合法 restore | R309/R317/R319/R321/R335 受托冷启 REBOUND、拒绝 0；R318 缺陷修复（forwarding 持久化 + companion 单元由 Agent 启用，R321）；R292 续再接管后受托 boot | 有 |
| 初始化先退役再原 native inverse；子记录结算、退役、历史、重新接管 | R292 整链（#5 签收核对表）；R130/R234 | 有 |
| forward / confirm / inverse / observation / stopped / expiry | #5 签收核对表逐阶段；受托 forward/confirm 另见 R301、R335 | 有 |
| 配置入口的实际完整接受 | R266–R269 畸形值写前拒绝；**R336** 读回体可原样回写（R335 新登记缺陷已修复并实机复验） | 有（本轮补） |
| Wi-Fi / modem | 无硬件；冻结台账已记“因夹具无硬件留待原矩阵” | 外部延期（不阻碍签收，同 #2 等父项的 external deferred） |
| 初始 INTERNAL 生命周期根因、并行 maintenance-lock flake | 按冻结原文保留为已登记项，未被本轮重放或关闭 | 保留 |

## R320 所列签收前缺口的处置

1. R318（含 IPv6 NAT 的受托网关冷启失败）：用户核定方向 (a)，Agent `3e34e7a` 修复，`yofc-gw-6` 重做 R318 流程后两次受托冷启 REBOUND、拒绝 0（R321）；companion 单元启用缺口随之关闭。
2. R315（Kura 先于其 NM 设备启动时评审被拒且不可诊断）：用户核定 (a)+(d)，R322 证实约 104 s 自愈，R334 落地可诊断拒绝与现场规则。
3. R316 的 `CONFLICT`：R335 定位并修复。

## 边界与登记（不影响本父项签收，转入对应父项）

- **修复未入本版发行标签**：Agent `3e34e7a`（R318）、`13627be`/`b3dc4b7`（可诊断拒绝）、`23508ca`（veth 以太网型采用），kura-networking `f8ee022`（bridge 日志，因 bridge jar 摘要配对未实机）与 `3b05b49`（REST 读回）。`v2026.12.0-yofc` 的 Agent/Networking 不含这些修复；随下一版包/标签发布待用户核定，属 #3/#12 的发行门禁。
- 物理以太网口（NM DeviceType 1）的受托采用无硬件正面核证；R335 证明的是代码路径对 1 与 20 同等处理。
- kura-networking bridge 的 Kura 侧日志未实机（R334）。
- v4 防火墙的 GET 取自实时规则，PUT 返回后规则才异步下发；应用窗口（约 0.5–1 秒）内的读回体写回（200）会把刚提交的规则回退，快照与 reboot 不受影响（R336 更正、R337 量测）：属 #4 第 10 组，处置待核定。
- 时钟 broker 正向核证需 Parallels（用户已允许，R328 登记），属 #3 broker 缺口。

本核对只使用上表检查点的冷读证据；各检查点的 `verify.py` 与 `SHA256SUMS` 可从已提交树复核。
