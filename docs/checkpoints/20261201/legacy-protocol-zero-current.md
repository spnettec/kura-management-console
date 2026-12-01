# 父项 #8 运行中协议 0 中心的受控升版

2026-12-01 在新 Debian 13 ARM64 Root 的默认中心服务验证 `v0-schema10`。旧服务从运行中进入受控停机，同 Root 冷启动后沿原停机回执安装新包，再显式启动新服务。补父项 #7、#8、#12，累计 **1/12**。

## 源码和制品

历史 `458fad7d4a391b743e84bc2d5b71521281729412` 从 Git 归档用 Rust 1.95 和 React 构建 ARM64，再使用该提交自己的 `packaging/build.py` 生成历史 `.deb`。候选 `e24f627d4fa1f9b2eb1d934c15407c993b194540` 实现受控过渡，`9d8eed81a1c92c6d5fdbc4bfa715808c7d1d6aa1` 核对实际 systemd drop-in 和停止方式，`fc8e8b65589429708d25982d7dd6ee2de6353251` 校正安装后可用的主机工具入口。最终包的 Rust、迁移、React 和锁文件与已实构的 `f4ad90a` 一致，中心 ELF 沿用匹配的 ARM64 构建，包代码和说明从最终 Git 提交重新暂存。

| 制品 | 版本或 SHA-256 |
| --- | --- |
| 旧中心 ARM64 deb `0.1.0~20261102.458fad7-1` | `b086e9d70cbf9481f772033b605b60efe01fe538dcf9688968a1176c7e45db5e` |
| 旧中心实装 ELF | `686d9497ab9fda467543705156e3a84fbc3a90823082ed883cf12497417d6a0c` |
| 最终中心 ARM64 deb `0.1.0~20261201065400.fc8e8b6-1` | `688d85c0e7e1a4d38a7835a6da603959fe43fb45714bb895929227f427c1dd2e` |
| 独立安装器 all deb `0.1.0~20261201065400.fc8e8b6-1` | `8d32eca6bfaefef8d3c9d188929fa5bba533f1d8d8efc8a6ac199504ee7351a9` |
| 最终中心实装 ELF | `80da352d5b87d1675a39af4ce748049fe29d4225f42ca277c6cecf3ae262c1b2` |

[制品完整校验记录](legacy-console-r10/final-package.sha256) · [旧包和实际 unit pin](legacy-console-r10/approved-legacy-pin.json) · [产品过渡入口](../../console-first-setup-platform-v1.md)。

## 现场和原编号

- OrbStack `yofc-legacy-r10-20261201`，机器 `01M8R5HMWG61FQJG4AXF7RV8MZ`，Root `76:257`，machine-id SHA-256 `1ab861c89eca4766b8e928a732a1e02ea8154b4f38df715f95bdc34f3038a799`。boot `5f8a3ad3-fb91-4a39-a550-308656b36485` 冷启到 `127edb04-3f83-4ca8-9fc7-8b6e4b99254f`。中心监听本机 `127.0.0.1:19743`。
- 独立 PostgreSQL 16 容器 `83145ac1cb6855a06fc764729ad8ed9f773f25c1456a119956a6107ec05c42bc`，目录卷 `yofc-legacy-r10-pg-data-20261201`，逻辑库 `console_r10`，受限专用库主。此库用本轮新建的合成账号、网关记录和实际 HTTPS 请求产生的加密任务数据。
- 原只读任务 `675aa3fe-7130-49d8-915a-8abaa382c7dc`。正式受控停机 `48813c54-c4ee-41c6-9e5f-318d5ca6f123`。正式 Debian 包操作 `1c34d73e-161f-4fd0-80a2-134f9c661178`。

## 验收和实际退出码

| 阶段 | 实际结果 |
| --- | --- |
| 历史实装及未经保护的真实 `dpkg --unpack` | 原包先 real `prerm upgrade` 再新 `preinst`。在一条 `QUEUED` 任务存在时，旧 `prerm` 已使 PID `2744` 退出。`dpkg` 退出 `1`，旧包 `ii`、旧 ELF 和原任务保持。核对后显式恢复旧服务为 PID `2845`。 |
| 在线装独立工具 | 真实 APT 退出 `0`，原服务仍为 PID `2845`，InvocationID `7570b36b2a6d4c29aa0d0be92da18b6a`。 |
| 保护入口的两种拒绝 | 原任务 `QUEUED` 时，以及任务到期后持有真实 `ROW EXCLUSIVE` 锁时，主机入口均退出 `1`。两个请求均读回 `UNOBSERVED`，无活动围栏，PID `2845` 保持。 |
| 原服务受控停机 | 工具退出 `0`。PostgreSQL SHARE 锁和任务状态在停机后再次验证。停机实际返回 `0`，旧服务 inactive，MainPID `0`，Job 为空。默认和模板持久 mask 仍在，强制尝试启动旧 unit 被 systemd 拒绝。 |
| 同 Root 冷续接 | 正常关机及新 boot，Root `76:257` 保持。原停机回执逐字节一致，两个 mask 和活动围栏在，旧 PID `0`。观察脚本退出 `0`。 |
| 安装器按原号实际换版 | 核准目录封存、实际 `dpkg` 成功及已装载荷核对后，包操作为 `APPLIED`，关联同一维护号，维护回执为 `COMPLETE`。主机围栏和持久 mask 已释放，新服务仍为 PID `0`，`dpkg --audit` 为空。只读复核退出 `0`。 |
| 正式显式启动并迁移 | 使用原 `--port 19743`，实际 HTTPS `/health/ready` 返回 `ready`，新中心 PID `880`，原管理员登录 `200`、原号任务 GET `200` 且 `EXPIRED`。schema 10→32。原任务密文字节摘要、数据库密钥绑定摘要、管理员摘要、网关证书摘要前后一致。原环境文件、服务器证书和任务密钥原件通过 SHA 核对。启动与连续性核验均退出 `0`。 |
| Linux 包测试 | `python3 -B -m unittest discover` 通过 143 项，退出 `0`。 |

[原始 dpkg 顺序](legacy-console-r10/raw-dpkg.txt) · [排队拒绝](legacy-console-r10/protected-queued.txt) · [真实数据库锁忙](legacy-console-r10/protected-busy.txt) · [原停机](legacy-console-r10/live-adopted.json) · [原包回执](legacy-console-r10/native-package-receipt.json) · [维护完成回执](legacy-console-r10/maintenance-complete.json) · [新进程和原任务](legacy-console-r10/successor-ready.txt) · [数据库配对摘要](legacy-console-r10/data-after.sha256)。

OrbStack 的实际全局 drop-in 已在打最终包前核对并加入 pin，实际 KillMode 为 `control-group`，无自定义停止钩子。首次误用仅负责基础环境的 `kura-console-setup` 包装器，参数解析退出 `2`，未接受操作。更新到安装器入口后两项拒绝通过。首次升级验收脚本对两个路径使用同一个 `test -e`，校验脚本退出 `2`，原安装器已读成 `APPLIED`。改为逐项只读核验，包操作未重发。安装成功后的第一次显式 start 使用默认端口而遭原设置保护，服务 PID `0`、Job 为空，带原端口重新执行后通过。

本轮服务、VM 和独立 PostgreSQL 正常停放，原数据卷和证据保留。[原始日志、脚本和各代 Debian 原件](../../../../.management-restart-20261201/legacy-console-r10/)。检查消费者已退出后只删除可重建源码、构建载荷和 Debian 展开副本。目录减少 `266,128 KiB`，同一次 `df -k` 宿主可用空间变化 `0 KiB`。

## 后续范围

本轮完成经审阅的默认单实例协议 0 过渡，含受控服务停止及显式重启。其他旧包形态及实例组合仍需各自实证。父项 #8 继续核对真实客户旧库、外部正式 crate 发行和完整跨组件代际验收。
