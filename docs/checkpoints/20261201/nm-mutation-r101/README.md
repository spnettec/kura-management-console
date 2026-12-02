# R101 实机 NetworkManager 检查点、写入与回滚

2026-12-02。父项 #3、#6、#12 补证，完整父项 **3/12**。

## 来源和现场

| 项目 | 实测身份 |
| --- | --- |
| 隔离 VM | Parallels `9d652d56-2d13-4fe9-82c6-8a6318abcf77`，Ubuntu 26.04.1 LTS ARM64，2 GiB |
| 系统和测试 Root | 系统 Root `2050:2`，boot `d052d1da-e119-4711-aff6-7d50a29731cb`。首次事务使用 `/srv/yofc-r101/transaction-evidence`，新用例使用 `/srv/yofc-r101/transaction-fixed` |
| 系统后端 | NetworkManager `1.54.3-2ubuntu3.2`，测试口 `enp0s6` 为 host-only virtio Ethernet，主网卡 `enp0s5` 路由全程保持 |
| 正式两代制品 | Agent `25065ba` → `c0940a9`，Rust 1.95 ARM64，以发布的协议 crate 和相同 Java bridge 构建 `native-nonroot-v1` Agent 与同版本观察包。升级验证 Debian 版本顺序、安装载荷和运行 ELF 摘要 |

克隆从 R37 关机测试快照创建。新克隆的专用快照在完全关机时还原并核证。R37 原快照与其他现场的运行状态在操作前后逐项核对。[克隆身份](parallels-clone-after-restore.json) · [原 VM 前](parallels-source-before.json) · [原 VM 后](parallels-source-final.json) · [新机器身份](identity.txt) · [源码](lineage.tsv) · [四个 DEB、ELF 与两个验证器的 SHA-256](artifacts.tsv)

## 写入和回滚

协调器用固定操作类型构建检查点、持久配置写入、设备应用、回滚和确认。派发及核定绑定原 D-Bus 握手 GUID、总线 ID 与服务唯一名。检查点仅含已审核设备。持久写入的 `Update2` 使用 `TO_DISK | NO_REAPPLY` 与持久版本 CAS，`Reapply` 使用独立的非零设备应用版本。虚拟网卡的实际 D-Bus 接口与 NetworkManager 的持久载荷参加实测。[Update2](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.Settings.Connection.html) · [Reapply](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.Device.html) · [初始有线配置](wired-source.txt)

- 首次真实写入和设备应用通过。回滚回复后 NetworkManager 仍在激活原配置，两次读取期间设备状态变化。原号 `17332bc0-9e2b-4822-a01f-84ec55423c38` 保留为 `ROLLBACK_RUNNING`，明确记录已派发。随后核对实际地址已回原 `192.0.2.10/24`，检查点已消失，原日志与意图保持。修复版在已收到回滚应答后有界复读，并在进入终态前再核对原 D-Bus 绑定。[首次失败](first-rollback.log) · [当时实际状态](first-rollback-actual.log)
- 直接换包被正式维护闸门拒绝。实际状态为旧 Agent 已配置、新观察包已解包，NetworkManager 仍运行，原事务摘要通过。随后用原初始化号和受审查的后继包执行 `prepare-source-update`、正式 dpkg 解包配置、`complete-source-update`。原维护号 `00b009cc-b961-4f5d-bed9-23f07547ea0c` 从 `UNKNOWN` 到 `APPLIED`。Agent 数据库 inode、原事务文件及 NetworkManager PID 保持。新版 Agent 专用 UID、cap0、NNP1，正式观察入口可读，远程 OFF。[首次换包失败](initial-upgrade-refusal.log) · [实际 dpkg 状态](partial-upgrade-actual.log) · [正式续配](official-upgrade.log) · [维护终态](agent-source-update-status.json) · [安装后观察](installed-r101.2-preview.json)
- 在同一 Root、boot 和原操作号核证第一次回滚。检查点前后均为空，原号终态 `ROLLED_BACK`。再使用独立测试 Root、新配置 UUID `2d6b05cd-d7dc-4c85-90ba-8b5a0028dbaf` 创建两个新操作。回滚恢复存储与设备地址 `192.0.2.10/24`，确认保留存储与设备地址 `192.0.2.30/24`。核对实际内核地址、空检查点、原主路由和三份与原意图绑定的回执。[同号核定和新实测](live-retest.log) · [实际最终状态](final-backend.log) · [原号回执](17332bc0-9e2b-4822-a01f-84ec55423c38.receipt.json) · [回滚新回执](d980c672-2627-40a1-8503-dded9250679c.receipt.json) · [确认新回执](9854adcb-0c4c-4b76-886a-d5fc5edbad7a.receipt.json)

最初的非零版本单测在准备基线时就给入零版本。调整测试使基线先读成功，再在准备前给入零版本，验证原观察门禁正确拒绝且无日志或检查点。修复版协调器回归 **131 项通过**。首次最终证据导出使用了错误的回执哈希字段，按实际 `terminalReceiptSha256` 更正并复核三份原件。[回归](test-results.txt) · [退出码](exit-codes.tsv)

实际系统 D-Bus 和原协调器完成上述动作。测试验证器提供隔离的 Kura 委托和 NAT 夹具，正式非 root Agent 的写入入口仍返回 `UNSUPPORTED`。后续需将验证过的五种动作接到正式窄委托及实际 Kura 写入所有权，验证真实 NAT、未决事务的 R017 停机门禁和当前四网关发行变体。原三类外部延期继续照台账执行。

R101 已正常关机并保留。R21 网关、R35 容器及其他原 VM 现场前后身份核对通过。清理限于两次构建可重建且无消费者的 checkout、target，保留两个版本的 DEB、ELF、源码归档和验证器。目录减少和宿主实际可用空间分别记录。[停放](parked.txt) · [空间](cleanup.tsv)
