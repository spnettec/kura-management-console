# R330 · 本版发行集的日志下载：真实浏览器经 GWT 走 typed journal export，拿到 `Kura_Logs.zip`

父项 #3（“完整 privileged broker”），承接 R326–R329。全新 OrbStack 来宾 `yofc-gw-7`（发行集六组件：Core `a04b2f5`、Networking `729c661`、Agent `017f799`、GWT `e03c807`、Deployment `a893fa5`、Wires `36b6aff`；`PACKAGE-PAIR` 与载荷逐一核对）。**结果：journal-export 的正向路径在本版上通过。** 完整父项仍 **5/12**。

## 经过

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 首装 | 六包按 SHA 装入，Main 启动 | [安装](evidence/install.log) · [输入](evidence/control/input-pins.tsv) |
| 浏览器登录 | Chrome（Playwright）经宿主回环中继到网关 443；`admin/admin` 登录后被强制改密 | [登录页](evidence/screenshots/gwt-discover.png) · [改密](evidence/screenshots/gwt-after-login.png) |
| 导航 | Device → System Logs → Download | [控制台](evidence/screenshots/gwt-console.png) · [Device](evidence/screenshots/gwt-device.png) · [System Logs](evidence/screenshots/gwt-system-logs.png) |
| **下载** | `Kura_Logs.zip`，151,739 字节，SHA-256 `af5abd46…`，17 个条目：`kura_journal.log`（108 行）、`system_journal.log`（12,944 行，885 KB）、`kura.log`、`kura-audit.log`、`kura-console.log`、`dpkg.log`、`bootstrap.log`、五个安装日志等 | [清单](evidence/archive-manifest.json) · [下载后](evidence/screenshots/gwt-after-download.png) |
| 服务端 | 两个 `kura-journal-export@` 实例（PID 16796/16815，UID 999）启动并 `Deactivated successfully`；worker 以 `kura-journal-export` 运行，**capability 全空、NNP、`ProtectSystem=strict`**；审计日志 `UI Log Download - Success - Download device logs`（entrypoint=WebConsole，identity=admin）；Main `NRestarts 0`，`dpkg --audit` 空 | [VM 侧](evidence/vm-side2.log) |

## 说明

- 网关是 OrbStack 的 NAT 网络，宿主没有直达路由；本轮用 `orbctl run` 的 stdin/stdout 做了一条到网关 443 的回环中继（[脚本](evidence/control/relay.py)），浏览器访问 `https://127.0.0.1:18443/`。
- 这是 web2 控制台的浏览器路径；REST 的下载入口与“非 Main 调用被拒”沿 11-19 的 `actual-core-typed-journal-export-checkpoint`（`nonMainRefusal: 1`），本轮未重做。
- 安装阶段 `install` 标签有三次 rc≠0：一次是暂存脚本对相对路径的处理、两次是暂存只成功了一部分（`orbctl run` 连续调用时偶发），都是现场脚本的迭代，发生在网关安装之前；逐包手工暂存后最后一次安装 `== install done ==`。
- [退出码](evidence/exit-codes.tsv)

## #3 broker 空白格更新

R326 的 C 类里，**journal-export 已闭合**；command-executor/icmp-probe/generation-proof 由 R329 闭合；剩 clock broker 正向（需 Parallels）、reboot service、modem（原登记的厂商限制）。

VM `yofc-gw-7` 停放（唯一一台除 R21 外的 OrbStack VM，供后续 reboot broker 核证复用，核完即删）。R21 仍常驻。
