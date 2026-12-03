# R229 · 实际 NAT 确认后的同代停机证据

父项 #5/#6 补证，关联 #3/#12。当前完整 **3/12**（#2、#10、#11）。Debian 13 ARM64 独立系统容器完成正式 Core 接管、实际 VLAN 地址变更、NAT 确认归档及 Core 恢复候选暂存。停机来源校验拒绝，交还链仍未闭环。[命令退出码](exit-codes.tsv)

## 正式实装和同号业务

工作区当前 Core `9351c9739e2a4555182b62a982ec59dad2876811`、Networking `d8c651b64ef23c3903ec9758ce3d0f6303c46049`、Agent 与配套观察包 `f248c3cd0e4f98c7a3245e7b6fe47dc8de6e5de0` 沿用前轮正式产物。先装 `native-nonroot-v1` Agent，再装 API2 Core、Networking、GWT、Deployment、Wires，265 件已装载荷核对。实装版本、存量路径和逐件复算 SHA-256 见附件。[安装配对](final-runtime-and-packages.log) · [制品与提交](verified-input-pins.log)

原接管号 `041a7638-1cc5-4549-a45e-a2bdd69fd662` 经实际 Core 主进程接管后为 COMMITTED。随后正式 writer 将独立测试 VLAN `y229edit` 的同一活动 profile 从 `203.0.113.1/24` 更新到 `203.0.113.3/24`。实际 ARP 响应、活动设备、持久配置和检查点依次核对，显式确认并按 `a55b5ad7-5a3f-467a-b2cc-6fc0bef6b8c6` 归档。NAT 保持 Kura 当前角色给出的 `y229lan4 → y229wan` 矩阵，新增有绑定归档回执的独立 `inet yofc_nm` 规则。[实际确认与归档](edit-with-authoritative-matrix.log) · [原接管终态](original-settled-records.log)

## 失败、修正与剩余缺口

首次夹具以 ICMP 测试地址时失败，核对 VLAN 与路由后改用 ARP。第二次准备缺少 Kura 角色要求的 NAT 矩阵，正式入口返回 FORBIDDEN。原地址、检查点和事务记录均核定后，使用实际角色生成完整矩阵再提交。初装监听器早到探针及最后一次误用 `kura` 包名的版本查询也记录为失败，分别等待实际监听及用 `kura-core` 重核通过。[原探针状态](edit-probe-refused-state.log) · [准备拒绝状态](edit-refused-ownership-state.log) · [退出码](exit-codes.tsv)

正常停 Core 后，正式 `stopped-source` 退出 1，报 `imported current native source changed`。对已确认的初始来源与实时规则集核对，按计数器独立归一后，65 项原声明及 163 条有序规则完全一致。当前唯一的额外对象为独立 NAT 表、链及一条与归档回执一致的 MASQUERADE。现行停机来源比较包含完整规则集和内核代际。实际启动条件只读探针也拒绝了当前来源，观察服务报原接管缺少完整内核确认。原接管号仍可读为 COMMITTED，退役回执缺席，NM 检查点清空。没有调用退役写入、逆向派发或普通快照发布。[停机入口](retire-inverse.log) · [实际差异](actual-native-source-diff.log) · [启动观察进程](settled-nat-boot-observer-diagnosis.log) · [原号核定](original-settled-records.log)

同一已装 Core 用已确认地址生成单字段候选，`stage`、`prepare-main`、`inspect-main` 均退出 0。恢复号为 `rec-7679553b-064a-4c82-b2fc-27ded642e41a`，候选 SHA-256 为 `2c303f45c5ff09e4f063ccdb3e72314f66d89b803a69b40f23854dca3a402468`。用实际安装的交还投影代码核对归档事务及两个 XML。原三份普通快照 inode 与字节一致，候选尚未发布，MainPID 为 0。[正式暂存](stage-confirmed-candidate.log) · [原件 SHA-256](retained-live-originals.log)

Core 停机后独立客户端收到原 IPv4 DHCP 地址 `192.0.2.110` 和 DNS `192.0.2.1`。IPv4、IPv6 客户端各完成 UDP 与 TCP 真实解析，独立上游收到四笔相符查询。常驻非 root Agent、NM、DHCP 和 BIND 进程未更换，DHCP/BIND 十一件历史在接管前后逐文件一致。[实际报文结果](stopped-real-packets.log) · [接管后历史](approved-history.log) · [停机历史](stopped-history.log)

下一步是使已确认且有归档回执的 NAT 变更进入原防火墙来源的正式核定。复验需区分同号授权变更和无原件的额外内核变更，继续核对退役、真实逆向、候选发布、写者交还、实际普通 Main 与再接管。R139 跨 Linux boot 的实机边界沿原台账待验。[R139 版本证据](../nm-release-lineage-r141/README.md)

## 现场与空间

R229 容器 `5fbb47f13ab5fc89f38acfb0a924243cb977c299e74dbfdce69d1ee91446dc27`，系统 Root `1048610:13086902`，writer Root `1048610:13089544`，boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。容器使用独立网络命名空间、无外部网络及无挂载卷。保留运行状态，以便复核当前内核来源。R190 原进程和 R21 原 boot 相符，未增开测试 VM。现场和私有原件在工作空间 `.management-restart-20261201/nm-handback-publication-r229/`。本轮无中间产物删除，目录清理量 0 KiB，宿主可用空间同期由 110,244,892 KiB 变为 109,440,848 KiB。[现场身份](in-place-container.log) · [R190/R21](protected-after.log) · [开始空间](df-before) · [结束空间](df-after)

在证据目录执行 `shasum -a 256 -c SHA256SUMS` 核对去敏材料。
