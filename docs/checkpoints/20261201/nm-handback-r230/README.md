# R230 · 原 R229 退役逆向与 Core 快照正式发布

父项 #5/#6 补证，关联 #3/#12，完整 **3/12**（#2、#10、#11）。沿 R229 原 Root、原接管号、原 NM 归档事务和当前 Linux 启动代，依次通过原来源登记、退役、内核逆向、Core 单字段快照正式发布及实际服务回读。[退出码](exit-codes.tsv) · [现场身份](original-scene.log)

## 修复、配对制品与保留换版

Agent `a71e2b6aa4ac258da07374b631a91fae9394cf15` 增加已停 Core 的正式 NAT 来源观察。以原租约和 NM 归档回执限定首次 NAT 创建，要求 81→82 的紧邻代际、表外完整原声明和规则、NAT 原始 Netlink 表达式全部匹配。通过原审查登记后，物理来源写入现有防火墙历史，逻辑修订仍为 1。以同号同输入查回结果。[安装 README](../../../../../kura-management-agent/README.md) · [原失败](../nm-stopped-nat-r229/README.md) · [实际观察](stopped-nat-original.log)

从登记 Git 提交、发布版协议 crate 及原 Java bridge，在缓存复用的 ARM64 Rust 1.95 容器用 `native-nonroot-v1` 正式打包。相关回归 96 通过、3 跳过，最终提交的精确新增回归通过。Debian 版本从 `0.1.0~r225.f248c3c-1` 升到 `0.1.0~r230.a71e2b6-1`，Agent 与观察包版本完全配对，原 API2 Core `9351c9739e` 和 Networking `d8c651b` 沿用 R229 已核制品。[ARM64 回归](full-arm64.log) · [最终构建及包元数据](build-arm64.log) · [制品 SHA-256](artifacts.tsv)

正式材料保留换版 `518cf595-8735-47fd-968e-5db837258432` 达 APPLIED，包处理时 `unitStarted=false`。原来宾 Root 和启动代保持，随后通过 systemd 恢复 Agent。比对两个后继包的 21 件实装载荷，6 件文档落在容器既有 dpkg 排除规则内。运行 ELF SHA-256 为 `1c98b5324ec535a340d8a81d3baf0af889c4892537cd06593e1b4f615f7aa296`。[正式换版](upgrade-original-owned.log) · [载荷](installed-executable-payload.log)

第一轮构建探针缺少镜像内 Rust 工具链路径，修正路径后第一次筛选未命中测试，再以实际模块名运行。首次转存的 Debian 包由宿主 UID 501 持有，维护入口在发布意图前拒绝。实查两个旧包仍正常安装，原维护号无意图、无回执。将该轮两份转存包确认为来宾 root 所有并复算内容摘要后，沿原维护号完成升级。首次载荷核对按全包检查时触及实际 dpkg 文档排除项，随后保留该证据并完成实装配对。[失败命令](exit-codes.tsv) · [原拒绝状态](upgrade-refused-state.log) · [容器文档排除](payload-doc-filter.log)

## 原号退役、逆向与发布

- 原接管 `041a7638-1cc5-4549-a45e-a2bdd69fd662`，原 NM 事务 `a55b5ad7-5a3f-467a-b2cc-6fc0bef6b8c6`。错误 NM 号及变更审查摘要的提交都退出 1。原审查登记后同号查回 `OBSERVED`，内核代际保持 82，正式停机来源读到 `STOPPED_SOURCE_VERIFIED`，原 Core 启动条件的独立观察返回 `ORIGINAL_EPOCH`。[原号登记](stopped-nat-original.log) · [启动条件](admitted-stopped-core.log)
- 原号正式退役后，逆向只派发一次，回读代际 83，恢复 120 条原规则、保留 44 条当前规则。沿原归档事务核验持久和已应用地址、原逆向回执及同一启动代后，获得 `RETIRED_HANDBACK_SOURCE_VERIFIED`。[退役及实际读回](retired-publication.log)
- 已装 Core 沿原恢复号 `rec-7679553b-064a-4c82-b2fc-27ded642e41a` 两次读回相同审查，仅允许发布 `net.interface.y229edit.config.ip4.address`。正式发布 `snapshot_1796320286122.xml`，同号查询返回同一 `NM_HANDBACK_PUBLISHED`。已发布文件 `1048610:13094463`，SHA-256 `2c303f45c5ff09e4f063ccdb3e72314f66d89b803a69b40f23854dca3a402468`。原三份普通快照 inode、SHA-256 保持，正式恢复选择缺席。[发布与同号核定](retired-publication.log) · [真实回执摘要](final-publication-records.log)

## 数据连续与剩余范围

发布后原活动 VLAN profile `f50f892a-78c7-477f-bdcd-9f54e0dae7c4` 继续使用 `203.0.113.3/24`，真实客户端收到原 DHCP `192.0.2.110` 和 DNS `192.0.2.1`，IPv4/IPv6 的 UDP/TCP 共四笔经独立上游实收。DHCP、BIND、NetworkManager PID 与接管前相同，升级后 Agent 以 UID 996、空有效 capabilities 和 NoNewPrivileges 运行。原 28 件静态原件逐件相符，动态租约文件因本轮真实续租更新，到期时间随之更新，地址和客户端收到的配置保持。[报文结果](published-real-packets.log) · [原件](retained-immutable-originals.log) · [最终状态](final-state.log)

正式发布证明返回 `ownerGrant=false`，发布后安装版 Core 条件仍按退役围栏拒绝普通 Main。写入权正式交还、合法普通 Main、再次接管及真实跨 Linux boot 仍待验。这里的 `ORIGINAL_EPOCH` 发生在退役前，退役后的实际门禁以发布后回执为准。[发布后门禁](published-boot-boundary.log)

R229 仍保留运行以维持已核定的物理来源。系统 Root `1048610:13086902`，writer Root `1048610:13089544`，boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`，独立网络命名空间及零挂载卷。R190 和 R21 的原进程或 boot 保持，未增开 VM。清理仅限两个已核可重建的 `.deb` 打包暂存目录，目录减少 26,644 KiB，清理窗口宿主可用空间增加 26,664 KiB。最终宿主可用 109,333,024 KiB。原始命令和正式包保存在 `.management-restart-20261201/nm-stopped-nat-r230/`，来宾原件仍在 `/srv/yofc-r229/` 和正式状态目录。[保护现场](protected-after.log) · [容器身份](retained-container.log) · [空间计量](cleanup-space.tsv)

可用 `shasum -a 256 -c SHA256SUMS` 核对本目录去敏材料。
