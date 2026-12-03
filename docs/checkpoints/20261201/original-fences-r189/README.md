# R189 · R21 原发布围栏核对与 Docker 原启动核定

父项 #1、#7、#12，关联 #8。R21 原记录保留。新隔离现场核证现行正式 Cockpit 的后继已启动、就绪观察失败和原号续接。完整父项仍为 3/12。

## R21 只读核对

OrbStack ID `01M8RG4NQQ4MX3X2VCGE9BRFWF`、Root `96:257`、boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db`、机器身份摘要、锁 inode 1795 与原号一致。Core 留在 `b39318f` 对应的正式包。Main PID 0，worker 保持 PID 16903、NoNewPrivs 与零 capability。发布 `d34bb14f-521c-469c-afde-1a0f2396ffd9` 的根回执仍为 UNKNOWN，签名恢复回执摘要仍为 `778520c858c1315a9dc623537961e960ac5c62f1c5946e128dc0d18ddb397d96`。原启动号未发出，先后两次完整去敏状态相同。[VM](r21-vm.json) · [实际单位](r21-live.txt) · [原号](r21-original.json) · [原件摘要](r21-readback-sha256.txt)

首次探针使用了 12 月 1 日续接前的校验条件，要求活动 key 和 provisioning 尚未更新，退出 1。对准最后一次正式续接后，证实原备份中的旧 key 和 provisioning 仍匹配，当前 ring、活动 key、provisioning、generation receipt 和 Main drop-in 已落盘。缺投影目录、发布提交和 current 指针。只读调用已装包的原记录校验，普通检查因原 UNKNOWN 拒绝，带正确原发布号时该原记录排除条件通过。已装 worker 的 `ReadWritePaths` 缺投影目录，命名空间内的 `/var/lib` 为只读。R22 的独立 Root 已通过对应包修复。R21 未再次发送发布、续接或启动。[现场预检](r21-package-gate.txt) · [R22](../interrupted-generation-publication-current.md)

## 正式 Cockpit 原启动核定

新 Debian 13.7 ARM64 systemd 容器 `e1b02322136e74fc8fba2d8055310aaa7a613a7921d7759714f39f19abaa887c`、Root `246:12397858`、新 Docker daemon 和独立 PostgreSQL 卷。复用 R188 已登记的两代正式镜像与 `0.1.0~r188-1_all.deb`，安装器源提交 `6ebcda6`，SHA-256 `0e3a2b589f67997efeb3b68a2dbb5e39fed44ada1fb0cc10f19becb6778c592d`。外层容器使用特权模式运行专用嵌套 Docker，无宿主 socket 和宿主挂载。首次复制安装器时 Docker 复制了参考符号链接，SHA 校验退出 1。按原摘要复制实际字节，正式安装退出 0。[现场](scene.log) · [数据库](db-start.txt) · [安装器摘要](installer.sha256) · [镜像与源码](../docker-console-host-r188/README.md)

1. 真实 Cockpit 完成归档导入和部署。按新安装 ID 完成 pair→operations、受信 HTTPS 和原管理员登录。按新测试维护号 `9fcefe06-d7e9-420a-bc61-d7a5f482289c` 冻结，通过实际 pidfd 停旧代，退出 0。[部署](ui-deploy.json) · [安装号](ui-credential.json) · [停机](stopped-original.json)
2. 在新测试机的隔离网络命名空间内，只阻断回环 published HTTPS 19443 的就绪探测。Docker 后继启动返回成功，容器内部数据库 readiness 为 ready，原号围栏有效。30 次宿主探测命中测试规则。原号为 UNKNOWN，启动成功回执仍在，尚无解除围栏意图。[故障计数](filter-counters.txt) · [内部就绪](candidate-inside-health.json) · [原围栏](active-fence-before.json) · [UNKNOWN 回执](unknown-start.json) · [界面](fenced-start-unknown.png)
3. 撤销该精确规则并比对网络规则原件。新浏览器先观察原号，再使用“核定已启动代”。原号转为 COMPLETE，容器 ID、PID 5785 和 StartedAt 一致，启动策略恢复，原围栏解除。原启动成功回执保持，新增实际动作只有完成维护和恢复重启策略。首次停放前读取 Docker 初始 start 事件时保留窗口已从启动后开始，最终按同一进程身份、原成功回执及核定动作记录复核。[续接回执](completed-original.json) · [成功界面](original-start-verified.png) · [事件窗口](event-retention.txt)
4. 原中心卷、配置与任务数据钥摘要、证书、PostgreSQL 实例标识、原管理员和 HTTPS 登录一致。前后 Main 的 ELF 分别匹配登记镜像。旧代、后继和 PostgreSQL 均退出 0。外层 systemd 完成 poweroff，Docker 回报 130、PID 0、无 OOM。保留全套现场和原回执。[升级前](capture-before.txt) · [核定后](capture-after.txt) · [停放](park.txt)

只删除本轮隔离现场经哈希和打开者检查的 110 份可重建安装副本，目录减少 37,820 KiB。该窗口宿主可用减少 100 KiB，整轮净减少 1,168,180 KiB。去敏记录可用 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS` 冷核。[退出码](exit-codes.tsv) · [空间](storage.txt)
