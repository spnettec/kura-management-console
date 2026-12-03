# R233 交还后再次接管来源审查

父项 #5 补证，关联 #6/#12。完整通过 **3/12**（#2、#10、#11）。原 R229 Debian 13 ARM64 容器继续使用系统 Root `1048610:13086902`、writer Root `1048610:13089544`、Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。正式的旧版审查返回 `OUTCOME_UNKNOWN`，原接管号仍能查询到历史 `COMMITTED`，普通 Kura 和 NetworkManager 读取仍可用。[R232](../nm-handback-release-r232/README.md) · [旧版入口](baseline-formal-entry.log) · [现场身份](original-container.log)

## 正式配对与失败回执

Agent 本地提交 `47b3473f81e7e4c2506fb2d82180677200c1eb6a` 为交还后的正式 root 本机审查恢复正确来源。它核定旧交还回执，使用当前 Java 注册角色、当前 Core 防火墙模型、NetworkManager 与 Netfilter 双重采样形成审查结果。原写入守卫仍按已退役代拒绝新准备。319 件阶段源码与干净 Git HEAD 匹配，正式 ARM64 配对从登记的协议 crate、Java bridge 和 `native-nonroot-v1` 构建。四项定向回归通过。[源码](source-lineage.log) · [构建](build-arm64.log)

| 发行件 | SHA-256 |
| --- | --- |
| Agent ARM64 DEB | `1b2196bdcfcd5d90a47816bc1072f7fac0e4daeb95da70b472cdeed201c61b82` |
| 同版本观察 DEB | `7779f85a33197c52b5af63af83cacf9c3fab1f776f31d588f41b8e6847f53d01` |

两包同为 `0.1.0~r233.47b3473-1`，Debian 升序检查通过，原材料正式维护号 `6f8ea2c3-0b3e-4247-b49b-c611140e90f8` 返回 APPLIED 与 `unitStarted=false`，27 件实装路径与包一致。首次预检的 shell 引用错误使版本格式为空，退出 1 时原 Main 仍为 43585。修正探针后，按正式入口停机更换两包，再启动普通 Main 47269，写租约、实际 HTTPS 和原 VLAN 地址通过。[失败原件](original-preflight-shell-failure.log) · [换版](formal-upgrade.log) · [载荷](installed-payload.log) · [普通 Main](ordinary-ready.log)

## 审查结果与边界

原接管号 `041a7638-1cc5-4549-a45e-a2bdd69fd662` 仍关联交还回执 SHA-256 `6ff965abc550598146c52ee8319fed2a5f8eefae3f219744bd5d1083c490493e`。新包的首次探针在服务启动后获得 `NOT_FOUND`，同时当前普通 Main 的 NetworkManager provider 仍在完成初始化。保留 Main 47269、InvocationID `357e7d20081b47ed8bfc989b116acbe3`，待来源可读后从同一正式入口复验。审查返回 `HANDBACK_RELEASED`、实际内核代次 84、120 条原规则、58 条链，当前来源 SHA-256 `ed53b109a063426877b7f754731b5bf789ce7be662c82d33ee58436dff6362d6`。实际 `preparationReady=false`、`ownerGrant=false`、`kernelEffect=false`。[首次响应](recommission-review.log) · [当前来源与拒绝](recommission-review-ready.log)

用独立新 ID `53dfa962-f15e-48b5-b2d2-c23b079e518a` 和该来源摘要调用正式准备入口，返回 `FORBIDDEN`，未派发。原号历史查询仍返回同一 `COMMITTED`。审查前后 64 个 writer 原路径的设备号、inode、权限、所有权和文件摘要保持，Netfilter 全表和 NM 检查点清单保持。包括普通参数、发布快照和原围栏原件的 62 个摘要均复核通过。独立 Agent 非 root、capabilities 为空，NetworkManager 维持原 PID，编辑 profile 和 `203.0.113.3/24` 仍一致。[查询探针](review.py) · [最终运行与原件](final-runtime.log)

## 下一项验收

下一步实现并验证旧代状态的正式归档，以及为新接管准备切换当前状态槽。旧 `nm-ownership`、`nm-template`、`firewall` 和 `nm/nat-confirmed.json` 的引用覆盖租约、模板、逆向、防火墙和 NM 历史。新代须能使用正式准备、围栏、普通启动配置和激活入口，同时旧号可独立读回。真正的再次接管、新旧租约隔离、实机中断和跨 Linux boot 仍待验。这轮保持 R229 普通运行供续接，R190/R21 的原 Root 与启动身份已核，R21 是唯一运行的测试 VM。清理两处可重建打包暂存目录，目录减少 26,844 KiB，清理窗口宿主可用空间增加 26,832 KiB。正式制品与本机未去敏原件分别留在 `.management-restart-20261201/nm-recommission-r233/` 和原 R229 容器。[退出码](exit-codes.tsv) · [保护现场](protected-after.log) · [清理计量](cleanup-space.tsv)

本目录证据可用 `shasum -a 256 -c SHA256SUMS` 核对。
