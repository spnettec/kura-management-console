# R319 · R318 缺陷的修复方向 (a) 实机验证：系统所有者持久化 IPv6 forwarding 后受托恢复 REBOUND；受托 IPv6 分片经 NAT 转发通过

父项 #6（受托 IPv6 分片经转发/NAT），关联 #3/#12。承接 R318（含 IPv6 NAT 的受托网关冷启失败）。本轮在 R318 现场（`yofc-gw-2`，受托 COMMITTED `cc686627…`）上：(1) 再次开机复现失败（新 boot `5af7e4e0…`：`net.ipv6.conf.all.forwarding=0`、v4=1，firewall-boot failed、Kura inactive——失败可重复）；(2) 以系统所有者身份写入 `/etc/sysctl.d/90-yofc-r319-ipv6-forwarding.conf` 并 `sysctl -p`；(3) 重跑 `kura-management-nm-firewall-boot` → **恢复成功、Core 冷启 REBOUND、Kura 启动**；(4) 受托模式下做 IPv6 分片 UDP 经 NAT 转发。**结论：forwarding 未持久化是唯一缺口（方向 (a) 实机有效）；#6 的“IPv6 受托分片经转发/NAT”格子闭合。** 完整父项仍 **5/12**。

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 开机复现（修复前） | forwarding v6=0 / v4=1；firewall-boot failed；Kura inactive | [日志](evidence/before-fix.log) |
| 持久化 `net.ipv6.conf.all.forwarding = 1`（sysctl.d + sysctl -p） | 读回 1 | [日志](evidence/sysctl-persist.log) |
| `systemctl start kura-management-nm-firewall-boot` → Core 启动门禁 → `systemctl start kura` | shared baseline 发布完成 → firewall-boot **Finished** → **REBOUND**（boot `5af7e4e0…`）→ GWT 302；DHCP/named 随 relink 恢复 active；本 boot 共 1 次 `startup refused`（即修复前那次） | [日志](evidence/restore-after-fix.log) |
| 受托 IPv6 分片：LAN `2001:db8:235::20`（r297-v6）→ WAN 侧 `2001:db8:235:237::77`，96 与 2440 字节 UDP | 客户端回显一致（两尺寸）；服务端从**翻译地址 `2001:db8:235:237::1`** 收到完整数据报；WAN 侧抓包：出向 2440 字节以两片（offset 0 more=1 len 1448 / offset 1448 more=0 len 1000）出现且 **src 为翻译地址**；回程分片亦被捕获（2 组） | [日志](evidence/v6frag-owned.log) · [首次（断言过严）](evidence/v6frag-first-strict-capture.log) |

## 对 R318 缺陷的补充

- 失败在第二次开机自动复现（无需任何操作），是确定性的。
- 修复方向 (a)（接管/prepare-cold 时持久化导入策略所需的 forwarding 族）在实机上成立：只需一个 sysctl.d 条目，随后的受托恢复与数据面全部正常。
- 捕获断言首次过严（把回程分片也当作异常）已修正；数据面在首次运行即通过。

## 现场

`yofc-gw-2` 停放（受托 COMMITTED，已持久化 IPv6 forwarding，冷启可恢复；开机后 `relink-boot.sh` + `resolver-fixture.sh`）。R21 仍常驻。
