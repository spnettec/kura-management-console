# R301 · 受托网关的 IPv6 WAN 与受托 IPv6 分片：writer 正式事务通过，转发受冻结策略限制（边界实证）

父项 #6（受托双栈、IPv6 分片、NAT true/false、unsupported），关联 #3/#5。R298 登记“IPv6 分片受托模式未覆盖（本现场 WAN 无 IPv6）”。本轮不新建 VM，沿 R297 受托现场（VM `yofc-nm-owned-r297-20261205`，Root `1048752:257`，受托 COMMITTED `d5499e1f…`，Core `a04b2f5` + Networking `729c661`）完成三件事：**(1) 经正式 writer 事务给 WAN 加 IPv6（首个实机 IPv6 typed edit）；(2) 受托 IPv6 分片到网关自身的重组与应答，编辑前后各一次冷启复验；(3) 实证受托模式下 IPv6 LAN→WAN 转发与防火墙变更的边界。** 完整父项仍 **5/12**。

## 1. writer 正式事务：`y289wan` 获得 IPv6（编辑 boot `ca198c37…`）

`network.nm.writer.execute`：`source`（`CURRENT_CORE_VERIFIED`）→ `prepare` PREPARED / writeEnabled → `apply` WAIT_CONFIRM（NM 检查点 `ao 1`，地址 tentative）→ `confirm` COMMITTED → `archive`。事务 `c01eaf01-0fde-4a20-acd6-9c370ceecd07`。

| 项 | 编辑前 | 编辑后 |
| --- | --- | --- |
| `y289wan` ipv6.method / addresses | `disabled` / 空 | `manual` / `2001:db8:237::1/64` |
| `y289wan` ipv4 | `198.51.100.1/24` | 不变 |
| NAT 矩阵 | `y289lan4 → y289wan` | 原样随事务提交，`nm/nat-confirmed.json` 指向本事务 |
| 回执 | — | `nm/history/c01eaf01….receipt.json` COMMITTED，candidateDigest `65c0e70d…` |

[事务日志](evidence/ipv6-wan.log) · [confirm/archive](evidence/ipv6-confirm.log) · [prepare 回执](evidence/vm/r301-ipv6-prepare.raw) · [receipt](evidence/vm/writer/c01eaf01-0fde-4a20-acd6-9c370ceecd07.receipt.json) · [nat-confirmed](evidence/vm/writer/nat-confirmed.json)

夹具披露：`r301-ipv6-wan.py` 在 `apply` 之后对 `nmcli` 输出做断言时没考虑 `nmcli` 对冒号的转义（`2001\:db8\:…`），脚本以 rc=1 退出，事务停在 WAIT_CONFIRM 约 30 s；随后用 prepare 回执里的 token 单独执行 `confirm`/`archive`（窗口 150 s 内），未触发检查点到期回滚。原始退出码保留在 [exit-codes.tsv](evidence/exit-codes.tsv)。

## 2. 受托 IPv6 分片（INPUT 路径）：两片上线、重组、named 转发上游并正确应答

LAN v6 客户端 `2001:db8:235::20`（`r297-v6/vlan235`）向网关 `2001:db8:235::1:53` 发带 EDNS0 padding 的 DNS 查询，96 与 2440 字节各一组、A/AAAA 各一名。链路 MTU 1500：

- 2440 字节查询在 `vlan235` 上以两片出现：`offset=0 more=1 length=1448` 与 `offset=1448 more=0 length=1000`（同一 id；1448+1000 = 2440 + 8 字节 UDP 头），共两组。
- 网关重组后 named 转发到夹具上游 `198.51.100.2`，上游日志实见 4 条来自 `198.51.100.1` 的查询；客户端得到 rcode=0 的正确答案（A `203.0.113.235`、AAAA `2001:db8:ffff::235`）。
- 编辑后冷启（`4cdc4e73…`）复验：地址随 NM profile 恢复，同样的两片重组与应答再次通过；`service-packets.sh`（v4 DHCP 租约 + v4/v6 × UDP/TCP DNS）再次通过。

[编辑前](evidence/fragments.log) · [编辑后冷启](evidence/after-boot.log) · [抓包](evidence/vm/r301-lan-fragments-p1.log) · [上游查询](evidence/vm/r301-upstream-queries-p1) · [服务报文](evidence/service-packets.log) · 脚本 [r301-dns6.py](evidence/control/r301-dns6.py)

## 3. 边界实证：受托模式的 IPv6 转发与防火墙变更

| 尝试 | 结果 |
| --- | --- |
| LAN → WAN 侧 `2001:db8:237::77`（系统 `ipv6 forwarding=0`） | 内核不转发，WAN 侧监听无到达 |
| 同上，夹具以系统所有者身份临时置 `forwarding=1`（不持久） | 包到达 `ip6 filter forward-kura`（计数 0→1），链内只有 11 条 icmpv6 accept、**无 LAN→WAN accept**，return 后被 FORWARD policy drop 丢弃；WAN 侧无到达；sysctl 已复原为 0 |
| 经 Core REST `PUT firewall.ipv6.nat`（加 `y289lan→y289wan` 规则） | HTTP 500 `UNSUPPORTED: explicit firewall transaction required`；读回 `firewall.agent.revision` 仍为 1、sourceDigest `36438649…` 不变、`firewall.ipv6.nat` 仍为空、无 forward accept 被加入 |
| 从 LAN ping 网关 WAN 侧 v6 地址、向网关未开放 UDP 端口发包 | INPUT policy drop（只放 53 与 icmpv6 echo），符合冻结策略 |
| Core 确认视图（REST GET NetworkConfigurationService） | `y289wan ip6.status` 仍为 `netIPv6StatusDisabled`；受托确认模板目录 `nm-template/` 自接管（18:25）未改写；本地读取 `network.nm.template.confirmed` 为 FORBIDDEN（仅 Core 连接身份可读） |

结论：受托模式下 IPv6 的转发/NAT 规则属于**接管时冻结的防火墙策略**（本场景接管前未配置 `firewall.ipv6.nat`，所以 v6 只有 INPUT 放行、无转发 accept），writer 只写 NM profile 与 IPv4 自动 NAT，Core 改防火墙被 `ConfirmedFirewall` 拒绝；writer 确认的网络变更（v4 改址、v6 新增）留在 Agent 的 NM 层与回执里，不回写接管时的确认模板。要得到“受托 IPv6 转发 / 多 WAN”的正面实证，必须从带 `firewall.ipv6.nat` 与双 WAN 的策略（如 R277b 现场）重新接管——这是下一步。[防火墙拒绝](evidence/firewall-refusal.log) · [Core 视图](evidence/core-view.log) · [模板读取](evidence/template.log) · [writer 回执核对](evidence/post-commit.log)

## 4. 冷启（编辑后两次）

| boot | 结果 |
| --- | --- |
| `4cdc4e73…` | 同 Root；kura/NM/agent/kura-dhcp/named/upstream 全 active；`y289wan` `2001:db8:237::1/64` 与 `198.51.100.1/24` 恢复；v4 LAN→WAN accept 2 条、v6 仅 icmpv6、ip6 nat masquerade 0；分片与 `service-packets` 通过 [日志](evidence/after-boot.log) |
| `60491e5e…` | 同 Root，受托恢复 REBOUND、`startup refused` 0、`handover request refused` 0，四个 y289 连接 activated [观察](evidence/cold-observe-boot2.log) |

夹具披露：第一次编辑后冷启的 `cold-observe` 因 `record.sh` 不覆盖同名日志而未执行（我误读了上一 boot 的旧日志才发现），因此补做了第二次冷启单独记录；第二次的 `after-boot` 复验因脚本路径写错未执行（rc=127，不影响结论，第一次冷启后的复验已有）。

## 5. 其他披露

- 本轮 `vm.sh` 初稿取错 VM id 路径，两次不带 `-m` 的 `orbctl run` 自动启动了 OrbStack 默认机器 `yofc-wires-r1-20261201`（只执行了 `hostname`/`uptime`/`systemctl is-active`），发现后已停回；该 VM 原为停放态。
- 入档排除 `rest-cookie-*`、`fixture-password`；`read-after-r301refuse.json` 经扫描无口令类属性；`r301-ipv6-prepare.raw` 内的一次性 confirm token 已消费并归档。
- VM 已停放（`yofc-nm-owned-r297-20261205`），R21 仍唯一运行 VM；再次开机需 `relink-boot.sh` + `resolver-fixture.sh`，并把 `r297-v6` 到 `2001:db8:237::1` 的路由重新加上（夹具不跨 boot）。
