# R318 修复方案（代码位置已核对，待用户选向后实施）

## 现状（以 `kura-management-agent` 当前 HEAD `757e120` 为准）

| 位置 | 行为 |
| --- | --- |
| `src/firewall.rs:277` `require_forwarding((ipv4, ipv6))` | 对每个必需族读 `/proc/sys/net/ipv4/ip_forward` / `/proc/sys/net/ipv6/conf/all/forwarding`，不为 1 即 `FORBIDDEN: requested address family forwarding is not enabled by the system owner`——**设计上把 forwarding 留给系统所有者** |
| `src/nm/handover/native/lineage/boot.rs:205` `Image::forwarding_families()` | 导入策略所需的族：v4 = 原策略 ‖ 自动 NAT；v6 = 原策略（`firewall.ipv6.nat` 规则使 v6 = true） |
| `src/firewall/boot/networking.rs:216` `publish_baseline` | 共享基线发布前调用 `require_forwarding` → R318 看到的第一条 FORBIDDEN |
| `src/firewall/boot/imported.rs:79` `restore_under_guard` | 恢复前调用 `require_forwarding`（第二条 CONFLICT 由共享基线缺失引出） |
| `src/firewall.rs:295` `Firewall::forwarding_ready` | 候选应用前检查（接管时 v6=1 所以通过） |
| `src/nm/handover.rs:698` `Store::activate_inner` | 接管提交（lease + receipt + confirmed.json），**不持久化任何开机前置**；开机 companion 单元由现场脚本 `systemctl enable`（产品缺口“接管时未启用 companion 单元”已登记） |

根因：Kura 普通模式在运行时写 `ipv6 forwarding=1`；接管提交时该值为 1 所以通过，但产品没有把 `Image::forwarding_families()` 持久化，冷启后为 0 → `publish_baseline` FORBIDDEN → 恢复 CONFLICT → Core 冷启被拒。v4 forwarding 在本环境开机即为 1，所以只有 v6 暴露。

## 方向 (a)：接管提交时持久化开机前置（R319 已实机验证可行）

1. 新增 `src/nm/handover/boot_prerequisites.rs`（或并入 `native/lineage`）：`persist(image: &Image) -> Result<Value>`：
   - 读 `image.forwarding_families()`；
   - 原子写 `/etc/sysctl.d/90-yofc-nm-owned-forwarding.conf`（root:root 0644，`durable::publish_new` 风格：临时文件 + rename），内容只含必需族 `net.ipv4.ip_forward = 1` / `net.ipv6.conf.all.forwarding = 1`；
   - `sysctl -p <file>` 并读回 `/proc/sys/...` 验证；
   - `systemctl enable kura-management-nm-firewall-boot.service kura-management-agent-v2.service kura-management-nm-writer.socket kura-management-nm-observer.socket`（同时关闭“接管时未启用 companion 单元”缺口）；
   - 返回 `{schemaVersion, families:{ipv4,ipv6}, sysctlFile, sha256, units:[...]}`。
2. `Store::activate_inner`：在发布 lease 之前调用 `persist`；失败 → `FORBIDDEN: owned boot prerequisites cannot be persisted (<family>/<unit>)`，不进入 LeaseIntent（保持“未提交即无 lease”）。
3. `network.nm.writer.handover review`：增加 `bootPrerequisites: {requiredFamilies, persisted: bool, unitsEnabled: bool}`，让评审阶段就能看到“策略需要 v6 forwarding 且尚未持久化”。
4. 把 R318 的冷启失败码保留但更可诊断：`require_forwarding` 的消息附带族名与文件路径（`FORBIDDEN: net.ipv6.conf.all.forwarding is 0 (owned policy requires IPv6 forwarding; persisted file …/90-yofc-nm-owned-forwarding.conf missing or not applied)`）。
5. 测试：`src/firewall/boot/tests.rs` 增加 families → sysctl 内容、幂等重写、`sysctl -p` 失败拒绝；`src/nm/handover.rs` 单测：activate 在 persist 失败时不发布 lease；ARM64 Linux 容器跑 `test_native_lifecycle` / `test_runtime_setup`（若动了 unit 文件）。
6. 构建/交付：按 R231 保留换版路径出 agent deb（版本号高于 `0.1.0~r289.017f799-1`），新 VM 复验 R318 流程（含 IPv6 NAT 的接管 → prepare-cold → 冷启应 REBOUND）+ R317 双 WAN 回归。

## 方向 (b)：不持久化，但提前拒绝（改动小，不解决“现网双栈网关无法受托”）

1. `require_forwarding` 的 FORBIDDEN 带族名与修复提示；
2. 在 prepare-cold 的 `review`（`native-nm-firewall-boot review`）里对 `Image::forwarding_families()` 做持久化检查（sysctl.d 中是否存在对应条目且当前值为 1），缺则 `FORBIDDEN` 且不允许进入可冷启状态；
3. 评审结果同样暴露 `bootPrerequisites`。
4. 代价：含 IPv6 NAT 的网关在操作员手工持久化 forwarding 前不能被受托接管（需要文档/安装器配合）。

## 建议

(a) 为默认（已验证、覆盖现网双栈、顺带关闭 companion 单元缺口），(b) 的可诊断拒绝作为 (a) 的补充一起做。两者都需要用户核定后再改产品代码。
