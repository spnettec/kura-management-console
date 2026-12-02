# R173 · 正式 Docker 设置后的任务数据钥生命周期

父项 #8，关联 #7、#12。R172 正式设置后的中心可以执行任务，但任务数据钥状态接口读取旧环境变量，返回服务不可用。中心本地提交 `bb9f3c6ba3b04b5b59abc79798a60977e1c17afa` 将启动时解析并实际用于加载密钥的路径传给状态接口。轮换后按当前密钥指纹读取保留槽。状态校验仍需确认证据文件与当前密钥一致。备份、轮换和恢复继续使用同一进程的当前密钥和数据库绑定。[R172 原错误](../center-origin-r172/task-key-gap.log) · [Git 和镜像](build-source.txt)

## 现场与结果

使用正式 Dockerfile 从登记 Git 构建 ARM64 镜像 `sha256:76758d6f3aee03519695fe02760ddeef46ff727f5e82c44ee5118d78d2c51af9`，运行容器、ELF 和 React 载荷配对。新的 Debian 13.7 ARM64 systemd 网关容器 `47b44ca85967…`、Root `241:12079524`，中心和 PostgreSQL 各有独立卷。先装 Agent，再安装 Core 及四组件，核对 265 件载荷。新 CSR 独立外签，中心 pair→operations 后登记，再由原 GWT 绑定。实际 React 发出状态、快照列表和网络检查，PostgreSQL 三笔均为 `SUCCEEDED`。[发行件](live-inputs.tsv) · [运行载荷](image-provenance.txt) · [现场](center-identity.txt) · [原任务](before-tasks.txt)

1. 运行环境没有 `CONSOLE_DATA_KEY_FILE`。实际 React 的状态请求返回 200，路径来自首次设置的 `6157eb91-3ce0-4a90-8e79-7e968880093c`，显示原密钥指纹。下载原钥加密备份，随后在确认后完成在线轮换并下载新钥加密备份。活动指纹切到匹配的保留槽。两份浏览器下载各 98 字节，原件和口令在本轮私有测试区。[环境](key-env.txt) · [初始状态](initial-state.json) · [轮换状态](rotated-state.json) · [备份摘要](backup-receipts.json) · [浏览器](browser-rotated.png)
2. PostgreSQL 密钥检查版本从 1 到 2。三笔原任务的输入和结果仍为加密封装，六个密文摘要都发生变化。原任务 ID、状态及经真实登录读取的三个结果摘要一致。[轮换前密文](before-task-envelopes.txt) · [轮换后密文](rotated-task-envelopes.txt) · [原结果](initial-task-results.json)
3. 用原口令上传旧钥备份，后端确认密钥与当前数据库不匹配，未产生待恢复状态。页面目前显示通用服务错误，HTTP 为 503。上传匹配的当前备份返回 200 并暂存，待恢复原件和当前槽摘要相同。原发行钥及两个保留槽均保持，三份钥匙文件为 0600、单硬链接、32 字节。[拒绝](old-backup-refused.json) · [拒绝原因](obsolete-key-rejection.log) · [暂存](staged-restore.json) · [暂存截图](browser-restore-pending.png)
4. 中心同容器、同镜像和同卷重启。恢复件归档且待恢复状态清除。新浏览器实读同一活动指纹及三笔结果。数据库密钥检查封装和六个任务密文摘要与重启前一致，备份、轮换和恢复各只有一笔成功审计。网关仍使用原绑定，实际回到在线和 Kura 可用。[恢复后状态](restarted-state.json) · [恢复文件](applied-recovery-hashes.txt) · [恢复后截图](browser-new-session-after-restore.png) · [审计](key-audit.txt) · [网关](final-center.json)

首次宿主回归因一处测试夹具重复使用已移动的路径变量返回 101。修正后 Rust 128 项通过，56 项按原标记跳过。ARM64 正式构建、浏览器四入口、同卷重启和最终关停均退出 0。[回归](rust-regression.txt) · [退出码](command-exits.tsv) · [关停](park.log)

仅移除可重建的 Git 归档构建上下文，目录减少 112,472 KiB，宿主同期可用空间增加 115,376 KiB。三个测试容器正常退出，卷和保留证据完整。R21 继续为唯一运行中的测试 VM。真实旧客户库、其他旧实例形态及正式协议跨组件联合代际仍继续按 #8 验收。完整父项 **3/12**。[磁盘](storage-cleanup.txt) · [逐项台账](../current-parent-audit.md)
