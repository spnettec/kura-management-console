# R100 Parallels 持久有线配置的 NetworkManager 预览

2026-12-02，补父项 #3、#6、#12。完整闭环 **3/12**。

| 实装项目 | 身份 |
| --- | --- |
| 隔离现场 | Ubuntu 26.04.1 LTS ARM64，Parallels `c8a5b074-54e7-4c21-aac8-d67f61d27198`，2 GiB，现场根 `/srv/yofc-r100`，系统 Root `2050:2` |
| VM 来源 | R37 测试 VM `b4ab518d-9b17-4e1b-84ee-8a0683ccfe0b` 的关机快照 `e9802f1a-7226-45f6-8b26-292640a5a1c4`。在新克隆完全关机时建立并还原其专用快照 `1f6b28fe-90f8-4070-9c43-bb7a416b7cd8`，原 VM 前后保持停机及同一快照 |
| 正式制品 | Agent 源码 `39b6c300d440a501a2881063e05ded0018da202b`，`native-nonroot-v1` ARM64。配套 `kura-management-nm-observer` 依赖相同 Debian 版本 `0.1.0~r99.1.39b6c30-1`。沿用 R99 登记制品，宿主与来宾分别核对摘要，实际运行 ELF 与登记摘要一致 |
| NetworkManager | 实装 `1.54.3-2ubuntu3.2`，D-Bus `1.54.3`。新 host-only virtio Ethernet `enp0s6` 使用原持久配置 UUID `d74de887-12cf-463b-8965-d54bd3af1b69`。原 SSH 网卡 `enp0s5` 保持在 broker 范围外 |

[克隆和关机还原](parallels-clone-after-restore.json) · [原 VM 前值](parallels-source-before.json) · [复核](parallels-source-final.json) · [来源提交](lineage.tsv) · [两个 DEB 的 SHA-256](packages.sha256) · [实装包](installed-cold.txt) · [正在运行的 ELF、UID 和能力](installed-cold-runtime.txt)

## 实装结果

- 实际 D-Bus 读到 `DeviceType=1`、`Flags=0`、`Unsaved=false` 和独立的持久配置版本、设备应用版本。通过正式 Agent 本机 socket 提议从 `192.0.2.10/24` 改为 `192.0.2.20/24`，两次返回相同候选摘要。预览前后，活动地址、路由、进程、两份配置载荷摘要和 D-Bus 应用版本逐字相等。越权接口返回 `FORBIDDEN`，`network.nm.prepare` 返回 `UNSUPPORTED`。 [Agent 实际响应](live-before.json) · [系统前值](native-before.txt) · [系统后值](native-after.txt)
- 用 `nmcli connection modify` 仅修改这次测试的已存路由 metric，未对设备重新应用。实际已存摘要改变，设备应用版本和摘要保持，使用修改前真实来源摘要的预览得到 `CONFLICT`。还原原 metric 后恢复原来源及原候选摘要。 [已存修改](live-stored-change.json) · [同源还原](live-restored.json) · [实际变更后的系统值](native-stored-change.txt) · [预览后](native-stored-after-preview.txt)
- 冷启时 Agent 由 PID 1 自动启动，远程通道保持 OFF。系统最先给副网卡提供外部 DHCP 状态，NetworkManager 记录为 `Flags=15`、`Unsaved=true` 的临时连接，预览返回 `UNSUPPORTED`。用 `nmcli connection up uuid … ifname enp0s6` 激活同一持久配置，副网卡恢复 `192.0.2.10/24`，主网卡路由保持。预览再次成功，原 Root、机器 ID SHA-256、SSH 指纹和配置 UUID 连续，boot ID 与 D-Bus ID 更新，前一 boot 的真实来源摘要得到 `CONFLICT`。 [冷启时外部状态](cold-external-network.log) · [实际拒绝](live-cold-external.json) · [正式激活](cold-resume.log) · [冷启实测](live-cold.json) · [身份前值](identity-before.txt) · [身份后值](cold-identity.txt) · [冷启预览前](native-cold-before.txt) · [冷启预览后](native-cold-after.txt)

首次准备因 Parallels 显示 `type=host` 而未读到副网卡 MAC，校正后按同一 VM 的实际 MAC 核验。首次现场比较假定存在 `/etc/NetworkManager/system-connections` 原件，实际 Ubuntu 将该配置持久化至 `/etc/netplan/90-NM-<UUID>.yaml`，并为 NetworkManager 生成 `/run` keyfile。已按实际两份文件重新采集并比较，测试路由和激活均由 NetworkManager 管理。冷启首次尝试的临时配置记录也保留。 [MAC 查找](bootstrap-first.txt) · [持久化路径](profile-first.txt) · [首次冷启](cold-first.log) · [命令退出码](exit-codes.tsv) · [探针](probe.py)

R100 已完全停机并保留。原 R37 与其他 Parallels VM 的运行状态、R21 OrbStack VM 和 R35 三容器身份均通过前后核对。工作区删除量 0 B，宿主 `df -h` 可用量从约 187 GiB 到 186 GiB。此次为本机离线验收，未登记中心。 [停放回读](parked.txt) · [宿主空间](host-resources.txt)

接下来通过正式窄委托接通已核验的 NetworkManager 来源与原事务协调器，核证授权写入、确认和回滚，再用实际未决事务复验 R017 停机拒绝。真实 NM/cloud-init/物理硬件交接继续按原台账延期。
