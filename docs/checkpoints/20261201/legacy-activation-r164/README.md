# R164 Cockpit 读取不到服务进程时显示原号 UNKNOWN

父项 #9 的实装缺陷修复。R163 首次在服务已启动后读取 `/proc/<PID>/exe` 遭拒，安装器退出，页面仍显示导入成功，直到手动读取原号。修复后的正式入口在进程退出或无权读取时返回原持久状态 UNKNOWN。激活意图保持，只有查证进程实际运行已装可执行文件才写激活回执。页面收到 UNKNOWN 后立即禁用启动，刷新可读取同一维护号和导入号。

## 制品与安装

从中心仓 Git `eea56bc33dc9e16d0c97998300781e6c05c101c2` 导出独立源码，走 `packaging/build.py source` 与 `installer-deb`，在 ARM64 Linux 核对 Debian 版本高于 R163 所装版本并比对包内 Python。新安装器为 `0.1.0~r164.eea56bc-1`，SHA-256 `1a95273bc511eaab7d3c380d8dad7cf0dff9f16ad912c80a4eaf383a74adae64`。Agent 沿用 R163 的正式 ARM64 Debian 包和 `legacy-root-v1`。实例为新 Ubuntu 26.04.1 ARM64 systemd 容器 Root `229:11880463`，新网关 ID `r164-history` 和新 CSR。中心及独立 PostgreSQL 用其已有设置和测试卷，按归属核对后启动，外部签回的公开叶证书先登记。测试网关始终离线。[制品日志](package.log) · [装载](installed.txt) · [现场](platform.txt) · [登记复读](final-registered.json)

## 实际复验

- 管理员在正式 Cockpit 下载、审查和签回原 CSR，确认停机后按原维护号导入。点击独立启动后，Agent PID 从 199 变为 868，unit 保持 enabled。容器的进程观察权限实测不足，服务处于 active。页面显示 UNKNOWN 并禁用启动，刷新后从正式入口读到相同维护和导入号，PID 保持 868。[页面截图](unknown.png) · [浏览器观测](unknown.json) · [原回执](maintenance.json)
- Linux ARM64 的 Agent 管理回归共 31 项通过。新增回归覆盖读取被拒和进程已消失两种情况，均保护激活意图、拒绝重复启动。初次宿主运行触发 macOS 路径保护，Linux 初次新增测试因模拟方法未接收 `optional` 参数失败。修正测试后整套退出 0。正式构建、安装、登记和浏览器复验均退出 0。[退出码](exit-codes.tsv) · [回归](contracts.txt)
- 实机负向验收完成后正常停止 R164 容器、中心和 PostgreSQL，原意图与数据保存在各自 Root 和卷。首次 R163 UNKNOWN 容器保持暂停，唯一运行测试 VM 仍为 R21。[停放](park.txt)
- 逐文件验证导出的 Git 源码、构建副本和 JAR 从已留存输入复原，确认无进程及 Docker 挂载后清理。目录减少 181,516 KiB，宿主同期可用量增加 184,356 KiB。[磁盘记录](cleanup.tsv)

R164 对应本轮故障路径，正向激活见 [R163](../ubuntu-cockpit-r163/README.md)。旧防火墙 `229:257` 的原现场证据缺口保持，累计 3/12。完整记录与正式安装器位于工作空间 `.management-restart-20261201/legacy-activation-r164`。本目录从 `SHA256SUMS` 复核。
