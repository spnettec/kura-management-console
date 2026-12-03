# R235 激活后原号查询与新租约实际回滚

父项 #5/#6，关联 #3/#12。完整通过 **3/12**（#2、#10、#11）。本轮使用 R229 原 Debian 13 ARM64 容器 `5fbb47f13ab5`，系统 Root `1048610:13086902`、writer Root `1048610:13089544`、Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。Runtime 保留 R234 已归档旧接管号及已激活新接管号。[R234 旧入口失败](../nm-owner-archive-r234/active-generation-validation.log) · [现场身份](original-container.log)

## 正式配对制品

Agent `d95834571e91b2a98f34dced05eb7c35073f4604` 改通本机 Root UDS `network.nm.writer.handover` 的 `original`。旧入口先请求 JVM 的旧写者来源，导致激活后对新旧原号均返回 `UNSUPPORTED`。新入口先在既有锁中核对归档及当前持久回执。只有准确匹配尚未发布计划的原始导出，查询才继续使用当前注册源。未知或不匹配的 ID 直接拒绝。[源码](source-lineage.log) · [正式构建与五项回归](build-arm64.log)

正式 `native-nonroot-v1` ARM64 Agent 与同版本观察包均为 `0.1.0~r235.d958345-1`。从 320 个干净 Git 源文件及已核协议、bridge 构建。原材料维护号 `763d6ff9-b83c-4746-97e5-fbc0355bf3d4` 返回 APPLIED、`unitStarted=false`，核对 27 件实际执行载荷。[换版](formal-upgrade.log) · [实装](installed-payload.log)

| 发行件 | SHA-256 |
| --- | --- |
| Agent ARM64 DEB | `f0b3206c53662685bed61685472571454eb67057a455eb656d4458d09d7cada4` |
| 同版本观察 DEB | `de46ab0a67ce6ee7c3952238735b92501daf8609ced356a323f2f3a37d0ff47f` |

## 停机及复机同号读回

Core Main 为 0、`kuraAvailable=false` 时，本机 Root UDS 读回旧号 `041a7638-1cc5-4549-a45e-a2bdd69fd662` 的 `NM_OWNER_ARCHIVED` 和新号 `f608aa3f-2eab-4e8a-949f-704e2d9b299a` 的 `COMMITTED`。现行 broker 审查仍要求真正的 Core 所有者，停机时拒绝。复机后 Main 66912 持有合法写租约，`ORIGINAL_EPOCH` 通过。同一 UDS 再次返回相同回执，实际 broker 恢复 `CURRENT_CORE_VERIFIED`，拒绝用旧号绑定现行租约。未知号被拒，非特权 `kurad` 未取得回执。各轮读回前后比对 112 个原路径的设备号、inode、权限、文件摘要及实际完整内核规则，结果一致。[停机读回](cold-original-uds.log) · [复机](delegated-main-ready.log) · [复机读回](live-original-uds.log) · [权限](nonroot-original-authorization.log)

## 新租约实际写入、回滚和归档

通过新租约正式 broker 运行事务 `c7c6ac52-c900-430b-9e1d-54fb3abd3602`。对原 VLAN profile 将持久及运行地址从 `203.0.113.3/24` 暂改为 `203.0.113.4/24`，实测 NM 一个检查点和对端 ARP 应答。沿原号显式回滚到 `ROLLED_BACK`，检查点归零，原 profile 和两处地址均恢复 `203.0.113.3/24`，对端再次收到 ARP 应答。正式归档回执 SHA-256 为 `152ebcae396178c70c4052a20e9a4814bff7434c6b38cb66467a0459a0806a34`，新事务历史绑定新租约。旧归档、原发布快照和合计 103 份原件摘要继续匹配。[报文与事务](current-lease-rollback.log) · [持久回执](rollback-receipts.log) · [最终状态](final-runtime.log)

实机归档和交还中断、真实跨 Linux boot 继续待验。R190、R21 的原身份已核，R21 是唯一运行的测试 VM。仅清理两处可重建包暂存目录，减少 26,964 KiB，清理窗口宿主可用空间增加 26,956 KiB。正式制品和原始记录保存在 `.management-restart-20261201/nm-original-uds-r235/` 与原 R229 容器。[保护现场](protected-after.log) · [退出码](exit-codes.tsv) · [清理](cleanup-space.tsv)

本目录证据可用 `shasum -a 256 -c SHA256SUMS` 核对。
