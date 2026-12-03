# R257 · 已登记网关跨 Core loader 摘要的正式联合换版

父项 #3、#4、#8、#12，关联 #7。通过已绑定网关跨 loader 摘要的 Core 与 Agent 正式换版。原 CSR、证书、中心绑定、SQLite 与 WAL、原任务和快照保持，恢复后实际远程状态与快照查询成功。完整父项 **3/12**，已签收 #2、#10、#11。

## 正式制品与现场

独占 Debian 13.7 ARM64 systemd 容器 `c19ceb22708b5bcdfd8b71adffa897b93f8f3f087417e50c2f84a3ca4ddd057f`，Root `1048735:13281238`，Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。网关使用私有 cgroup、network none、无外部挂载。Docker 正式 ARM64 中心 `fd1f9063b59f96f3baedf08ea8475eaa8f3db881` 的镜像为 `sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e`，另用独立 PostgreSQL 容器及独占卷。先装 Agent 后装 Core，再装 Networking、GWT、Deployment、Wires。中心完成 setup pair→operations 后登记，GWT 随后 bind。网关私钥与 CSR 由 Kura 后端生成，外部测试 CA 只收到 CSR。[现场](scene-create.log) · [前继来源和摘要](stage.log) · [中心及独立卷](center-identity.txt) · [公开证书](leaf.txt)

| 制品 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| Core 前继 | `6.0.0+api2~git20261203204759.195823b-1` | `18d131189976f610f29060c4f5e7b95be3752a45c7e0752f1d2b263a44b7f633` |
| Core 后继 | `6.0.0+api2~git20261203212718.fda2db7-1` | `4b143b5651e12e449baa7613bf704a72a5616804a0a57c65fadd1e77cf567cfc` |
| Agent 前继 | `0.1.0~r248.fe43055-1` | `870aa1f5907cfb06d2339d3baf3d1d8cc2a0122ae99ab9be7446372c0d1a61e4` |
| Agent 后继 | `0.1.0~r257.c31cb18-1` | `ccfd12180a7838e2e45514e8a3090907055bc35982e95aa41793fc123830ae45` |

使用登记过的 R253 Core 制品验证真正跨 loader 摘要的场景。两包的正式 Debian 版本顺序通过。Agent `c31cb18b793c437551e1b0cff773aa6a000b3b19` 增加原 enrollment UUID 和既有业务库存的联合保留。使用 `native-nonroot-v1` 正式 ARM64 打包。与前继正式包内的源清单比较，263 项编译输入、协议归档及其内文件一致，因此使用了 SHA 已核的原 Rust 1.95 ELF。Java bridge JAR 保持 `55d18528083ba60bb3e5aaa6030e53c923133e49db1a305004ad2ecc6eb03f6b`。Core loader 从 `547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033` 升到 `935e56987e9104e56a9a0476729147f2c22ce89da2f6a7e3053e01c6b4a8b0fa`。ARM64 125 项回归通过。[正式 Agent](agent-package.json) · [源清单](agent-source-manifest.json) · [输入对照](agent-binary-lineage.txt) · [ARM64 回归](arm64-regression.log)

## 正式验收

1. GWT 原绑定使用证书 SHA `706c47cc5424daff043d73697285ef331050c123b6451f68c36a893177d24dfd`、绑定代 1、CSR `c8588aa7-1e6c-4a7b-a6cf-06ae22f8cea4`。实际中心状态任务终态 SUCCEEDED。GWT 关闭远程通道，中心离线，本机 Agent 仍运行。随后停 Main、Agent 并排空两个材料 socket。[首次在线](bound-center.json) · [停机](maintenance-stopped.txt) · [原任务](before-task-rows.txt)
2. 从经核对的 Agent 后继包提取 Root 控制器，使用正式 `prepare-installed-core-loader-update --preserve-enrollment`。错误登记 UUID 退出 1，未创建意图或 mask。正确请求守住原号 `5e88dc04-7121-4412-bae3-bb799e2d26b7`，Core 子维护号 `b6385ea9-6506-42d3-b542-e7330678f94b`。在同 Root 同 boot 中，Core 与 Agent 依序正式解包、续配均退出 0，`dpkg --audit` 为空。UID 996、NNP 1 的正式检查器核对原数据库与 WAL，原一笔 SUCCEEDED，未决数为零。Core 签名交接核对原载荷、原数据 inode 和唯一 ctime 变化。Agent 在原登记、材料授权和原状态均相符后发布，两次只读查询同号返回 APPLIED。37 个原文件摘要匹配，两端仍停。[正式准备](joint-prepare.log) · [Core 续配](joint-core-configure.log) · [Agent 续配](joint-agent-configure.log) · [去敏保留证明](retention-summary.json)
3. 显式先启 Agent 再启 Core。合法 Main 实际持写租约、HTTPS 9443 回 200，并打开 Core 脚本 provider JAR。Agent UID 996、有效能力为零、NNP 1。六包 265 件实际载荷与归档一致。远程 OFF 保持，GWT 读回原绑定后显式重新打开。中心同一证书、绑定代与加密配置，连接纪元更新。原 PostgreSQL 任务一行逐字段匹配，新状态与快照列表两笔均 SUCCEEDED。中心和 PostgreSQL 的进程及卷身份未变化，新旧 CSR 摘要一致。[合法 Main](legal-main.log) · [实装载荷](installed-payload.log) · [保持 OFF](restored-off-center.json) · [原绑定复连](restored-on-center.json) · [复连截图](reconnect.png) · [中心任务](after-task-rows.txt) · [任务截图](mixed-browser.png)
4. 停放前核对中心和 PostgreSQL 独占卷的标签与实际挂载。三个容器正常退出 0，无 OOM。冷读三个联合回执、四份签名 Core 文件、原机器标识和两件安装载荷全部匹配。R190 原进程和 Root、R21 原 Root 和 boot 已按原值复核，R229 原运行实例保留。R21 仍为唯一运行的测试 VM。[停放](park.log) · [停机冷读](stopped-readback.log) · [保护现场](protected-after.log)

首次离线核验把快照列表操作号写成 2。根据正式浏览器派发和 PostgreSQL 原行改为 3，并按原任务 ID 核对，离线复验退出 0。已执行的业务任务保持原回执。[首次核验](verify-application.log) · [复验](verify-application-checked.log) · [全轮退出码](exit-codes.tsv)

清理仅移除已保存正式源清单且无进程引用的可重建打包阶段。目录减少 7,216 KiB，清理窗口宿主实际可用空间增加 7,376 KiB。保留新旧发行档案、原配置、凭据、签名、容器与两份独占卷。[空间计量](cleanup.json)

本轮实装验证绑定代 1 的同 boot 联合换版。续期后的已登记网关、真实 Linux 跨 boot、其余发行和中断矩阵，以及最终候选四网关仍待核证。R256 的同 Root PID 1 冷续配与 R208 已通过的热升级继续沿原证计入。完整原现场位于工作空间 `.management-restart-20261201/enrolled-loader-transition-r257/`。在本目录执行 `python3 -B verify.py` 与 `shasum -a 256 -c SHA256SUMS` 复核公开证据。
