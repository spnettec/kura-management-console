# R154 · Wires 和 Core 脚本代码归属复核

父项 #4，关联 #12。上游跟踪提交 `00862ece` 在 Wires 中实现 EngineProvider。YOFC 的生产实现已随 Core `7114b609a4` 和 Wires `6e40ef4` 完成迁移，Filter、Conditional 通过 OSGi 导入 Core 导出的脚本包。Wires deb 预依赖 Core 的对应能力。R154 发现主工作树还保有迁移前的编译类和发布暂存 JAR，五项只涉及引擎本身的测试仍由 Wires 持有。

| 仓库 | 本地提交 | 结果 |
|---|---|---|
| Core | `0491dee4d4297a5bf7d3838a8a6aa5f4fd0be16f` | 共享引擎的初始化、关闭和 JS 全局 quit、exit 行为全部在 Core 自身测试，5/5 |
| Wires | `36b6aff1105f608e6114fef1373f8735905fcb80` | 移除原 EngineProviderTest。Wires reactor 394/394，包含 Filter 和 Conditional 的组件行为 |

宿主 Temurin 21.0.13.1、Maven 3.10.2。Core 从包含该次测试变更的工作树完成模块 install 后提交；Wires 从登记的提交 clean install。两个命令均退出 0，使用同一个专用 Maven 写缓存，后备仓为 R137。打包后的 Core 引擎类及 Wires 脚本组件的全部四个类与 R151 Debian 现场已经运行的字节码逐个一致。Wires deb 与 dp 中的脚本组件 JAR 内容相同，均未携带引擎类、嵌入依赖或 Core provider。主工作树中旧的 EngineProvider.class 和 Wires 暂存的 provider JAR 已随 clean 构建移除。Core、Wires 两个真实仓库分别更新了代码图谱。

制品冷存于工作区 `.management-restart-20261201/workspace-storage-r154/artifacts/`，包含 Core provider JAR、Wires deb 及 DP。SHA-256 和测试计数见 [payload.txt](payload.txt)。载荷复核程序退出 0，可将 [verify-packages.py](verify-packages.py) 放在原隔离目录的 control 下重新运行。R151 的 Debian 13.7 ARM64 升级、Wires 单独移除及重装依据见 [原始实装回执](../wires-script-source-r151/README.md)。本轮为宿主构建与制品检查。正式网关 Main 的 READY、候选四网关终验及父项 #12 剩余矩阵继续待验。完整父项 3/12。

## 工作区占用

九个隔离构建目录的 Maven 暂存副本逐个对比了对应提交中受 Git 管理的原文件以及模块 JAR 中的封装成员。清除 243 个三方字节一致的暂存 JAR。另清理 Agent 宿主调试目录中全部硬链接都位于该目录的 579 个 Rust Mach-O 编译目标文件，共 1985 个路径，以及本轮专用 Maven 写缓存。清理前检查了进程打开文件及全部 Docker 容器挂载，所用程序均退出 0。新旧 Wires 制品已分别留存。R21 原 boot、R139、VM、Docker 容器和卷均保留。

[分类计量](cleanup.json) · [Maven 路径与三方摘要依据](removed.tsv.gz) · [Rust 路径及硬链接归属](removed-rust.tsv.gz)

整轮按同一工作区执行 du -xsk，296.52 GiB → 294.08 GiB，净减少 2.44 GiB。宿主 Data 卷 df -k 从 174,664,052 KiB 到 174,920,656 KiB，净增加 250.59 MiB。期间包括重新构建和保留制品。
