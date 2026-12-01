# 父项 #3、#8、#12 当前六件制品与四网关终验现场

## 当前源码和制品

R24 锁定 18 仓的实际 heyoulin-kura 提交。在独立 checkout 与独立 Maven 缓存先构建 PLC4X Java 入口，再用 JDK 21.0.13.1 运行现行 `build-all.sh`。本次生产打包跳过测试，17 次 Maven reactor 均成功。ARM64 独立构建 Rust Agent 和 Rust/React 中心镜像。 [18 仓 Git](release-r24/source-lineage.tsv) · [工具链](release-r24/toolchain.txt) · [17 次构建](release-r24/build-all-stages.txt)

最新 Console 重新归档协议时，0.1.0 新归档与已有校验和不同。在两个归档的 10 个文件逐项验证，差异仅为 `.cargo_vcs_info.json` 的清单提交，Git 的协议源码无差异。Agent 正式暂存使用已有 0.1.0 归档 SHA-256 `8f917123bc3b40aca824cc4fbace587d6582ad650a384d98dfa3c9f76c2587f9`。Linux ARM64 离线构建得到与已验证发行相同的 ELF，再按 `native-nonroot-v1` 正式打包，核对当前 Networking 构建的 Java 桥和 Core 包内 loader。 [归档差异](release-r24/protocol-archive-content.txt) · [Agent 载荷证明](release-r24/agent-provenance.json) · [中心镜像](release-r24/console-image-lineage.txt)

全量构建产生的七份 reader JAR 与已验收的同代安装包在 JAR 成员核对中只有 `META-INF/MANIFEST.MF` 差异，抽查 crypto 清单仅 Bundle-Version 的构建 qualifier 不同。使用已审查的 qualifier 从同一源码重编 Core 并正式打包，精确绑定四份前代发布清单。最终 Core 版本 `6.0.0+api2~git20261201115417.6abcb4f-1`，SHA-256 `6f3f1f19e30c43ad9f32cfa5aca7e9a3b99dbf37ac3367b801055077ab60914e`。Core 和 Agent 的 Debian 版本实际比较均为正向。 [构建差异](release-r24/core-rebuild-reader-entry-delta.tsv) · [Core 清单样例](release-r24/core-rebuild-crypto-manifest.diff) · [前代清单](release-r24/release-predecessors.sha256) · [六件制品摘要](release-r24/six-candidate.sha256) · [Debian 包合同](release-r24/all-six-controls.txt)

## 实际隔离部署现场

旧脚本的三个 OrbStack 名称均不存在，旧中心和 PostgreSQL 容器没有同名消费者，原 `docker_console-data` 卷仍在，保留。旧 Parallels 测试机为 suspended，另一个方案 A 现场正在运行，关机快照有明确 UUID。Parallels 对正在运行的母机拒绝从其关机快照克隆，退出 255。根据已核对的官方 ISO 建立独立 R24 Ubuntu ARM64 虚拟机 `{52d50198-846e-4004-8c83-8f1a5e7a1419}`，独立磁盘、NAT MAC、禁用宿主共享目录，已启动到安装介质。原两个 Parallels 测试机维持原状态。 [旧目标和卷](release-r24/deployment-existing-targets.txt) · [原快照](release-r24/parallels-source-snapshot.txt) · [拒绝克隆](release-r24/parallels-clone.log) · [新 VM](release-r24/parallels-new-config.txt)

Docker 中心和独立 PostgreSQL 使用新的网络、容器和专用卷。旧签发镜像标签缺失，首次部署在资源创建前退出，重新构建 ARM64 签发镜像后通过。当前中心镜像 `sha256:a1a5d51709a25c22d92a87f3741ad275beaa82b412b84def8eeaba338d842a69`。安装 ID `9e8de7a5-5eef-4704-af54-d39788bf4407`，先 pair 再执行原 setup operation `cd69e36a-a4dd-4948-b27d-1fd55ed740ef`。实际 PostgreSQL readiness 和通过根证书校验的中心 HTTPS 健康响应均通过。 [容器身份](release-r24/live-center-services.txt) · [卷归属](release-r24/live-center-volumes.txt) · [初始化回执](release-r24/isolated-center-setup.txt)

三个新的 Debian 13 ARM64 OrbStack 网关有独立 VM ID、Root、boot 和机器身份。当前部署从实装 GWT 的 Kura 后端为每台生成新 CSR，外部签发公开叶证书，中心登记后再由 GWT 使用原申请绑定。历史 2026-11-27 的 OpenSSL keygen 脚本保留为历史。 [网关 1](release-r24/yofc-r24-gw-1-guest.txt) · [网关 2](release-r24/yofc-r24-gw-2-guest.txt) · [网关 3](release-r24/yofc-r24-gw-3-guest.txt)

三台先装 Agent，再装 Core 和 Networking、GWT、Deployment、Wires。六件均已安装，`dpkg --audit` 为空，loader、桥、两份 API JAR、ELF 与 Core 清单的摘要均核对。正式本地授权完成后，NetworkManager 独立运行，Java Main 使用 `kurad` 并持有写租约，三个 Agent 以 UID 500、零 capability 和 `NoNewPrivs=1` 运行。安装批处理首发因 zsh 保留变量退出，在实际三台上确认未写入后重跑。三台后续的安装退出 1 源自过早观察启动进程，真实 Main 就绪后同 Root 只读复核均退出 0。 [网关 1 实装](release-r24/yofc-r24-gw-1/installed-payloads-and-authorities.txt) · [三台进程样例](release-r24/yofc-r24-gw-3/ready-yofc-r24-gw-3.log) · [命令退出码](release-r24/exit-codes.tsv)

## 当前实际上线结果

| 网关 | GWT 原 CSR 申请 | 实际状态 |
| --- | --- | --- |
| Debian 13 网关 1 | `6ad09b42-b23a-471d-9387-42310915ba93` | `online=true`、`kuraAvailable=true` [中心回读](release-r24/yofc-r24-gw-1/online-yofc-r24-gw-1.json) |
| Debian 13 网关 2 | `ad407eea-9700-4762-aaed-5b8686d0e7ef` | `online=true`、`kuraAvailable=true` [中心回读](release-r24/yofc-r24-gw-2/online-yofc-r24-gw-2.json) |
| Debian 13 网关 3 | `b57f7d75-d893-4cf2-873f-621ddd0f9004` | `online=true`、`kuraAvailable=true` [中心回读](release-r24/yofc-r24-gw-3/online-yofc-r24-gw-3.json) |
| Ubuntu 26.04 Parallels 网关 4 | 待生成 | 测试机已进 Ubuntu 安装器，待完成系统安装、独立关机基线及正式登记。 [实际画面](release-r24/parallels-r24-installer.png) |

三个 CSR 自签名通过，每个 CSR 与签回叶的 SPKI 完全一致，三机 SPKI 各自不同。独立 PostgreSQL 三行均为绑定代际 1、各自不同连接纪元，只有公开叶证书登记，均报告上线和 Kura 可用。首台浏览器代理曾指向不存在的测试机名称，在导航前中止，修正后沿同一已装现场生成新 CSR。后续中心只读观察器因 API 未返回连接纪元字段退出，重新读取 API 的实际在线状态，并从实际数据库核对连接纪元。三台中心登记先于 GWT 绑定，中心未收到私钥。 [SPKI](release-r24/distinct-csr-spki.tsv) · [实际 PostgreSQL](release-r24/pg-gateway-readback.csv) · [GWT 绑定截图](release-r24/yofc-r24-gw-1/gwt-scheme-a-bound.png)

当前四网关部署点实际通过 **3/4**。完整父项仍为 **1/12**，仅 #2 单网关方案 A。保留三个运行网关、独立中心和 PostgreSQL、Parallels 新旧现场、各制品与原件。四网关正式终验和最终 HTML、PPTX 待该 Ubuntu 网关按相同合同上线后补齐。
