# R114 正式配对的 Core 启动配置准入

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

Agent `b0e0a17609e9ba4c7095941ec9f84a86d5b0855a` 在正式 `native-nonroot-v1` ARM64 包中加入可显式启用的 Core 配置模板。预启动检查核对 Debian 配对、固定路径与内容、参数文件权限、systemd 实际参数、目标 JVM 环境变量剔除和 daemon reload。Linux ARM64 Rust 回归 310 通过、0 失败、10 忽略。Root Python 准入与 peer 回归 41 通过，覆盖成功配对、错误包归属、内容不符、过期 systemd 配置、额外的环境参数文件和路径变化。[制品](artifacts.tsv) · [包元数据](agent-build.json) · [Python 回归](python-registered-regression.log) · [ARM64 回归](linux-tests.log)

本轮仅启动新的 Ubuntu 26.04.1 ARM64 Parallels VM `b12abaa9-ea30-431c-856e-c69e641f661e`，boot `6460b450-8e67-4053-8a4d-ddcc34fd851d`，系统 Root `2050:2`。正式安装 Agent `0.1.0~r114.1.b0e0a17-1` 后安装 R37 Core、Networking。使用同一只已核对的 Agent 本地 peer 授权。实机验出安装模板和 systemd 配置副本的 SHA-256 完全一致，manager 显示从固定位置加载 JVM 文件，实际预启动结果未取得。[隔离现场](new-identity.txt) · [安装顺序和退出码](exit-codes.tsv) · [配置现场](guest-core-resume.log)

1. 首装脚本在主机名回环解析预检处退出 1。隔离克隆仍在 `/etc/hosts` 记录 R37 的旧名字。检查 Core、Agent 和防火墙尚未启动、无 writer Root 后，保留本轮旧文件并只修正克隆的回环解析。读取原 peer 回执 `c8a798a0-44eb-4f0a-a1d7-8ef49b4cd424`，状态仍为 `APPLIED`。[初次诊断](guest-core-first-diagnosis.log) · [原号与修复](guest-fixture-hosts.log)
2. 续跑提取的脚本漏了原脚本的严格模式和工作目录。临时 SSH 放行规则因此没有安装，流程仍启动防火墙。在正式 drop-in 安装后 SSH 超时，续跑退出 255，待执行的接管脚本和 broker 实写脚本未提交到来宾。[续跑脚本](core-resume.sh) · [实际末次输出](guest-core-resume.log)
3. 通过 Parallels 向本轮 VM 发出 ACPI 关机请求，CLI 最终返回 0。Hypervisor 日志显示 120 秒超时后强停。盘和现场保持在 stopped，未将此计为正常关机或硬断电测试通过。R113、R112、R37、原 Parallels 现场、OrbStack 和 R35 容器均比对。只清理无消费者的本轮可重建目录，目录计量减少 559764 KiB，宿主实际可用空间增加 561000 KiB。[Hypervisor 观察](guest-isolation-poweroff.log) · [停放](parked.txt) · [清理](cleanup.tsv)

下一轮使用独立 VM 和同一已构建的 R114 正式包，提前核验新克隆主机名回环解析和 pinned SSH，整套严格脚本一次运行，先验证正式 `ExecStartPre` 和实际 JVM 注册，再形成接管 ID，继续原号启动与租约提交。当前仍缺实际业务写入、确认和恢复证据。
