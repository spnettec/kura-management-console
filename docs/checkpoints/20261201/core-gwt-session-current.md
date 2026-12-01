# R44 GWT 会话分配与 Core 上游核对

2026-12-02。在隔离 Debian 13 ARM64 网关实装 GWT 后继，补父项 #3、#4、#7、#11、#12。完整父项累计 **2/12**。 [命令与退出码](core-gwt-r44/exit-codes.tsv) · [本机原件与制品](../../../../.management-restart-20261201/core-gwt-session-r44/)

## 源流和制品

| 制品 | 源提交和 Debian 版本 | SHA-256 |
| --- | --- | --- |
| GWT | `6e785167737ab19252f09f48c95bbb97055d57fc` → `7ae1817742af7ee1b3eb5b50c7fc269b5b8ac5d9`，`3.0.0+api2~git20261201172843.7ae1817-1` | `68c0bf45952194c7d9b78ceb73d27c9e683a4af7bb7898bc90c8ae791f16022d` |
| Core ARM64 | R38 原件，`8c063090c3443b22e37d18b83411f360de426d62`，`6.0.0+api2~git20261201153459.8c06309-1` | `883bfc68a015f779aa26a9c299452f7dcea35c8f91c424e4ac68a4df3e87ffad` |
| Agent ARM64 | R37 原件，`96c493f9f188402ad729d46d682e18b87ea2d259`，`0.1.0~cohort20261201151032.96c493f-1`，`native-nonroot-v1` | `0c11db8938e88ee93fad55a6ce1c694e69e78072dff5850ca4f8f39bc3f8032c` |

GWT 适配上游 `79659e4b7381dfd1f21747b545e157cb2a098d19`，凭据和首次改密条件通过后再分配会话 ID。首次改密限制先于认证标记，改密后轮换会话。会话结束竞态和请求内审计上下文沿现有访问控制路径处理。以 Temurin JDK 21.0.13.1、Maven 3.10.2 在隔离缓存正式构建 GWT，545 项测试通过，两组 GWT 编译各 6 个 permutation。Core 在独立的干净检出运行 REST provider 151 项、watchdog 114 项测试，全部通过，实装沿用已登记制品。正式安装包通过 `dpkg --compare-versions` 确认 GWT 版本高于 R37，实装三个包均为 `ii`。Reactor、Debian 和已装 GWT JAR 的 SHA-256 均为 `c6c5f33384b234b8a74067033a5745c23da01b5d249bdec14e28dc00d953aca6`。Maven API、Core 插件 API 与离线 recovery API 匹配 `5e95306f762aff2d260069608a671b6a3ba3edc7759b4844d5c6d0a1fe9682c6`。 [构建与计数](core-gwt-r44/build-results.txt) · [实装文件](core-gwt-r44/native-readback.txt)

## 实机与原盘冷启

新虚机 `yofc-gwt-session-r44-20261202`，ID `01M8SAF0K9BYWEYW7T5399DBFH`，Root `54:257`，机器身份 SHA-256 `e3aaec8fb11fae10e5e61dadd3b8659d314692c9cc39faeae184ca7ba5f4971a`。Agent→Core→GWT 依次通过 apt 安装。Chrome 固定该网关当次 TLS 公钥。证书入口在无证书时返回 401 且无会话 Cookie，匿名登录页 200 且无会话 Cookie，正确凭据建立一个会话。首次改密界面实际出现，提交 200，应用只保有一个新的会话 Cookie。

通过包内 `kura-agent-setup` 完成本机 initialize 和 peer 授权，结果为 `APPLIED`，两份回执均记录远程关闭。GWT 读取本机状态返回 200，界面显示未登记身份、Agent 正在运行，远程连接按钮禁用。随后正常停服务和虚机，从同盘冷启到 boot `177b23f4-86ca-407b-b5d2-e1e1bf2fb3a3`。Agent 与 Core 自行启动。Agent 独立 UID 500、有效 capability 为零、`NoNewPrivs=1`，实际 UNIX socket 为 0660。Core 同一维护 ID 的 READY、CONFIGURED HMAC 再次通过，UID 995 的 Java 21 Main 持 FD 9 写租约。原改密后的密码继续可用，浏览器再次读到本机状态。 [Agent 回执](core-gwt-r44/agent-setup-results.json) · [浏览器断言](core-gwt-r44/browser-results.json) · [冷启实机截图](core-gwt-r44/agent-after-cold-boot.png)

首次安装探针猜错包内 JAR 名称，使用 `dpkg-query -L` 查明实际以 `_` 分隔并补完校验。首次浏览器的 Node HTTP 客户端未使用 Chrome 的固定公钥，换成同一浏览器页面完成验证。未初始化 Agent 时首次改密和会话轮换已通过，本机状态读取待续。续测按包内入口初始化，核对实际服务账名 `kura-management-agent`，按未授予远程操作权限时的正式状态文案完成浏览器复验。 [失败与复验退出码](core-gwt-r44/exit-codes.tsv)

## 冻结游标与剩余验收

| 登记项 | 当前核证 | 待补 |
| --- | --- | --- |
| Core JWT `eb0c9a1eac` | `ec8e7d8ae4` 已携带 token family 撤销，现行 REST provider 回归通过。 | R52 独立当前 ARM64 Core 实装通过签发、续期、撤销和冷启。联合候选仍走发行门禁。 [R52](core-jwt-family-current.md) |
| Core watchdog `2089abcb16`、`f7717a30cb` | 现行 watchdog 状态与配对 broker 路径 114 项回归通过。上游 systemd notify 后端、单元及状态迁移与现行权限边界不同。 | 在一次性隔离现场按原权限合同适配并核证正式通知与实际后端选择。 |
| Core API `e3b1f8bc9b` | R44 登记 Kapua 和 EclipseIoT 的真实消费者待核。 | R50 确认三个废弃入口已经随本地 API 2.0 迁移删除，实装与 BIRTH 兼容通过。 [R50 复验](message-api-current.md) |
| Paho `e89a223766` | 实装 Core 已由包管理发布独立 Paho 1.2.5 JAR，实机路径及哈希已读回。 | 在现行 Cloud 及 Sparkplug 核对 WebSocket 空闲行为与选项差异。 |
| GWT 其余登记项 | 当前源码已有 RequestQueue 异步读取及单次排序处理 `23de647`，DHCP 原值 `9495468`、按 factory PID 发现 `1c51246`、watchdog 状态 `4c9b9b8` 相关测试通过。`05b1613` 涉及已移除的 Command 页。 | R51 完成冻结条目处置，实际验证动态可选服务和成对 Wires 厂商校验。现行 Cloud 兼容路径保持。上传及下载的实装 GUI 边界并入后续。 [R51](frozen-gwt-current.md) |

GWT 候选已快进到本地 `heyoulin-kura`。R44 VM 和专用隧道已正常关闭，原盘、凭据和正式包保留。R21 原 boot 与 R35 容器身份不变。仅清理已核对无消费者的 R44 Maven 副本，目录计量减少 17,335,968 KiB，宿主同期可用增加 48,992 KiB。后续继续核对 Core watchdog 与 Cloud 客户端，再将候选纳入正式配对发行和最终四网关联验。 [资源与载荷](core-gwt-r44/native-readback.txt) · [磁盘计量](core-gwt-r44/disk-cleanup.tsv)
