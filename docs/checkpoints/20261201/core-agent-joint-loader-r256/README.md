# R255–R256 · 已授权网关跨 loader SHA 联合维护

父项 #3、#4、#12。已授权、未登记中心凭据的正式 ARM64 网关跨两个 loader 摘要换版通过。保留原初始化、本机对等、材料和远程开关授权。完整父项 **3/12**（#2、#10、#11）。

## 正式入口与配对

Agent 本地 `79b55e6` 增加 `prepare-installed-core-loader-update`。从经核对的后继包提取 Root 控制器，使用原初始化号登记两份归档、新旧 loader 摘要、Core 权限及原状态。保持同一 Java bridge 和 Main 单元。持久 Agent mask 随原意图停放，包钩子只有在原 Root 和 Linux boot 的 Core 正式续配证据、四个实际 maintainer 摘要与新 loader 相符后，才接受后继 Agent。沿用正式 source-pair 历史发布，旧授权原件不被替换。 [维护说明](../../../../../kura-management-agent/docs/native-source-maintenance-v1.md)

| 正式制品 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| Core 前继 | `6.0.0+api2~git20261203204759.195823b-1` | `18d131189976f610f29060c4f5e7b95be3752a45c7e0752f1d2b263a44b7f633` |
| Core 跨摘要后继 | `6.0.0+api2~git20261203212718.fda2db7-1` | `4b143b5651e12e449baa7613bf704a72a5616804a0a57c65fadd1e77cf567cfc` |
| Agent 前继 | `0.1.0~r248.fe43055-1` | `870aa1f5907cfb06d2339d3baf3d1d8cc2a0122ae99ab9be7446372c0d1a61e4` |
| R255 Agent | `0.1.0~r255.79b55e6-1` | `417c7092a4f377180c5081c66118bfec318fae30d818fa332f8f680a6aa315ad` |
| R256 Agent | `0.1.0~r256.5fb52a0-1` | `b7ce0199ef6238e730ce047b52810530bc823fc545c5aeab0680b355f0b606c4` |

Core 后继采用已登记的 R253 跨摘要制品。现行保留原摘要的 Core 候选及其 [R254](../core-agent-loader-transition-r254/README.md) 验收仍有效。Agent 用 `native-nonroot-v1` 正式打包，两代 Debian 顺序真实比较通过。编译输入与原登记的 Rust 1.95 ARM64 ELF 相匹配，沿用校验后的正式 ELF 与原 Java bridge。Core loader 从 `547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033` 变更为 `935e56987e9104e56a9a0476729147f2c22ce89da2f6a7e3053e01c6b4a8b0fa`。 [制品](agent-package.json) · [原配对](original-pins.tsv) · [真实归档](stage-reviewed-release.log)

## R255 原失败及修复

R255 的安装输入复制保留宿主 UID/GID，首次准备被 Root 文件校验拒绝。仅更正本现场的试验归档归属后完成原正式准备 `ef60c3c4-6dca-466d-81a0-b4c1a6427e34`。错误 Core 归档摘要被拒，Agent 先于 Core 的实际 dpkg 退出 1，均保持原意图且无 admitted 回执。Core 同 Root 冷续配后，再次解包 Agent 时远程开关授权检查仍以旧 loader 摘要核对新 Core，正式 prerm 和 preinst 均拒绝。R255 的原号、mask、原 15 份 Agent 原件和两份快照保留，旧 Agent 与后继 Core 保持 installed，原 UNKNOWN 现场停止并冷读。 [准备与错误摘要](r255-paired-authority-prepared.log) · [顺序拒绝](r255-agent-before-core-refused.log) · [授权检查失败](r255-agent-unpack.log) · [原 UNKNOWN 冷读](final-signed-root.log)

Agent `5fb52a0` 修复远程开关的稳定权限在双代维护窗口内如何核对 Core。只有原意图与签名 Core 完成证明配对时，才使用后继 loader 审查实际权限。原授权范围和环境保持一致。ARM64 共 110 项回归通过，覆盖旧入口、材料、远程开关和新签名绑定回归。 [回归摘要](native-source-regressions.log)

## R256 正式换版、冷续配和业务

新 Debian 13.7 ARM64 隔离容器 `d6d600ffcbda5506a05390158aef9dbe3c473f0341eafb2cb86ce0b530e596c3`，Root `1048735:13265347`，独立 cgroup、网络 none、无挂载。旧配对在本 Root 创建原配置和授权。联合维护原号 `5d17f7d2-e4d3-431c-b69c-a4c43ddb4a14`，Core 子维护原号 `1dad9e64-b886-4410-8146-f92b8d682bc1`。 [现场](scene-create.log) · [原配置](original-position-data.log)

1. 正式准备返回 UNKNOWN。Core 解包退出 0 后，两端 Main 为 0，原 Agent mask 保持。经 systemd 正常关机，离线核对原意图、原快照、Core fence 和 capture。新 PID 1 的 Root、machine-id 和实际 Linux boot 与原一致。Core 正式续配退出 0，四份签名的 capture、READY、broker 恢复与 configured 匹配，此后 Agent 仍在维护 mask 下。 [冷读原件](unpacked-cold-proof.log) · [新 PID 1](cold-pid1.log) · [Core 正式续配](core-cold-configure.log)
2. 首次 Agent 解包遇到冷启时重新打开的两个材料 socket，dpkg 退出 1，原意图无 admitted。核对原 Root 后显式停妥并排空 socket，再以原归档及原号正式解包和续配，均退出 0，dpkg audit 为空。原号两次只读返回 APPLIED，原三份 intent、admitted、result 冷读匹配，正式包维护结束时两端仍停，mask 已撤。 [首次真实拒绝](agent-unpack.log) · [排空](material-sockets-drained.log) · [Agent 续配](agent-configure.log)
3. 显式先启 Agent 再启 Core。首个即时观察早于 UDS 建立，随后在同一 Agent 1808 继续观察。真实 UDS 报 `agentAvailable=true`、`kuraAvailable=true`，Agent 自动重启数 0、NNP 1、能力集 0。合法 Main 2205 运行于 kurad、NNP 1、CapEff `0x400`、FD 9 实际持写租约，恢复页 HTTPS 200。原初始化及三项授权均为 READY，远程管理仍 OFF。实际 Position provider 从原快照恢复与独立 gpsd TPV 一致的新定位 (50.3875, -121.045833333)。269 件实装载荷、原数据目录 inode 和 17 个原件可核。 [实际启动](final-live-after-ready.log) · [基础包 265 件](installed-payloads.tsv)
4. 正常关机后终态离线复核。四件 Core 签名及联合维护三份原回执摘要保持。R190、R21、R229、R252、R253、R254 及 R255 原身份保持，新增测试 VM 为 0。清理六个可重建阶段，目录减少 68480 KiB，宿主同期实际可用空间增加 68816 KiB。保留两轮正式包、全部原日志、原容器与签名记录。 [停机核证](cold-final-proof.log) · [签名](final-signed-root.log) · [清理](cleanup.json)

本次通过的是已具有本机及材料授权且远程 OFF 的网关。已登记远程凭据、已有业务账本和真实 Linux 跨 boot 的联合换版继续按原矩阵核证。现场及正式产物保留于工作空间 `.management-restart-20261201/core-agent-joint-loader-r255/` 与 `.management-restart-20261201/core-agent-joint-loader-r256/`。使用 `python3 verify.py` 与 `shasum -a 256 -c SHA256SUMS` 本地复核。
