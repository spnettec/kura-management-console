# R176 · linked-runtime Main 正式迁移与 H2 数据续接

父项 #9，关联 #3、#4 和 #12。新 Debian 13.7 ARM64 systemd 容器，独立 Root `240:12098792`。先装非 root Agent，再装 Core、Networking、GWT、Deployment、Wires、Cloud。正式 Cockpit 337 安装器同工作树现行包装源码。Core 使用登记的 JDK 21 正式包，由 `7cbf79b` 升至 `74ac9271a9`。本轮保留前代 Agent `7c049a5` 及其本机授权。当前 Agent `cd6c083` 的联合换版证据在 R174。 [现场](scene.log) · [制品](stage.log) · [源码与工具链](release-gate-inputs.tsv) · [R174](../protocol-lineage-r174/README.md)

## 实装结果

1. 管理员用与已装 Core 逐字节相同的定义启用实际 `linked-runtime`。JDK 21 测试 bundle 从已装 GWT 具名工厂入口创建文件型 H2 provider。已装 `H2DbService` 写入带原配置操作号的一条业务记录，读回 `17621`。同一 source 在当前 Git 没改生产代码。[原 Main、真实 provider 和配置回执](linked-and-seed.log)
2. 活动 Main 上试图迁移时，待装包的正式 `preinst --migrate-linked-main` 返回 1，Main、启动选择和原链接保持。实际 Cockpit 拒绝发起 R017，未生成维护号。管理员在 Cockpit Services 正常停 Main。已装 Networking 的 drop-in 仍在时，正式入口拒绝并保留原链接。先正式移除 Networking，按同一路径运行 Core 配对迁移，再用同一正式 Networking DEB 重装。原 launcher 源文件、已停机 H2 文件和重装后的 drop-in 摘要均匹配。vendor Main 成为 `disabled` 且保持停机，NetworkManager active。[运行中拒绝](active-migration-refusal.log) · [Cockpit 拒绝](linked-r017-refusal.png) · [停机](linked-stop.png) · [有 drop-in 的拒绝](linked-migration.log) · [正式迁移与重装](linked-migration-cohort.log)
3. 从 Cockpit Services 重新启动已配对的 vendor Main。未确认时不派发维护。实装 R017 显式停机后获得唯一维护号，Core、Agent 和两个材料 socket 实际停妥。按原回执执行 Debian 后继解包和配置。配置后仍按原号显示 STOPPED，原停机回执和 H2 文件摘要不变。Main 保持 `disabled`，无自启。[原号](browser-stopped.json) · [停机观测](stopped.txt) · [解包](unpack.log) · [配置](configure.log) · [原号停妥](configured.txt)
4. 新 Cockpit 会话从同号独立激活。合法 Java Main、FD 9 写租约和恢复 HTTPS 200 核验通过。以生产 H2 provider 读取同一配置号、同一数据库与原业务行，数值仍为 `17621`。Core 后继的 API2 和 API JAR，以及七包 273 件载荷均与正式输入核对。[激活](gateway-activated.png) · [原回执摘要链](final-original.log) · [Java Main](native-main.log) · [真实 H2 业务读取](storage-after.log) · [API2](package-api2.log) · [装机载荷](installed-payload.log)

首次 Deployment 首装因归档保留了宿主的 `machine-id` 属主而拒绝。确认没有局部安装后，在本测试现场纠正属主与权限，身份字节不变。浏览器曾遇到 linked 状态准入、两处实际 Services 状态文案和观察超时。每次重开前核实实际进程和零维护派发。原激活已经通过后，采集器误读初始化记录字段。只读从原停机回执取得初始化 ID，再按同号核验成功。[文件权限](identity-permission.log) · [诊断及分段退出码](exit-codes.tsv)

Core launcher 15 项和 Linux Cockpit 原号维护 7 项均通过。18 仓构建输入在复核时均为干净的 `heyoulin-kura`。隔离网关正常关机退出 0，原 R21 继续运行。只清理 120 件从正式制品复制的来宾暂存包，逐件核对 SHA-256、所属目录和无消费者。来宾目录减少 493,684 KiB，宿主可用空间同期减少 84 KiB。[Core 回归](core-layout-tests.log) · [Cockpit 回归](cockpit-maintenance-linux.log) · [18 仓](source-inventory.tsv) · [清理](cleanup.tsv) · [停放](parked)

历史 v1 的原持久 Root 与围栏仍缺证据。本轮覆盖一条当前 launcher 路径及文件型 H2 业务保全。其他存储、launcher 和正式候选四机继续按原清单验收，完整父项 **3/12**。运行 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS` 复核。除工作区保留的原始控制器外，仓内日志统一行尾格式。[逐项台账](../current-parent-audit.md)
