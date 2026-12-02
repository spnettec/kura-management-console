# R110 非 root Agent 的正式双围栏

2026-12-02。父项 #3、#5、#6、#12 补证，完整验收 **3/12**。

Agent `dd8a4e48c1fea4d61582755f7230e89e049f6a33` 使用 Rust 1.95 和已发布协议 crate 离线构建。正式 `native-nonroot-v1` ARM64 Agent 和配套包 `0.1.0~r110.1.dd8a4e4-1` 高于 R109。同一安装版 Agent 在 root-only 本机 UDS 中接收原号 arm 请求，经实际注册 Kura 来源、合法 Main PID 检查和固定 systemd writer worker 核对原计划。实际 Agent 为专用非 root UID、cap0、NNP1。独立 Root 发布器核对当前 systemd Agent、已运行程序、实际 Kura Main 和原武装回执，以原号和原计划摘要发布两份围栏。旧版 Root 路径仍可按自己的原号核定。[提交与制品 SHA-256](artifacts.tsv) · [实装](guest-core.log) · [回归](linux-tests.log)

独立 Ubuntu 26.04.1 ARM64 Parallels `d1fd791a-805e-401a-96ca-453d5b8032ad`，boot `d683ac81-60b7-43a5-a640-4250b17bba21`，系统 Root `2050:2`，native writer Root `2050:2884287`。R37 关机快照先核对、独立克隆关机还原后改变机器及 SSH 身份。首次因未创建克隆目标目录退出 255，核对未生成 VM 后补本轮目录并正常克隆。Agent 先装，随后安装已登记的 R37 Core 和 Networking，读取 JDK 21、API2、bridge、loader 和实际 ELF。临时 SSH 放行在正式 Core IPv4 安全规则生效后移除。NetworkManager 使用独立副网卡配置，主路由保持。[VM 身份](new-identity.txt) · [克隆快照](parallels-clone-after-restore.json) · [克隆拒绝](clone-first.log) · [Core 正式安装和双族发布](guest-core.log)

- 首次实机探针仍使用 R109 主机名前缀，身份门禁退出 1。核对实际 VM 后确认 Root、原号和新配置均未创建，再用正确身份启动验证。真实 Kura 双栈预览覆盖 58 条链、114 条规则，过期摘要拒绝，新的原号 `7b8213f2-5fec-4e2d-bf59-7e7c305fa523` 一次加密导出进入 `PREPARED`，原号读回一致。[初次探针状态](guest-fence-first-observation.log) · [实际准备](guest-fence-root-group-mismatch.log)
- 首次原号检查以 `root:root` 运行，固定元数据核对拒绝读取 worker 写入的 `root:kura-management` 0600 文件，退出 1。核对实际文件、Root 与无围栏状态后，以正式 worker 的固定主组运行 Root 读取和发布。Root、原号、模板、计划和权限保持，未再次准备或导出。操作入口和组要求写入 Agent README。[权限实测](guest-fence-owner-diagnostic.log) · [组匹配后原号读回](guest-fence-group-proof.log) · [原号续接验证器](resume-fence-probe.py)
- 非 root 调用、错误原号、错误 Kura PID、错误确认字段分别拒绝，原 `PREPARED` 日志、inode 与围栏目录保持。正式 Root 发布一次退出 0。独立原号读取验证两份围栏各自的 inode、SHA-256、原号和计划摘要，武装与派发字节一致。第二次发布请求在准入被拒绝，原件完全保持。末次读取为 `FENCED`，写入 broker 因缺提交租约返回 `UNSUPPORTED`，实际 NM 检查点为 0。原维护检查报告所有权 `UNVERIFIED`，须继续验证 R017 对真实事务的读取与拒绝。[围栏结果](guest-fence.log) · [末次检查](guest-final-observation.log)
- ARM64 八组定向回归 **194 通过，9 忽略**。实机核对两族规则和正式双围栏，仍需 Java drain、初始化策略、原启动归属、实际提交租约和经 broker 的持久写入及恢复。[回归](linux-tests.log) · [命令退出码](exit-codes.tsv)

本轮唯一启动的 R110 已正常关机。保留 R110 的原号、围栏、密文和全部原件。R109 继续关机，原接管计划为 `PREPARED`，旧注册身份的跨 boot 续接仍待核证。R37 原快照、R21、R35、R102 与其余 VM 前后核对通过。只清理已确认可重建且无消费者的本轮编译目录，宿主可用空间另计。[停放](parked.txt) · [R37 原快照](parallels-source-final.json) · [清理测量](cleanup.tsv)
