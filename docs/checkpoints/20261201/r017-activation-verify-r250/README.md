# R250 · R017 原启服回执丢失后的界面核定

父项 #9，关联 #3 和 #12。原生网关由 R017 按原号正常启服、核证实际进程后，若最终激活回执未写入，可通过正式 Cockpit 核对原进程并补上原回执。完整父项仍为 **3/12**，已签收 #2、#10、#11。[R017 原验收路径](../r017-native-gateway-current.md)

## 原号核定条件

中心安装器 `dbcc070195908d55987d6fe2740f05d8ec3e27c6` 在启动返回 0、原审查及原 Boot 条件一致且实际服务合法后，将观测原件与激活意图摘要先行耐久写入。服务证据包括 systemd InvocationID、活动起点、Main PID、进程起点及运行文件身份。非 root Agent 的实际可执行文件与正式已装文件配对。原停止记录与原激活意图持续保留。

管理员通过「核定原启动结果」明确核定。固定命令核对原 Root、boot、安装 ID、原审查摘要与当前进程，只写原号终态回执。无先行核对证据、进程代际变化或 boot 变化时拒绝，原号继续 `UNKNOWN`。读取状态入口独立。ARM64 安装器、代理控制、维护回归共 40 项通过，覆盖缺证、跨 boot、进程被替换和终态幂等。[回归](regression-summary.log)

## 正式包实装与真实中断

Debian 13.7 ARM64、Cockpit 337 隔离容器 `6aef2d1eb3e2dd3dc635707cb713d0439d3f30fd8c58dec396dd303574296801`，Root `1048735:13214922`，独立 cgroup、无外部网络和宿主挂载。Agent `fe43055` 先于 Core `195823bc22` 正式安装，配对 Networking、GWT、Deployment、Wires 范围内的 265 件实装载荷有本机核对。Cockpit 安装器使用登记提交的独立源码，经 ARM64 Linux 正式 `installer-deb` 构建。制品为 `0.1.0~r250.dbcc070-1`，SHA-256 `4435d3aa8b4d85d7e16824af69572f2ce07a59deb2d29aca096618941f6718d8`。浏览器限制本次自签证书公钥，使用实际 PAM 普通用户和独立管理员。[现场](create.log) · [配对输入](input-pins.tsv) · [安装器](installer-package.json)

在真实 Cockpit 页面确认停机并留下原维护 UUID `a2fccbf2-337b-41a1-95d7-235d44faea05`。测试夹具通过实际已安装入口发出唯一一次启动请求，在操作已返回、原启服观测记录已耐久、最终 `activationReceipt` 的原子替换尚未执行处截断。原进程已 active，命令实际被 SIGKILL，原号只读返回 `UNKNOWN` 和可核定标志。普通用户看不到核定入口。新管理员浏览器会话读回原号，旧激活按钮保持禁用，通过 Enter 执行「核定原启动结果」后，页面原号成为 `ACTIVATED`，键盘焦点回到原维护查看按钮。[实际停机](browser-stopped.json) · [真实中断](r017-real-receipt-interruption.log) · [UNKNOWN 截图](activation-unknown.png) · [终态截图](activation-verified.png)

核定前后四个单元的 systemd 代际、Root、boot、原停止和原启服证据、执行库与远程 OFF 一致。Core Main 7705 持正常读写租约，恢复 HTTPS 返回 200，Agent PID 7712 保持。终态再查询时回执字节与 inode 一致。隔离容器正常关机，退出 130、PID 0、无 OOM，最终冷读原号的终态文件匹配。[核定前](original-processes-before-verify.log) · [核定后](original-processes-after-verify.log) · [终态幂等](verify-already-terminal.log) · [正常 Main](healthy-activated-main.log) · [停放冷读](final-cold-original-record.log)

## 失败记录与验收范围

首次打包目标已存在，正式打包器退出 1，选新目录后从同一已登记源码退出 0。Debian 容器的 dpkg 路径过滤略过安装器说明 Markdown，实际依赖、包状态和受保护执行载荷均验证；账户与服务配置沿原 Root 补完。首个浏览器观测同时匹配两处已有的「核对原维护」按钮，浏览器在核定前退出，原号和进程未变化。改用网关区的具体定位后，新会话在原号完成核定。清理夹具识别的 Debian 文件名需要接受 apt 转义的 epoch 百分号，确认未删除后按原清单核对并清理。[打包拒绝](installer-arm64-formal-build.log) · [容器文档过滤](cockpit-document-filter-readback.log) · [首次浏览器定位](r017-browser-verify.log) · [实际退出码](exit-codes.tsv)

R190、R21、R229 原现场已核对，R21 是唯一运行的测试 VM。已清理基础包暂存 250,432 KiB、Cockpit 暂存 37,836 KiB、宿主可重建源码与打包工作目录 157,828 KiB。三个清理窗口宿主实测分别变化 -12、-16、+162,472 KiB。正式安装器、源清单、截图和原回执保留，去敏证据可通过 `shasum -a 256 -c SHA256SUMS` 验证。[现场保护](protected-after.log) · [VM 盘点](final-running-inventory.log) · [清理](cleanup-summary.log)

本轮通过原生网关已有先行启服证据时的终态核定。历史 v1 防火墙原 Root 续接、旧记录缺少启服证据时的历史归属、其他 launcher 与当前候选跨平台及四网关终验继续按原台账。完整现场与制品位于工作空间 `.management-restart-20261201/r017-activation-verify-r250/`。
