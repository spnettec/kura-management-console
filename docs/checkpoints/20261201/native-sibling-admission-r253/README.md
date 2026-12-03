# R253 · 原生启动推迟未配置的 sibling

父项 #3、#4、#12。修复 [R252](../position-native-r252/README.md) 实测的 Position 在 dpkg 仍为 `unpacked` 时提前加载。完整父项 **3/12**，通过 #2、#10、#11。

## 修复及正式配对

Core `fda2db7580844da61bf70ebdf22e6e784b27f997` 从原生 dpkg 数据库读取包名、状态和版本。在生成启动清单时推迟对应未配置包的 sibling，已配妥的组件继续参与正常顺序和去重。发布配置时复核读到的状态和版本，若生成期间有变更则保留前一份完整配置。正式包命名下 `kura-firewall-only` 对应 `firewall`。测试覆盖已登记和未登记的未配置 sibling、同名 JAR 的有效替代与无原生 Core 包记录的解包运行集。ARM64 同一场地 80 项回归通过。[ARM64 回归](arm64-launcher-umask.log)

| 正式制品 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| Core ARM64 | `6.0.0+api2~git20261203212718.fda2db7-1` | `4b143b5651e12e449baa7613bf704a72a5616804a0a57c65fadd1e77cf567cfc` |
| Agent ARM64，`native-nonroot-v1` | `0.1.0~r253.fe43055-1` | `1cabf76364a88c756c716e56d1899d41bee88bd2b3f621fb634a2900ef220814` |
| NetworkManager observer 发行伴随包 | `0.1.0~r253.fe43055-1` | `96bc2d3203ed31f0565d314fa1d0e72945ea157e6bfbe5dc6f58b9e799fe60c2` |
| Position 后继 | `2.0.0+api2~git20261203211353.9a6c0ea-1` | `5c4278c9310363868c26135b807f8b04210b8774bec657eaf38f3902e76d7e17` |

JDK 21、Maven 3.10.2 从独立 Git 工作树构建公共支持、Core reactor 和 ARM64 distribution，三段退出 0。新版 loader 的 SHA-256 为 `935e56987e9104e56a9a0476729147f2c22ce89da2f6a7e3053e01c6b4a8b0fa`。Agent 沿用 `fe4305512b35ba1c4f3c9be98e331f5a254e9bf3` 的正式 Rust 1.95 ARM64 ELF，重新核验同版源码及已登记的协议归档，在 ARM64 上用正式入口与新 loader 绑定出包。Core、Agent 和 Position 的 Debian 顺序已比较。已装 loader、Agent bridge 及六基础包 265 件、Position 四件全部与发行输入匹配。Observer 本轮核对正式出品，现场沿用已核验的其他四个组件。 [配对](installed-pair.log) · [协议归档](protocol-pin.json) · [出品记录](agent-package.json) · [输入](input-pins.tsv) · [实装清单](installed-payloads.tsv)

## 同 Root 实装复验

新隔离 Debian 13.7 ARM64 容器 `c97e3742b5ad886c4a3357b82f6a08e21af0965bcd39b6ad63e60fa7d93d6007`，Root `1048735:13243062`，独立 PID 1、cgroup、网络 none、无挂载。按 Agent、Core、四组件顺序正式安装。安装已登记的两代 Position 内的前继包，用正式 Core ConfigurationService 保存一次本现场 GPSD 配置。实际 gpsd 3.25 接收伪终端 NMEA，以独立 TCP 客户端确认 TPV。[现场](scene-create.log) · [原业务与快照](seed-position.log)

1. 停 Main，解包升序 Position 后继，原登记、两份快照和 Agent 保持。systemd poweroff 后对同容器冷读，dpkg 仍为 `unpacked`。新 PID 1 自启时，Core Main 656 和 Agent 646 可用，实际框架中 Position Bundle 和 PositionService 均缺席。四个其他组件仍在启动清单内，独立 gpsd 已能返回新定位。宿主 Linux boot ID 相同。 [原生解包](upgrade-unpack.log) · [停机冷读](cold-read-unpacked.log) · [新 PID 1](cold-unpacked.log)
2. 独占本测试 Root 的正式 sibling 登记锁，真实 `dpkg --configure` 的 postinst 等锁超时退出 1，状态为 `half-configured`，两份快照和登记保持。释放锁，正常入口重启 Main 1607，实际 OSGi 仍无 Position，Agent 646 的 InvocationID 与自动重启数保持。 [真实 postinst 失败](actual-postinst-refusal.log) · [半配置 Main](half-configured-main.log)
3. 原 Root 正式续配退出 0，dpkg audit 为空。续配时 Main 1607 仍在运行，随后执行一次显式 systemd restart。新 Main 2400 加载后继的 Position 和 REST Bundle，从原快照恢复 GPSD 配置，读到独立 TPV 对应的 (44.3875, -121.045833333) 和带 .250 秒的 UTC。实际 provider class 摘要与包内类匹配。Agent 仍为 646，同一个 InvocationID，自动重启数 0，最后报告 `kuraAvailable=true`。 [续配、重启及实际定位](finish-position-configure.log)
4. 最终停机后从原容器核对七包、两份原快照和 machine-id，原数据目录和快照目录 inode 与开始相同。R190、R21、R229 和停放的 R252 均通过原身份检查。未增开测试 VM。 [停机冷读](cold-read-installed.log) · [保护现场](protected-after.log)

第一次 ARM64 适配器回归受来宾默认 umask 0000 影响，测试生成的文件违反本机载荷模式约定，使用 022 重跑后 80 项皆通过。初装观察在 Main 尚未取到 FD 9 时先退出 1，在同一进程等待实际租约和 Agent 就绪后继续，保留一次提交的原 Position 配置。完成后显式重启期间，Main 1607 的 OSGi 停机超过既有期限，现场记录同时有 Networking system reader 超时。由 systemd 处理后新 Main 恢复，Agent 原进程持续在场。该停机时延缺口继续单独核证。清理 81 个可重建阶段，目录分配减少 1999716 KiB，宿主同期实际可用空间增加 833440 KiB。 [工具与运行退出码](exit-codes.tsv) · [停机超时原证](restart-stop-observation.log) · [清理](cleanup.json)

正式制品和原容器保留在工作空间 `.management-restart-20261201/native-sibling-admission-r253/`。使用 `python3 verify.py` 和 `shasum -a 256 -c SHA256SUMS` 复核本目录。保留既有安装上跨 loader SHA 的原生 Core/Agent 配对换版、其余 sibling 的真实中断组合及四网关终验范围。
