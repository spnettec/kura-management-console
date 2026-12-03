# R211/R212 SystemUpdate 跨 Deployment 维护与原作业查询

2026-12-03。父项 #3、#7、#12 增量，关联 #9 的同 Root 维护。完整闭环仍为 **3/12（#2、#10、#11）**。本轮验证更新成功与 Verifier 领取之间的包维护，随后修复 MQTT 作业结果查询。

## R211 已安装 Deployment 的直接 purge 和原 Verifier 续接

Debian 13.7 ARM64 systemd 容器 `9bb91b176054ed2f4470732f9bf0b67db0fb0235bd5243b0ec14b5681c560853`，当次 Root `1048610:12994184`，测试作业 `21192160898842`，发布 UUID `2a0a90d5-c2d2-43ee-b131-50c211d439af`，原快照 `1796307520036`。七包按正式入口安装，Agent 为 `native-nonroot-v1`，Core 为 `e15d27c`，Deployment 为 `411256d`，Cloud 为 `3fe51ee` 构建载荷，后续 Cloud HEAD 仅更改忽略项。实际 MQTT 经本轮独立内部网络 TLS 1.3 连接，脚本仅写测试进程观察件。原作业获得本机 Root 对精确脚本摘要的正式授权。[制品表](r211/stage.log) · [审批](r211/approve.log)

- 原端点派发一笔安装。Main `3756` 完成更新，持久化原 claim/success，Verifier 此时未领取。两脚本执行者为非 root UID 993、CapEff 0、NNP 1。更新前后同一作业、原发布和原端点保持。[原执行](r211/capture.log)
- 正式 `dpkg --purge kura-deployment` 退出 0。包缺席后正常 poweroff，再在当次相同 Root 与新 D-Bus 实例启动。Core、Cloud 和 Agent READY，实际 Deployment bundle 与 Verifier 领取缺席。13 份原文件的摘要、设备号、inode、属主、mode、mtime 保持。[purge](r211/purge.log) · [冷续](r211/read-while-absent.log)
- 原摘要 Deployment deb 重装退出 0。新 Main `1961` 只执行原 Verifier，旧更新及 13 份记录保持。Broker 记录原 MQTT 请求一次、向原订阅端的通知转发一次。首次调用端的宿主采集只保存 ACK，终态传输在本轮由 Broker 记录证明。随后以原请求者和作业发只读 `GET/install/result`，正式旧包实际返回 404。[原包重装](r211/reinstall-original.log) · [Verifier](r211/original-terminal.log) · [Broker](r211/broker-terminal.log) · [404](r211/original-get-wire.log)

R211 某些探针日志沿用了旧标签 `absent Agent`。实际状态以同阶段 systemd 和原初始化号查询的 READY 回执为准。

候选发版后的复机预检发现相同容器的根挂载设备号变为 `1048696`，inode 仍为 `12994184`。原批准仍绑定 `1048610:12994184` 和原机器身份，正式换版未派发。保留原 Root、原包、原批准和工作数据，在既有容器上正常关机。原 R211 现场的候选查询保留为此证据边界。[预检原件](r211/root-drift.log) · [停放](r211/drift-parked.log)

## 修复与 R212 正式包验收

原只读查询只读取普通 DP 的 `CloudInstallReceipt`。提交 `a893fa5dfcede729a9f3cf5c201dfd17c5eff65a` 在请求带 `dp.install.system.update=true` 时读取 SystemUpdate 原发布和执行记录。读取核对作业、版本、网关、请求者、publisher 与原端点，重新验证正式 Root 授权和原摘要。只有原 update 与所需的 Verifier 都有配对的领取和成功回执时返回 `COMPLETED`；存在原领取但未完成时返回 `UNKNOWN`。作业或请求身份不匹配时返回未找到。普通 DP 的既有查询继续使用原入口。查询不会运行更新脚本或 Verifier，缺席记录也不会创建锁。JDK 21 和隔离 Maven 写缓存完成 267 项回归，正式包前后 Core API 精确 SHA-256 均为 `848934f92cae06ba8edeb05cf3cd07599e0ecea47fb9404bb46f4d392eb58f34`。首次测试把 macOS 临时路径当作规范路径，修正测试断言后通过。[失败及诊断](r211/deployment-regression.log) · [正式构建](r211/official-successor-package.log) · [候选 SHA-256](r211/successor-pin.tsv)

在全新的 Debian 13.7 ARM64 容器 `c9e292147aab03a76231bd9ba895a6629b64c86ea7e9e53e28da165be6c5771e`，Root `1048610:12997869`，用正式候选 `2.0.0+api2~git20261203142658.a893fa5-1`，SHA-256 `38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9` 首装。按七包登记逐件比对 273 份实际载荷。独立作业 `21238133765695`、发布 UUID `bd105931-08eb-48ce-9581-f3f3b01d4ac9`，独立申请与测试 CA。原 R211 作业未重发，也未在 R212 查询。R212 使用正式 Main 重启接续自有作业，验证候选读取路径。[制品](r212/stage.log) · [实装](r212/installed-payloads.log)

| 实际验收 | 结果 |
| --- | --- |
| 更新成功而 Verifier 未领取 | 原作业只读 GET 返回 200、`UNKNOWN`；查询后仍无 Verifier 领取，13 份原记录保持。 |
| 同 Root 正式 Main 停启 | 原 update 继续一份领取、一份成功回执；新 Main 第一次执行 Verifier，原端点的独立订阅实收同作业的一条 `COMPLETED`。 |
| 再查原作业 | MQTT GET 返回 200、相同作业号、`COMPLETED`。 |
| 查询不同作业 | 返回 404。Broker 日志仍只有一笔原 install、一次原终态通知。 |
| 停放和原件 | 网关、broker 均已停止，网关 PID 0、无 OOM；16 份原件关机冷读一致。确认 R190 的进程与 Root、R21 的 Root 与 boot 保持。一台测试 VM 上限继续适用。 |

[未验证时查询](r212/lookup-unverified-wire.log) · [Verifier 与原执行](r212/original-verifier.log) · [完成查询](r212/lookup-verified-wire.log) · [错号查询](r212/lookup-wrong-job-wire.log) · [接收端终态](r212/install-wire-final.log) · [停机原件](r212/cold-originals.log) · [原现场保护](r212/protected-after.txt)

默认 Docker 网段不足后使用经归属核对的独立 internal 网段。R211 保留 broker 自有两份自动卷；R212 的两个 broker 数据路径由 tmpfs 提供，核心网关均无宿主挂载及端口发布。两轮只清理了已确认可重建且无消费者的探针编译目录，目录减少 4344 KiB，宿主可用空间同期增加 4320 KiB；整轮宿主可用空间净减少 1688412 KiB。原正式包、Brokers、原始日志、凭据与运行数据留在两个工作区现场。其余 typed broker、provider、launcher 和六组件组合的发行与中断矩阵继续待验，候选四网关部署仍独立验收。[空间](r212/cleanup.tsv) · [退出码 R211](r211/exit-codes.tsv) · [退出码 R212](r212/exit-codes.tsv)
