# R237 · 先换 Agent 的协议联合代际

父项 #8 补证，关联 #3、#7、#12。已验证旧中心与后继 Agent 在正式实装中通过原绑定互操作，并继续完成中心带围栏换版。完整父项仍为 **3/12**（#2、#10、#11）。[退出码](exit-codes.tsv)

## 现场与制品

新 Debian 13.7 ARM64 systemd 容器 `55ab5befed34e851e273102825c2edcb69cd8aa0002fb3f45b70636fb9ae8b4c`，Root `1048735:13107262`，Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。网关及两代中心和 PostgreSQL 共用该隔离网络命名空间，中心和 PostgreSQL 分别使用独占工作卷。先装 Agent，再装 Core、Networking、GWT、Deployment、Wires，逐件核对 265 份执行载荷。Kura 从 GWT 生成新 CSR `01b224d9-19b7-4cfb-98e2-0d96df0f362b`，由独立测试 CA 签发。中心经正式 pair→operations，先登记再绑定。[现场](runtime-identity.log) · [容器和卷](center-identity.txt) · [正式六包](input-pins.tsv) · [初装载荷](installed-base-payloads.log) · [原 CSR](identity-in.txt)

| 制品 | 源码提交 | 标识或 SHA-256 |
| --- | --- | --- |
| 旧中心 ARM64 镜像 | `f4ad90a01c89851e3fe858b403fc252361fab1d8` | `sha256:ca70ef026f8b8c7281b9156810840effac66dea4de82667e3dc31b9bf885063b` |
| 前代 Agent ARM64 deb | `7c049a5ad808c5234ee7c13e5dd5dd8e1b64a973` | `0251f5910cb37a55b9b0b4ddc759652df9c7cc94085b1061fdbfcbc086e40ef8` |
| 后继 Agent ARM64 deb | `d95834571e91b2a98f34dced05eb7c35073f4604` | `f0b3206c53662685bed61685472571454eb67057a455eb656d4458d09d7cada4` |
| 后继中心 ARM64 镜像 | `fd1f9063b59f96f3baedf08ea8475eaa8f3db881` | `sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` |

两代中心协议源文件和后继 Agent 来源清单逐件匹配既有正式归档 `yofc-management-protocol 0.1.0`，SHA-256 `8f917123bc3b40aca824cc4fbace587d6582ad650a384d98dfa3c9f76c2587f9`。后继 Agent 实装 ELF 与独立正式 deb 制品一致；runtime profile 为 `native-nonroot-v1`。后继中心的实际 ELF 匹配 R201 正式镜像回执。旧中心镜像和后继镜像均核对实际 ARM64 和 Git 标签。[协议源流](protocol-lineage.log) · [打包来源](new-agent-protocol.json) · [中心载荷](center-successor-payload.txt) · [Agent ELF](successor-installed-elf.txt)

## 实装互操作与原数据

1. **前代中心和前代 Agent。** 原绑定代 1，以实际 mTLS 连接。中心页面发出一条状态查询，PostgreSQL 为原号 `SUCCEEDED`。该记录作为接下来的业务连续性基线。[绑定](before-registration.txt) · [数据库原记录](before-task-rows.txt)
2. **先换 Agent。** 原 GWT 关闭远程通道时原 Agent 仍 active，中心读到离线。停服务后，正式保留业务入口为维护号 `dd1a2802-b63b-4bd8-90af-4bbbbfe266c2` 签发准入。按原号解包和配置到 `0.1.0~r235.d958345-1`，读取 `APPLIED`。停机期间核对原身份、加密执行库、SQLite WAL/SHM、计划钥和远程决定原字节。显式启动后 Java Main 5154 持有正式写租约，非 root Agent 的有效 capabilities 为空。旧中心与 PostgreSQL 原容器进程身份一致，后继 Agent 在同证书、同绑定代恢复 mTLS。旧中心读回原任务，并执行两条新任务，分别为状态和快照列表。[Agent 原维护回执](agent-published-state.json) · [停机数据](agent-stopped-preserved.txt) · [旧中心进程](original-processes-after-agent.txt) · [混代任务](mixed-current-tasks.jsonl) · [实测界面](mixed-browser.png)
3. **随后换中心。** 旧中心在正式维护号 `6bad27d8-3738-4296-ab61-0160c8b263df` 冻结后退出 0。后继通过同卷 `serve-maintenance` 启动，在原围栏下受信 HTTPS READY，协议主版本 1。同号完成并解除围栏，PostgreSQL 与网关 Java Main、Agent 均沿原进程。新中心浏览器原号读回前三条任务，再完成第四条。[原冻结](center-frozen.json) · [带围栏就绪](fenced-ready.json) · [原号完成](center-maintenance-complete.json) · [末代原任务](current-originals.jsonl) · [实测界面](current-browser.png)

三阶段具有三个实际 mTLS 连接纪元。原绑定、证书、中心配置摘要、数据库密钥绑定及已存在的任务输入和结果密文保持。四笔实际 `SUCCEEDED` 输入和结果均具有真实加密封套，原任务的浏览器结果摘要前后一致。首次离线检查把 GET 回执中的数字操作枚举当作操作名，退出 1。按实际契约关联 POST 名称、任务号、GET 枚举和 PostgreSQL 原行，离线校验退出 0。复验只读取现有回执。[最终任务](final-task-rows.txt) · [加密字段](encrypted-envelopes.log) · [离线校验脚本](verify.py)

## 停放与剩余验收

四个 R237 测试容器均已退出 0，保留所有原件和两个独占卷。R229、R190、R21 的原现场核对一致，未增开测试 VM。宿主工作区目录删除量为 0 KiB，停放窗口宿主可用空间变化为 -304 KiB。更多私有原件与命令保存在工作空间 `.management-restart-20261201/protocol-agent-first-r237/`。[停放](park.log) · [卷归属](volume-ownership.log) · [R190 和 R21](protected-after.log) · [R229](r229-preserved.log) · [空间](storage.tsv)

R174 的中心先换沿原件计入。本轮补齐先换 Agent 的当前实装组合。真实客户旧加密库、其余旧中心包与实例形态、正式外部 crate 发布及剩余跨组件组合沿原台账待验。

在本目录执行 `python3 -B verify.py` 与 `shasum -a 256 -c SHA256SUMS`。
