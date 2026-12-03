# R244 · Core 解包后独立 PID 1 冷启动与配置入口中断

父项 #3、#12，关联 #6。继续核证 R243 的正式配对包。在同一已证明的 Root 内，经过实际容器停机、PID 1 重启、Core 配置入口中断及原地续配。完整父项 **3/12**，已核证 #2、#10、#11。[R243 的同 boot Agent 进程复验](../core-agent-cold-maintenance-r243/README.md)

## 独立 PID 1 冷启动

新 Debian 13.7 ARM64 systemd 场景 `1886a78c6ae913f934eb0e3d4bbf56df88e41460d0c0047cc67dd15b9468f6ec`，Root `1048735:13179952`，隔离网络 none，无卷挂载。正式配对按当前 Agent、Core 及四个 sibling 安装，原 Core ARM64 `9351c9739e` 经 dpkg 解包到升序后继 `3014285b73`。解包退出 0，Core 为 `install ok unpacked`、Main PID 0，原 Agent 调用保持。[现场](create.log) · [基础包](input-pins.tsv) · [解包](original-core-unpack.log)

走正式 systemd poweroff，Docker 报容器停止。停机核对原 16 件文件和 3 件升级围栏关联文件。正常冷启动同一个容器，宿主 PID 和 StartedAt、来宾 PID 1 的起始 tick、D-Bus ID 均改变。原 Root 设备号与 inode、Linux boot、签名 capture、维护指针及 Core dpkg 状态逐项相符。两代各自的身份原件可核。[停机回执](pid1-unpacked-stopped.json) · [冷读](stopped-unpacked-originals.log) · [旧 PID 1](pid1-before-poweroff.log) · [新 PID 1](pid1-after-cold-start.log)

Agent 由正式开机单元自动启动，PID 330，`NRestarts=0`。UDS 返回 Agent 可用、Kura 暂未启动，Main PID 仍为 0。启动证明匹配当前 InvocationID、原 Root、Linux boot 和原身份摘要。手工核验入口仍拒绝未配置 Core。[自动启动](automatic-agent-cold-ready.log)

## 配置入口的真实中断与原号续配

沿同一次升级使用正式 `dpkg --configure kura-core`。仅在已装 Core 后继 postinst 的 exec 停点终止该子进程，切点位于脚本第一条用户态指令之前。dpkg 实际退出 1，进入 `install ok half-configured`。原 capture、维护指针、快照及权限记录保持，Main PID 0。Agent PID 330 和 InvocationID 保持，UDS 可用。[中断与原件](core-postinst-entry-interruption.log)

重新接入本夹具的测试链路，以原 NetworkManager profile UUID 激活 VLAN。原签名包及原记录保持，正式 `dpkg --configure` 续配退出 0，清洁 dpkg 审计，维护指针按正式流程结算。同一 Agent PID 330、InvocationID 不变且重启次数仍为 0，两端 UDS 均可用。新 Main PID 1814 由 `kurad` 运行，`NoNewPrivileges=1`，有效 capability 为 `CAP_NET_BIND_SERVICE`，持实际写租约。Agent 以独立 UID 运行，ambient capability 为空。[续配](original-native-configure.log) · [Main 与 GWT](loaded-main-and-ready-gwt.log)

原 HTTPS 证书保持，GWT 302，登录、XSRF 和配置回读 200。最早 HTTPS 探针曾等待超时，同一 Main 就绪后通过。11 个原字段逐项相同，VLAN 244 的实际带标签 IPv4、IPv6 分别 3/3 往返。原快照从暂存恢复到正式路径后按原 SHA 确认。停机回读正式升级历史 `548b6136-fd61-4080-8fc5-780b43af73ce` 及其引用的安装历史 `73cfa092-0325-4859-a186-aea8b0ee9441`，均保存原件。解包阶段的 capture 和维护指针已由正式续配结算，保留其前后核验摘要。[业务与原值](original-vlan-after-configure.log) · [正式历史冷读](stopped-formal-package-history.log)

## 出品、现场与剩余验证

| 本轮沿用的正式配对 | SHA-256 |
| --- | --- |
| Agent `0.1.0~r243.7eb8f4a-1`，ARM64 | `f71667237e33d062fc8a764c340bd1537c19b79a83a30fc96476bb1aaadc5cf1` |
| Core `6.0.0+api2~git20261203195107.3014285-1`，ARM64 | `4a746e79fb19b21794e9df1ba21d20ad30fdc506300dff4687f44a5d7a1fdc1d` |

JDK 21.0.13.1 实装检查，六包 265 件运行载荷与正式出品逐件匹配。包来自已登记的 R240、R243 源码与构建，SHA 和 Debian 版本均现场复核。本轮只增量提交验证证据和台账。[实装](installed-pair-final.log) · [阶段退出码](exit-codes.tsv)

R244 正常关机，退出 130、PID 0、无 OOM，冷读原 16 件及正式历史两件。R190 原 Root/进程、R21 原 boot 与 R229 原进程保持，R21 是唯一运行的测试 VM。来宾清理已核证可重建的 package staging，目录减少 251,804 KiB，清理窗口宿主可用变化 −4 KiB。原夹具、完整原始日志及回执位于 `.management-restart-20261201/core-agent-cold-maintenance-r244/`。[最终冷读](final-poweroff-and-cold-read.log) · [现场保护](protected-inventory-final.log) · [清理](cleanup-verified-package-stage.log)

本轮核证 Core 处于 unpacked 时独立 PID 1 在同一 Linux boot 冷启动、half-configured 入口中断时已启动 Agent 连续可用、以及原签名升级正式续配。half-configured 状态再冷启、较深的 Core 布局发布中断、Root 设备号变化后的原号续接、其余 provider/launcher 与四网关终验继续留在原台账。外部延期仍按原三类。
