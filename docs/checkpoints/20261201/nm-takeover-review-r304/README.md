# R304 · `handover review` 的 `UNSUPPORTED` 定位：接管前置是必要条件；原位升级假设被排除，R277b 仍被拒的原因待定

父项 #6（受托双 WAN 接管），关联 #3/#5/#12。R303 在 R277b（本版发行集、原位升级、前置齐全）得到 `UNSUPPORTED: registered Kura handover source unavailable`。本轮做两组对照并把来宾侧能排除的都排除，**更正 R303 的“原位升级 Core”假设：不成立。** 完整父项仍 **5/12**。

## 对照一：全新首装的同版发行集网关（R300 的 `yofc-gw-1`，单 WAN，普通模式）

| 状态 | `review` 结果 |
| --- | --- |
| 原样（无普通 profile 参数、无观察包、writer root 未供给） | `UNSUPPORTED` [日志](evidence/fresh-review.log) |
| 补齐与 R297/R303 相同的前置：`/etc/kura-startup/nm-owner.jvm.args`（普通 profile）并重启 Kura；观察包 `0.1.0~r289.017f799-1`（deb `f4cf113e…`）与 `config.json` 接口 `["eth0"]`；两个 socket 启动；`provision-nm-writer-root`（`cb6215ed…`）→ `rootProvisioned: true`、目录为空 | **返回 result**（`preparationSource` 含 `firewallKernel` nft 规则集…，即 `UNMANAGED`）[日志](evidence/prereqs.log) |

结论：**接管前置是 `review` 返回 `UNMANAGED` 的必要条件**；缺前置时的 `UNSUPPORTED` 与 R303 现象同形，不能据此推断升级缺陷。

## 对照二：R277b 来宾侧排除（前置齐全仍 `UNSUPPORTED`）

- OSGi（Equinox Gogo，端口 5002）：`org.eclipse.kura.api 3.0.0.20261205025427`、`org.eclipse.kura.core.configuration 3.0.0.20261205025427`、`org.eclipse.kura.management.bridge 1.0.0.202612020942`、`org.eclipse.kura.firewall.agent`、`org.eclipse.kura.nm 2.0.0.20261205102111` 全部 Active；`ConfigurationRevisionService` 由 core.configuration 注册、`NetworkWriterStateService` 由 nm 注册，两者都被桥使用 [bundle](evidence/osgi-gogo2.log) · [服务](evidence/osgi-gogo3.log) · [writer](evidence/osgi-writer.log)
- 系统属性：无 `kura.configuration.external.pids`、无 `kura.network.confirmed.provider`/`kura.firewall.provider`，只有三项普通 profile 属性 [属性](evidence/osgi-props2.log)；JVM 以 `@/etc/kura-startup/nm-owner.jvm.args` 启动，`osgi.clean=true`，JVM 持有的 core.configuration / api jar 即当前文件（无 deleted）
- 防火墙持久化属性：两族 pid 的键只有 `open.ports`/`port.forwarding`/`nat` 与 pid 别名，值均为可打印 ASCII；`service.pid` 与 `kura.service.pid` 均等于 pid [键](evidence/fw-keys.log) · [pid](evidence/fw-pids.log)
- Kura 日志（`/var/log/kura.log`）：桥 “Local management bridge connected; configured methods registered”；评审时刻无任何桥/配置错误行 [日志](evidence/kura-log2.log)

## 对照三：在 R277b 上去掉策略差异变量（经正式 REST，事后已还原）

| 步骤 | `review` |
| --- | --- |
| 原策略（双 WAN、`firewall.ipv6.nat` 两 WAN） | `UNSUPPORTED` |
| 清空 `firewall.ipv6.nat`（PUT 200） | `UNSUPPORTED` [日志](evidence/isolate.log) |
| 再把 `y277wan2` 两族置 Disabled（PUT 200，NM 只剩 lan/wan1） | `UNSUPPORTED` [日志](evidence/isolate-step2.log) |
| 用原请求体还原（PUT 200）：两族 MASQUERADE 各 2、三 profile activated | — [还原](evidence/restore.log) |

结论：R277b 被拒**不是**（至少不只是）IPv6 NAT 或第二 WAN 造成。

## 剩余差异与下一步

R277b 与通过的 `yofc-gw-1`（前置齐全）之间仍有三类差异未分离：(1) R277b 的 Core 经历过原位升级（`/opt/eclipse/kura → kura_6.0.0-SNAPSHOT_linux`，`kura.properties` 20:18 重写）与多次 Agent 升级/重启；(2) 场景形态：Kura 所属的三个 `kura-y277*-connection` profile、MTU 1280 的 veth、R277 遗留的 `/var/lib/kura-legacy-firewall/rules/{iptables,ip6tables}`（06:15 旧 Core 写，未再更新）；(3) Agent 的 kura-peer 材料是 R277 首装（`9f54d9e` 期）授权的，R302 升级后未重新授权（`authorize-kura-peer` 被围栏拒绝）。建议下一步：在 `yofc-gw-1` 上按 R297 链完成一次单 WAN 接管（它已满足前置），确认本版发行集的整条链可用；再对 R277b 做“全新首装 Core 的同配置网关”对照，把差异收敛到升级路径或场景形态。

## 现场与披露

- `yofc-gw-1`（R300 四机终验现场之一）本轮被改动：新增 `/etc/kura-startup/nm-owner.jvm.args`（普通 profile `profile-…`，Kura 已按此重启）、安装观察包并配置 `["eth0"]`、writer root 已供给（空）；已停放。R300 的证据已归档不受影响，但该 VM 不再是“纯首装”状态。
- 本轮一条命令因 shell 变量未导入新会话而落到 OrbStack 默认机器 `yofc-wires-r1-20261201`（`orbctl run` 不带 `-m` 自动启动，只执行了只读 `ls`/`grep`），已停回；`exit-codes.tsv` 中有注明。
- R277b 配置已还原到 R302 状态并停放（普通模式，接管未开始）。
