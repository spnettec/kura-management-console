# R170 · R017 原号维护与 runtime-only Main 后继换版

父项 #9，关联 #3、#12。独立 Debian 13.7 ARM64 systemd 容器 `8f577d213d95…`，Root `229:11963672`。先装 `native-nonroot-v1` Agent，再装 Core、Networking、GWT、Deployment、Wires 和 Cloud。实际 Cockpit 337 PAM 登录，正式安装器 Git `8947290`。Core 的维护前后为祖先 `7cbf79b` 与当前 `74ac9271a9`，均沿用正式 JDK 21 构建的登记原件。Debian 确认版本升序，后继提供 API2。SHA-256 和全部配套输入见 [制品](stage.log) · [Git 祖先链](core-lineage.txt) · [Cockpit 安装器](installer-package.log) · [现场](scene.log)。

## 实装行为

1. 测试 Main 使用原 vendor unit，管理员通过 systemd 将启动选择从持久 enabled 切到 `enabled-runtime`。实际 `/run` 启用链接指向 `/usr/lib/systemd/system/kura.service`，`/etc` 对应启用链接缺席。合法 Main PID 3048 是 Java，持 FD 9 写租约。普通 Cockpit 用户被拒；管理员未勾选确认时，观测与前态一致。[原始状态](before.txt) · [未确认](unchecked.txt)
2. 界面明确确认后，维护号 `a0f49e66-61fe-42c2-8203-9eb3d32264d7` 持久化原停机意图和回执。Main、非 root Agent 和两个材料 socket 都停在原编号下。正式 `dpkg --unpack` 达到 `iU`，随后 `dpkg --configure` 到 `ii`。两段都保持停机回执逐字节相同。配置完成后原维护返回 STOPPED，`currentStopped=true`，Main PID 为 0。运行时启用选择和原链接保持。[界面停机](gateway-stopped.png) · [解包](unpack.log) · [配置](configure.log) · [实装状态](configured.txt)
3. 新浏览器窗口以同一个维护号观察，再从界面显式激活。原单元组恢复，正式入口读回 ACTIVATED。Core 后继 Java Main PID 10499、NNP 1，持写租约并实际打开 Core 脚本 provider JAR，恢复 HTTPS 返回 200。Agent PID 10495，远程开关保持 OFF。原停机和激活意图、回执的三层摘要链一致。[界面激活](gateway-activated.png) · [原号](original-activated.log) · [主进程](main-after.log)
4. 初装、未确认、停妥、配置后和激活后比对均通过。Root、boot、初始化、启动选择、原快照、Core 凭据标记、Agent peer 与材料授权、远程开关及 SQLite 执行库逻辑摘要保持。后继的 273 件装机载荷均与正式输入配对，配置 JAR 包括 Core 插件与恢复副本。[激活后状态](activated.txt) · [装机载荷](installed-payload.tsv) · [配置 JAR](configuration-jar-pair.tsv)

安装器装机校验最初报告 `first-setup.md` 缺席，夹具检查因此退出 1。只读核定显示该文件在正式包内，来宾实际 `dpkg` 配置排除了 `/usr/share/doc/*`，检查没有其他差异。保留原始输出与政策证据。网关正常停机，R21 原现场保持。仅移除全部逐件与宿主原包配对、停止分发且无打开消费者的 120 个来宾暂存副本。来宾目录减少 493,684 KiB，同期宿主实际可用量减少 16 KiB。[政策](installer-doc-policy.log) · [退出码](exit-codes.tsv) · [停放](park.log) · [清理](cleanup.tsv)

本轮核证同一 boot 内临时启用的 vendor launcher 的正式换版与 R017 显式激活。独立内核启动代、其余 launcher 和存储组合、历史 v1 原 Root 连续性以及最终候选四机继续按原台账验收。完整父项 **3/12**。完整本机原件位于 `.management-restart-20261201/r017-runtime-upgrade-r170/`。

在本目录运行 `python3.12 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS` 冷核。
