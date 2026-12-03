# R224 · Core 原代启动门禁

2026-12-04，父项 #3、#5、#12。R222 原现场的运行事实与最初失败保留。网络命名空间数字身份曾被复用，实际规则为空，原代快速分支仍返回 `ORIGINAL_EPOCH`。Agent `b5a989b56305f2f5577e7c5154a8289f96bee1e3` 使 `ORIGINAL_EPOCH` 和 `REBOUND` 都必须取得实际 Netfilter 观察，并与同 Root 的原策略或当前导入谱系核对。观察使用固定命令，在原 writer 共享锁内完成，同一观察内核对 Netfilter 代号和规则指纹，前后重核物理代与原文件绑定。[R222 原证据](../nm-vlan-expiry-r223/README.md) · [源提交](agent-lineage-final)

## 正式入口与权限

独立 Debian 13.7 ARM64 systemd 容器 `7659968da23b6fdae4ecf67c84f612cfed58af401746645bc8591c7963b821cc`，系统 Root `1048712:13068573`，writer Root `1048712:13071209`。无 Docker 外部网络和宿主挂载。按 Agent、Core、四组件的顺序正式安装，按原接管入口登记 `af699f5b-acc7-41b7-be12-bf6cbbcac335`。接管前 Core 已启动，观察 socket 尚未创建。接管后原 Main 4052 换为 8122，真正的 broker 归属为 `CURRENT_CORE_VERIFIED`。六包 265 件执行载荷与 observer 的两个已装单元逐件配对。[现场](create.log) · [输入](input-pins.tsv) · [实装](companion-install.log) · [正式接管](startup-handover-private.log)

| 场景 | 实测结果 |
| --- | --- |
| 已接管原代 | Core 的无 capability 判定进程通过 root 0600 socket 请求一次观察。实际 157 条规则中 114 条为接管标记，返回 `ORIGINAL_EPOCH`。独立服务有效能力限于 `CAP_NET_ADMIN`，`ProtectSystem=strict`，普通 Agent 连接返回 EACCES。 |
| 观察服务不可用 | 临时掩蔽本测试 Root 的观察 socket 后走 `systemctl start kura.service`。systemctl 退出 0，`ExecCondition` 的实际退出码是 1，`Result=exec-condition`、Main PID 0。 |
| 同 Root 恢复可用 | 还原 socket 后由正式 Core 单元拉起观察，`ExecCondition` 退出 0，新 Java Main 为 10498，GWT HTTPS 302、恢复 HTTPS 200。原 writer 租约和实际 provider 均核证，Agent 2705 与 NetworkManager 3424 连续；两份围栏、导入策略、原租约、启动台账及三份快照的 SHA-256 保持。 |

使用同一台现场、同一 Linux boot。正常关机后 PID 0、退出 130、无 OOM，11 份原件从已关机容器逐件冷读。R190 容器原 PID、StartedAt 与 Root，R21 原 Root 与 boot 回读相同。R21 是唯一运行的测试 VM。[门禁及退出码](boot-verify.log) · [实际 Main](actual-main-agent.log) · [实际 provider 与 Agent](owner-after-restart.log) · [停放](parked-state.log) · [停机原件](stopped-original-read.log) · [保护现场](protected-after.log)

## 发行、失败和剩余条件

| 正式制品 | SHA-256 |
| --- | --- |
| `kura-management-agent_0.1.0~r224.b5a989b-1_arm64.deb` | `62d4e8195c85a1d010b1892bfbf547dd3e34dc00aadf836647b375dcc1674ab5` |
| `kura-management-nm-observer_0.1.0~r224.b5a989b-1_all.deb` | `365c85488273213cce85df2c36e61a613eea1ffa1859baa35850195ed7142d6b` |

Rust 1.95.0 在 ARM64 中从登记提交离线构建，使用 `native-nonroot-v1`、正式协议 crate、准确的 Bridge 与 Core loader 摘要。依赖声明锁定 companion 与 Agent 同版本，安装前验证新版 Debian 顺序。55 项初始化与门禁回归通过，包含缺规则、规则漂移、观察缺失以及新物理代缺重绑定。首次 ARM64 编译报文件描述符借用类型错误，改传 `RawFd` 后正式打包退出 0。首次夹具启动授权因请求文件模式 0666 在派发前拒绝，保留原拒绝与原 Main，用私有模式在同 Root 同号正式续接。macOS 打包回归另有 1 项本机身份文件属主检查失败，前代与当前提交均出现相同结果。当前实际 Debian 正式打包、实装和门禁退出码为 0。[正式构建](arm64-package-final.log) · [Agent 收据](agent-package.json) · [Observer 收据](observer-package.json) · [回归](initialization-regression.log) · [退出码](exit-codes.tsv)

仅清理无进程和 Docker 挂载消费者的宿主 Agent debug 编译目录，目录减少 1,553,532 KiB，清理窗口宿主可用空间增加 1,547,520 KiB。含构建和现场的整轮可用空间净减少 82,028 KiB。正式制品、共享发行缓存、各原现场与原始记录继续可用。[清理](cleanup-space.tsv)

完整父项 **3/12（#2、#10、#11）**。当前候选的真实 Linux 跨 boot `REBOUND`、原物理 Root 保持下的正式恢复仍待核证。后续在单测试 VM 限额允许时验证，并继续原接管退役、受托 DHCP/DNS 和其余发行矩阵。R208 的热升级沿原件核算。[父项台账](../current-parent-audit.md) · [R208](../abplc-hot-upgrade-r208/README.md)

原始记录及制品目录为工作空间 `.management-restart-20261201/nm-core-boot-r224/`。本目录用 `shasum -a 256 -c SHA256SUMS` 冷核。
