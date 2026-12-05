# R309 · R297 原脚本链在本版发行集（v2026.12.0-yofc）的全新 VM 上完整通过：受托接管 → COMMITTED → 受托冷启 REBOUND → DHCP/DNS 报文

父项 #6（受托接管链），关联 #3/#5/#12。R303–R308 在 E2E 安装的网关（gw-1/2/3、R277b）上评审稳态 `UNSUPPORTED`，本轮按用户可选方向 (a) 新建隔离 VM `yofc-nm-replay-r309-20261206`（Root `1048753:257`），把 R297 的控制脚本原样复制、只改场景名，用同一组发行包（Core `a04b2f5`、Networking `729c661`、Agent/observer `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`，SHA-256 与发行清单一致）重放整条链。**结论：发行集的受托接管链本身可用；此前被拒是安装路径/场景差异，不是发行集缺陷。** 完整父项仍 **5/12**。

## 链条结果

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| create / deps / stage / install（`vm-install.sh`） | `== install done ==`，agent 与 Kura active | [install](evidence/install.log) |
| companion-install、lan-fixture（`/etc/kura-startup/nm-owner.jvm.args` 普通 profile、四个 VLAN 夹具）、stock-resolver、upstream、configure-lan、await-model、baseline-history | 首次 baseline-history 撞上 DHCP 事务（R297 已登记的夹具竞态），重跑通过 | [commission](evidence/commission.log) |
| commission（provision writer root → native-fence-probe） | review `UNMANAGED` → prepare PREPARED → publish FENCED（markerPairVerified）→ nativeApply **APPLIED**（163 条规则，120 条替换）→ initialize **COMMITTED**（revision 1） | [日志](evidence/commission.log) |
| handover（native-startup-probe） | seal → prepare → verify OLD_JVM_ASSOCIATED → stop（LAN 监听者 PID 保持）→ publish → start（新 Main 15981→23955，持 writers lease）→ complete STARTUP_VERIFIED → **activate COMMITTED**，ownership `CURRENT_CORE_VERIFIED` | [日志](evidence/handover.log) |
| 未准备的 boot `ba93ccc5…` | 门禁正确拒绝 1 次，无 REBOUND（与 R297 同） | [观察](evidence/unprepared-boot.log) |
| prepare-cold → 真实 boot `07ef1b80…` | 受托恢复 **REBOUND**、`startup refused` 0、四个 y289 连接 activated；DHCP/DNS 报文（租约 + v4/v6 × UDP/TCP DNS → 夹具上游）通过，上游实见 4 条查询 | [冷启](evidence/cold-observe.log) · [报文](evidence/service-packets.log) |

## 与被拒现场的差异（待逐项核对）

| | R309（通过） | gw-1/2/3、R277b（被拒） |
| --- | --- | --- |
| 安装路径 | `vm-install.sh`（initialize → authorize-kura-peer → authorize-enrollment-reader → authorize-kura-remote-switch → 启动）+ `companion-install`（observer 与 agent 同批，`installed.py` 配对核对） | E2E 安装；observer 与 writer root 为事后补装 |
| 远程开关 | disabled（探针断言） | enabled/bound（R300 登记） |
| 夹具 | 四个 VLAN（lan4/vlan/wan/edit），Kura 配置含 WAN + LAN NAT，观察包列出全部接口 | 见 R305–R307 |

## 下一步

在 gw-3（或新建 E2E 安装的 VM）上按 R309 的顺序补做差异项：先关闭/解绑远程开关（经中心或正式 CLI），再按 `companion-install`（含 `installed.py`）重装观察包，复核评审；逐项定位后再回到受托双 WAN（R277b）。

## 现场

`yofc-nm-replay-r309-20261206` 已停放（受托 COMMITTED `11355a00…`，开机后需 `relink-boot.sh` + `resolver-fixture.sh`）；R21 仍唯一运行 VM。
