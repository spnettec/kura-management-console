# 父项 #6 网络矩阵及历史 · 签收就绪核对（2026-12-06，只读盘点，不是签收）

依据 2026-11-24 [冻结台账](../20261116/OPEN-TASKS.md#冻结完整台账) 第 6 条：“ordinary/recovery、NetworkManager/CM/runtime、双族、NAT true/false、多WAN/modem/DHCP/DNS/Wi-Fi/VLAN/packet/fragment/unsupported；boot/netns/handle 重建后的合法 restore；初始化先退役再原 native inverse；子记录结算、退役、历史、重新接管。原 forward/confirm/inverse、observation、stopped/expiry 的实际完整接受不以模型/临时存储验证替代。”按格子对当前证据做盘点，给出签收前尚缺的项。完整父项仍 **5/12**；本文件不改变任何状态。

## 格子 → 证据

| 冻结格子 | 已有实证（检查点） | 状态 |
| --- | --- | --- |
| ordinary 模式 | R274/R275b/R277 首装、跨 boot 策略与流量；R302 发行集同 Root 升级后主备/恢复 | 有 |
| recovery / 受托链 | R292 整链（#5 已签收）；R309、R317、R318 发行集全新 VM 复现 | 有 |
| NetworkManager / CM / runtime | R116 单接口持久配置、R124 角色绑定与自动 NAT、R238 半安装/缺包冷启动；受托下 Core 写入被拒（R301、R303） | 有 |
| 双族（v4/v6） | v4：R298 分片、R317 双 WAN；v6：R301（INPUT 路径分片）、R319（受托 NAT 转发分片） | 有 |
| NAT true / false | true：R124/R127/R128/R317/R319；false：R277 `mixed` 阶段、R301 受托 IPv6 无 NAT（转发被冻结策略丢弃） | 有 |
| 多 WAN | 普通模式 R265/R277（主/备/恢复）；受托模式 R317（两对 NAT 矩阵、主用→切备→主用，Kura 回滚 0） | 有 |
| DHCP / DNS | 受托冷启恢复 R297/R298（约 10 s）；R301/R317/R319 冷启后 DHCP/named 随 LAN 恢复 | 有 |
| Wi-Fi / modem | 无硬件；冻结台账已记“因夹具无硬件留待原矩阵” | 外部延期 |
| VLAN | 全部受托场景均为 veth trunk 上的 VLAN（235–239），每次 boot 重建 netns/veth 后 profile 以原 UUID 激活、REBOUND（R309/R317/R319） | 有 |
| packet / fragment | v4 分片 R298；v6 分片 R301（INPUT）与 R319（受托 NAT 转发，翻译源地址、两片 1448+1000） | 有 |
| unsupported | R295 拒绝矩阵（FORBIDDEN/INVALID_ARGUMENT/CONFLICT 七类零副作用）；受托下 Core 改防火墙 `UNSUPPORTED`（R301） | 有（以拒绝矩阵形式） |
| boot / netns/handle 重建后的合法 restore | R309/R317/R319 受托冷启 REBOUND、拒绝 0；R292 续 再接管后受托 boot | 有 |
| 初始化先退役再原 native inverse；子记录结算、退役、历史、重新接管 | R292 整链（#5 签收核对表）；R130/R234 | 有 |
| forward / confirm / inverse / observation / stopped / expiry | #5 签收核对表逐阶段 | 有 |

## 签收前尚缺

1. **R318 缺陷未修复**：含 IPv6 NAT 的受托网关冷启失败（IPv6 forwarding 未持久化）。修复方向 (a) 已实机验证（R319），代码位置见 [fix-plan](nm-owned-ipv6nat-boot-r318/fix-plan.md)，待用户核定后实施并复验（新 VM 重做 R318 流程 + R317 回归）。在 #6 范围内的已知缺陷未修复前不宜签收。
2. **R315 缺陷待核定**：Kura 先于其 NM 设备启动时受托评审被拒且拒绝码不可诊断（重启 Kura 恢复）。若登记为缺口，需修复或给出可诊断拒绝后才能签收。
3. **已登记的相关缺口**：产品未在接管时启用开机 companion 单元（现场脚本 `systemctl enable` 代替）；“不带权威 NAT 矩阵的提案 FORBIDDEN”的可诊断性。前者可并入 R318 方向 (a)。
4. Wi-Fi / modem：外部延期，按冻结台账原规则保留，不阻碍签收（与 #2 等父项的 external deferred 同类）。

## 结论

#6 的可执行矩阵在发行集上已基本闭合；**剩余工作集中在两项已知缺陷的处置**（R318、R315）与 companion 单元启用缺口。三项修复并复验后，可按本文件与 #5 核对表的格式做签收核对，预计累计 **6/12**。
