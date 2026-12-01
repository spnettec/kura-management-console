# 2026-12-01 六组件首装与 Wires 同 Root 冷续配

本轮补父项 #3、#4、#9、#12 的实际发行、API2 配对、本机安装顺序和当前源码门禁证据。冻结完整父项仍为 **0/12**。Rebuild 使用登记时的 18 仓 `heyoulin-kura` HEAD。出场制品的完整 Git 提交、tree、Debian 版本、SHA-256 和命令退出码见[本轮回执](wires-cold-resume.json)。

## 构建与配对

- JDK 21.0.13.1、Maven 3.10.2。PLC4X 从登记源码安装到独立 Maven 缓存，缓存中的 Kura、YOFC 和 PLC4X 本地项目制品均由本轮源码重新构建。现行 `BUILD_DOCKER=0 ./build-all.sh -o` 完成 17 次 Maven 调用。
- Agent 使用登记的 Rust 源码和从当前 Console 源码打包的协议 crate。在 Rust 1.95 Bookworm ARM64 构建，使用正式 `packaging/build.py deb` 和明确的 `native-nonroot-v1`。Agent 测试 808 通过、50 默认忽略，Wires 定向测试 50 通过。
- Wires 基线为 `ff26c25`。Debian 发行标识使用该提交的 UTC 秒级时间。后继为当前 `78a8ddd`，其中 `6c9d7e6` 引入实际 REST 代码改动。Debian `dpkg --compare-versions` 确认 `3.0.0+api2~git20261126143229.ff26c25-1` 小于 `3.0.0+api2~git20261201031850.78a8ddd-1`。
- 归档核验覆盖 Core API2 虚拟包与 GWT、Deployment、Wires 的预依赖，Core 两份 API JAR、Agent bridge 与安装器 loader 配对，以及 Networking 的内嵌 D-Bus/JNR JAR。Wires 两版和 Core 的脚本 provider 含 27 个内嵌 JAR，整包字节相同。另验当前 Position 归档的 SPI 与新建 Core SPI 字节一致，其 comm 导入为 `[2.0,3.0)`。Position 只做归档核验。

## 独立现场与续配

1. 新 OrbStack Linux 机器 `yofc-wires-r1-20261201`，ID `01M8QS8QYEKX20HE5D0M6A65RX`，Debian 13.7 ARM64，Root `44:257`。关闭宿主文件共享，隔离同宿主与其他机器的网络访问。现场身份与停放状态见回执。
2. 正式 APT 先装 Agent，再装 Core，随后装 Networking、GWT、Deployment 和 Wires 基线。六包均为 `ii`，`dpkg --audit` 空。Agent 初始化及两项本机授权均由正式入口发起，原编号分别保留。首次启动通过 HTTPS session 登录及首改密码，在空图上仅提交一次合成 Timer→Logger。真实 Logger 收到 Timer 的 WireEnvelope。
3. 停 Main 和 Agent，正式 `dpkg --unpack` 后继并核实 Wires `iU`，然后正常停放。第一次重启时 Core 的开机自启带起 Main，续配观察器在 dpkg 调用前退出。记录了自动启动、`iU` 及配置尝试文件缺席，并仅在该夹具停用 Main 自启后再次正常停放。
4. 新 boot-id 的同一 Root 冷读数据指纹通过后，正式 `dpkg --configure kura-wires` 只调用一次并返回 0。六包回到 `ii`，`dpkg --audit` 空。原 Agent 三个编号均返回 `READY`，远程通道仍为 OFF。Core 原 READY/configured 摘要保持。
5. 复起合法 Java Main，PID 1597，UID 999，`CapEff=0x400`，实际 `NoNewPrivs=1`，FD 9 持有 writer lease。Agent PID 1231，UID 499，五组 capabilities 为零且 `NoNewPrivs=1`。NetworkManager active/connected。带固定 TLS 公钥的回环检查得到 GWT HTTPS 302、原口令登录和 Wires 读取 200，原图的 Timer→Logger 再次实际送达。
6. 解包前、解包后、新 boot 续配前和续配后四份记录逐字节相同，包含注册表和合成数据标记的 inode、权限、摘要，原 data 目录和三份快照摘要。前后 Wires 图的规范化摘要相同。本轮最终核对 687 份包文件、264 个 JAR 和 21 份 Debian 钩子。Main 已打开的 Wires REST、GWT、Deployment、Networking 四个 JAR 均与发行包一致。Main 与 Agent 正常停止并 disabled，机器已停放。

## 失败与证据边界

- 构建初次缺少已发布的 PLC4X 1.9.0 生成器依赖。补进独立缓存后，继续从源码构建 PLC4X 本地项目版本。默认本机 Rust 镜像是 amd64，改用 ARM64 镜像和容器内的固定 toolchain 路径。首次官方 Maven 链因沙箱中的 Git 临时目录告警进入 Debian 版本而停在 Position，使用同一输入离线复验成功。
- 观察器曾把两份 Core API JAR 当成单份，把 Logger 发件方当成夹具逻辑 PID，并向续配后的日志过滤命令多传了一个参数。按实际归档路径和 OSGi 运行日志修正后只读核定。首装和续配的严格文件比较列出相同的 73 个正式清理的安装模板及六个已核对的安装期生成或运行期文件。其余文件和 Debian 钩子逐字节匹配。
- 自动启动首次打断冷续配观察。未在该次启动调用 dpkg，正式续配发生在第二次正常冷启动。该记录覆盖显式停放与同 Root 续配，保留默认启用 Main 在 addon 解包状态下启动的观察作为单独待核项。
- 2026-11-27 的 4/4 首装登记仍按历史现场、历史制品记录。旧 `.management-close-20261116` 已不存在，引用该目录的原件缺口保留，未决历史号仍受原 Root、原 ID、原围栏约束。

完整日志与正式 deb 保存在工作空间 `.management-restart-20261201/wires-successor`。清理只移除本轮 Core ZIP 的一个无消费者硬链接，Maven 缓存留有原 inode。目录计量减少 218,157,056 字节，宿主实测可用空间变化 0 字节。

下一段父项核验优先覆盖当前配对版本的密钥发布、原钥恢复和实际 provider 数据。剩余 12 父项缺口以[冻结台账](../20261116/OPEN-TASKS.md#冻结完整台账)与[逐项复核](../20261116/parent-status-review-20261124.md)为索引。外部延期仍是实际 NM/cloud-init/物理硬件交接、amd64、磁盘满或硬断电。
