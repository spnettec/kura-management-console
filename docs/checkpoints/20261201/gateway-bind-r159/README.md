# R159 原网关请求的中心绑定、开关和故障恢复

父项 #5、#6、#7、#12，关联 #2 的单网关方案 A。R158 的 Debian 13 ARM64 系统容器在原 Root `194:11794193` 正式续接，machine-id 摘要和原请求目录五个文件均与前轮相符。原请求为 `e8f0094c-5374-4e92-89ed-f814b39d1431`。本轮覆盖一个实际运行的网关，原 12 个父项完整通过仍为 #2、#10、#11，共 3/12。

## 从公开 CSR 到中心上线

1. 使用 R158 保存的公开 CSR 和原 Kura 后端密钥。新建独立的外部签发目录，签发容器无网络。网关和中心仅获得其所需材料。中心为 R157 正式 Dockerfile 产出的 Linux ARM64 镜像 `sha256:8b9f404f5f8b849f0a275dd20123e4cfc99be3c413ab1a333733afe7d04a3881`，基础运行时代码与本轮 console 基线 `33596ac` 相同。PostgreSQL 16 使用单独容器和新卷。三方有独立文件系统，本轮只通过隔离网关的同一环回网络通信。网关六份制品的构建提交和 SHA-256 沿用 [R158 输入清单](../main-cold-r158/inputs.tsv)。[容器及卷身份](center-identity.txt)
2. 新中心先完成 setup pair → operations，再登记网关。POST 返回 201；绑定前 GET 返回 200、第一代、离线且证书指纹匹配。浏览器登录原 GWT，选择原请求，先逐字节验证 CSR，再导入公开叶证书、客户端和服务端信任根。后端暂存清单 SHA-256 为 `cbcab0bd69169b14bfd3ad7d0b554cd5c2097f3ea0d700b9f2e785c5a4051671`，Agent 首次绑定回执同时包含该摘要、完整原请求号和证书指纹 `62ee1677dfd5fb51bf72db712bc84529a2f171a9b256f94079364196a50da094`。[登记回执](public/gw/yofc-r158-gw/registration.json) · [后端原件](public/gw/yofc-r158-gw/staged-manifest.json) · [GWT 绑定](bind.png)
3. GWT 启用、关闭、再次启用中心通道。中心依次实测在线且 Kura 可用、离线、再次在线且 Kura 可用。三步中 Agent PID 634、Main PID 638 和 Agent InvocationID 均相同。Agent 的 UID 为 996，CapEff 为零，NoNewPrivs 为 1。关闭后的详情保留最近一次 Kura 可用值，以 online=false 和实际 TCP 连接消失确认离线。[关闭时](states/disable-center.json) · [重连时](states/reconnect-services.txt) · [重连截图](reconnect.png)

## 中心任务和中断

| 场景 | 实际结果 |
|---|---|
| 中心 React 页面经真实 Agent 查询状态、列出 Kura 快照、读取网络 | 三次 HTTP 202 的原任务 ID 均在详情和 PostgreSQL 中达到 SUCCEEDED，绑定代次均为 1。网络读取返回一个接口、无活动事务、写入关闭。[数据库回执](tasks/tasks-db.tsv) · [网络页面](network.inspect.png) |
| 单独重启 Agent | Agent 获得新 InvocationID，Main 保持原进程。使用同一代证书重新上线，本机绑定文件摘要一致。[中心观察](states/agent-restart-center.json) |
| 单独停止、启动中心 | 中心停止时网关本地 Agent、Kura、NetworkManager 均运行，9443 返回 200；新 GWT 会话从 Agent 读回与原件相同的绑定回执。原中心容器重启后，网关自动重连。[离线读回](read-bind.txt) · [恢复](states/center-restart-center.json) |
| 单独停止、启动 Kura Main | Agent 保持在线，中心实际报告 kuraAvailable=false，恢复 HTTPS 仍为 200；新合法 Main 启动后，中心再次观察到两项均 true，Agent InvocationID 保持。[停机时](states/main-down-center.json) · [恢复后](states/main-restored-services.txt) |

## 发行验收修复

旧核对程序对绑定回执中“暂存材料 SHA-256”只检查 64 位格式。在本轮真实公开回执的副本上，仅替换这一个摘要，旧程序仍通过。console 本地提交 `07a9a7e` 改为正式 GWT 发起绑定前，经测试 VM 控制通道读取后端已完成的公开清单，并核对原请求、网关、公钥、双方 CA、端点和证书有效期。绑定与归档使用清单原始字节的 SHA-256。相同反例现在退出 1，缺失清单及错端点也退出 1；原件验证退出 0。六项自动回归通过，R37 四份历史材料仍按当时的证据范围冷读通过。本轮新清单在现场绑定后由原 Root 读取，与实际 Agent 回执一致；修复后的提前取证顺序仍待正式 VM 部署入口复跑。[反例](public-stage-tests.tsv) · [回归](regression.txt) · [历史复核](historical.tsv)

首次中心 GUI 探针将文件复制到容器 /run 后，运行中的 tmpfs 看不到该文件，TLS 连接中止，尚未提交任务。经已核定的运行中容器写入专用探针并验证摘要后，同一中心入口成功执行三项任务。没有重发已受理的任务。[退出码](exit-codes.tsv)

## 现场、清理与下一步

网关、中心和 PostgreSQL 已依次核验身份并正常退出 0，入场、退场三类运行清单相同，R21 保持原 boot。保留原网关身份、新签发目录、PostgreSQL 数据卷和中心状态卷的归属记录及浏览器原件。工作区未删除中间产物；整轮宿主可用空间净减少 58,540 KiB，停机窗口净增加 2,364 KiB。[停机记录](park.txt) · [空间计量](disk.tsv)

在本目录执行 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS` 可复核公开原件。现场控制脚本和原始日志保存在工作区 `.management-restart-20261201/gateway-bind-r159/`。候选仍需独立 Debian VM 和四网关部署窗口的跨机通信、开关与业务回执。真实 NM/cloud-init/物理硬件交接、amd64、磁盘满/硬断电沿原约定延期。
