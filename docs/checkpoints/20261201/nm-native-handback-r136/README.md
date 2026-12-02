# R136 原接管事务与 Core 快照输入

父项 #3、#5、#6、#12 补证。R133 的 LAN 候选已从暂存目录进入已安装 Core 的恢复输入库，并经核验生成启动计划。原普通快照、写者围栏和已确认 NM 配置仍在原处。完整父项为 3/12。

## Core 正式接收候选

使用 R133 原 Root、已完成逆向的原接管号，以及 R135 核出的候选。每次启动前核对唯一测试 VM，沿原固定 SSH 主机身份操作。Core 从自己的验证服务返回当前凭据绑定，以正式 `--recovery-input stage` 校验并收下 49,463 字节，随后 `original` 同号读取、`prepare-main` 与 `inspect-main` 均成功。候选文件位于 root 创建、Core 组可读的恢复投影。两次升级和冷启之后，原恢复号和计划 SHA-256 保持一致。[原机身份](identity.json) · [暂存与计划](core-staged.log) · [投影 inode 与 SHA-256](core-plan-files.log) · [升级后同号读取](core-reopened.log) · [操作脚本](core-input.py)

## 已安装的 Agent 来源核验

Agent 提交 `a5b0f59` 新增 `native-nm-startup <原接管号> retired-handback-source <原 NM 事务号>`。它在原系统变更锁内校验原令牌、首次与当前启动代的逆向完成回执、实际内核结果、Core 停机及无在途检查点，再沿原委托与租约验证已归档的 COMMITTED 事务、profile 操作摘要和实际持久及已应用字段。输出绑定当前启动代、网络命名空间、writer Root、网络及防火墙来源。它没有授予启动或写入权。

核验时发现旧日志以 `ethernet` 命名编辑字段，而实际 profile 使用 `802-3-ethernet`。旧日志在清除网关时也可能省略该字段。提交 `1b8aa16` 将历史和当前编辑字段映射到真实 D-Bus 属性，按各属性自己的缺省值核验。回归覆盖实际 MTU 不符、显式关闭与缺省三态的区别，以及原网关未清除的拒绝。Agent 操作说明提交 `9185f0d`。[宿主回归](host-regression.log) · [Linux ARM64 回归](linux-readback-lock.log)

两次以登记提交、发布的协议 crate 和 `native-nonroot-v1` 正式构建并校验 Debian 版本顺序、包内 ELF、bridge、loader 与 NM 启动单元。沿原初始化号，用正式维护入口升级，两个维护请求均到 APPLIED，包处理阶段的 unitStarted 为 false。最终 ARM64 Agent 版本为 `0.1.0~r136.2.1b8aa16-1`。错误令牌和错误 NM 事务号都退出 1。最终现场同启动代重复得到相同报告，再次关机启动后从新代核验同一原事务、归档回执和已确认 profile。[包与提交 SHA-256](artifacts.tsv) · [首次升级](r136.1-upgrade.log) · [最终升级](r136.2-upgrade.log) · [首次实机结果](installed-source.log) · [冷启实机结果](cold-source.log) · [实机脚本](source-proof.py)

## 普通快照发布的实际边界

在原机以该次有效网络来源摘要调用已安装 Core 的 `publish-ordinary-snapshot`，退出 1，返回 CONFLICT。该入口要求来自已执行恢复 Main 的 MAIN_STOPPED 回执。调用前后原普通目录三份快照的 inode 与字节一致，同号查询为 ORDINARY_SNAPSHOT_ABSENT，恢复选择文件缺席。Core MainPID 为 0，NetworkManager 活跃，常驻 Agent UID 995、有效 capabilities 为 0、NoNewPrivs 为 1。[发布入口实机结果](publisher-boundary.log) · [验证脚本](publication-boundary.py) · [退出码](exit-codes.tsv)

下一轮沿已登记的 Core 恢复号、原接管号和 NM 事务，接入退役交还专用的发布授权。发布必须绑定实际最高快照、正式暂存候选和当前来源，保留原件；以同号状态和 inode 核定中断，再验证写者交还、合法 Main 冷启及再次接管。R102 和 R134 的原 UNKNOWN 继续保留。结束时所有 Parallels VM 均关机，OrbStack 和 Docker 运行身份一致。仅清理四份有相同正式制品且无打开句柄的传输副本。[关机](final-park.log) · [目录与宿主空间](cleanup.tsv)
