# R126–R127 自动 NAT 冷启修复与保留式正式升级

2026-12-02。补父项 #3、#5、#6、#12。完整验收 **3/12**。

Agent `edbe152` 将已经确认的自动 NAT 绑定到原 NM 决策、归档回执及原接管租约。原 Networking 独立发布之后，由现行 Agent 防火墙恢复器在同一代际围栏批次中一并恢复旧防火墙和 `inet yofc_nm`，内核读回才允许原号重新绑定。新启动 intent 使用 schema 4，读取旧 schema 3 保持既有证明。新规则仅由原确认的 LAN/WAN 对渲染，只允许创建自己的表；现存同名表在启动准备被拒绝。转发系统开关仍由系统所有者设置。 [R125 基线](../nm-native-nat-cold-r125/README.md) · [制品、版本、完整提交及 SHA-256](artifacts.tsv)

沿 Parallels VM `5b335c1a-196a-4cfe-94e9-6692020944a4`，系统 Root `2050:2`、writer Root `2050:2884875`。原接管 `8bb43147-4c86-47ed-9205-ae7fcf3ca30d`；原确认 `a5fb502d-13d2-4c91-a2b0-0eb362bce589` 保持。R126 首次尝试因新包暂存为 0644 失败。第二次预检把无 Main 的 failed 当作未停，修正为与正式维护规则一致后走原号。随后定位正式维护器拒绝包中的固定 `kura-nm-startup.conf` 成员。Agent `72692b2` 把该文件纳入严格来源校验，带原版本 R126 的实际拒绝证据；Python 维护及原生审查回归 33 项通过。[预检失败](r126-guest-upgrade.log) · [停止状态](r126-guest-upgrade-private-after-failure.log) · [正式包成员拒绝](r126-guest-upgrade-stopped.log) · [实际归档成员](r126-native-archive-member.log) · [Python 回归](maintenance-tests.log)

R127 依固定原维护入口，从已校验的新 Deb 提取并核验两个控制器文件后，沿原初始化 `f6591654-bb8f-49a4-9ce1-71fad1deff7a` 和原维护号 `e5bd3647-e566-4608-b355-007e09531726` 改用修正版。官方准备留下原 `UNKNOWN`，正式 dpkg 按维护记录装入两件同版后验收 `APPLIED / unitStarted=false`。Rust 1.95 使用已发布协议 crate，ARM64 正式 `native-nonroot-v1`。Agent/observer 版本顺序、嵌入 bridge、安装 ELF、命令退出码和原材料 SHA 均核对，Core API2 和 Networking 使用原制品。[正式升级](guest-approved-upgrade.log) · [ARM64 构建](rust-build.log) · [正式打包](agent-package.log) · [退出码](exit-codes.tsv)

第一次完全关机后启动 `515316bc-d3aa-4f51-bba4-055ae6dc15cb`。实际顺序为 Networking 自主基线、Agent 模型和自动 NAT、NetworkManager、合法 Core Main。两份原 profile 自动上来，LAN `.12`、WAN `.10`，IPv4 转发为 1。`inet yofc_nm` 与原确认的表、链、接口匹配及 MASQUERADE 语义一致。Agent UID 995、cap0、NNP1，Core 持原 FD9。重复调用 `ALREADY_REBOUND` 时 Netlink 代际 3、规范全规则哈希、两族读取哈希和三份回执保持；原始 nft 输出可随瞬时计数变化。[冷启及重复调用](guest-cold.log) · [实装服务](guest-services.log)

旧包已复核实际 writer socket 接受连接并返回 `UNSUPPORTED`。新版冷启等待合法 JVM 注册后，Review 返回 `CURRENT_CORE_VERIFIED`，实机用正式 broker 将 LAN 写到 `.16` 并进入 `WAIT_CONFIRM`，原号 `0d6e57ec-93b4-4533-9d58-924edeba585b` 显式回滚 `.12` 并归档，checkpoint 回到 0。同一 NAT 表、原租约、原确认指针、两份原回执、原路由保持。随后完全关机再冷启 `1699fef7-e7a4-4b64-a23b-147677847235`，再次恢复相同语义。核实原 R125 schema 3 回执字节不变，两笔 schema 4 回执绑定相同原确认号及其 SHA-256、原租约与各自实际内核代际。[修复前拒绝](r126-guest-original-broker.log) · [冷启后 broker 实写](guest-broker.log) · [第二次冷启](guest-next-epoch.log) · [新旧谱系](guest-lineage.log)

正式源码的 Linux ARM64 NM 及协调器回归串行 452 项通过、26 项忽略。新测试覆盖确认 NAT 只创建自身表、并入原代际批次和拒绝错误内核读回及同名表。 [ARM64 回归](linux-nm-tests.log) · [测试 ELF 摘要](linux-test-binary.sha256)

同一测试 VM 每次均正常关机，既有运行现场和未决证据保留。逐包命中、multi-WAN、停机态原只读、退役和逆向仍沿原台账，四网关当前候选终验继续待核。[启动代](boots.tsv) · [最终正常关机](next-epoch-hypervisor-stop.log)

仅清理初代 R126 已确认无消费者、可从锁定源码重建的依赖对象，保留源、正式包、发行 ELF、R127 当前缓存及现场。目录计量减少 446512 KiB，同次宿主可用空间增加 1408 KiB。[空间计量](cleanup.tsv)
