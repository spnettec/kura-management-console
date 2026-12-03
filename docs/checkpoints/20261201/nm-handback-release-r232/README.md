# R232 原号写入权交还与普通 Main 复机

父项 #5/#6 补证，关联 #3/#12。当前完整通过 **3/12**（#2、#10、#11）。R232 在同一个 Debian 13 ARM64 原 R229 系统容器内消化 R231 已批准计划。系统 Root `1048610:13086902`、writer Root `1048610:13089544`、Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。未额外启动测试 VM。[R231](../nm-handback-release-r231/README.md) · [现场身份](original-container.log) · [退出码](exit-codes.tsv)

## 正式配对换版

Agent 本地提交 `b284e8666e04eb713cc12f96c8e7554c29475fa7`。核对 319 件正式阶段源码对应干净 Git HEAD，使用 Rust 1.95、正式协议 crate、登记的 Java bridge 和 `native-nonroot-v1` 构建 Agent ARM64 包与同版本观察包。四项定向回归通过，包含保留文件的中断续接与同字节异 inode 拒绝。两个包同为 `0.1.0~r232.b284e86-1`，经 Debian 顺序检查及原材料维护号 `7ead98c3-ca68-41b8-9f6d-61f5569e371f` 正式就地更新，状态 APPLIED、`unitStarted=false`。逐件核对 27 个实装路径。Core 与 Networking 继续使用原登记配对。[源码](source-lineage.log) · [构建](build-arm64.log) · [换版](formal-upgrade.log) · [实装](installed-payload.log)

| 发行件 | SHA-256 |
| --- | --- |
| Agent ARM64 DEB | `98e7d4184f08d8c2bb560985e962953910af3b0f3f6bb6daed221d65e9fc6ad0` |
| 同版本观察 DEB | `adbfa04a2cb0e921bedd38d262f20e8e84f2c4413708b6a59a47834ad24059ec` |

## 原号发布与交还

原接管号 `041a7638-1cc5-4549-a45e-a2bdd69fd662`、NM 事务 `a55b5ad7-5a3f-467a-b2cc-6fc0bef6b8c6`、Core 恢复号 `rec-7679553b-064a-4c82-b2fc-27ded642e41a`。错误审查摘要退出 1，未签发执行 intent。正确摘要经 `native-nm-startup handback-release-apply` 退出 0。真实 Netfilter 代次 83→84，只移除已归档的 `inet yofc_nm` 表、链和规则，表外 229 条原 JSON 记录逐项相同，包含 Kura 的 `ip nat/postrouting-kura`。普通 JVM 参数从 inode `13089044` 的原备份重新发布，四个原围栏和 Agent 参数原件沿各自 inode 在相邻归档位置保留。40 件原静态材料按原摘要核对通过。[实测回执与文件](release.log) · [原材料](retained-after.log)

原号查询、再次调用 apply 以及普通 Main 就绪后的原号查询均返回同一 `NM_HANDBACK_RELEASED`，内核未再次派发。完成回执在原 Root 的 inode 为 `13097813`，文件 SHA-256 为 `6ff965abc550598146c52ee8319fed2a5f8eefae3f219744bd5d1083c490493e`。普通 Main 的准入经原安装的观察服务返回 `HANDBACK_RELEASED`。[交还命令](release.py) · [普通 Main 后的读回](original-after-main.log)

## 普通 Main、实际 provider 与原数据

由已安装的 systemd 入口启动普通 Main。首个探针待租约时间不足，退出 1。保持同一 Main 和 InvocationID，用只读续查验证 Main 43585、写租约 fd 9、`kurad`、`NoNewPrivs=1`、仅 `CAP_NET_BIND_SERVICE`、HTTPS 302。实际 Main 使用 NetworkManager D-Bus provider，仍读取原 profile UUID 与 `203.0.113.3/24`。NetworkManager PID 3695 持续运行，Agent 非 root、有效 capabilities 为空。发布快照 inode `13094463` 与 SHA-256 `2c303f45c5ff09e4f063ccdb3e72314f66d89b803a69b40f23854dca3a402468` 保持。交还后的实收 DHCPACK 仍为 `192.0.2.110`，IPv4/IPv6 的 UDP/TCP DNS 四笔均命中原上游。[首次探针](ordinary-main.log) · [同一 Main 只读复验](ordinary-main-readonly.log) · [报文](ordinary-dhcp-dns.log) · [最终进程](final-runtime.log)

## 剩余范围

仍需从普通 Main 在保留历史的同 Root 上发起新接管，核证新旧租约及历史的隔离，并补交还过程的实机中断和真实跨 Linux boot。R190 原容器 PID、Root 与启动时间及 R21 的原 VM Root 和 boot 已核。仅清理两处可重建包暂存目录，减少 26,808 KiB，清理窗口宿主可用空间增加 26,796 KiB。正式包、原始回执和现场存放在 `.management-restart-20261201/nm-handback-release-r232/` 及原 R229 容器。[保护现场](protected-after.log) · [清理计量](cleanup-space.tsv)

本目录证据可用 `shasum -a 256 -c SHA256SUMS` 核对。
