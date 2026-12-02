# R178 · 既有 Agent 授权跨 Core 与 Networking 配套升级

父项 #3、#9、#12，关联 #4、#5。独立 Debian 13.7 ARM64 systemd 容器，Root `240:12142620`。正式 Agent `cd6c083` 先装，采用 `native-nonroot-v1`。随后装 Core `74ac9271a9`、Networking `017fe03`、GWT、Deployment、Wires、Cloud 及现行 Cockpit 安装器。建立独立初始化、peer、只读材料和远程开关授权，远程保持 OFF。实装 GWT 后端创建文件型 H2，实际 provider 写入业务行 `17821`。[现场](scene.log) · [入场制品](stage.log) · [原数据](h2-seed.log)

## 正式配套续接

1. 实装 Cockpit 生成 R017 停机号 `3c3c5f2e-1726-4f67-ad72-f6355d87e0ec`。停止 Core、Agent 与两个材料 socket。原授权和 Root 核对通过后，以受保护档案运行 `prepare-kura-companion-update`。配套号 `f6c6589e-903a-4842-a39c-88cf478ae60e` 进入待续状态。两件 Debian 制品均在来宾核实升序。Core 后继沿用 R177 发行件 `c9f65134ed`。Networking 由原 Git 提交、当前 API2 与 JDK 21 Maven 正式 reactor 重建为 `3.0.0~git20261202230921.017fe03-178`。[界面停机](gateway-stopped.png) · [配套制品 SHA-256](companion-sha256.tsv) · [正式准备](companion-prepare.log)
2. Core 正式解包至 iU 后配置，原 R017 停机回执和配套意图保持。只配置 Core 时，`complete-source-update` 返回 1，原号继续 UNKNOWN。装妥 Networking 后，沿原号完成并读回 APPLIED。原 peer、材料读取和远程开关授权均为 READY，远程保持 OFF。原 peer 仅 Core unit 摘要按制品更新，其余字段逐项一致。原初始化、密钥、快照、H2 文件和 R017 停机回执摘要均保持。[Core 解包与配置](companion-core.log) · [缺一包的拒绝](companion-incomplete.log) · [Networking 安装](companion-networking.log) · [原号发布](companion-complete.log)
3. 配套完成后，四个原单元仍停妥。新 Cockpit 会话沿原 R017 号显式激活。合法 Java Main 持 FD 9 写租约，使用新私有框架缓存，恢复 HTTPS 返回 200。非 root Agent 的能力集合全零，NNP 为 1。以 `kurad` 从真实 UNIX socket 读回 Agent 与 Kura 均可用，实际 H2 provider 读回原业务行。新 Core 和新 Networking 在内的七包 273 件已装载荷核对通过。NetworkManager active，隔离网关无外部接口接管路径。[原号激活](gateway-activated.png) · [激活回执](final-r017.log) · [Main](final-main.log) · [运行权限](runtime-scope.log) · [真实 peer 查询](final-local-peer.log) · [原业务](h2-read.log) · [载荷](installed-payload.log)

## 回归、保全与边界

首次非 root 探针读取受保护暂存脚本被拒，复验从 stdin 传入，保留原目录权限。首次 Cockpit 观察在等待原号时超时，原记录仅有停机意图和回执。拉长读取等待后，沿原号执行一次显式激活。Linux 初次配套回归因旧测试在连接地址准备时使用错误的保留库检查器而失败。Agent 本地提交 `f0d181c` 更新同一夹具的检查阶段，配套 11 项与连接地址 25 项通过。现场 Agent ELF 仍与原 `cd6c083` 制品一致。[退出码](exit-codes.tsv) · [编译和回归](build-and-test.log)

网关退出 0，R21 继续运行。已清理 119 件可重建来宾暂存副本，来宾目录减少 293,192 KiB。宿主构建目录减少 356,028 KiB，宿主清理期间可用空间增加 342,792 KiB。正式制品、受保护原配套档案、数据和回执保留。[现场停放](parked) · [来宾计量](cleanup.tsv) · [宿主计量](host-cleanup.tsv)

本轮覆盖未登记中心绑定且远程 OFF 的已有三项授权、正式配套换版和实际旧业务保全。已绑定的密钥、证书与执行库组合、独立内核启动代、旧 v1 原件及最新候选四机仍待核证。完整父项 **3/12**。可运行 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS`。完整原件保留在工作区 `.management-restart-20261201/sqlcipher-companion-r178/`。[逐项台账](../current-parent-audit.md)
