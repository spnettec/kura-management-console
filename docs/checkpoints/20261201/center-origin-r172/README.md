# R172 · 中心发布地址与网关连接地址联合验收

父项 #7，关联 #3、#8、#9、#12。中心本地提交 `439e7aee706b05b7e0c268decd07a374ec3f1144`。用登记 Git 归档和正式 Dockerfile 构建 ARM64 镜像 `sha256:3311e1e30a0013e05d35d187a9a771dfdf0640b4e7edbd47141795bb012edab6`，镜像标签、运行容器、Rust ELF 和 React 载荷均已核对。复用 R171 的 Agent、Core、Networking、GWT、Deployment、Wires 和 Cockpit 安装器。Debian 13.7 ARM64 systemd 测试容器 `0dd9bf0bee41…`、Root `235:12044426`，独立中心与 PostgreSQL 卷。先装 Agent，核对六包 265 件实际载荷。[Git 和镜像](build-source.txt) · [运行载荷](image-provenance.txt) · [六包](live-inputs.tsv) · [现场](center-identity.txt)

## 现场结果

1. 用新网关的独立 CSR 外部签发。中心 pair→operations 后先登记，再由原 GWT 绑定。通过实际 React 查询状态、列快照和读网络，原 PostgreSQL 三条任务全部 `SUCCEEDED`。[已装载荷](installed-payload.txt) · [原任务](before-origin-tasks.txt)
2. 从 `https://localhost:18443` 登录真实 React 运营页。提交当前证书未覆盖的主机名，得到原号 `REJECTED`，发布状态逐项保持。经用户确认发布证书已覆盖的 `https://127.0.0.1:18443`，原操作 `92fc40f5-0e34-44a2-b9e6-8de1967a6e7c` 返回 `APPLIED`。旧地址已登录会话携带有效 CSRF 的写操作返回 403。新浏览器从新地址登录并按原号读取；安装 ID、首次设置编号、TLS 与客户端 CA 指纹保持。两个操作各只有一项 PostgreSQL 请求审计。[拒绝](browser-rejected.json) · [发布](browser-applied.json) · [旧址写入](old-origin-response.json) · [新址读回](published-origin.json) · [原号审计](publication-audit.txt)
3. 中心改址前后，Agent PID 4759、socket inode 31655042、PostgreSQL 中该网关原连接纪元和三笔任务均一致。随后从 GWT 关闭远程，在 Cockpit 同 Root 发布网关连接地址 `https://localhost:28444`，原号 `9f6faea2-a92d-427e-9a9e-5121940f8f10` 为 `APPLIED / READY`，启动后实际非 root Agent 连到新端口，原绑定和叶证书代际保持。Java Main 持写租约，恢复 HTTPS 200，三笔任务和原 CSR 摘要保持。[连接连续](before-origin-socket-identity.txt) · [PostgreSQL 原纪元](before-origin-identity.txt) · [网关回执](host-status.json) · [实际新通道](host-socket.txt) · [Main](host-main.txt)
4. 中心同容器、同镜像、同卷重启。新浏览器以新地址登录并显示同一原号，持久意图、回执和当前指针逐字节一致。已迁移的网关重新上线，Kura 可用，原三笔任务仍在。[重启身份](after-restart-identifiers.txt) · [原号](after-restart-origin.json) · [截图](browser-new-origin-restarted.png) · [持久摘要](restarted-publication-files.sha256) · [网关](final-center.json)

React 构建退出 0。Rust 127 项通过，56 项按原标记跳过。正式镜像构建、双端浏览器和关停均退出 0。首次轮询 PID 1 期间系统总线尚未就绪，随后同实例系统总线和安装入口正常。[回归](rust-regression.txt) · [命令退出码](command-exits.tsv) · [关停](park.log)

另发现正式 Docker 首装的任务数据钥状态页返回服务不可用。日志为 `CONSOLE_DATA_KEY_FILE required`。`settings::task_key_status` 直接读取环境变量，而正式设置后的中心由 `console_settings::connection` 读取已配置的数据钥路径。该缺口列入父项 #8，下一步核对状态、备份、轮换和恢复各入口共用的实际数据钥路径，并沿正式 Docker 设置验证。[任务钥实际错误](task-key-gap.log)

仅清理无消费者的 Git 归档构建上下文。目录减少 111,632 KiB，宿主同期可用空间增加 114,632 KiB。三只测试容器正常退出，数据卷、原运行资源及 R21 原启动现场保留。两端地址维护的本轮证据已具备，父项 #7 的其他恢复和界面条件仍按原清单验收。完整父项 **3/12**。[磁盘](storage-cleanup.txt) · [逐项台账](../current-parent-audit.md)
