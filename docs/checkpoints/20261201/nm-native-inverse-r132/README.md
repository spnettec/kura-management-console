# R132 正式退役逆向、同号查询和同 Root 冷启

2026-12-02。原父项 #3、#5、#6、#12 增补，完整通过 **3/12**（#2、#10、#11）。R102 原锁核验、R124/R128 非 root Agent 对真实 NetworkManager 的持久配置、确认和回滚继续以各自的实机证据为准。[R102](../nm-lock-r102/README.md) · [R128](../nm-native-nat-r128/README.md)

## 源码、制品与现场

Agent `3a33c9b5cfb52a618d7f54d4ffc848252f1b680a` 从登记提交离线构建，使用 Rust 1.95.0 和 `native-nonroot-v1`，发行版本 `0.1.0~r132.1.3a33c9b-1` 高于已装 R131。已核对包内 ARM64 ELF、runtime_setup、启动模板、内嵌 Java bridge、Core loader 和配对 observer。沿用已有证据的 API2 Core 与 Networking。实包保留在工作空间 `.management-restart-20261201/nm-native-inverse-r132/{agent-deb,observer-deb}/`。[制品与源码 SHA-256](artifacts.tsv) · [打包输出](agent-package.log) · [18 仓 HEAD](repositories.tsv)

单台 Ubuntu 26.04 ARM64 Parallels VM `5c2c9416-e718-4cff-b56a-3aa2ca917140`，系统 Root 为 `2050:2`，writer Root 为 `2050:2884298`，原接管号 `5721ad94-fcaa-44b6-98f9-001e6f173b94`。在完全关机时核对已保留的 R130 快照，再为 R131 当前状态新建关机快照 `b437bafd-8fb7-4451-af4d-2a7c38fd919c`。沿原初始化号正式升级，新维护号 `c84f595d-b138-409f-99a5-e8af983086f3` 从 UNKNOWN 进入 APPLIED，升级期间服务保持停止。[快照身份](retained-snapshot.log) · [升级原件](approved-upgrade.log)

## 两次实机回读

| 核验 | 实际结果 |
| --- | --- |
| 现场准备 | 错误审查摘要、错误原令牌、跳过准备均退出 1。相同摘要两次准备得到同一结果，内核和六份原件的 inode 与哈希保持。 |
| 正式执行 | 在网关初始网络命名空间内沿原号派发。首个调用退出 0，客户端丢弃返回体；同号只读查询取得完成回执，再次 apply 核对同一物理结果。 |
| 规则和独立数据 | 内核代际 3→4。120 条原规则的表达式及原生参数恢复，43 条共享规则与 2 条自动 NAT 的句柄及原生参数保持。独立 nft 读取逐条核对原布局中的 163 条规则与两条附加 NAT。 |
| 下一次冷启 | 原退役决议重建保护基线，再按新启动代实际句柄逆向。新启动代有独立派发记录和回执，内核摘要与前次相同。原号仍能读出首次回执，跨启动代使用旧摘要退出 1。重复调用两种启动入口时内核状态保持。 |
| 服务与围栏 | Agent UID 995、有效 capabilities 为 0、NoNewPrivs=1。NetworkManager、已确认三口 profile 及管理路由正常；Core 按退役围栏维持 PID 0。测试后正常关机，核对其余 VM 与运行容器身份。 |

[首次派发和调用方丢失返回体](candidate-apply.log) · [首次回执](original-receipt.json) · [新启动回执](cold-receipt.json) · [冷启服务](inverse-cold-services.log) · [冷启复核](inverse-cold-verify.log) · [核验脚本](verify-gateway.py) · [最终关机](inverse-cold-park.log)

## 回归、失败记录和剩余缺口

宿主协调器及逆向定向回归 139 通过、1 忽略。Linux ARM64 接管、原生 lineage 及变更锁回归 43 通过、3 忽略。初次测试漏计接管历史表，生产回读正确地拒绝了缺少声明的夹具；保留该声明后回归通过。一次 Cargo 命令将第二个筛选参数传给了 Cargo，修正至测试运行器后完整执行。[回归与首次失败](regression.log) · [Linux 输出](linux-inverse-lineage.log) · [命令退出码](exit-codes.tsv)

本轮验证了丢失成功响应后的同号核定。内核派发前后进程实际中断、退役后正式交还 Core 写者和再次接管仍需独立核验。原 R102 未决现场、R130 原租约、退役回执、独立 NAT 指针与旧包、快照均保留。仅清理经哈希比对、无打开句柄的暂存 ELF，目录减少 23,432 KiB，宿主可用空间实增 23,428 KiB。[空间计量](cleanup.tsv)
