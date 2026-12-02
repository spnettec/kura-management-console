# R124 原生双网口的自动 NAT 写入、确认和回滚

2026-12-02。补父项 #3、#5、#6、#12。完整验收 **3/12**。

独立 Ubuntu 26.04.1 ARM64 Parallels VM `5b335c1a-196a-4cfe-94e9-6692020944a4`，关机快照 `17ecb9de-0a8f-4d70-8730-fb31069f63b0` 还原核对后启动至 `d31da099-7df3-4453-a73c-d8117b86467b`。系统 Root `2050:2`，writer Root `2050:2884875`。先装正式 Agent 和 observer `94aeae8`，再装 Core API2 `5be18a5433` 和 Networking `017fe03`。四份正式制品来自 R123 配对清单，逐个 SHA-256 相等，已装 bridge、API2 JAR 和运行 ELF 核证。[制品](artifacts.tsv) · [快照](clone-after-restore.log) · [机器身份](new-identity.txt) · [终态实装和权限](guest-final-observation.log)

用 DEB 内 JDK 21 目标 API 和 Equinox ABI 编译临时 OSGi 夹具，经过实际 Kura ConfigurationService 一次建立 LAN `enp0s6` 和 WAN `enp0s7` 角色。两者均是独立 host-only virtio Ethernet 和已激活的持久 NM profile。管理口不加入角色与 broker 范围。普通 Kura 持久化了角色及 NAT 标志，实际 IPv4 forwarding 为 1，原 `postrouting-kura` 对 WAN 的 MASQUERADE 存在。夹具查询在异步配置通知完成前退出 32，后续只读核对真实快照、内核、活动 profile 后卸载临时 bundle。两次 Telnet 协商、一次实际提示符解析和首次 DEB 路径失误均在本次原件中保留。[夹具](NatFixture.java) · [已装载荷的夹具摘要](nat-fixture-jar.sha256) · [角色终态](guest-role-after-async.log) · [退出码](exit-codes.tsv)

原 `8bb43147-4c86-47ed-9205-ae7fcf3ca30d` 完成导出、双围栏和 native 转交。全内核 160 条规则保持，117 条原规则取得接管标记，43 条共享规则逐条验证。策略初始化修订 1，Core Main 从 25142 合法切换到 31917，并持原 FD9；原接管租约 `COMMITTED`。Agent UID 995、cap0、NNP 1，中心通道关闭。[共享规则](guest-flood-proof.log) · [原接管](guest-transfer.log) · [正式受管启动](guest-startup.log)

相反方向的 NAT 提案被角色校验拒绝。未创建事务、检查点或 Agent NAT 表。正式 broker 创建两笔新事务，实际 NetworkManager 进入一个 checkpoint，内核出现精确 `iifname enp0s6 oifname enp0s7 masquerade`。

- `052f8f6d-946c-48a8-a3fa-f6a178eda1c9` 实写 LAN `.11`，原号回滚到 `.10`，本笔创建的 `inet yofc_nm` 消失，checkpoint 归零并归档。[待确认内核见证](kernel-nat/rollback-pending.json)
- `a5fb502d-13d2-4c91-a2b0-0eb362bce589` 实写并确认 LAN `.12`，checkpoint 归零，NAT 表保留，确认指针绑定了归档回执的 SHA-256。首个汇总探针在确认归档之后误读 JSON 字段而退出 1，随后只读沿原号核验真实 camelCase 指针、两份已归档回执、原接管租约及同一内核见证。实际 broker Source 在归档后仍读通。[原日志](guest-nat-live.log) · [终局只读复核](guest-nat-terminal-readback.log) · [确认内核见证](kernel-nat/confirm-settled.json) · [正式 Source](guest-nat-final-source.log)

两笔事务中，原租约、规则内容与顺序、WAN profile 及管理口路由保持。原转交的 legacy NAT 与新 `inet` 表同时存在，本轮证明安装的 kernel 规则、落地和回滚，后续仍要验证逐包命中与多 WAN、冷启、退役和逆向。R124 已由来宾正常关机，外围关机包装器将带空格的行数当作字符串退出 1，实际来宾关机和 hypervisor 两条记录均核对通过。原环境和未决证据保留，仅清理已经封入可重建 JAR 的无消费者临时 class。[正常关机](hypervisor-stop.log) · [空间变化](cleanup.tsv)
