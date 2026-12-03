# R254 · 既有网关的 Core 升级与稳定 loader 配对

父项 #3、#4、#12。核证已授权网关的换版路径。当前候选保留原 Agent loader 配对，同时保留 R253 修复的 Position 未配置启动门禁。完整父项 **3/12**（#2、#10、#11）。

## 跨摘要实际拒绝

在新 Debian 13.7 ARM64 容器先正式安装 R248 Agent、R249 Core 和四个组件，完成原应用配置及本地授权。R253 新摘要的 Agent 候选经 SHA-256、Debian 升序和实际架构核对。对已安装的 Core 原位使用现有联合材料授权源维护入口，停妥两端进程和材料 sockets 后预检退出 1，明确拒绝不同 loader SHA 的组合。未安装 Core 的更新入口也拒绝已授权现场。直接执行原生 Agent 解包，旧 prerm 和新 preinst 分别拒绝，dpkg 退出 1。两包仍为原版本、dpkg audit 为空，17 个原件字节保持。 [现场](scene-create.log) · [正式发布件输入](next-installed-archive-pins.log) · [正式预检拒绝](native-changed-loader-refused.log) · [实际 dpkg 拒绝](native-agent-raw-refusal.log)

## 修正及发行输入

Core 提交 `78cd3f2553119f32bd9bad05e2e34db042438121` 将 Debian 准入前移到配置生成层。在已登记的 loader 处理顺序和同名 JAR 去重之前，只提供可加载的 sibling 目录；最终落盘采用实际安装路径，临时目录不会进入 Equinox 配置。固定 loader 字节和 SHA-256 `547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033`。JDK 21、Maven 3.10.2 三段正式构建退出 0。Debian ARM64 的 launcher、适配器、所有权和 postinst 80 项回归通过。回归覆盖暂缓包的同名 JAR 不遮蔽正常候选，也覆盖状态变化时保留前一份完整配置。 [构建](build-summary.log) · [80 项 ARM64 回归](arm64-launcher.log)

| 正式制品 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| R249 Core 前继 | `6.0.0+api2~git20261203204759.195823b-1` | `18d131189976f610f29060c4f5e7b95be3752a45c7e0752f1d2b263a44b7f633` |
| R254 Core 后继 | `6.0.0+api2~git20261203213932.78cd3f2-1` | `6ce9d054d037900e24975d059bdbf863f01b5d862dc0f09fb726196c468ce26f` |
| 原 Agent ARM64，`native-nonroot-v1` | `0.1.0~r248.fe43055-1` | `870aa1f5907cfb06d2339d3baf3d1d8cc2a0122ae99ab9be7446372c0d1a61e4` |
| Position | `2.0.0+api2~git20261203211353.9a6c0ea-1` | `5c4278c9310363868c26135b807f8b04210b8774bec657eaf38f3902e76d7e17` |

## 正式同 Root 换版

独占现场容器 `50adef86ab45d6016dd58edb19305c2f4769ecd7348b09a43c089adf73f2f381`，Root `1048735:13247178`，网络 none、独立 cgroup、无挂载。原授权和快照在本现场生成。拒绝验证后恢复旧配对正常运行，再提交 Core 升版。 [输入及 18 仓](input-pins.tsv) · [Git lineage](lineage.tsv)

1. 正式 Core 解包完成，Main 停止。Agent 5256 保持 InvocationID，实际 UDS 返回 `agentAvailable=true`、`kuraAvailable=false`。两份原快照移入 Core 原围栏暂存树，原签名维护记录、capture 和快照摘要在停机时可独立读回。主操作在解包检查末尾因观察器仍读逻辑快照旧路径而退出 1；按实际暂存路径恢复只读核证，未重复解包。 [首次解包命令](native-core-unpack.log) · [原围栏](native-unpacked-preserved.log) · [停机冷读](cold-unpacked-evidence.log)
2. 同 Root 启动新 PID 1，旧 Agent 包自动启动且零重启，Main 仍为 0。使用原围栏正式续配 Core 退出 0，dpkg audit 为空。就地校验原维护号 `d6601a06-ba41-41e3-ac2b-acdc0ca22b1e` 的 READY、broker 恢复和 configured 三份 HMAC 回执，均匹配实际 postinst。新 PID 1 后的 Agent 358 在续配及随后操作期间保持原 InvocationID。 [同 Root](cold-root-identity.log) · [正式续配](native-core-configure.log) · [签名核证](signed-configure.log)
3. 在后继 Core 上使用同一正式 Position 包解包。合法 Main 和原 Agent 可用，实际 OSGi 无 Position 服务，四个其他组件仍在启动清单。正式配妥 Position 后恢复原配置，并从真实 gpsd 读取新定位。独立客户端 TPV 与 Main 的 `47.3875, -121.045833333` 一致。读取载荷阶段首次使用错误归档名退出 1，原 Main 和配置保留，纠正路径后只读核对全部四个 Position JAR、265 份基础包载荷、17 个原件及原数据目录 inode。Main 实际持写租约，NNP 1，CapEff `0x400`，恢复页 HTTPS 200。 [未配置期](position-negative-start.log) · [实际 TPV](successor-gpsd.log) · [已配置后回读](final-position-observe.log) · [基础包载荷](installed-payloads.tsv)
4. 正常 poweroff，停机冷读七包、两份原快照、15 份 Agent 原件与三份 Core 签名回执。R190、R21、R229、R252、R253 原身份保持，新增测试 VM 为 0。 [停机原件](cold-installed-evidence.log) · [Core 原回执冷读](signed-stopped.log) · [保护回执](protected-after.log)

清理 78 个可重建阶段，目录减少 2021748 KiB，宿主同期实际可用空间增加 827104 KiB。原正式包、容器和全部证据保留。 [清理](cleanup.json)

本轮核证保留 loader 摘要的已装网关实际升级。R253 的跨摘要联合维护缺口继续留在原发行矩阵。相关源码、正式包、原容器和全部日志位于 `.management-restart-20261201/core-agent-loader-transition-r254/`。复核本目录运行 `python3 verify.py` 与 `shasum -a 256 -c SHA256SUMS`。
