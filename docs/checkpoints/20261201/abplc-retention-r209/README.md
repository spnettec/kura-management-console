# R209 · AB PLC DP 保留配置重装与显式删除

父项 #4 原第 6、7、8 组，关联 #12。本轮验证 DP 卸载、包缺席时 Main 冷启、同包保留重装、依赖保护和显式删除。完整父项仍为 **3/12**。R208 已验收的批量和逐项业务写入、异常标签与热升级沿原件计入。[R208](../abplc-hot-upgrade-r208/README.md)

## 验收结果

独占 Debian 13.7 ARM64 systemd 容器 `59757de80bb5b06c737fc598239e1e08ca4bca9d27090756e1fe6a0081634cea`，Root `1048610:12986741`，无宿主挂载，网络为 none。使用新逻辑 PID `r209-ab-c53c2e3be8` 和 `r209-ab-c53c2e3be8-asset`，实际 EtherNet/IP CIP 对端仅监听该 Root 回环。独立客户端一次写入本轮新夹具数据。产品侧只读取，四个值为 `209000 / 20901 / 209.25 / true`。[现场](scene.log) · [对端种子](start-peer.log) · [实际帧](frames-retained.jsonl)

| 条件 | 结果 |
| --- | --- |
| 正式 DP 初装和原业务 | GWT 上传 R208 正式修复 DP 后，只派发一次具名 Driver 创建及一次 Asset 创建。已装 Driver 为 ACTIVE，WireAsset 为实际消费者。四种已配置标签成功读回。[基线](observe-baseline.log) · [业务回执](browser-baseline-read.json) |
| 正式 GWT 卸载 | 选中版本 `0.0.1.20261203134722`，确认并派发一次。RPC 返回 200，包条目、归档和 Driver 服务消失。原 Driver 和 Asset 各保留一份 CM 配置，快照和配置回执相同。[卸载](browser-uninstall-dp.json) · [原配置](observe-removed.log) |
| 包缺席时 Main 冷启 | 确认 Main PID 清零，再在同 Root 启动。Main 8676→10000，原逻辑 PID 和属性已从持久配置恢复，物理 CM PID 重新分配。DP、Driver 服务仍缺席。Agent 和协议对端保持原进程。[停启](main-cold-restart.log) · [新 Main](main-cold.log) · [缺席状态](observe-cold-absent.log) |
| 保留重装 | 用同一摘要的 DP 从 GWT 重装。Main 仍为 10000，原 CM 实例保持，SCR 注册新 Driver，实际缓存 JAR 摘要配对；原 Asset 读回全部四个值。全程未再派发创建，6 份快照、12 份配置原件逐字节相同。[包](browser-reinstall-dp.json) · [载荷](reinstalled-bundle-sha.txt) · [实读](reinstalled-read.png) |
| 引用保护与显式删除 | 选择仍有引用的 Driver，GWT 提示必须先删 Asset，未发送删除 RPC。随后先后确认 Asset 和 Driver 两个独立具名删除，均获 200/OK 及原终态回执。[拒绝](browser-guard-driver-delete.json) · [Asset 删除](browser-delete-asset.json) · [Driver 删除](browser-delete-driver.json) |
| 删除后冷启 | Main 10000 完全停止后启动至 11418，DP 在位，两份 CM 配置及服务均未复活。四个对端业务值继续可读。原 12 份配置记录和新增 8 份删除记录从关机 Root 冷读一致。[缺席读回](observe-deleted-cold.log) · [浏览器](deleted-cold.png) · [对端](peer-final.log) · [原回执](journal-cold/) |

GWT 创建和删除的四组浏览器号经正式 DriverAsset 命名空间映射成对应 Core 原号。核证程序读取 request、dispatch、intent、complete 的真实数据，验算各摘要绑定与目标作用域。未使用测试代码创建、修改或删除目标服务。[只读核证](verify.py) · [观察器](control/ABObserver.java)

## 制品和停放

沿用来自 yofc-iot `1d0a3d2ca46333fb794498dacdd1fea51d212f75` 的登记制品。DP SHA-256 为 `e67d47fb8a58cc0fec469bd95cd8ecebb6ceb16f5dd3ce8355247c70fe4c1ecc`，内层 JAR SHA-256 为 `2756c4f5f1fe1136a61646f3ec65c6e576865fe26cce5f109558dbc50efa0a9e`。六个基础 Debian 包同 R208 登记输入，Agent 明确使用 native-nonroot-v1，本轮 265 份已装载荷均逐件配对。原正式构建与 46 项测试、6 项跳过沿 R208 证据计入。本轮只重新编译诊断 Bundle，API 来自实际安装。[制品](dp-input.json) · [基础包](control/input-pins.tsv) · [实装载荷](installed-base-payloads.tsv)

诊断 Bundle 首次从宿主复制时保留了宿主 UID，导致 Main 的 writer lease 检查拒绝。记录原状态后修正诊断 JAR 所有者并正式启动，实际 Main、写租约和 9443 通过。两个浏览器前置命令在证书不可用时退出，DP 上传和创建均未派发。停机冷读脚本首次用了 systemd 单元同名目录，改用实际 StateDirectory 后读回，全程保持关机。[启动失败](main-start-refusal.log) · [恢复](main-after-observer-owner-repair.log) · [退出码](exit-codes.tsv)

R209 已正常 poweroff，退出 130、PID 0、无 OOM。R208 保持关机，R190 原进程与 R21 原 boot 保持，无新增 VM。仅清理无消费者的诊断编译副本，目录减少 2292 KiB，清理窗口宿主可用空间增加 2276 KiB。全轮宿主可用空间净减少 829824 KiB，包含新保留容器的安装和证据。原制品、现场、快照及回执保留。[保护身份](protected-after.txt) · [停放状态](parked-state.json) · [清理](cleanup.json)

R208 和 R209 合起来补齐了本轮 AB PLC 具名业务及 DP 生命周期条件。#4 原其余 provider、动态 PID 与健康路径继续核证，历史逐 PID 原件仍缺。物理 PLC 未在本轮接入。现场与正式制品在工作空间 `.management-restart-20261201/abplc-retention-r209/` 和其 R208 制品引用。使用 `python3 verify.py` 和 `shasum -a 256 -c SHA256SUMS` 冷核本目录。
