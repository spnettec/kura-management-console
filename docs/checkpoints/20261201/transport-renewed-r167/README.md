# R167 证书续期后继续维护已绑定网关的端点

父项 #7，关联 #3、#9、#12。原先端点维护只核对首代身份。当前正式入口复用 Agent 本身的受管续期校验，经原 native UID 只读核对候选身份、历史验收时间、原续期终态和相关回执，再由 Root 核对 Core 与 Agent 的独立副本。检查器只输出公开编号、代次和摘要。实际用 Root 直接调用退出 1，配对的低权限调用返回两代身份及一个续期终态。停机次序、现有原号及已结算执行库门禁继续按原合同执行。[原历史报告](renewed-inspection.json) · [Root 调用结果](root-inspector-refused.txt)

## 现场、配对和回归

独立 Debian 13.7 ARM64 systemd 系统容器 `f79d05ae99e3…`，Root `229:11942390`，网关 ID `yofc-r167-gw)。JDK 21，先正式安装 Agent，再安装 Core、Networking、GWT、Deployment、Wires。正式 Agent `0.1.0~r167.7c049a5-1` 从 Git `7c049a5` 重新构建 ARM64 ELF，Debian 版本高于 R166，核对所装 ELF、Python、Java bridge 和组件 JAR。包 SHA-256 `0251f5910cb37a55b9b0b4ddc759652df9c7cc94085b1061fdbfcbc086e40ef8`。Cockpit 使用 R166 安装器 Git `8947290`，中心镜像对应 `6170835`。中心、独立 PostgreSQL 及外部签发方分别保有自己的数据。51 项 ARM64 Python 回归和 31 项 Rust 登记、续期回归通过，另有四项 Rust 特定夹具测试按原配置忽略。[制品清单](live-inputs.tsv) · [Agent 制品](agent-package.log) · [Cockpit 制品](installer-package.log) · [载荷](installed-payload.txt) · [中心与卷](center-identity.txt) · [回归](regression.txt)

## 实装端点及续期

1. GWT 生成首份独立 CSR，由外部 CA 签回。中心完成 pair→operations 后先登记公开证书，再由 GWT 暂存和绑定。原网关在 `18444` 上线，真实中心界面发出状态、快照和网络三项只读任务。均为 SUCCEEDED。关闭通道并停妥服务后，真实 Cockpit 发布 `28444`，原号 `def94402-4275-4543-be13-acfcd2e3bf56`。独立回环转发承接同一中心的 gRPC，Agent 实际连到 `28444`。[首登](registration.json) · [第一次发布](first-status.json) · [实际套接字](first-socket.txt)
2. 保留第一次端点发布，通过 GWT 关闭通道并生成新密钥、新 CSR `fbbae46c-44d0-42ed-a0a1-6a2ebe078764`。外签后在真实中心界面完成原号 `b4be25ba-d995-42c6-9731-69cdd6abe0d9` 的单网关证书续期，界面下载公开回执。GWT 按原号 `f7ffd3d4-6c3c-40c5-bb33-630e323dd78b` 导入和读回 APPLIED。随后明确启用远程，第二代证书在 `28444` 实际上线。[中心原号](center-original-renewal-approval.json) · [下载的公开回执](center-public-renewal-receipt.json) · [GWT 原号](gwt-renewal-original-observation.json) · [GWT 实际界面](gwt-scheme-a-renewed.png) · [第二代套接字](renewed-alias-socket.txt)
3. 再从 GWT 关闭通道并停服。正式工具按上述两代历史核验后，管理员从实际 Cockpit 确认返回登记端口 `18444`。页面刷新读回第二笔 `42be45e7-ee13-44d2-8a67-0d483807a738`；正式入口返回 APPLIED/READY，原号引用首笔原结果摘要。重启后合法 Java Main、原脚本 provider 和恢复 HTTPS 可用。单独启用通道后，Agent PID 11394、UID 996 实际在 `18444` 连回中心，保持新证书及第 2 代。[第二笔回执](second-result.json) · [刷新复读](return-published.png) · [Main](second-main.txt) · [实际套接字](second-socket.txt) · [上线样本](second-on-center.json)
4. 首笔端点的 intent、result、published 三件原件逐字节一致，原号保留 APPLIED。第 2 代正式发布前后，Core 申请、两代 Agent 候选和原续期回执共 63 份文件摘要一致。两次核出的执行库逻辑库存一致，PostgreSQL 的原三条任务按编号、数据与代次比对一致。两份归档公开 CSR 自签名和签回证书均核验通过，两个公钥各自匹配且互不相同。[首笔原件](first-receipt-preserved.txt) · [63 件文件](renewed-history-preserved.txt) · [原任务](tasks-after.txt)

## 失败、停车及剩余

借用旧现场的 GWT 自动化假定选择已保存 CSR 后会填充用于新请求的 Original request ID 输入。两个观察失败均发生于生成新请求前。实查 Core 只有首代申请且中心仍是第 1 代离线。改为核对选中的保存项及原公开 CSR，并验证新请求的实际 CSR 后退出 0。中心续期、GWT 导入、续期后发布、实际重连及最终停放均退出 0。[原退出码](exit-codes.tsv)

关闭远程后正常停止隔离网关、中心和 PostgreSQL，唯一运行测试 VM 为 R21。只清理从 Git 和正式 deb 逐字节可复原、无消费者的暂存副本。目录减少 33,444 KiB，测量窗口内宿主可用空间增加 33,608 KiB。[停放](parked.txt) · [空间](cleanup.tsv) · [本机完整原件和制品](../../../../../.management-restart-20261201/transport-renewed-r167/)

本轮验收了续期前发布端口的连续性和续期后另行发布。跨主机名及中心发布地址维护仍按父项 #7 继续核证。完整父项仍为 3/12。用 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS` 冷核本目录。
