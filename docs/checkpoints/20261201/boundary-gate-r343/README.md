# R343 · 边界门禁：Kura 不依赖 Agent 与管理台独立安装、运行、冷启动，网络配置生效；Agent 可以后装

用户核定的边界（2026-12-06）：**Kura 必须能独立安装运行，不依赖 Agent 和管理控制台；管理控制台与 Agent 不能依赖 Kura 是先装还是后装。** 本轮只测发行标签 `v2026.12.0-yofc` 的包（Core `a04b2f5`、Networking `729c661`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`、Agent `b3dc4b7`），不含任何未发布改动。完整父项仍 **6/12**；本文件不改变状态。

## 结果

| 边界条件 | 结果 | 证据 |
| --- | --- | --- |
| 包级依赖：五个 Kura 包是否依赖 Agent | **不依赖**。Core 的 Depends/Pre-Depends 里没有 `kura-management-agent`；Networking/GWT/Deployment/Wires 只依赖 kura-core 及其能力包；五个包的 Depends/Pre-Depends/Recommends/Suggests 中对 Agent 的引用数为 0 | [包关系](evidence/gw16-standalone-then-agent-standalone-install.log) |
| **Kura 独立安装**（`yofc-gw-16`，只装五个包，不装 Agent、观察包、管理台） | 安装成功、audit 空；`systemctl start kura` 后 active，HTTPS 302，生成 `snapshot_0.xml` | [日志](evidence/gw16-standalone-then-agent-standalone-install.log) |
| **独立 Kura 上网络配置生效**（产品 REST 提交双 WAN + DHCP/DNS LAN） | PUT 200；5 个 profile activated；kura-dhcp、named active；53 端口两族监听；NAT 4 条、67 端口开放；读回与提交一致 | [配置](evidence/gw16-standalone-then-agent-configure-lan.log) · [生效](evidence/gw16-standalone-then-agent-configured-effect.log) |
| **独立 Kura 冷启动**（`yofc-gw-17`，真实 reboot，无 Agent） | Kura 自己起来（`Result=success`、HTTPS 302，Agent 单元不存在）；链路重建后 5 个 profile 以原配置重新激活、DHCP active、NAT 4、67 开放；named 在链路回来后约 1–2 分钟重新监听 53（两族） | [冷启动](evidence/gw17-standalone-cold-boot-cold-boot.log) · [重建后](evidence/gw17-standalone-cold-boot-cold-effect-settled.log) · [DNS 与日志](evidence/gw17-standalone-cold-boot-dns-and-errors.txt) · [终态](evidence/gw17-standalone-cold-boot-final-state.log) |
| **Agent 后装**（在已独立运行并配好网络的 Kura 上，按发行链自己的步骤：`initialize` → `authorize-kura-peer` → `authorize-enrollment-reader` → `authorize-kura-remote-switch` → 启用单元） | 全部 rc=0；Agent active；`agent.status` → `agentAvailable: true, kuraAvailable: true`；Kura 以新的 Main 继续运行、HTTPS 302、audit 空；网络配置原样保持（5 profile、DHCP/DNS、NAT 4）；没有产生归属标记（仍是普通模式）；Agent 安装后 Kura 日志无 error/warn | [日志](evidence/gw16-standalone-then-agent-agent-later.log) · [之后生效状态](evidence/gw16-standalone-then-agent-after-agent-effect.log) |
| **Agent 先装** | 既有证据：发行链固定 Agent 先于 Core，R300 四机终验 12 步 12 OK、4/4 online + kuraAvailable | [R300](release-tag-r300/README.md) |
| **管理台先后** | 既有证据、本轮未重跑：中心先于网关——R300/R37（中心起来后网关再注册）；网关侧 Agent 不依赖中心在线——本轮 `remote.status` 为 `enabled: false / UNBOUND / canControl: true`，R159/R167/R172 的端点维护与 R237 的旧中心接入 | [R237](protocol-agent-first-r237/README.md) · [R159](gateway-bind-r159/README.md) |

## 观察与登记（不是边界违反）

- 独立冷启动后，named 先于 LAN 设备拿到地址启动，链路重建后约 1–2 分钟才重新监听 53；期间 DHCP 已可用。R297 的受托场景是约 10 秒。记为普通模式独立冷启动的 DNS 恢复时延，供 #6 核定。
- 独立冷启动的 Kura 日志有 9 条 `Unable to apply configuration to the device lo/eth0/y289*` ERROR（上联口、回环与当时尚不存在的夹具设备）。未与装了 Agent 的机器对比，不下结论。
- Agent 的 `remote.status` 在未绑定中心时 `enabled: false`，符合“远程开关只控制到中心的通道”。

## 同时撤回的改动

本轮曾按 R338 的建议把值校验下沉到 Core 写路径（Core 的扩展接口 + 写入钩子 + 通用 REST 的 400 映射）。用户判定：都走 Core，Core 损坏时网络层就无法控制——**该方向撤回**，Core 恢复为发行标签原样（`a04b2f533a`，零差异）。补丁只作记录：[parked](evidence/parked-core-write-validator.patch)。R338 改为在 Networking 自己的生效路径上守（见 R344）。

## 现场

两台 VM 用后删除，只留 R21（[gw-16](evidence/gw16-standalone-then-agent-vm-inventory.log) · [gw-17](evidence/gw17-standalone-cold-boot-vm-inventory.log)）。退出码非 0 的三项都是夹具：两次脚本路径/管道写法的返工保留为 stale；`standalone-effect` 在 LAN 夹具建立之前读（无 `root`/`machine.sha256`）；`agent-later` 末尾的日志筛选无匹配。
