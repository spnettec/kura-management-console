# R177 · SQLCipher 原生加载修复与 R017 加密数据保全

父项 #9，关联 #3、#4、#12。本轮采用两台依次运行的 Debian 13.7 ARM64 systemd 隔离容器。构建与网关使用 JDK 21。网关先装当前 Agent `cd6c083`，采用 `native-nonroot-v1`，再装 Core、Networking、GWT、Deployment、Wires 和 Cloud。测试现场之外的运行 VM 清单保持，R21 继续运行。[首个 Root](first-scene.log) · [正式联验 Root](scene.log) · [网关制品与 SHA-256](stage.log)

## 发行修复

| Core 本地提交 | 实际结果 |
| --- | --- |
| `cd3460ae09` | 干净源码构建缺少 H2 和 SQLite 共同引用的测试合同。从 Git 恢复原件。SQLite 83 项、H2 42 项通过。 |
| `53d8d07f90` | 正式 SQLCipher DP 声明所附 ARM64 JNI。Equinox 实际解析到该库。旧 Core 将框架缓存落在 `noexec` 的 `/tmp`，因此仍不能加载。 |
| `c9f65134ed` | 正式 systemd Core 使用 `0700` 的专用框架缓存。原 `/tmp` 继续为 `noexec`。当前包由独立干净 Git 工作树经 JDK 21 与 Maven 正式发行 reactor 构建。 |

[缺失测试合同](test-contract-first.log) · [构建与回归](build-results.log) · [首次 JNI 失败](native-noexec-first.log) · [Equinox 缓存失败](native-osgi-noexec.log) · [Core 与依赖制品摘要](core-successor.sha256) · [DP、JAR 和 JNI](dp-payload.tsv)

第一个 Root `240:12118064` 在已装 GWT 正式上传 DP 并升级到声明 JNI 的后继。Core 经正式解包、配置并启动后，原配置号保持 `CORE_COMMITTED`，生产 provider 写入并实际读回原定消息。实际 JVM 的 JNI 映射来自新私有目录，内容与发行 DP 内嵌 JNI 一致。随后 R017 拒绝直接 Core 换版遗留的旧 Agent peer scope。未派发停机号。该现场、原授权和原数据停放保留。[DP 界面](gwt-dp-upgrade.png) · [Core 换版](core-apply.log) · [JNI 实际映射](native-mapped.log) · [消息回执](storage-rebind.log) · [原授权拒绝](old-peer-refusal.log)

## 当前制品的 R017 联验

新 Root `240:12130864` 用当前 Core `c9f65134ed` 与当前 Agent 建立独立授权。通过正式 GWT 安装 SQLCipher DP。生产 SQLite provider、Xerial JNI 和系统 `libsqlcipher1 4.6.1-2` 实际在合法 Main 内写入一条持久化 QoS 1 消息。测试使用新原号和独立加密文件。普通 SQLite 只读检查无法打开该文件。[正式安装界面](gwt-dp-upload.png) · [写入回执](storage-seed.log)

维护号 `60b7612a-6366-4c52-82ee-03cca5876179` 由实际 Cockpit 明确确认后生成。停妥 Core、Agent 和两个材料 socket 后，对 Deployment 正式执行 remove、独立 purge 和解包。原生 SQLCipher 库也正式 purge 并从原配对包装回。Deployment 在 iU 阶段带正式生成的 Main 维护 drop-in。随后配置完成，原 R017 号仍为 STOPPED，原加密文件、DP 注册表、DP 归档和停机回执的 SHA-256 保持。[原操作号](browser-stopped.json) · [正式双层包维护](deployment-retained.log) · [原号停妥](configured.txt)

经新 Cockpit 会话显式激活同一原号后，Java Main 持 FD 9 写租约，恢复 HTTPS 返回 200。实际 SQLCipher 4.6.1 再读同一消息 ID、QoS、优先级和内容摘要。新 GWT 会话读到同一已注册部署包。实际 /tmp 仍为 noexec，新 Main 再次从私有缓存加载与发行件逐字节一致的 JNI。七个 Debian 包共 273 件已装载荷和 API2 均按发行件核对。[激活](gateway-activated.png) · [原回执链](final-original.log) · [Main](main-after.log) · [真实读回](storage-after.log) · [GWT 冷读](gwt-dp-observe.png) · [新 Main 的 JNI](native-after.log) · [已装载荷](installed-payload.log)

两个网关均正常停放。清理了无消费者的构建容器、构建工作树、专用缓存和 119 件来宾暂存副本。来宾目录减少 293,192 KiB，宿主构建目录减少 2,049,416 KiB，宿主清理期间可用空间增加 1,419,852 KiB。原业务存储、两个网关、制品、失败原件和授权保留。[退出码](exit-codes.tsv) · [网关停放](parked) · [来宾清理](cleanup.tsv) · [宿主清理](host-cleanup.tsv)

第一现场的直接换版拒绝需要后续用正式配套维护，从原授权 scope 出发验证。历史 v1 原 Root 与围栏、其余原组合及正式候选四机仍待核对。完整父项 **3/12**。离线复核运行 python3 -B verify.py 与 shasum -a 256 -c SHA256SUMS。去敏副本统一行尾格式。完整原件保存在工作区 .management-restart-20261201/r017-sqlcipher-r177/ 和 .management-restart-20261201/r017-sqlcipher-r177b/。[逐项台账](../current-parent-audit.md)
