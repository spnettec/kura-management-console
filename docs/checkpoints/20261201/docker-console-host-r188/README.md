# R188 · 正式 Cockpit Docker 中心维护与原号续接

父项 #7，关联 #8、#12。完成公开归档批准、正式 Cockpit 安装、跨镜像维护、同镜像停启，以及新浏览器从主机重新观察原停服号。完整父项仍为 3/12。

## 发行与现场

安装器本地提交 `6ebcda6` 接收当前 Docker 镜像的正式发行回执。回执将单架构归档的 SHA-256、OCI manifest、镜像配置、编号 Git 提交及实际可执行文件绑定到 root 保护的批准目录。历史批准条目继续可读。安装器构建时再次核对输入归档。正式 ARM64 打包与 Docker 控制回归 27 项通过。第一次在来宾默认 umask 0000 下运行，两项既有测试因临时 provenance 可写退出 1。按普通系统默认 umask 022 复验通过。[安装器提交](installer-revision.txt) · [测试](arm64-packaging-tests.log) · [退出码](exit-codes.tsv)

| 正式制品 | 来源提交 | SHA-256 |
| --- | --- | --- |
| ARM64 前代镜像离线归档 | `439e7ae` | `65c68e6ea71c834e1c6c95dd4a1b5e6a76ae3a6d7699316c7dc2048f04f6c3f3` |
| ARM64 后继镜像离线归档 | `bb9f3c6` | `98dfa51cda76d0a8c1facd8e4bceddf0cbf97181c98ededb6b918a510637612e` |
| `0.1.0~r188-1_all.deb` | `6ebcda6` | `0e3a2b589f67997efeb3b68a2dbb5e39fed44ada1fb0cc10f19becb6778c592d` |

前后代均复用已登记的实际 ARM64 镜像。后继运行源码、Rust/React、migrations、Docker 文件与本轮安装器提交对应路径一致。[前代回执](older-image.json) · [后继回执](current-image.json) · [安装器摘要](installer.sha256) · [实际 dpkg](installer-dpkg.txt)

Debian 13.7 ARM64 systemd 容器 `f4a1febc04d9c483b97650ab498a100daaaa7acbd15fdb77747e86f08046d13e`，Root `246:12221715`。无宿主挂载、无宿主 Docker socket、无外部网络。专用 Docker 29.1.3 daemon 的 ID 为 `379a7fdd-0570-4abf-80bd-18b263a82890`，其所有子容器、数据卷及 PID 命名范围属于本次现场。外层容器为运行嵌套 daemon 使用特权模式。中心产品进程在三代容器均以 UID 999 运行，已核对 Main PID、原启动时间和 ELF 摘要。[现场](scene.log) · [专用 daemon](dedicated-engine.txt) · [独立 PostgreSQL](db-start.txt)

## 实际验收

1. Cockpit 真实 PAM 和管理员提权。选择前代条目却上传后继归档，界面在发出编号前拒绝。两份匹配归档分别经 Cockpit 上传，完成原号实际 Docker load。由界面创建前代，发布 HTTPS 19443、gRPC 19444，中心专用卷与 PostgreSQL 专用卷各自独立。新的界面会话下载中心安装凭据，实际核对临时证书指纹，随后原安装号经过正式 pair→operations。常规 HTTPS 经外部测试 CA 校验后进入 READY，原管理员登录成功。[错配](wrong-archive.png) · [导入与部署](ui-deploy.json) · [公开安装凭据回执](ui-credential.json) · [设置](console-setup.log)
2. 原部署号 `3be6a226-f4aa-422b-8d1e-a50abcf2a207`。Cockpit 按原维护号 `90f32ace-4e57-435a-8618-105080bb3efa` 冻结、观察、通过实际 pidfd SIGINT 停服和升版。旧代确认退出 0，后继通过 `serve-maintenance` 持原围栏启动。在原数据库 ready 后才完成维护和恢复重启策略。新的 ELF 与受批准归档匹配。[停服截图](stopped-old-generation.png) · [后继截图](ready-new-generation.png) · [实际根回执](operation-receipts.jsonl)
3. 第二次维护在同一现场停住后关闭浏览器。全新浏览器会话从主机恢复原号 `bf7f370d-579d-41f0-acc8-f1961d4e320a`，仅观察时保持 STOPPED，同镜像升级按钮禁用。显式选择恢复后，同一个原号以同镜像建立新进程代，发布端口和原卷保持。[跨会话截图](observed-stopped-original.png) · [暂停](ui-stop-original.json) · [续接](ui-resume-original.json)
4. 三次实际 HTTPS READY、原管理员登录 HTTP 200。数据库 system identifier、管理员 ID/角色、公共表数与任务数据钥检查记录不变。中心配置代、证书、客户端 CA、设置回执及任务数据钥摘要逐项一致。第一次 Python 回读因隔离测试证书缺少 AKI 被 Python 3.13 严格扩展检查拒绝。按与实际 curl 一致的链和主机名验证口径重验，使用原受信 CA，原中心状态未变。[换版前](capture-before.txt) · [换版后](capture-after.txt) · [同镜像恢复后](capture-after-resume.txt)

## 停放与范围

三个中心代及 PostgreSQL 均已退出 0。系统容器实际走完 systemd poweroff，Docker 回报 130、PID 0、OOM=false。脚本原先要求外层退出 0，最终用实际状态和系统关机日志复核停放。R21 仍是唯一运行的测试 VM，原现场继续保留。本轮数据库和中心的独立持久卷及原回执可冷读，正式包、两代镜像归档及实验原件保存在 `.management-restart-20261201/docker-console-host-r188/`。[停放](nested-park.txt) · [系统关机](systemd-poweroff.txt)

只移除经哈希比对、无打开者的来宾内引擎可执行文件副本和打包镜像副本，目录减少 315,228 KiB。清理窗口宿主可用减少 32 KiB，整轮宿主可用净减少 1,851,580 KiB。[清理明细](cleanup.tsv) · [宿主计量](storage.txt)

#7 可签收的新增条件是正式 Cockpit 的 Docker 安装、维护升级和跨会话按原号恢复。#8 增加当前业务数据库和数据钥记录跨中心两类维护的证据。完整四机终验、必须沿原始编号核证的历史错误以及原台账其余条件继续核对。去敏归档用 `python3 -B verify.py` 与 `shasum -a 256 -c SHA256SUMS` 复核。
