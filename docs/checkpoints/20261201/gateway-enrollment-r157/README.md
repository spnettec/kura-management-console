# R157 网关 CSR 的生成、签发和中心登记

父项 #12，本轮复核 #2 方案 A 的登记边界及 #4 的 Wires 脚本归属。原 12 个父项仍通过 #2、#10、#11，共 3/12。

## Wires 代码归属

当前 Core `0491dee4d4`、Wires `36b6aff` 均为干净工作树。对照 Wires 上游跟踪分支，生产 EngineProvider 和五项引擎测试均已从 YOFC Wires 删除。Filter、Conditional 使用 Core 导出的 WireScriptEngine。重读 R151 Debian、R154 的 Core JAR、Wires Debian 与 DP，两个 Wires 发行物均无 provider 或引擎类，四个组件类与实装验证的字节一致。冷读校验退出 0，已有 Surefire 回执为 Core 5/5、Wires 394/394。[本轮摘要](wires-recheck.txt) · [ARM64 安装、移除与保留重装](../wires-script-source-r151/README.md)

## 当前候选

管理中心仓 `7855956` 将四网关正式部署入口接到原 GWT 的方案 A。领取每台 Kura 后端生成的公开 CSR 和原请求号，外部签发后先提交中心，再核对绑定前的离线记录、原 GWT 绑定回执及上线后的实际证书。重复现场、另一台的证书、缺少六包清单和错误网关 ID 的拒绝均已留证。脚本测试 5/5。[退出码](exit-codes.tsv)

1. GWT 基线为 `7880866e8e2c7b506e6efd3996bb10f6d9e3fc6b`，Debian SHA-256 为 `b8d596eb0ab4ecca17af549aa2b657b37ef7fc380df8c76ca810f4b9e133d63d`。首次 JDK 21 reactor 测试因目录形式的序列化策略检查失败。第一次改用独立测试模块时 Maven 返回 0，但实际使用了后备缓存 JAR。显式按 JAR 安装后，五份 Surefire XML 的实际 classpath 均命中 Debian 中的 `b82e9e3fc1ef3fb18100db07f6ccca266a02a54cfc095d87e060298a8bf6c125`，22 项全部通过。[各套件及摘要](classpath.tsv)
2. 使用这份发行 JAR 的 RemoteIdentityStore，在宿主四个独立存储目录实际生成四把新网关密钥与 CSR，由外部测试签发目录签证。四份客户端证书的公钥均与原 CSR 一致，均在原请求中通过后端证书暂存。归档只含公开材料。签发工具的默认镜像标签在本机缺失，改用已核定的 ARM64 镜像 ID；独立无网络签发回归通过。[后端调用](PackagedEnrollment.java) · [暂存回执](fresh-stage.tsv)
3. 从 `d05cbe131e029a8ed6e0fed6b9b85df59c5967d9` 对应的正式 Dockerfile 和干净运行时代码构建 Linux ARM64 中心，配独立 PostgreSQL 16 容器和两个新卷。默认 Docker 地址池耗尽，核对所有现有子网后创建独立内部网络。第一次经宿主端口请求 setup 被拒，中心仍处于 setup-required。用原容器 ID、原卷和完全相同的安装凭据冷续，在中心网络命名空间运行验收客户端，经 setup pair → operations 完成正式初始化。四次提交均为 HTTP 201，按各自 ID 读取均为 HTTP 200，均为第一代、离线、指纹匹配。完成后两容器均正常退出 0。[镜像及源码](center-image.txt) · [容器和卷](center-identity.txt) · [四份登记](registered.tsv) · [停机](center-final-stop.txt)
4. R37 四个历史原请求的公开 CSR、签发证书、原绑定回执与最终在线指纹均可只读复核。本轮新实测覆盖宿主后端与真实中心登记。候选在四台网关的正式 Main、浏览器绑定、远程通道与四机同时在线仍待验。R21 保留原 boot，占用唯一运行测试 VM 名额。[历史请求](historical.tsv)

在此目录执行 `python3 -B verify.py` 可按取证时间冷核四份当前公开回执。原始构建日志、首次错误、私有材料及已登记现场保存在工作区 `.management-restart-20261201/gateway-enrollment-r157/`。公开材料的摘要见 [SHA256SUMS](SHA256SUMS)。

## 磁盘与后续

校验发行 JAR、测试 XML、Git 与 Docker 挂载及打开文件后，清除本轮专用检出中可重建的 GWT 编译目录。该隔离目录计量减少 98,544 KiB；清理窗口宿主实际可用空间增加 4,932 KiB。专用测试 classpath 的现有消费者和原件保留。[清理计量](cleanup.tsv)

下一次有测试 VM 名额时，先在单个独立网关验证 9443、正式 Main 的启动租约和浏览器登记回执。四机同时上线按已授权的最终部署窗口另行取证。
