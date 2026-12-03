# R241–R243 · Core 换版期间非 root Agent 冷启动

本轮补父项 #3、#12，关联 #6。R243 在已登记的 Core 升级中成功冷启动正式 Agent。正式续配后同一 Agent 接回合法 Main，原业务配置保持。完整父项 **3/12**，已核证 #2、#10、#11。

## 失败原件与修复

- R241 的旧 Agent 在正式 Core 后继已解包、Main PID 为 0 时，启动前检查连续报 `Configured Core required for local peer authorization`。正常停放后同一容器曾重启，Root 由 `1048735:13149627` 变为 `1048738:13149627`。仍能读取 D-Bus 代际、原 Linux boot 和 dpkg 状态。这一现场保持未配置，签名升级记录留在原卷层。[R241](r241-old-agent-and-root.log)
- Agent `2c11ef4` 将正式 systemd 的当前启动调用与手工检查分开。只在已签名 Core 升级、同 Root、同 Linux boot、版本命中和 Main 停止的条件下，沿原已授权的 Core unit 和 loader 继续启动。普通核验和新授权保留已配置门禁。R242 实测 Core 解包后，原快照与 Networking 模板均被移入已审查的暂存目录。首次修复仍从原路径读取模板，导致实际 `FileNotFoundError`。[R242 暂存原件](r242-preserved-template-and-data.log) · [R242 拒绝](r242-first-fix-refusal.log)
- Agent `7eb8f4a` 在原模板缺失且当前签名升级仍有效时，从 Core 的原暂存目录读取模板。继续核对已发行模板摘要、systemd 实际副本和有效 capability 范围。现有原授权、远程开关、材料证明和 UID 检查均经正式启动配置执行。[回归与构建](build-checks.log)

## R243 正式复验

新 Debian 13.7 ARM64 systemd 场景 `7032cc084178e67bef58e3696af018fa613953869524d7daa1f2887db37ab750`，独占 Root `1048735:13176113`。容器网络为 none，无卷挂载。正式入口安装独立的六包，在实际 NetworkManager VLAN 243 上取得原配置。使用已登记的 Core `9351c9739e` 正式 ARM64 后继 `3014285b73`，dpkg 比较确认版本递增，解包退出 0 后为 `install ok unpacked`。原来运行的 Agent 跨解包保持 PID 和 InvocationID，Core Main 为 0。[现场](create.log) · [输入](input-pins.tsv) · [解包](original-core-unpack.log)

停止原 Agent 进程后重新经正式 systemd 单元启动。普通检查退出 1，实际服务首次启动后 UDS 返回 `agentAvailable=true` 和 `kuraAvailable=false`，Main 仍为 0。Root 启动证明绑定当前 InvocationID、同 boot、同 Root 和原 Agent 身份摘要。Agent PID 为 4371，自动重启次数为 0。[冷启动](authenticated-cold-agent.log)

同 Root 正式 `dpkg --configure kura-core` 退出 0，维护围栏正常结算。Agent PID 4371、InvocationID 和重启次数保持，UDS 同时报 Agent 和 Kura 可用。Java Main PID 5663 为 `kurad`，`NoNewPrivileges=yes`，仅 `cap_net_bind_service`；Agent 为独立 UID、无 ambient capability。GWT 首次探针观察到 404，同一 Main 就绪后为 302，HTTPS 原证书、正式登录、XSRF 与配置读取通过。原 UUID、11 个 VLAN 字段及带实际 802.1Q 标签的两族 ICMP 往返均一致。原快照在解包时按暂存路径核证、续配后按实装路径核证。[正式续配](original-native-configure.log) · [首次 404](original-vlan-after-configure.log) · [同 Main 就绪](same-main-gwt-ready.log) · [双栈报文](original-vlan-on-ready-main.log) · [原字段](original-network-values.log)

## 出品、停放与余项

| 出品 | 版本、源码或摘要 |
| --- | --- |
| 正式非 root Agent ARM64 | `0.1.0~r243.7eb8f4a-1` |
| Agent deb SHA-256 | `f71667237e33d062fc8a764c340bd1537c19b79a83a30fc96476bb1aaadc5cf1` |
| Agent ELF SHA-256 | `d858bba57513d6a268097c228f703427efb8d6882bf8a5c82c12c32944d7b05b` |
| Agent source manifest SHA-256 | `b64f395ee00eebcbfd0ff3adcc51ef44aafe2fb65e5eb19d5d0193a86db08076` |
| 同构建 observer all deb SHA-256 | `bef3fff82b4a26efc1c718e91426e6322ac125b4039df807a211b91cb9ee847d` |
| Core 后继 ARM64 版本 | `6.0.0+api2~git20261203195107.3014285-1` |
| Core 后继 ARM64 deb SHA-256 | `4a746e79fb19b21794e9df1ba21d20ad30fdc506300dff4687f44a5d7a1fdc1d` |

JDK 21.0.13.1，实装六包 265 件载荷匹配。最终 Rust 1.95.0 ARM64 重新编译，262 项登记 Rust 输入和协议摘要与通过 20 项 runtime identity 回归的制品相同。Python 的最新启动与模板回归 21 项，既有 native-source 21 项及 Debian 13 正式打包回归 101 项通过。较早一次包装套件使用旧 Python，另一次使用已经重写协议引用的出品树，两次失败随退出码保留。候选 observer 已出品，其余验证继续按台账。[实装逐件](installed-pair-final.log) · [回归与构建](build-checks.log) · [三轮退出码](exit-codes.tsv) · [R241 退出码](exit-codes-r241.tsv) · [R242 退出码](exit-codes-r242.tsv)

R243 正常 poweroff，退出 130、PID 0、无 OOM，停机核对 16 件原件逐字节一致。R241 和 R242 保持停放，失败记录与 Core 未配置现场保留。R190 原 Root 和进程、R21 原 boot、R229 原进程核证一致，唯一运行测试 VM 是 R21。只清理 R243 经 SHA-256 配对的来宾暂存副本，目录减少 251,804 KiB，窗口内宿主可用空间变化 −4 KiB。原制品、原 Root、正式退出码及私有夹具留在工作空间 `.management-restart-20261201/core-agent-cold-maintenance-r24{1,2,3}/`。[停机冷核](final-poweroff-and-cold-read.log) · [原现场](protected-inventory-final.log) · [清理](cleanup-verified-package-stage.log)

本轮的冷启动指在同一 Linux boot 内停止并重新启动 Agent 进程，Core 保持原 Root 的 unpacked 状态。独立 PID 1 冷启且 Root 继续可证、物理设备号变化时的合法续接、其他 Core 中断点、全部 provider/launcher 矩阵及四台网关终验继续留在原台账。外部延期仍按原三类。
