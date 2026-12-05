# R298 · 受托网关的分片 UDP 经 NAT：翻译源地址、分片转发、对端重组

父项 #6（受托报文/分片），关联 #5。在 R297 的受托现场（OrbStack 来宾，Core `a04b2f5` + Networking `729c661`，接管 `d5499e1f…` COMMITTED）第四次受托冷启 `47adcf50…`（REBOUND、拒绝 0，`kura-dhcp` 约 10 s 内恢复）后，沿 R219 的分片证明改写到本现场：LAN 客户端 `192.0.2.10`（r297-v4/wire4）向 WAN 侧 `198.51.100.20`（r297-wan）发送 96 与 2440 字节 UDP，两边命名空间都只有特定路由、无默认路由。[脚本](evidence/owned-fragments.py) · [日志](evidence/r298-fragments.log)

| 证据 | 结果 |
| --- | --- |
| WAN 侧抓包（`upstream`） | 2440 字节数据报以两片到达：`src=198.51.100.1`（受托 NAT 翻译后的 WAN 地址）`dst=198.51.100.20`，`offset=0 more=1 length=1500` 与 `offset=1480 more=0 length=988`，同一 id |
| WAN 服务端 | 两个尺寸都从 `198.51.100.1` 收到完整数据报（SHA-256 与载荷一致）并原样回送 |
| LAN 客户端 | 两个回送都来自 `198.51.100.20` 且载荷一致 |

说明：此现场的 `/proc/net/snmp` 在 veth 命名空间里不维护分片计数（差值为空），因此证明以 WAN 侧抓包与对端完整重组为准；IPv6 分片在受托模式未覆盖（本现场 WAN 无 IPv6），普通模式双栈分片见 R219。夹具重跑四次：默认路由断言（`ip -j` 输出 `[]`）、抓包须在 `r297-wan` 命名空间内绑定 `upstream`、“未分片”过滤用错字段、snmp 计数为空——均为夹具错误，[记录](evidence/)。VM 已停放，R21 仍唯一运行 VM。完整父项仍 **4/12**。

## 续：受托冷启后的策略等价（核定 R290 登记项 3）

同一受托网关第五次冷启 `0e1814ad…` 后核对：表集合与接管前基线完全相同（`ip/ip6 filter/nat/mangle` 六张），**163 条规则 = R289 `prepare-cold` 登记的 120 条已确认规则 + 43 条夹具规则**，34 条 `*-kura` 链，`postrouting-kura` 恰有 1 条 `oifname y289wan masquerade`；boot receipt `kernelGeneration 3`。接管 nativeApply 时写入的 `yofc-t-` 标记注释与 `inet yofc_nm` 表在冷启后不存在：开机恢复的是**已确认的导入（iptables-nft）模型**，与接管前基线逐项同形，NAT 翻译行为由上文分片证明实证。结论：R290 的“策略等价性待核定”按表/规则/链/伪装计数核定通过；“标记注释不跨 boot、confirmed edit 后才出现 `inet yofc_nm`”记为模型说明，不作缺陷。[核对](evidence/owned-policy-equivalence.log)
