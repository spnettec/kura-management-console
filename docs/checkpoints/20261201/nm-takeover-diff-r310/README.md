# R310 · 差异核对第一轮：远程开关不是原因；E2E 网关 gw-4 以 R309 等价配置复现 `UNSUPPORTED`；gw-3 因 R308 诊断后 Agent 启动被 Root 证明拒绝

父项 #6（受托接管），关联 #3/#12。承接 R309（R297 原链在发行集全新 VM 上通过）。本轮在未动过的 E2E 网关 `yofc-gw-4` 上复现并核对第一项差异。完整父项仍 **5/12**。

| 步骤（gw-4，全新首装、本版发行集、E2E 登记） | 结果 |
| --- | --- |
| 前置同 R304/R309：普通 profile 参数并重启 Kura、观察包 `0.1.0~r289.017f799-1`（`config.json` 列出全部 Kura 接口）、writer root 供给；VLAN 夹具 `y310trunk` + `r310-lan` | 通过 [日志](evidence/gw4-prep.log) |
| REST：`y310vlan`（VLAN LAN 1310，v4/v6 + DHCP/DNS + `nat.enabled`）+ `y310wan`（VLAN WAN 1311，手工 `198.51.100.1/24`）+ 67/53 开放端口，PUT 200，两 profile activated | `review` → **`UNSUPPORTED`**（与 R309 等价配置）[日志](evidence/gw4-rest.log) |
| `remote.set-enabled {expectedRevision, enabled:false}` → `enabled=false`、`connectionState=DISABLED`（仍 `bound=true`） | `review` 仍 `UNSUPPORTED` [日志](evidence/remote-toggle.log) |
| 重启观察包/writer 两个 socket（观察包重装**未执行**：步骤里的 deb 路径写错，`dpkg -i` 报 cannot access archive） | `UNSUPPORTED` [日志](evidence/companion.log) |

结论：**远程开关不是原因**（关闭后不变）；E2E 安装的网关在配置、观察包、writer root 与 R309 等价时仍被拒（观察包重装这一项本轮未真正执行，待补），差异收敄到安装路径本身（E2E 安装 vs `vm-install.sh` 的 `initialize → authorize-kura-peer → authorize-enrollment-reader → authorize-kura-remote-switch`，以及 Kura 在授权时的停止态）。

## gw-3：R308 诊断的后果（登记）

R308 把诊断桥装上又恢复原桥之后，gw-3 重启时 Agent 的 `ExecStartPre … runtime_setup.py check` 拒绝启动：**`Native agent setup refused: Kura peer authority differs from its original Root proof`**，`kura-management-agent-v2` 进入 auto-restart（计数 16）[日志](evidence/agent-why.log)。这是 fail-closed 的安全行为：Core 侧桥/对等体材料一经变化，Agent 不再启动。gw-3 不再能用于受托测试，需按原迁移路径重建 kura-peer 授权；R308 的“原桥已恢复”不足以恢复场景。

## 下一步

- 决定性对照：用 `vm-install.sh` 的授权步骤补齐一台 E2E 网关（停 Kura/Agent → `authorize-kura-peer` / `authorize-enrollment-reader` 的原迁移路径），或反过来在 R309 同款 VM 上改用 E2E 安装脚本——看评审是否随之翻转；定位后回到受托双 WAN（R277b）。
- gw-3：按原迁移路径修复 Agent 启动，或作为 R308 后果现场保留。

## 现场

gw-4 停放（普通模式，Kura 持有 `y310vlan`/`y310wan`，远程开关已关，前置齐全）；gw-3 停放（Agent 启动失败循环）；gw-1/gw-2/R309/R277b 停放；R21 仍唯一运行 VM。
