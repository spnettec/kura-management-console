# R203 正式 Cockpit 停机观察超时后的原号保护

父项 #7，关联 #3、#8、#12。本轮核证一个新的隔离停机故障。R188 的正常维护、R189 的已启动后继核定及 R193—R202 的 TLS 条件继续使用各自原件。

## 正式制品和隔离现场

从 console 提交 `9d2a98eb80558bd784cd893cbfd531e44e02c472` 的源清单生成正式 Cockpit 安装器，在 Debian ARM64 来宾经现行 `packaging/build.py installer-deb` 打包。Docker 维护、控制与安装器回归共 27 项通过。正式安装器经 APT 安装，dpkg 状态完整。[构建提交](installer-revision.txt) · [源清单](source-manifest.json) · [正式发行回执](formal-installer.json) · [回归](arm64-packaging-tests.log)

| 制品 | SHA-256 |
| --- | --- |
| 安装器 `0.1.0~r203-1_all.deb` | `14ba00b9bb922dd6b93bcd95819cbefab1d35652ee870dc71a2bc34ccb9f7aed` |
| R201 正式 ARM64 镜像 ID | `1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` |
| 正式镜像归档 | `69162715e180ad788f78b44fe9bc58a08df58dce121ee1d6c28f4e8dd5177b7e` |
| 实际 Rust ELF | `2f0d37f79cafb00e0000c509c7ccaf4f598c73536518b082afba516291675ed2` |

新 Debian 13.7 ARM64 systemd 容器为 `aba545eb909bde5223555da4925e7ff524491a569fa5e2566b0c199fd6b1a4fb`，Root `1048610:12667700`。专用 Docker 29.1.3 daemon ID 为 `441766ab-e6bc-4e1c-8d9f-9e1cfb3b665c`，数据根目录 `/var/lib/yofc-r203-docker`。外层容器使用特权模式支持嵌套引擎，无宿主绑定挂载、宿主 Docker socket 或外部网络。中心及 PostgreSQL 位于专用引擎内，独占各自状态卷。中心实际 UID 999，实装 ELF 与正式回执匹配。Cockpit 仅经宿主回环端口 19203 访问。[场景](scene.log) · [引擎](dedicated-engine.txt) · [镜像回执](formal-image.json) · [原进程](capture-before.txt)

真实 Cockpit 上传和导入本轮批准归档，部署 `5bc19c41-f1cb-4e36-befd-51309b87afbf`，下载安装凭据。新安装 ID 为 `40daa3f8-fe9d-41b1-8e93-621b8ccb3b5f`，指纹核对后按正式 pair→operations 进入 READY，原管理员登录成功。CA 私钥在宿主外部测试签发目录，未复制到中心。[导入部署](ui-deploy.json) · [安装凭据公开信息](ui-credential.json) · [初始数据](capture-before.txt)

## 本轮通过的条件

1. Cockpit 按原维护号 `3a8b2c61-fa1e-4154-9b91-0cc0d251b5e8` 冻结中心，原服务保持运行。实际冻结回执、独占卷与原进程先核对。[冻结](frozen-original.json) · [围栏](fence-before.json)
2. 测试只对本轮已核对的 Rust 进程 PID 3441、startTime `52131138` 使用 pidfd SIGSTOP，模拟进程暂时停止调度。正式 Cockpit 只派发一次 stop 阶段。生产 worker 记录原 pidfd SIGINT 已送达，观察期限用尽后原号为 UNKNOWN，尚无 stopReceipt。原进程内核状态为 T，SIGINT 在共享待处理集合中。[故障身份](scheduler-stopped.json) · [实际原记录](unknown-while-process-stopped.json) · [界面](stop-timeout.png)
3. 测试按同一个 pidfd 身份使用 SIGCONT 恢复调度，内核递交原已挂起的 SIGINT。原容器自行正常退出 0、PID 0、OOM=false，重启策略为 no。测试没有另行发出停止命令。[原挂起信号](scheduler-resumed.json) · [真实退出](original-exited.tsv)
4. 新 Cockpit 会话从主机重新找到同一原号，仍显示 UNKNOWN，停止、续启、升级、新冻结和后继已启动核定入口均显示禁用。原阶段只有 freeze 和 stop，既无新代，也无解除围栏意图。进程退出后的记录、浏览器观察后的记录逐字节与超时时一致。[新会话](ui-observe-after-exit.json) · [截图](observe-after-exit.png) · [观察后的原件](unknown-after-fresh-browser.json)
5. 通过独占卷的只读观察容器比对原配置、TLS 指针、证书、客户端 CA、设置、任务数据钥与初始化回执。七份文件摘要及 PostgreSQL system identifier、原管理员、业务表数和数据钥记录数与故障前一致。原安装冻结围栏仍为 FROZEN。[停机后数据](stopped-state-and-db.txt) · [原围栏](fence-after.json)

上述为当前正式产品对停机结果未决的保护证据。本轮维护原号保留 UNKNOWN，后继启动和解除围栏均未获得终态证明。新会话调用只读观察时截取界面，按钮状态和对应原生记录一并留存。

## 构建和现场准备失败

源码和首个安装器输出目录已存在时，正式构建入口拒绝继续。随后改用独立输出目录。宿主缺少 dpkg-deb 的尝试失败，最终在实际 ARM64 来宾由正式入口完成打包。初次离线 APT 准备遗漏专用本地源配置，APT 尝试使用不可达来源。核对精确 APT 进程后发送 TERM，仅在本轮隔离来宾选择本地校验包续装，最终 dpkg audit 为空。首次安装器目录预检失败的原始日志已被后续构建日志覆盖，退出码保留。[退出码](exit-codes.tsv) · [成功的正式构建](installer-build.log)

## 父项结算和下一缺口

#7 新增停机已送信号、观察超时、延迟正常退出后仍保留原号和冻结围栏的产品证据。R203 的原号随场景保留，可从停放文件系统按原号冷读。#7 仍需核对主机、具名实例、容器其余部署故障分支，以及历史原件缺口。早于 R55 的首次 TLS 资料、R195、旧 R197、R199 的未决原号仍按各自原 Root、原 ID 和围栏处理。完整父项继续为 **3/12**。[当前父项](../current-parent-audit.md)

## 停放与空间

中心和 PostgreSQL 均退出 0。独占引擎停止后，systemd 正常完成 poweroff，外层 Docker 回报退出 130、PID 0、无 OOM。停放后直接冷读原操作仍为 UNKNOWN，原冻结文件保持。全部卷、数据库、源清单、正式包、原回执和故障记录保留在工作空间 `.management-restart-20261201/docker-stop-r203/`。[内层停放](nested-parked.tsv) · [外层停放](outer-parked.tsv) · [关机日志](systemd-poweroff.txt) · [原号冷读](unknown-after-park.json) · [冻结文件冷读](fence-after-park.json)

R190 原 Root `246:12555351`、PID 和启动时间，R21 原 Root `96:257` 与 boot 均前后一致。R21 仍为唯一运行的测试 VM。[既有现场](protected-after.txt) · [运行 VM](after-orb)

只清理经 SHA-256 和进程打开者核对的来宾引擎压缩包副本 183,496 KiB，其宿主源归档保留。工作空间目录清理减少 0 KiB，现场最终计量 5,572 KiB。清理窗口宿主可用变化 0 KiB，整轮宿主可用净减少 1,130,156 KiB。[清理](cleanup.json) · [空间](space.tsv)

运行 `python3 verify.py` 核对实际信号身份、原号、围栏、文件及数据库连续性。运行 `shasum -a 256 -c SHA256SUMS` 校验去敏原件。
