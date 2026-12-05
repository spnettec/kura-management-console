# R296 · Artemis 包的现代生命周期：实装 + 双向 TLS MQTT、直接 purge、包缺席冷启、保留重装

父项 #3（最小权限与完整发行），关联 #4/#12。补齐 R270/R271 之后仍缺的 Artemis 格子：以**当前候选**（Core `a04b2f5`、Networking `9ef768b`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`）加 **kura-artemis `29af8b9`（HEAD，正式包 `fadae337…`）** 在新 OrbStack 来宾 `yofc-artemis-retention-r296-20261205`（[id](evidence/id.txt)，Root `1048751:257`）首装，业务层用正式 REST 配置 `org.eclipse.kura.broker.artemis.xml.BrokerInstance`，在回环 `127.0.0.1:28983` 起双向 TLS 的 MQTT 接收器。[pins](evidence/control/input-pins.tsv)

## 结果

| 阶段 | 结果 | 证据 |
| --- | --- | --- |
| 首装 | 七包按 Agent → Core → Networking/GWT/Deployment/Wires/Artemis 顺序 `apt-get install ./deb`，载荷 JAR 与包逐一相同（10 文件），Agent 初始化、合法 Main 持写租约、Recovery HTTPS 200 | [安装](evidence/install.log) · [Main](evidence/installed-main.log) · [载荷](evidence/installed-payload.log) |
| 业务层 | 正式 REST 更新 BrokerInstance（`takeSnapshot`）；无客户端证书与错误应用口令均被拒；QoS 1 RETAIN 发布被确认，订阅读回同一载荷 | [REST](evidence/material/seed.http.jsonl) · [MQTT](evidence/seed-mqtt.log) |
| 直接 purge | 已装态 `dpkg --purge kura-artemis`（Core 运行中）→ 审计干净、`siblings/artemis` 消失；重启后 REST 无配置、无 MQTT 监听，Main 合法 | [purge](evidence/purge-direct.log) · [缺失](evidence/broker-absent.log) · [MQTT 缺失](evidence/mqtt-absent.log) |
| 包缺席冷启 | 真实 PID 1 冷启后包仍缺席、Main 合法、无监听 | [冷启](evidence/cold-absent-check.log) · [MQTT 缺失](evidence/mqtt-absent-cold.log) |
| 保留重装 | 原包 `apt-get install ./artemis.deb` → 10 文件逐一相同、重启后 REST 读回原配置（`configMatches=true`）、MQTT 监听回来、服务端叶子证书与 seed 相同、同一 retained 载荷再次读回；四份快照前后逐字节相同 | [重装](evidence/reinstalled-payload.log) · [REST](evidence/material/restored.facts.json) · [MQTT](evidence/mqtt-restored.log) · [材料](evidence/final-material.log) · [快照](evidence/snapshots-reinstalled.log) |

## 夹具记录

- 沿用 R40 教训：`/etc/kura` 为 `0700 root:root`，kurad Main 无法读取其下的测试 PKCS12（首个接收器加载失败，[记录](evidence/seed-mqtt-first-run-store-unreadable.log)）；把同一份存储复制到 `/usr/local/share/yofc-r296-artemis`（`root:kurad 0750/0640`），经 REST 以新请求只修正路径（[修复](evidence/store-path-repair.log)、[REST](evidence/repair-broker-rest.log)）。原路径、原失败证据与权限保留。
- 其余失败重跑：`installed-main` 首次在租约获取前探测（20 s 后通过）；`material` 步骤首轮把本地 `__pycache__` 当文件推送（清理后通过）。终态取证另起了一次 boot，探测过早不作证据（[文件](evidence/final-state-premature-probe-not-evidence.log)），终态以上表“保留重装”行为准。
- 所有正式步骤退出码 0（[退出码](evidence/exit-codes.tsv)）。VM 已停放，R21 仍唯一运行 VM；本轮新增一台 3G VM 磁盘。完整父项仍 **4/12**。
