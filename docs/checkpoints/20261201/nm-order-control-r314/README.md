# R314 · 顺序对照：按 gw-* 顺序（先配置网络、再补 observer 与 writer root）评审仍通过；v6+DHCP+NAT 同口、NM 配置变更后仍通过

父项 #6（受托接管）。承接 R312（登记排除，剩余差异为前置先后顺序）。本轮全新 VM `yofc-gw-2`（原停放的 gw-2 改名 `yofc-gw-2-r307`），**严格按 gw-* 的顺序**：`vm-install` → `lan-fixture`（`/etc/kura-startup` 参数 + Kura 重启）→ `stock-resolver`/`upstream` → `configure-lan`（网络配置）→ `baseline-history` → 之后才 `dpkg -i observer.deb`（含 `installed.py` 配对核对）与 `provision-nm-writer-root` → 评审。**结果：通过。** 随后两项追加变更后复评仍通过：(1) 经 REST 给 DHCP+NAT 的 LAN `y289lan4` 加 IPv6 LAN（手工地址）——gw-* 的同口 v4/v6+DHCP+NAT 形态；(2) 去掉 NM `dns=default rc-manager=file` 并重启 NM、resolv.conf 回到 OrbStack 软链。完整父项仍 **5/12**。

| 步骤（`yofc-gw-2`，R314） | `review` |
| --- | --- |
| gw-* 顺序：配置在前、observer/writer root 在后 | result（`UNMANAGED`）[日志](evidence/review-order2.log) |
| + LAN 同口 IPv6（PUT 200，地址生效，DHCP/named active） | result [日志](evidence/add-v6.log) |
| + NM conf 去 dns/rc-manager、NM 重启、四个 y289 profile 重新 activated | result [日志](evidence/review-nmconf.log) |

## 至此的对照总表（发行集）

| 被排除的差异 | 轮次 |
| --- | --- |
| 安装路径（E2E 的 vm-install.sh 与 R297 实质相同） | R311 |
| Kura 运行时长（约 6 分钟） | R311 |
| 远程开关 | R310 |
| 中心登记（方案 A，CONNECTED） | R312 |
| 前置先后顺序（配置在前、observer/writer root 在后） | R314 |
| LAN 同口 v6 + DHCP + NAT；NM dns/rc-manager | R314 |

gw-1/2/3/4（E2E 现场）与 R277b 仍 `UNSUPPORTED`。剩余差异：E2E 网关在 R300 之后**运行了数小时到一天**（agent 已登记、与中心断连）、Kura 经 E2E 的 `06-verify` 与 R304–R307 的多次配置改动；以及 R277b 的原位升级历史。下一步：让 R314 VM 保持运行并在 30–60 分钟后复评（验证“登记后随时间翻转”）；若不变，则在 gw-4-r310 上对比 agent 侧状态（`/var/lib/kura-management-agent-admin`、enrollment、remote 历史）与 R312 的差异。

## 现场

`yofc-gw-2`（R314）保持运行用于时延复评（接管未开始、无 operation）；`yofc-gw-2-r307` 停放；R21 仍运行。
