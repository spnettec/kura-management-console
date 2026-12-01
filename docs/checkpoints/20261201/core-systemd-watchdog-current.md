# R48 Core Main 的 systemd watchdog

2026-12-02。新 Debian 13 ARM64 现场补父项 #3、#4、#11、#12。完整父项累计 **2/12**。 [现场原件](../../../../.management-restart-20261201/core-systemd-watchdog-r48/) · [退出码](core-systemd-watchdog-r48/exit-codes.tsv)

## 实现与来源

对照上游 `f7717a30cb7b4ebb297ce097a0ab05df5afb8a3a` 和 `2089abcb1604c53d694a8b8b7e9abce2af9bced4`。前一项已在 YOFC 适配状态 API、硬件超时和重启结果。此次 Core 从 `9f6e625cc74d0c570460a76eef5fa9df6954ce23` 到 `9b76757599686fa0df44b071feadb37e0a1a6323`，在原 Config Admin 增加可显式选择的 `watchdogMode=systemd`。已有未设模式的配置仍使用 `direct`，启用缺省值仍是 false。

Java Main 通过共享 JNA 调用 `libsystemd.so.0`，由 PID 1 以 `NotifyAccess=main` 接收。包内缺省不启用服务计时器。动态超时是刷新间隔的三倍，启停均经原配置。提供 API 状态和实际最近刷新时间，软件模式保留空设备路径及 `deviceOpen=false`。设备直连和原硬件维护入口继续保留，关键组件请求整机重启沿现有 typed reboot broker。软件服务超时走原 `Restart=on-failure` 恢复 Main。 [systemd 服务超时](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html#WatchdogSec=) · [通知协议](https://www.freedesktop.org/software/systemd/man/latest/sd_notify.html#WATCHDOG=1)

## 同 Root 冷续配与配对发行

JDK 21 和 Maven 3.10.2 从干净提交构建。watchdog 模块 120 项，维护、Main 布局和代际包合同合计 49 项均通过。首次正式打包拒绝了未批准的 Main unit 变更。按旧、新两个精确摘要登记单向兼容过渡后，仍逐份绑定原前代清单。在现有限额内注册八份，含 R47，R19 原件保留且可经其已绑定的后继升级。保留原拒绝日志。 [测试结果](core-systemd-watchdog-r48/test-results.txt) · [前代摘要](core-systemd-watchdog-r48/predecessors.sha256) · [单元过渡摘要](core-systemd-watchdog-r48/reviewed-notify-unit-transition.sha256)

正式 Core ARM64 `6.0.0+api2~git20261201184506.9b76757-1`，SHA-256 `6e069b841f4bc018dcf46441ee1b3ae611f1b4f674372cd34938450de50f4196`。720 条载荷路径、权限、所有者和链接逐项比较。差异为 Main 单元、watchdog 插件、代际清单及 19 份 typed cohort 对 Main 的配对摘要，其中 reboot broker 保存一份相同的 vendor unit。两份 API2、共享 JNA 和 Paho 均字节一致。首次 Paho 重编使用了不同的 umask，ZIP 权限元数据导致摘要变化，随后用 R47 原源码和原发行权限重编，恢复相同摘要。 [正式负载](core-systemd-watchdog-r48/package-readback.txt) · [制品摘要](core-systemd-watchdog-r48/core-package.sha256)

实机 ID `01M8SEHV7CSPPJFYQME7H2WGX5`，Root `60:257`。Agent 先装，随后实装 Core、Networking、GWT、Deployment、Wires。Agent 完成当地初始化与授权，远程关闭。旧 Core 经实际 Config Admin 保存刷新间隔 2700 ms，保持 disabled。正式停止 Main、解包至 `iU`、完全关机，从 `93b3834b-520c-405e-9e2c-90a77ea0ddc8` 启动进入 `46f71f21-ae62-400b-8500-dc31744d0352`。同 Root、维护号 `6235d851-681c-47ae-98c2-a99f2f747081` 和三份围栏原件续配至 `ii`，READY/CONFIGURED 验签通过。原配置快照、原密钥、API2 和实装 JAR 已核对。 [现场身份](core-systemd-watchdog-r48/native-root.txt) · [六件包](core-systemd-watchdog-r48/baseline-install-packages.txt) · [原号解包](core-systemd-watchdog-r48/native-r48-core-unpack.log) · [冷续配](core-systemd-watchdog-r48/native-r48-core-configure.log)

## PID 1 实测与 Agent 配对缺口

Config Admin 回读了原 2700 ms。启用软件模式后，PID 1 实际报告 8.1 秒周期并记录持续递增的刷新时间。关闭后计时器归零，观察 9 秒时 Main PID 3571 保持。第二次启用后，仅在本轮隔离现场让该 PID 停止响应一次。PID 1 记录一个 `watchdog` 超时和一个重启任务，随后 Java Main PID 4640 由原系统服务启动，读回原配置并继续刷新。Boot 与 Root 保持，原钥和原快照摘要仍一致。Java UID 995、NNP 1、capability 0x400、FD 9 写租约，NetworkManager 保持 active。首次脚本读取的 `NRestarts` 快照回到 0，导致退出 1。后续用原时间窗的 PID 1 日志、同 boot、新 Main 和刷新时间只读核证，未再触发超时。 [动态启用](core-systemd-watchdog-r48/native-r48-enable.log) · [关闭和继续运行](core-systemd-watchdog-r48/native-r48-disable.log) · [原次失败](core-systemd-watchdog-r48/native-r48-timeout.log) · [同次只读核证](core-systemd-watchdog-r48/native-r48-timeout-readonly.log) · [实际进程](core-systemd-watchdog-r48/native-main-actual-state.txt)

已安装 Agent 的原 peer proof 仍绑定旧 Main 摘要。候选续配后，Agent 按合同拒绝启动，其原授权留存。该差异阻止候选进入本地发行主线。既有正式路径是升级前在原 Root 停 Core 与 Agent，以原初始化号和两份递增、精确的 Core 与 Networking 包准备 `prepare-kura-companion-update`。安装完成后在该路径要求的同 boot 上用原维护号调用 `complete-source-update`，再检查 Agent 自启和原权限。R48 已发生 Core 冷续配，后续在新独立现场按这个顺序重新验收。 [Agent 原拒绝](core-systemd-watchdog-r48/native-agent-first-failure.log) · [正式过渡入口](../../../../kura-management-agent/packaging/runtime_setup.py)

R48 VM 已关机，保留原盘、原失败和制品。测试探针移出自动加载目录，Core 恢复原自启设置。R21 原 boot 与 R35 容器运行集已复核。隔离 Maven 目录供下一轮配对构建复用，本轮目录清理量为 0 KiB。候选保存在隔离工作树的本地提交。 [关闭现场](core-systemd-watchdog-r48/native-r48-parked-orb.txt) · [退出码](core-systemd-watchdog-r48/exit-codes.tsv) · [证据校验](core-systemd-watchdog-r48/evidence.sha256)

2026-12-02 R49 已在独立 Root 用正式两包维护完成原 Agent 授权配对，并通过冷启复验。本 Core 候选已合入本地分支。 [R49 配对证据](core-watchdog-companion-current.md)
