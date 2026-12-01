# 父项 #8 管理协议归档和实装互操作

2026-12-01 补父项 #4、#8、#12。`yofc-management-protocol 0.1.0` 经过本地 Cargo 仓库消费验收，且在新 ARM64 场景随中心、Agent、Core 和 GWT 实装。父项累计 **1/12**。

## 提交与发行

- 中心 `f4ad90a01c89851e3fe858b403fc252361fab1d8` 加入 `packaging/build.py protocol-release`。从给定 Git 提交独立检出，以 `cargo package --frozen` 构建验证，逐文件核对协议归档与 Git，并输出校验和及发行记录。
- Agent `96c493f9f188402ad729d46d682e18b87ea2d259` 新增 `--protocol-release` 消费入口。暂存核对版本、长度、SHA-256 与归档内中心提交，自包含 Cargo 依赖指向对应摘要路径。发行清单记录 `consoleRevision`。Debian 打包再次核实实际暂存文件和归档内容。

| 实际制品 | SHA-256 |
| --- | --- |
| `yofc-management-protocol-0.1.0.crate`，27,610 字节 | `8f917123bc3b40aca824cc4fbace587d6582ad650a384d98dfa3c9f76c2587f9` |
| Agent `0.1.0~cohort20261201062839.96c493f-1` ARM64 `.deb`，`native-nonroot-v1` | `03677e43dbf88823d81f80fc696069a93140fdfcdd89de0b439a76643a2382d7` |
| Agent 实装 ELF | `86308aec6b414b2c9dd7c6a845985e24f3c8bfba17deb018047c9ad90d764f37` |
| 中心 ARM64 镜像 | `ca70ef026f8b8c7281b9156810840effac66dea4de82667e3dc31b9bf885063b` |
| 中心镜像离线归档 | `5af43590537be2e2dca2ebd7fc023f5963dbd7430b854755f5ac08fc74c7d30d` |
| 中心实装 ELF | `80da352d5b87d1675a39af4ce748049fe29d4225f42ca277c6cecf3ae262c1b2` |

[发行操作](../../protocol-release.md) · [协议归档回执](protocol-release-r9/protocol-release.json) · [Cargo 本地索引条目](protocol-release-r9/local-registry-index.jsonl) · [制品摘要](protocol-release-r9/paired-artifacts.sha256) · [六件已装包摘要](protocol-release-r9/six-package.sha256)。

## 实装身份和结果

Debian 13 ARM64 OrbStack `yofc-protocol-r9-20261201`，机器 ID `01M8R4T2TBTZMB2AE5Y41ZN0YB`，Root `81:257`，boot `2ca68cd8-abd7-4447-a95b-50c54f824beb`，machine-id SHA-256 `2efa0ca9135cc4600ba85e21d4c3b97b0448e5fe3f6def681e98648f3e7761be`。JDK `21.0.13.1`。先安装 Agent，再安装 Core `228e0f2`、Networking `3f065f7`、GWT `7143fe7`、Deployment `cc7e0d8`、Wires `78a8ddd`。六包 `ii`，`dpkg --audit` 为空，`dpkg --compare-versions` 证实候选 Agent 版本高于保留的 `8faf8df` 包。

中心容器 `d3174736c2b609c7b7ddc6a356259311bdec1d55596ac87c3f176122afb1af00` 使用新卷 `yofc-proto-r9-state-20261201`。独立 PostgreSQL 容器 `9e5f22e870e7c36edfa0afd8b2965e34efcc4d467a4d38d55c467819483254dd` 使用新卷 `yofc-proto-r9-pg-data-20261201`。安装 ID `22bf0bf1-a642-4259-93b9-b88b01b7decf`。正式 pair 后，原 setup 操作 `c57f9ba0-b2c5-4f11-a21c-4359bcb29d65` 生效。

GWT 调用了 Kura 后端生成本机新密钥和 CSR `1b8f6694-c112-4fdf-a167-eb66add2307e`，方案 A 的 CA 在独立目录签发。CSR 和叶证书 SPKI 一致，叶证书 SHA-256 `588ab1335e0640ad19e6b22a678256ad418b2f634aebe075b02863aabd6c3e84`。中心 HTTPS 登记 `201`，只读核对绑定前 offline，再完成原 GWT 暂存、绑定与显式开启。实际 mTLS 连接纪元 `8ee06578-75bb-4a09-9e73-6453a4bcd060`，代际 `1`，`online=true`、`kuraAvailable=true`。

| 原任务 | 结果 |
| --- | --- |
| `agent.status` `a2c531e6-99a1-4023-8985-efa6777bfefd` | 实际返回 Agent 和 Kura 可用性及版本，原号 `SUCCEEDED` |
| `kura.configuration.list` `b6105f8b-5187-4519-9d4d-1d626328b591` | 经本机桥返回 Kura 配置列表，原号 `SUCCEEDED` |

PostgreSQL 中两个原号均保留输入和结果。Agent PID `13787`、合法 Main PID `14152` 从连接建立到通道关闭保持，`NoNewPrivs=1`。Agent 的运行能力和能力上限皆为零。Core loader、Java bridge 与实装 Agent 的摘要匹配配对输入。验证后正式关闭远程通道，Agent 与 Main 均仍 active。该 VM 后续正常停放，中心及 PostgreSQL 退出 `0`，两个数据卷、设备私钥和签发材料仍有原位置。

[真实 GWT 连接截图](protocol-release-r9/gwt-connected.png) · [真实任务原号](protocol-release-r9/live-protocol-proof.json) · [PostgreSQL 终态](protocol-release-r9/postgres-protocol-proof.txt) · [已装载荷与进程](protocol-release-r9/live-gateway-installed.txt)。

## 退出码、失败与保留

| 检查 | 退出码与结果 |
| --- | --- |
| `cargo package --frozen`、两次独立发行及 `cmp` | `0`，两份归档逐字节一致 |
| 独立 Cargo 仓库消费 | `cargo run --locked` 为 `0`，从本地 Git 索引下载正式归档并运行。篡改一字节的独立归档使 `cargo fetch --locked` 返回 `101`，Cargo 明确拒绝校验和 |
| 归档直接运行协议测试、中心和 Agent 打包测试 | `0`，分别通过 24、4、10 项 |
| ARM64 Agent `cargo build --release --locked --offline` 与正式 Debian 打包 | `0`，构建加载发行摘要对应的实际 vendor 路径 |
| ARM64 Agent `cargo test --release --locked --offline` | `0`，808 项通过，50 项跳过 |
| ARM64 中心 Docker 构建、正式 setup、网关 APT、GWT CSR/签发/登记/绑定/开关、实际任务和 PostgreSQL 核验 | 各为 `0` |

首个宿主直连隔离机的浏览器导航超时，`curl` 退出 `28`。本机临时二进制透传未通过 TLS，`curl` 退出 `35`。检查实际网关 HTTPS 后改用 OrbStack 正式 SSH 回环转发，独立 TLS 核对返回 `302` 和原证书。原场景此时尚未生成 CSR。正式浏览器链按新 CSR 原编号通过，两个回环转发随后均关闭。

[私有原始证据、发行归档及本地 Cargo 索引](../../../../.management-restart-20261201/protocol-release-r9/)。只清理本轮可重建的临时源码展开、Cargo 缓存和宿主硬链接副本。目录计量减少 `2,476,036 KiB`，同次宿主 `df -k` 可用量变化 `0 KiB`。

## 待核证

原合同中的协议 0 是中心旧 Debian 包维护协议。该结论来自 V52 记录、中心平台合同和旧版 `458fad7` 的实际维护脚本。旧 `prerm` 在新版 `preinst` 之前执行，且该历史版本先 stop 再核对任务。代码核对厘清需保护的停机窗口，父项仍待正式在线过渡与实装。此次互操作使用 Protobuf 主版本 `1`，本地 Cargo 发行有实证，外部正式发布及跨组件完整联合代际仍待核证。真实客户旧加密库迁移继续保留待办。
