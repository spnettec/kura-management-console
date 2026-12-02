# R160 · 绑定网关上独立卸载和重装 GWT

父项 #3/#12，关联 #5/#7。网关已登记并在线时，用 Debian 正式维护入口中断 GWT 移除，按原 Root 续接，再直接从已安装状态独立 purge。两次重新启动 Main 均确认原 GWT 路径退出服务，恢复端口可用，Agent 维持同一 systemd InvocationID。完整父项仍为 3/12。

| 阶段 | 实测 |
|---|---|
| 安装与绑定 | Debian 13.7 ARM64，新 Docker systemd 容器，独立机器标识、网关 ID 和 Kura 后端 CSR；外部 CA 在隔离签发环境签发。先装 Agent，再装 Core、Networking、GWT、Deployment、Wires。中心和独立 PostgreSQL 使用新的容器和卷。setup pair→operations 后登记 201、读取 200，再在原 GWT stage、bind、打开远程通道。 |
| 制造中断 | 停止 Main，独占组件登记锁，让正式 postrm 到达自身 30 秒超时。dpkg 返回 1，状态 deinstall ok half-installed，两个 GWT JAR 均已移除，登记仍保留 management-ui。Agent 和恢复服务持续 active。 |
| 原地续接 | 释放测试锁，重跑 dpkg --remove 返回 0，进入 config-files。随后 dpkg --purge 返回 0，其他 sibling 顺序和内容逐字节一致。重新启动 Main，HTTPS /admin/auth 返回 404，9443 恢复入口返回 200。 |
| GWT 缺席期间 | 中心 React 页面下发 agent.status、kura.snapshot.list 和 network.inspect，三个任务均获 HTTP 202，原号均在 PostgreSQL 查到 SUCCEEDED，绑定代次均为 1。 |
| 独立 purge | 从原 deb 恢复 GWT，校验两个 JAR 与初装一致，重启 Main 确认 GWT 提供服务。再从完整安装状态直接 dpkg --purge，返回 0。新的 Main 持合法 fd 9 租约，采样时 443 尚无监听（curl 7），恢复页返回 200。此次仅核实包载荷和登记已移除、当时无 GWT 响应。 |
| 最终重装 | 再装同一 deb，两个实装 JAR 与归档 SHA-256 逐一相符，组件仅登记一次。新浏览器登录后读回原请求绑定文本，字节与初始回执相同。5 次中心采样均为 online=true、kuraAvailable=true，Agent 调用代次一致，Main 各阶段 PID 不同。 |

正式输入的提交、路径和 SHA-256 见 [inputs.tsv](inputs.tsv)。中心源码对照版本为 75efbff，使用 R157 已登记镜像，核实镜像修订标签以及发行路径 Git 差异。网关身份见 [create.txt](create.txt)，中心与数据库身份及卷见 [center-identity.txt](center-identity.txt)。原 CSR 为 37228965-7eab-41f7-a9f0-e3195280f31a，签发证书 SHA-256 为 602d8eb44acd1d75b5acf48dab36763ea448fd00e28ec9f17bd33260df011c7a。公开材料位于 public，敏感材料只保存在本机隔离现场。

本次使用同一容器 Root 与同一 OS boot 中的多次冷 JVM 启动。R21 原 boot 占用唯一测试 VM 名额。R158/R159 原现场保留。真实独立 VM 下的对应复验、其他组件及 launcher 的剩余中断组合、候选四网关终验继续按原台账推进。Wires 的 Core 引擎归属已复核，见 [R154](../wires-script-cleanup-r154/README.md)，本轮实际 Main 打开 Core plugins/4s 内的 provider。

从本目录执行 `python3 -B verify.py` 可离线验签并核对原请求、注册和绑定、任务及生命周期回执。原隔离脚本和精确命令保存在工作区 .management-restart-20261201/gwt-purge-r160/control。阶段退出码见 [exit-codes.tsv](exit-codes.tsv)，中断时的 dpkg 退出码 1 见 [interrupt.log](interrupt.log)。

结束后按容器 ID 和卷标签核对归属，三个 R160 容器均已停止并以 0 退出，运行中容器、OrbStack 和 Parallels VM 清单与开始前相符。临时包源与安装下载共 502268 KiB，所在容器 tmpfs 已随关机释放。现场目录保留，关机前后由 3428 KiB 到 3440 KiB，增加 12 KiB。宿主 Data 卷全轮实测可用空间从 171158372 KiB 至 170807436 KiB，净减少 342.71 MiB。
