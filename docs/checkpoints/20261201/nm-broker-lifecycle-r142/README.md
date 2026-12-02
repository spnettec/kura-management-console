# R142 · 独立 NM 配套包的冷续配、双 socket 准入与 purge

父项 #3、#6、#12 增量。Git 基线为 Agent b58b45626bad6d7db3a56e10c10001571b09da53。采用 R137 已登记的 native-nonroot-v1 发行包，Agent 与 observer 均为 0.1.0~r137.1.b58b456-1。正式安装前逐项校验。

| 制品 | SHA-256 |
|---|---|
| ARM64 Agent | 1c3a6f466ef3575319d4346b5c3eac479a736aa9eddf1291b8dba12775150431 |
| observer 配套包 | ab9372c3081df3e2c92dc157a80fef62a003c7631aeffc6c3660091f535e2787 |
| 运行中的 Agent ELF | 2a88a947b7af02c86d52a4b9354ed56b9a349bee61df2a3468d2a084c3b1d88c |

新建容器 3f0184931d3acf3e0b392045a2b137e57140afa74ea3849e138ab9248da8efcf。基础镜像 3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643，Debian 13.7 ARM64。独立网络命名空间，仅回环设备，无卷。首次启动前写入容器自己的 machine-id，SHA-256 为 d2e6ea88758058915bf65305897f29de4fcf6c2c4788f0797448963daee06ecc，Root 为 191:11723402。先安装并正式初始化 Agent，显式启用其常驻服务，再安装 broker。Core 未安装，没有生产所有权、围栏或 NM 写事务。

1. 单独安装后，观察与写入 socket、启动恢复 unit 均为 disabled。显式启用后，两只 socket 的实际模式为 0660，属主 root、属组 kura-management-agent。普通账号连接两者均收到 EACCES。UID 996 的真实 Agent 通过正式入口获得 lockVerified=true、ownership=ABSENT、writeEnabled=false。服务进程观察到 NNP=1、capability 为零。systemd 的 observer 模板边界为空，writer 模板为 CAP_NET_ADMIN，二者 ProtectSystem=strict。未安装围栏时启动恢复 unit 的 ConditionResult=no。[双 socket](first-resume.log) · [状态](phases.json)
2. dpkg 单独 remove 后三项 unit 均为 not-found，socket 路径消失，正式 Agent 请求返回 UNSUPPORTED。Agent 与 NetworkManager 原 PID 和服务调用 ID 保持。随后同版本正式 unpack 至 iU，在 configure 前经 systemd 正常关机、启动同一容器。相同系统 Root、同一 machine-id，两个服务调用 ID 均改变，Agent 仍自启并保持远程 OFF，dpkg 仍为 iU。沿原状态 configure 后为 ii，三项均 disabled，显式再启用后正式 writer 再次核实原锁。[冷停与重启](cold.log) · [续配与重启用](finish.log)
3. 从已安装且显式启用状态直接 purge。核实两个 socket 和启动恢复 unit 均撤销，dpkg 查无配套包，Agent 与 NetworkManager 持续活动，正式 writer 返回 UNSUPPORTED。全过程五份配置和状态文件逐项复核设备号、inode、mode、属主、组和 SHA-256，含管理员 observer 配置、原初始化记录、Agent 配置、数据库计划密钥和远程开关。去敏证据只公开数量及结果。原包的 19 份实际 Agent 文件按字节、UID、GID、模式核对，运行 ELF 通过原 PID 复核。dpkg 审计为空。[已装复核](final-audit.log)
4. 首次查询 dbus 时 systemd 尚在启动，实际进入 active 后方进入安装。首次取示例配置遇到镜像默认排除 /usr/share/doc/*，确认尚未启用 socket，从同一个已核验 DEB 取出示例后继续。purge 成功后，原验证脚本要求 dpkg verify 完全无文本，镜像排除的五份文档使该断言退出 1。实际包状态与服务先行保全，改为核对包内每份文件以及五份精确的文档例外。独立读取运行 ELF 首次因观察者组身份不符失败，改用服务实际 UID 996、主 GID 995、无补充组，只读核定成功。全程没有重发 purge。[初次失败](first.log) · [purge 后诊断](finish-diagnosis.log) · [运行 ELF 复查](same-user-group.log) · [退出码](exit-codes.tsv)

正常停放退出 0，OOM=false。前后核对原 OrbStack 运行集、Parallels 运行集、Docker 运行集与卷名均相符。R21 保持原 boot，R139 未开机。没有新增构建中间目录，容器保留供冷读复核。[停放](park.log) · [宿主空间](disk.tsv)

完整父项 **3/12**。本轮覆盖无已接管所有权场景及容器 PID 1 冷续配。已提交租约、在途事务或生效围栏下的配套包维护仍须独立核验，R139 跨内核启动代的真实写者交还及合法 Main 亦待验。
