# R252 · Position 正式换版、保留重装及冷启门禁

父项 #3、#4、#12。用当前 Core、Agent 和四组件配对补 Position 的正式换版与实际 GPSD 恢复。2026-11-25 旧现场的原始文件缺失，保留当时的台账结论和证据缺口。R62 的 API2 接线结果沿用其原件。完整父项 **3/12**，通过 #2、#10、#11。

## 发行输入

| 制品 | Git 提交或版本 | SHA-256 |
| --- | --- | --- |
| 正式 ARM64 Core | `195823bc22` | `18d131189976f610f29060c4f5e7b95be3752a45c7e0752f1d2b263a44b7f633` |
| 正式 ARM64 Agent，`native-nonroot-v1` | `fe4305512b` | `870aa1f5907cfb06d2339d3baf3d1d8cc2a0122ae99ab9be7446372c0d1a61e4` |
| R50 Position 原包 | `2.0.0+api2~git20261201190858.9a6c0ea-1` | `8b101af9c8aace4f5aa3ff09e47cc445440fc49372df90deb85b5cdfbc8a57f4` |
| R252 Position 后继包 | `2.0.0+api2~git20261203211353.9a6c0ea-1` | `5c4278c9310363868c26135b807f8b04210b8774bec657eaf38f3902e76d7e17` |

18 个子仓均在 `heyoulin-kura`。两代 Position 均源于 `9a6c0ea2f87c9af7cdb461620d648d9185d761ce`，后继按当前 Core API2 缓存重编。正式 JDK 21、Maven 3.10.2 执行完整 `clean install` 退出 0，Linux Position 74 项和 REST Position 8 项均通过。专用 Maven 缓存从已登记的 Core 缓存复制，离线构建因缺少 JUnit BOM 退出 1。补齐构建依赖后正式重建通过。两个包用实际 dpkg 作升序比较，各自四个 JAR 核对到发行载荷。后继 SPI 的 `comm` 和 `position` 均声明 `[2.0,3.0)`。GPSD4Java JAR 摘要与 R62 一致。正式 Kura Main 从新版本 Bundle 实际取得 GPSD provider，类摘要与已装 JAR 相符。[18 仓](lineage.tsv) · [基础包](base-pins.tsv) · [构建](build-summary.log) · [版本和载荷](position-package-pair-fixed.log)

## 实装、冷续配及业务

新隔离容器 Debian 13.7 ARM64，Root `1048735:13239157`，容器 `5601ad6fac203d5df11da1df1ab8ad0e246c1294e992e6ab6ba270b817f54409`。网络为 none，独立 cgroup，无宿主挂载。先装 Agent 后装 Core，用正式安装入口核验六基础包。定位数据由伪终端输送 NMEA，独立 gpsd 3.25 在回环监听，另一个客户端取得实际 TPV。仅在新 Root 内按 Core ConfigurationService 正式保存一次 Position 配置。三次产品读取返回独立 TPV 对应的纬经度及带 .250 秒的 UTC；独立客户端与产品采样时刻分别保留。[现场](scene-create.log) · [原定位](old-position.log) · [GPSD 原 TPV](gpsd-initial.log)

1. 停止 Main，Agent 保持原进程。正式解包后继退出 0，dpkg 为 `unpacked`，原登记和两份快照保持。正常关机后冷读原容器，快照摘要与原件匹配。同一 Root 启动新 PID 1，宿主 Linux boot ID 保持。[解包](position-unpack.log) · [停机原件](cold-read-unpacked.log)
2. **发现启动门禁缺口。** 新 PID 1 自启产生 Main 673，dpkg 仍为 `unpacked`。Main 实际加载后继 Position Bundle 并返回新的定位。原因是原 sibling 登记保留，Core 启动生成器按该登记和磁盘 JAR 组装 Bundle 清单，未查询 Position 的 Debian 配置状态。首次续配脚本在 Main PID 预检退出 1，dpkg 尚未执行。随后按正式入口停 Main，Agent 668 保持原 InvocationID。在同 Root 执行 `dpkg --configure kura-position` 退出 0，dpkg audit 为空，合法 Main 恢复定位。门禁问题继续待修，已通过的续配和定位据实记账。[dpkg 与 Main 状态](position-configure-cold-state.log) · [过早加载的实际服务](unpacked-live-position.log) · [正式续配](position-configure-controlled.log) · [后继合法 Main](successor-main.log)
3. 正式 remove 进入 config-files。包缺席时重启合法 Main，定位服务和 Position Bundle 缺席，原快照保持。独立 purge 退出 0，正式重装同 SHA 后继包，不重写配置，合法 Main 从原数据恢复第三组定位。暂停 NMEA 输入时 gpsd 进程继续运行，Position 按原 6 秒配置失锁。Agent 668 和 InvocationID 全程保持，自动重启数 0。[包缺席](absent-position.log) · [独立 purge](position-purge.log) · [保留重装](position-reinstall.log) · [恢复定位](retained-position.log) · [失锁](expired-position.log)

六基础包 265 件实装载荷和 Position 四件 JAR 逐件比对。Main 为 UID 993，NNP 1，CapEff `0x400`，实际 FD 9 持有写租约，Recovery HTTPS 200。原数据目录、快照目录 inode 和两份快照 bytes 保持，最终正常停放后再次冷读匹配。R190、R21、R229 原身份保持，新增测试 VM 0。首次观察器选到未加载的 Asset 类，在配置派发前退出；改用已加载的 ConfigurationService 后执行一次。一次版本观察命令的格式参数被 shell 展开，另一次因来宾没有 sudo 退出 127，均已改正观察器并留退出码。独占可重建阶段清理共减少 618744 KiB，宿主可用空间同期增加 89488 KiB。正式制品、原容器及记录保留。[实装 265 件](installed-payloads.tsv) · [退出码](exit-codes.tsv) · [冷读终态](final-cold-check.log) · [保护回执](post-protected.log) · [清理](cleanup.json)

## 复核与待验

在本目录运行 `python3 verify.py` 以及 `shasum -a 256 -c SHA256SUMS`。原包、后继正式制品、诊断脚本和未删原日志保留于工作空间 `.management-restart-20261201/position-native-r252/` 及 [基础包固定清单](base-pins.tsv) 所列位置。下一次修复按实际 Debian 状态约束原生 launcher 加载 sibling，复验解包后冷启和配妥后的业务恢复。其余 provider 模式、真正 Linux 跨 boot、完整组件矩阵及四网关终验按原台账推进。
