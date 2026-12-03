# R202 已配置中心的五类 TLS 材料故障与原件恢复

父项 #7，关联 #8、#12。沿用 R201 修复后的正式 ARM64 镜像，集中核证尚缺当前实装证据的五类配置材料错误。R193、R194、R200、R201 的既有场景沿用各轮原件。[R201 修复与发行](../console-tls-selector-r201/README.md)

## 正式制品和独占现场

正式镜像 `sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e`，构建源 `fd1f9063b59f96f3baedf08ea8475eaa8f3db881`，入场提交 `b81ccbe5f7cf5b3b447f4e5a1058021ba7789163`。实装 ELF 为 `2f0d37f79cafb00e0000c509c7ccaf4f598c73536518b082afba516291675ed2`，PID 1 实际 UID 999，三个 React 载荷逐件与 R201 相同。本轮复用正式归档 `69162715e180ad788f78b44fe9bc58a08df58dce121ee1d6c28f4e8dd5177b7e`。[源流](image-lineage.tsv) · [运行载荷](runtime.txt) · [正式回执](formal-image-receipt.json)

中心容器 `498e0fa2585f5403f9cbb755874216b744c19ceb3c82445d057b8b0d0b2b8993`，独占 Root `39:12663076`。独立 PostgreSQL、状态卷、数据库卷与内部网络均核对 R202 标签和唯一消费者，未启动新 VM。中心首次 pair→operations 各一次，在真实 React 生成 CSR `0dbaf598-4b1b-4d74-a205-abaa7d62e79e`，由本轮外部测试 CA 签回后上传并激活 `17385f32-7cf8-43b4-99ac-4e896aab4268`。后继证书指纹为 `01537d754082d48319eba53f7cbc66748c73f88ce48aeef14f6f3f6cbfdef44a`。[现场](scene.tsv) · [基线发布](verified.json) · [公开 CSR](successor-public.csr) · [公开签回](successor-public.pem)

## 本轮通过的条件

每项故障只在正常停机的本轮 Root 内处理指定文件，原件按原 inode 和 SHA-256 保留。故障现场采集正式进程退出码、PID、OOM、HTTPS、文件与数据库，再将原件按原 inode 归位。每次恢复后由新浏览器读取同一个激活号、CSR、上传及初始化回执。

| 故障 | 正式进程实际结果 | 同 Root 原件恢复后的新浏览器证据 |
| --- | --- | --- |
| 活跃选择器非法 JSON | 退出 1，报告 EOF，HTTPS 不可用。[状态](selector-invalid-json-state.tsv) · [日志](selector-invalid-json-native.log) | READY、维护检查 0、原激活 APPLIED，HTTPS 和 gRPC ALPN h2 为原后继叶。[回读](selector-invalid-json-browser-cold.json) · [截图](selector-invalid-json-browser.png) |
| 活跃选择器为断链符号链接 | 退出 1，报告符号链接错误，断链保持。[状态](selector-dangling-link-state.tsv) · [日志](selector-dangling-link-native.log) | 同上，原选择器 inode 与摘要归位。[回读](selector-dangling-link-browser-cold.json) · [截图](selector-dangling-link-browser.png) |
| 已选后继 TLS 私钥缺失 | 退出 1，报告文件缺失，原首装私钥仍在。[状态](server-key-missing-state.tsv) · [日志](server-key-missing-native.log) | 同上，原后继私钥按原 inode 归位。[回读](server-key-missing-browser-cold.json) · [截图](server-key-missing-browser.png) |
| 当前客户端 CA 文件缺失 | 退出 1，报告文件缺失。[状态](client-ca-missing-state.tsv) · [日志](client-ca-missing-native.log) | 同上，原客户端 CA、激活和数据库保持。[回读](client-ca-missing-browser-cold.json) · [截图](client-ca-missing-browser.png) |
| 活跃后继叶替换为同钥的另一张有效证书 | 新证书由同一 CA 签发并通过主机名验证，公钥与原证书相同，指纹不同。正式进程退出 1，报告 TLS generation fingerprint mismatch。[状态](server-cert-replaced-state.tsv) · [日志](server-cert-replaced-native.log) · [替换证书](same-key-replacement-public.pem) | 原叶证书按原 inode 归位，原指纹、激活、CSR 和数据库恢复。[回读](server-cert-replaced-browser-cold.json) · [截图](server-cert-replaced-browser.png) |

五次故障均为 PID 0、OOM=false。故障后文件清单与注入后清单相同，正式进程保留现场。每次归位后的清单与完整基线逐项一致，五次新浏览器的 Settings 写请求均为零。原激活保持 APPLIED 且 observedActive=true，CSR 保持 STAGED，原上传与初始化 APPLIED。PostgreSQL 安装号、管理员、system identifier 五轮保持。[基线文件](baseline-stamps.tsv) · [最终文件](final-stamps.tsv) · [基线数据库](baseline-db.txt)

首次脚本已发出单次正式激活，并实测两端后继叶，随后点击“查询原操作”的界面等待超时。先读取原 selector、intent 和 receipt，再用全新会话读同号 APPLIED，零次 Settings 写请求。随后才开始五项故障。停放预检第一次仍匹配 R201 的相对脚本路径，退出 40，核对实际 R202 PID 和命令后只结束本轮 relay。原始失败日志保存在现场，去敏日志只清理行末空白。[首次失败](initial-browser-timeout.log) · [原号补验](recovered-original.json) · [全部退出码](exit-codes.tsv)

## #7 本轮结算和剩余缺口

R193 已核已发布引导凭据，R194 已核活跃后继叶缺失，R200 已核激活回执缺失或内容不符，R201 已修复并实装核证活跃选择器缺失。本轮新增上述五类材料错误和各自原件恢复。相关现行成功条件均可依各轮原件核对。

#7 尚需把主机、具名实例与容器的剩余部署故障分支逐项对回冻结条件。早于 R55 的首次 TLS 原现场仍缺完整原件，R195、旧 R197、R199 的未决原号继续守各自 Root 与原围栏。完整父项仍为 **3/12**。[当前父项台账](../current-parent-audit.md)

## 资源与核验

中心及 PostgreSQL 均正常退出 0，本轮卷、网络、注入故障原件和全部回执保留。R190 原容器、Root `246:12555351`、PID 和启动时间保持。R21 的 Root `96:257` 与原 boot 保持，仍为唯一运行的测试 VM。[停放](parked.tsv) · [既有现场](protected-after.txt) · [运行测试 VM](after-orb-running.tsv)

本轮复用已构建制品，未新增构建缓存。目录清理减少 0 KiB，现场保留计量 1,716 KiB，宿主可用空间全轮净减少 58,580 KiB。[计量](space.tsv)

执行 `python3 verify.py` 核验五类实际拒绝、原 inode、TLS 指纹、浏览器回执与数据库。执行 `shasum -a 256 -c SHA256SUMS` 校验去敏原件。control 脚本固定本轮独占标识及卷归属。
