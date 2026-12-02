# R128 三口自动 NAT、WAN 切换及同 Root 冷启逐包验收

2026-12-02。补父项 #3、#5、#6、#12，完整验收仍为 **3/12**。

新建一台 Ubuntu 26.04.1 ARM64 Parallels 隔离 VM。核对关机快照、实际 VM 身份、测试口 MAC、新机器标识和新 SSH 身份。使用 R127 正式 `native-nonroot-v1` ARM64 Agent/observer、Core API2 和 Networking。校验全部 Deb SHA-256，先安装 Agent/observer 再安装 Core/Networking，核对实装与运行 ELF。临时 OSGi 夹具用 JDK 21 和实装 API2/Equinox ABI 编译，经真实 ConfigurationService 设定一个自动 NAT LAN 和两个 WAN；核对持久快照和两个活动 WAN 后卸载夹具。原生接管按独立新编号完成围栏、转换、初始化和合法 Core Main 切换。Agent UID 995、cap0、NNP1，中心通道关闭。[现场、快照及启动代](case.tsv) · [制品与提交](artifacts.tsv) · [输入校验](input-checks.log) · [角色持久化](guest-role-terminal.log) · [正式接管](guest-startup.log)

正式 broker 拒绝缺少备用 WAN 的单 WAN 提案，保持配置及零 checkpoint。完整 schema 2 矩阵进入 `WAIT_CONFIRM`，真实 LAN 从 `.10` 改为 `.12`，内核有两条指定入/出接口的 MASQUERADE。确认后 checkpoint 归零，同号归档。首个汇总脚本读错确认指针字段，随后沿原号只读复核确认状态、内核表、归档 SHA-256 和合法 broker 身份。[应用与原始失败](guest-matrix-confirm.log) · [内核矩阵](matrix-table-pending.json) · [只读复核](guest-matrix-readback.log)

三张实装 virtio 测试卡由 NetworkManager 管理。三个相互隔离的 Linux 网络命名空间通过 `tc` 和 veth 接入这三张卡的内核路径。仅给测试目的地址安装两条有序静态路由，管理口保留默认路由。独立 UDP 客户端和两个 WAN 端点完成真实收发。主 WAN 断开后选备用，原 profile 重连后重新选择主 WAN。初次运行和冷启后各三次，WAN 对端实际见到对应出口源地址并回送原负载，nft 逐包跟踪命中对应的 Agent `inet yofc_nm` 规则。六个新流均未命中 legacy MASQUERADE。临时 trace 表随后删除，核对 Agent 表、原确认指针、管理路由和 checkpoint。覆盖范围为隔离来宾中的 IPv4 UDP 新流和 NetworkManager 路由切换。[六次实测汇总](packet-matrix.tsv) · [初次逐包证据](packets-run-3/) · [冷启逐包证据](packets-cold/) · [终态读回](guest-final-readback.log)

首次冷启见到正式 boot 单元未启用、三个测试口被 initramfs 的 DHCP 抢先接管、Core 因恢复门禁拒绝启动。原租约和确认回执哈希保持。沿原 Root 按 R125 既有入口启用正式单元，以 MAC 将三个测试口排除出早期 DHCP，保留原 initramfs 与校验日志。系统所有者仅在本夹具持久配置 IPv4 forwarding。完全关机再启动后读到 `PUBLISHED / RESTORED / REBOUND`，三份原 NM profile、两条原 NAT 策略和合法 Core Main 自动恢复。schema 4 冷启回执绑定原 schema 2 策略、原确认号和原历史回执 SHA-256。重复调用返回 `ALREADY_REBOUND`，三个启动回执保持。[拒绝及原状态](guest-cold-enablement-before.log) · [冷启配置](guest-arm-vendor-cold.log) · [正式冷启和回执](guest-cold-observe.log)

夹具失败原件一并保留。来宾实际只枚举四张卡，端点改为来宾内独立命名空间。首个 JDK 夹具尝试仅找到来宾 JRE，改用宿主 JDK 21 配对实装 JAR。即时 CM 读回先于异步回调，沿原快照和活动 profile 只读核证。首个抓包脚本使用了 nft 保留字，修正后发现 veth 的网关目的 MAC 未保持，修正夹具 MAC 后实测通过。冷读探针的状态和 JSON 路径断言也分别留下原件。[命令退出码](exit-codes.tsv) · [来宾网卡枚举](guest-actual-pci.log) · [端点诊断](guest-packet-diagnosis.log) · [修正后端点](guest-packet-wire-destination.log)

R128 贯穿现场仅运行这一台测试 VM，每次正常关机后核对其他 VM、OrbStack 和 Docker 容器身份。原现场和未决证据均留存。只清理已经逐字节封入可重建 JAR 的宿主 class，目录减少 8 KiB，宿主可用空间当次测量变化 0 KiB。停机态只读、正式退役和逆向、网络矩阵其他原场景和四网关候选终验仍待核。[最终关机](final-park.log) · [空间计量](cleanup.tsv)
