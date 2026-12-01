# 父项 #2 单网关方案 A 实装验收

2026-12-01 按[用户确认的本版范围](client-ca-release-scope.md)验收通过，父项累计 **1/12**。本轮同时为 #1、#3、#7、#9、#12 增补原生 systemd、六组件配对、中心设置和部署证据。

## 现场及制品

- 网关 `yofc-ca-r4-live`，Parallels UUID `{e88fb086-5c0d-443f-a0b8-c43a7bbafaa3}`，Ubuntu 26.04 ARM64，Root `64512:2`，boot `b328c88a-9492-4206-94b5-815a8491fb65`。JDK 21.0.13.1，Agent `8faf8df` 的 `native-nonroot-v1`、Core `0a47bc7`、GWT `7143fe7`。Agent 先于 Core，六组件均 `ii`，`dpkg --audit` 为空。[冷基线和实装](parallels-native-systemd.md) · [六份 Debian SHA-256](../../../../.management-restart-20261201/parallels-fixture/evidence/pairing-deb-sha256s.txt)。
- 中心来自 `4b27f2320a0861997393eee6c89ae9ca9e3c1d9b`，Linux ARM64 镜像 `sha256:4c6fde12c176e5067b7a475aa2a2c6237a0f11fcac3a0880ed0a2d92d00feca3`，容器 `9e6d182541140fd87a1776e2e4017c7cea5e05ed77d6c1c127c2ee788ac3f376`，卷 `yofc-ca-r4-live-state-20261201`。PostgreSQL 容器 `b99d3f93442c99b0ae4c8396deb2ed381213cdc7575fb88659997b2eb4514e8c` 使用单独数据目录。正式 `pair → operations` 后按原操作号 `15a1a170-7da6-40f8-8f35-64053051daf3` 读到 `APPLIED`。管理端绑定回环，gRPC 为 Parallels NAT 宿主 `10.211.55.2:19444`。
- CA 私钥保存在独立签发目录。已装 Kura 后端通过正式 GWT 生成两份新私钥和公开 CSR，公开 CSR 下载到签发端。证书以客户端叶用途签回，逐次核对 CSR 自签名及同一 SPKI。中心单台登记和续期只提交公开叶证书，网关导入公开叶、签发 CA、中心信任 CA。原、本次两套网关私钥留在同一测试网关，原证书及两份回执留存并以摘要核对。

## 真实绑定和续期

| 阶段 | 原编号和证据 | 结果 |
| --- | --- | --- |
| 初次登记与绑定 | GWT CSR `baa7a677-7464-44e6-9ba2-5820cb9875d2`，SPKI `7ab38e6565b2b1b4b6fdec646ba7a31ce5c0cc159f2bffeefd300d671ee05d62`，叶 `579cc962f44181515e18c59dda8ae91e40fbb1c567c518013f10bc3925335283` | 真实 React `201`，中心只读 `200` 且绑定前 offline。GWT 同号暂存、正式绑定回执成功，显式开启后真实 mTLS 代际 1，`online=true`、`kuraAvailable=true`。 |
| 续期 | GWT 新 CSR `0f34948c-e4a5-46e3-ab50-996fb1109f7e`，SPKI `8d7d1d9236e35492090cd474bca5830a3a360ff2b86ee6049c562fa1d4b11e10`，叶 `5c0bcfe203575f4e411a99a4e5b9f9a5e31b753f25c1c677296df645e3859df5` | GWT 先关闭通道。中心单管理员一笔续期，原中心回执 `83350bbd-2982-4a72-9d32-57a01d7a3c01`，只读内容与首次响应一致，代际 1→2。下载公开回执交给 GWT，核对旧新指纹及代际后一次确认。GWT 原 Agent 回执 `d3b69f20-7c19-46fb-8670-7328c92fe355` 为 `APPLIED`，通道仍关闭。重新显式开启后实际第 2 代 mTLS，`online=true`、`kuraAvailable=true`。 |
| 两次连续性 | Main PID `25822`、Agent PID `25456`，`NoNewPrivs=1`；capability 分别为 `0x400` 和 0 | 两次上线、关闭、绑定及续期过程保留同进程。第 2 代的当前实际证书、原第 1 代和原续期结果分别从本机受限身份历史核对。实际 TCP 连接指向原 NAT 端点。 |

首个绑定确认后界面显示不确定。原 Root 两个已装材料套接字仍停用，真实 Agent 原绑定结果及身份文件缺席。正式启用 `kura-management-agent-enrollment.socket` 和 `kura-management-enrollment-reader.socket` 后，两 PID 不变。GWT 先读取 Agent 状态与绑定回执，确认显式准入后沿原 CSR 完成首次绑定。保留原错误。GWT 还出现菜单层级、保留请求锁定下拉框、状态行带端点后缀、续期原申请列表尚未加载四项观察器失败。更正定位后走正式 UI，原 CSR、暂存、续期或远程操作均以已核定状态继续。最终业务各步骤退出 0。

信任根换代以同一 Rust 提交的真实 PostgreSQL、HTTPS 与 gRPC 集成验收。默认两个不同的有效管理员批准后才允许发布，同一用户重复批准计 1，异租户、失效账号及错误待生效版本不能贡献有效批准；原已应用的三人策略和历史原回执仍生效。测试 14/14。已发布 ARM64 镜像另实测默认门槛为 2、六个退役写入均为 404、已通过的当前安装原号为 `APPLIED`。双语浏览器回归通过 44 项，另有 1 项通用浏览器用例因专用实机配置未启用而跳过，本文记录的是本轮实际部署的独立浏览器联合验收。

## 证据位置和保留

[退出码、原号和去敏日志](../../../../.management-restart-20261201/parallels-fixture/evidence) · [证据 SHA-256](../../../../.management-restart-20261201/parallels-fixture/evidence/scheme-a-reviewed-evidence-sha256.txt) · [中心/API 能力证据](../../../../.management-restart-20261201/ca-release/evidence/live-api-scope.json) · [GWT 绑定截图](../../../../.management-restart-20261201/parallels-fixture/evidence/gwt-scheme-a-bound.png) · [GWT 续期原回执截图](../../../../.management-restart-20261201/parallels-fixture/evidence/gwt-scheme-a-renewed.png) · [续期后心跳](../../../../.management-restart-20261201/parallels-fixture/evidence/center-renewed-mtls-live.json)。

移除新 VM 中确认无消费者的六份同摘要上传副本，保留正式安装缓存及宿主发行包。客体目录分配减少 374,935,552 字节，同期客体可用量增加相同字节数。宿主 `df -k` 可用量同期从 442,378,764 变到 442,377,768 KiB。测试网关、中心、数据库继续运行，保留两代材料、原回执、配置和未决证据。仅三个既定外部延期继续保留。四网关部署终验及其他 11 个父项继续进行。
