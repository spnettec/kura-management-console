# R166 已绑定网关再次换端口并保留原回执

父项 #7，关联 #3、#9、#12。管理员可在 Cockpit 复核当前已发布端口及操作号，再明确确认下一次发布。Agent 将替代请求绑定上一发布号和结果摘要。旧操作仍可按原号读取，运行选择来自当前发布。中断后只允许补全原请求。回归覆盖失去公开配置写入回执、拒绝过期审查、旧格式续配和历史摘要改动。[回归与退出码](regression.txt) · [命令退出码](exit-codes.tsv)

## 现场和制品

新 Debian 13.7 ARM64 系统容器 `6bab0f651676…`，Root `235:11914632`。Agent 来自 Git `fe4bc86`，以 Rust 1.95.0 重新构建 Linux ARM64 ELF，正式 `native-nonroot-v1` 包为 `0.1.0~r166.fe4bc86-1`，SHA-256 `f68bfe756f9c1c8c20fe564fc7c2f5366299bb74e265a21800111221fdb6bc85`。安装器来自 `8947290`，SHA-256 `1579886df50cbd5a7722823ba17449936d9a28f982369bc1cc72212165fddef9`。按 Agent→Core→四 addon 正式安装并核对载荷，原 Kura 启动入口使用 Java 21。真实 Cockpit 337 通过 PAM 登录。ARM64 Agent Python 回归 51 项、安装器 Python 回归 32 项、Rust 连接配置 6 项通过。[Agent 打包](agent-package.log) · [安装器](installer-package.log) · [六包载荷](installed-payload.txt) · [现场身份](create.txt)

中心沿用 Git `6170835` 的正式镜像，独立 PostgreSQL 与卷，经 pair→operations，Rust/React 真实页面发出状态、快照、网络三条只读任务。本网关在原 GWT 新生成 CSR，外部 CA 签发后先登记再绑定。[中心与卷](center-identity.txt) · [登记回执](registration.json) · [GWT 公开材料](staged-manifest.json)

## 原号与实际连接

| 运行阶段 | 确认结果 |
| --- | --- |
| 初始 | 网关使用 `127.0.0.1:18444` 上线，绑定代次 1。Cockpit 实测相关服务运行时禁用发布。[中心](bound-center.json) · [运行中](browser-running.json) |
| 第一次换端口 | 经 GWT 关闭通道后，Cockpit 正式发布返回 `26b3cc20-4db5-483f-898b-0fc915d079eb`。实际 Agent PID 7448、UID 996 的连接指向隔离中心的回环转发端口 `28444`，中心仍报告原证书和代次在线。[页面](port-published.png) · [状态](first-status.json) · [套接字](first-socket.txt) |
| 再次发布 | 用过期的上一操作号提交时安装器退出 1，经原 Root 查证仍只有首笔目录且无 pending。真实 Cockpit 确认返回 `18444`，新号 `9efa2c7e-9986-4e5f-bd79-35d59e47bcb5`，引用首笔原结果 SHA-256。正式状态为 APPLIED/READY，刷新得到同号。实际 Agent PID 9995、UID 996 在原登记端口重新上线。[确认](return-confirm.png) · [刷新复读](return-published.png) · [替代回执](second-result.json) · [套接字](second-socket.txt) |
| 原数据 | 首笔意图、结果与发布回执的文件 SHA-256 一致，原号仍为 APPLIED。两次发布均核对原身份回执和原执行库字节。两次只读检查的逻辑库存均为三个 SUCCEEDED，中心 PostgreSQL 的三个原任务编号、结果和绑定代次逐字节一致。[首笔核对](first-receipt-preserved.txt) · [旧原号](previous-status.json) · [任务原件](tasks-after.txt) |

## 失败与续接

开始时，首次回归发现返回登记端口仍在套用旧格式的提前校验，修正后 51 项完整回归退出 0。现场 Cockpit 安装前曾缺离线 apt 配置，停止对应 apt 进程，核实未解包；从已校验依赖原地续接后安装退出 0。运行中第二次准备时，状态轮询重复登录触发中心 HTTP 429。改用同一认证会话，续用已关闭的通道及首笔现场。过期审查拒绝后，测试错误地期待 CLI 公开内部异常文本，改为检查退出码和原目录。第二笔发出后，浏览器的 5 秒读回断言先退出，正式入口核对同 Root 新原号已发布。该笔按原号做只读复验，页面刷新与实际连接均通过。[退出码](exit-codes.tsv) · [超时后原号](second-observed-after-timeout.json)

网关、中心和 PostgreSQL 正常停止，唯一运行测试 VM 仍为 R21。校验 Git 导出和 Debian 暂存可精确复原，确认无进程和挂载消费者后清理。目录减少 142,608 KiB，宿主测量窗口可用空间增加 145,540 KiB。[停放](parked.txt) · [磁盘](cleanup.tsv) · [本机原件和制品](../../../../../.management-restart-20261201/transport-replace-r166/)

同主机名再次换端口已验收。跨主机名、续期后改端点和中心发布地址维护仍按父项 #7 核证。完整父项仍为 3/12。用 `python3 -B verify.py` 与 `shasum -a 256 -c SHA256SUMS` 冷核本目录。
