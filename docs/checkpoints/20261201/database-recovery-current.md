# 父项 #8 中心 PostgreSQL GUI 备份、恢复和切换

2026-12-01 从中心 `1e69420b3ac27b429425f5843ef3380ac386f257` 继续。以合成任务数据实测当前中心 PostgreSQL 备份与独立数据库恢复。父项累计 **1/12**。本轮补父项 #7、#8、#12 的中心 GUI、数据库和候选制品证据。

## 产品入口与提交

- `f2c1decd87337a7acfe3a1ac249d5475741f9f91` 提供离线 `serve-database-recovery` 与双语页面。原状态卷独占，目标连接串由安装主机配置，归档必须通过原安装及任务密钥核对，恢复写入原号意图和回执。
- `de19dbf5eb0ef2cea0d65f79c4cea6f7c0a664bf` 在备份和恢复校验中复用原未决任务门禁。
- `6df417b42a9acba8360b8cf8f748821f925363db` 沿用当前所选 TLS 代际。
- `1f6fb1094644ef31984091098c066fedcea9c148` 复用既有 API 错误格式和下载函数。
- `f2a92e54d9db2c7d161b36816e45bb8290741b37` 处理 SIGINT 和 SIGTERM，停机期间持有安装租约至已接受的操作落定。现场在收到回执后执行了正常停机。

[操作说明](../../database-recovery.md) · [实际网页](database-recovery-r8/01-database-maintenance.png) · [篡改拒绝](database-recovery-r8/02-tampered-archive-rejected.png) · [恢复成功](database-recovery-r8/03-database-restore-applied.png)

## 现场身份与制品

| 现场 | 实际身份 |
| --- | --- |
| 新安装 | `23468ed9-30d1-435d-b664-4af8e3b1c3b7`，原 setup `1811a715-15b3-445c-a667-3afe237e4672` 已生效 |
| 原中心与状态 | `b018f29585b42729c1a3cc19112882d12b22adfe8c6b26624d0c2b6a7f02a7dc`，卷 `yofc-db-r8-center-state-20261201`，仅映射宿主 `127.0.0.1:19543` |
| 原库 | `d0a2a520b88fb178b0b135cb50b51cc38f24b8b714cdc19037ec6f9c1f7dbbed`，卷 `yofc-db-r8-source-data-20261201`，数据库 `console_r8_source` |
| 独立恢复库 | `2f308505113e25d1430fa1084564014a28096eea591d9b9821ddcc88d3e205e2`，卷 `yofc-db-r8-target-data-20261201`，最终目标 `console_r8_final`，OID `16747` |
| 最终恢复模式 | `eda37dfd0c203c56dcea7b003f606a041bca93b5a3ea0126ca0f65281e0334e3`，与原中心使用同一状态卷 |
| 恢复库正常中心 | `cfcb7743bd5ff7b70f586c59c54641619f34b0a134ed0a153682bc6cd8ba00a4`，同一状态卷和 HTTPS 证书，`DATABASE_URL` 指向恢复库 |

PostgreSQL 源和目标都是 ARM64 16.15，运行于两套独立容器和数据卷，均无宿主端口。维护镜像中的 Ubuntu PostgreSQL 客户端同为 16.15。最终镜像由 `git archive f2a92e5` 和正式 `docker/Dockerfile` 执行 `docker build --platform linux/arm64` 构建，退出 `0`。镜像 ID 为 `sha256:c6e958098e346b443eaab3579b308f16b5fd7a01436d98a000f1bcb82348c8a1`。

| 制品 | SHA-256 |
| --- | --- |
| 镜像离线归档 `center-f2a92e5-arm64.tar.gz`，67,411,711 字节 | `c75222a49fe73e6b156135966188a575db3ae47d946891e1467312b581c5ff33` |
| 实际中心 ELF | `80da352d5b87d1675a39af4ce748049fe29d4225f42ca277c6cecf3ae262c1b2` |
| 实际 React 入口 JS | `778b9d640ebed520e4781115318b125a4af6a4edbe513039126e02ca49ef592c` |
| 浏览器下载的最终数据库归档，59,292 字节 | `b75b3c954db9d653f5ef5857dd70972e5eb8882631db7fe0fd2ac4abd70f8a38` |

## 实装与退出码

| 检查 | 结果 |
| --- | --- |
| `cargo test --offline --locked --workspace` 串行及默认并行复验 | 均退出 `0`。中心 123 项、协议 crate 24 项通过，56 项隔离依赖测试仍标记 ignored |
| Dockerfile React `npm ci`、TypeScript 和 Vite | 最终镜像内构建完成，退出 `0` |
| 原中心仍运行时，另启 `serve-database-recovery` | 退出 `1`，报告 `console state is already in use` |
| 令牌、Origin、未决任务 | 实际 HTTPS 请求依次验证无令牌 `401`、异源写 `403`、源库含真实 API 生成且已加密的 `QUEUED` 查询任务时备份 `503`。浏览器脚本退出 `0` |
| 真实浏览器备份和恢复 | 原编号 `cac947c6-43ae-4073-a66a-04391bb31757`。下载 `200`，篡改归档 `400`，合法归档 `202`，页面刷新后按同号读回 `APPLIED`，重复提交返回原记录 `200`，占用目标另号 `409`。脚本退出 `0` |
| `psql` 与 `cmp` | 源库备份前、恢复后和正式切换后的摘要逐字节一致。恢复库切换前与源库同摘要，包括 32 条迁移、账号、网关、审计、事件、加密任务和任务密钥绑定。源会话保持 1，目标切换前会话为 0。比较退出 `0` |
| 正常停机及 `serve` 切换 | 最终恢复容器进程退出 `0`。正常中心 `/health/ready` 返回 `protocolMajor=1` 和 `ready`，原管理员重新登录 `200`，原网关和同号 `EXPIRED` 任务 `882f7013-6bbb-4527-b19a-1d4b7ba80def` 均可读。切换脚本退出 `0` |
| 现场保留与归档 | 最终中心及两套 PostgreSQL 进程以 `0` 退出，三个数据卷、两个恢复库、原编号回执均留存。镜像归档 `gzip -t` 与 SHA-256 命令退出 `0` |

首轮本机沙箱不允许打开回环端口，四项网络测试退出 `101`。允许本机回环后通过。最终提交一次默认并行运行在既有维护租约测试收到短暂 `MAINTENANCE`，退出 `101`，串行与默认并行重跑均通过。首次 setup `7881f5ed-a335-46c3-a091-877d8c8f6069` 拒绝本机 LibreSSL 生成的材料，源库仍为空，改用镜像 OpenSSL 后通过。首次浏览器驱动在 `202` 后读取响应体出错，用已接受的原编号 `5340c3a8-d136-4fd9-8da0-496ca6189714` 只读回 `APPLIED`。此前维护进程正常停止请求升级为强制结束，实际退出 `137`。最终候选在新目标库复验，维护进程正常退出 `0`。

[浏览器状态和退出条件](database-recovery-r8/browser-final.txt) · [原编号回执](database-recovery-r8/restore-original.json) · [切换前数据摘要](database-recovery-r8/target-before-cutover.sha256) · [正常中心 API](database-recovery-r8/normal-cutover-api.txt) · [制品摘要](database-recovery-r8/artifacts.sha256) · [实装载荷摘要](database-recovery-r8/final-installed-sha256.txt)

原始日志、浏览器脚本、私有归档和镜像归档位于本机 [database-recovery-r8](../../../../.management-restart-20261201/database-recovery-r8/)。已确认本轮 Cargo 临时副本和五份 `git archive` 源码展开目录可重建且无消费者。目录合计减少 `4,134,628 KiB`，同次宿主 `df -k` 可用增加 `4,000,000 KiB`。旧 CA 测试的中心和数据库只读核对仍为 running。

## 待核证

完整父项 #8 仍缺真实客户旧加密库原件及迁移实证、协议 0 在线升级、带校验和的正式协议 crate 和跨组件代际联合实装。本轮使用当前 schema 32 合成库。下一步核对真实旧库证据来源，继续可独立执行的协议和联合版本验收。
