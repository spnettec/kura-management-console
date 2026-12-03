# R183 · Cockpit 双原生中心安装与整机维护

父项 #7，关联 #8、#12。Debian 13.7 ARM64 隔离系统容器中的真实 Cockpit，用公开的发行清单、实际 `dpkg` 与 systemd 完成两代中心的安装和原号维护。默认实例与具名 `workshop` 实例使用独立 HTTPS 端口、PostgreSQL 卷和设置代。完整父项仍为 3/12。

## 现场与候选

- 系统容器 `yofc-native-console-host-r183-20261203`，ID `eb1788089ea2427ad99d4c3b765f9f61bdfdc742267229d10bec2f05e89cc7c7`，来宾 Root `247:12196410`，machine-id SHA-256 `9864e1accb81f078453048945089644a244519fecb38da3674bebae72171d908`。PID 1 为 systemd，独立 cgroup 与网络命名空间。来宾没有宿主绑定挂载和 Docker socket。Cockpit 只经宿主回环转发，浏览器固定该来宾证书的 SPKI。
- 默认实例使用 `kura-management-console.service`、18443、数据库卷 `yofc-r183-pg-default-data`。具名实例使用 `kura-management-console@workshop.service`、28443、独立卷 `yofc-r183-pg-workshop-data`。各自确认 Cockpit 下载的安装 ID、启动证书指纹，随后通过正式 setup API 实际执行 pair→operations。每套公开 CA 与服务端证书独立。签发 CA 私钥留在测试签发目录。
- 两代运行载荷来自已登记且带源码标签的本地 ARM64 镜像，从相应 Git 源码快照经 `packaging/build.py source` 和 `deb` 打原生包。`packaging/build.py installer-deb` 读取两份发行回执生成安装器。升级后两个 Main PID 的 ELF 和已装 React 的 HTML、JS、CSS 逐一匹配当前镜像载荷。[镜像和提交](approved-images.tsv) · [实装载荷](successor-payload.txt)

| 制品 | Git 提交 | SHA-256 |
| --- | --- | --- |
| 中心前代 `0.1.0~r183.1-1_arm64.deb` | `439e7aee706b05b7e0c268decd07a374ec3f1144` | `29df8b65afd9aab2964666319ac918819dc2dbead52173ab2b97e003f828b131` |
| 中心后继 `0.1.0~r183.2-1_arm64.deb` | `bb9f3c6ba3b04b5b59abc79798a60977e1c17afa` | `2e39d8fcef796c4efbf00783c6d9081e99764bc9c4f06f2d2eef389d0a6cfce7` |
| 安装器 `0.1.0~r183.2-1_all.deb` | `bb9f3c6ba3b04b5b59abc79798a60977e1c17afa` | `d389d3134930af121ef67f022a0cb0f2218eb50a8323f5d0788b9289ea114ae0` |

## 验收

1. 选择前代批准条目却上传后继压缩包，Cockpit 因大小或 SHA 不符在生成安装编号前拒绝。选择配对前代并显式审批后，原安装号达到 APPLIED。[错配截图](wrong-archive.png)
2. 首次自动化等待英文状态时误把 `active` 当作界面文案，退出 1。先查 systemd 和界面，默认实例已 active，实际状态为 `Host HTTPS is ready`。修正断言，用界面只读状态和原安装凭据续接默认实例，再首次启动具名实例。两套从 Cockpit 下载的安装 ID、临时 TLS 指纹和正式设置操作均独立，分别进入 READY。[独立安装标识](ui-bootstrap-resume.json)
3. 首笔整机维护冻结后取消，原号终态为 `COMPLETE/CANCELLED_BEFORE_STOP_INTENT`，无停机意图和遗留围栏。第二笔维护使用独立操作号，先冻结、按原号只读核对，再停两套服务。原回执记录两份停机意图和两份实停回执。匹配的后继包经 Cockpit 上传、显式批准、正式换版，原安装号 APPLIED，原维护号 COMPLETE。两套服务仍为 inactive 且 MainPID 为 0。[原号回执](native-receipts.jsonl) · [升级后的停机证据](stopped-units.txt) · [维护完成截图](both-stopped-after-upgrade.png)
4. 独立浏览器会话逐一显式启动两套服务。新的 systemd InvocationID 和 Main PID 均已核对。两端各自经原受信 CA 返回 READY，原管理员经各自端点登录 HTTP 200。各自业务库管理员 ID、租户、角色与公共表计数一致。配置代引用、证书、客户端 CA、任务数据钥摘要与设置回执逐项一致。[连续性原件](instance-continuity.txt) · [后继安装截图](current-installed.png)

## 工作空间交接

构建、原号续接、两次设置、维护、停机核对、显式重启、数据库对照和载荷核对均退出 0。最终关停两套中心、两套独立 PostgreSQL 与该系统容器，三个本轮容器均为 exited (0)，保留卷和整个原现场。第一次停机脚本的全局 Docker 清单比较因短时出现其他容器返回 1。随后只按本轮身份复核退出码，原来三个基线容器和唯一运行的 R21 测试 VM 均仍在原状态。[退出码](exit-codes.tsv)

对两套包核对正式归档摘要且无打开文件或运行容器挂载后，只移除两份可从正式 deb 还原的临时打包目录。目录计量减少 36,916 KiB，清理窗口宿主可用空间增加 36,900 KiB。正式 deb、发行回执、现场日志和独立卷均保留在该轮隔离工作区。[清理明细](cleanup-rebuildable.tsv)

#7 下一条为正式 Cockpit 的容器维护与错误续接，随后按原条件核对剩余的历史材料及界面覆盖。#8 本轮证实两套独立已初始化原生中心的数据库连续。#12 本轮收录两代原生中心与安装器配对归档，当前完整候选四台 VM 仍待终验。
