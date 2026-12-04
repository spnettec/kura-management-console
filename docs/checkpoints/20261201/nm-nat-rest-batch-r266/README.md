# R266 正式网络 REST 拒绝畸形 NAT 规则并保持整批无写入

推进父项 #6，关联 #4 第 10 组和 #12。R265 发现正式网络 REST 对畸形 NAT 规则返回 HTTP 200 而规则实际未生效。本轮在 kura-networking `aaffc4b` 修复入口校验，先以回归复现旧版三处误报，再从登记提交正式构建 ARM64 包，在同一 Root 完成 Networking 保留升级，最后经正式 REST 实测两类畸形批次均返回 400 且整批无写入，正确批次正常生效。完整父项仍为 **3/12**。[R264–R265](../nm-dual-wan-r265/README.md) · [R265 登记的入口缺口](../nm-dual-wan-r265/README.md#实际报文与原政策恢复)

## 缺陷复现与修复

旧版 `NetworkConfigurationRestService.updateNetworkComponentConfigurations` 把整批更新直接交给 `updateConfigurations`。`FirewallConfiguration` 的旧解析器会跳过格式错误的规则，并把未识别的伪装开关读成 `false`，因此截断拼接的规则和写成 `enabled` 的开关都得到 HTTP 200，持久化的却是另一份规则。新增的回归用例在修复前实测三处误报：`rejectsTruncatedNatPolicyBeforeWritingEitherComponent` 的两个参数化和 `rejectsInvalidMasqueradeWithoutNormalizingItToFalse`，均 `expected: <400> but was: <200>`。[修复前复现](evidence/r266-rest-regression-before.log)

修复在 `failureHandler.checkStatus()` 之后、任何写入之前，对每个含 NAT 属性的更新调用 `validateNatRules`：用现有 `FirewallConfiguration` 解析再序列化，要求与提交值无损往返（忽略布尔大小写和可选的尾随分号），否则抛出 400 `Malformed NAT rules in <属性>`。provider 的 `MANIFEST.MF` 补 `org.eclipse.kura.net.firewall;version="[3.0,4.0)"`。修复后同一回归 18 项全过，正式构建 2,266 项测试 0 失败 0 错误。[修复后回归](evidence/r266-rest-regression-after.log) · [正式构建测试汇总](evidence/r266-formal-tests-summary.tsv) · [提交谱系](evidence/r266-networking-lineage) · [构建命令](evidence/r266-build.command) · [限定符](evidence/r266-build-qualifier)

## 同一 Root 的正式保留升级

R266 复用 R265 建立的 Debian 13.7 ARM64 隔离容器 `2cd216c84974304defe91b84c499aef0455194ad71710396e27b07de66fb540d`，Root `1048735:13372996`，Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。六包来源沿用输入清单：Core `b72be74ee2`、Agent `45cedea`、GWT `e03c8074`、Deployment `a893fa5d`、Wires `36b6aff1`，原 Networking `64909a7` 正式包 SHA-256 `114c3b5355fea218d6a18f2aebb1fa47cbe3b4492b13bd39dd13a34dc7cd466e`。[输入清单](evidence/input-pins.tsv)

新包由 `aaffc4b` 的独立 worktree 以限定符 `20261203231233` 构建：`kura-networking-3.0.0~git20261203231234.aaffc4b-266_all.deb` SHA-256 `c4c7fa86978fb31d4d220f01351f4c0eae8d8d23096badf3c7d177c813d030ce`，配套 `kura-firewall-only` SHA-256 `43b1fdf1311c06c8cdcbe18f4f7d69f5ed7a8c708aa7a7d8a4a8c4ba3ef39200`。升级序列：停 Main → `dpkg --unpack`（unpacked 期间 Main 保持停止）→ `dpkg --configure` → 核对 `dpkg --audit` 为空、Root 与 boot 不变、NetworkManager PID 3330 与 Agent PID 2692 的 InvocationID 不变、原三份快照和三份 NetworkManager profile 摘要不变 → 实装 JAR `/opt/eclipse/kura/siblings/networking/4s/org.eclipse.kura.rest.network.configuration.provider-3.0.0-SNAPSHOT.jar` SHA-256 `cb040760d8b91383be2689eb5a569b6f84fa5f24c8dd33b7d4ed085e5b72cedf`，`NetworkConfigurationRestService.class` SHA-256 `2dc02013e647a53e98908374f86e865a386129cb3d94653d9453c1ddc12f0be9` 含新拒绝文本，Bundle-Version `3.0.0.20261203231233`，Import-Package 含新增的 `org.eclipse.kura.net.firewall` → 启动 Main。[暂存](evidence/r266-staged-successor.log) · [解包门禁](evidence/r266-unpacked-gate.log) · [现场核对](evidence/r266-successor-site.log) · [实装载荷](evidence/r266-actual-artifacts.log) · [生效 provider](evidence/r266-effective-provider.log)

Main PID 5674 为合法 Java Main：UID 993（kurad）、`CapEff=0000000000000400`、`NoNewPrivs=1`、持有 `/run/kura-key-service/writers/lease.lock` 写租约，恢复 HTTPS 200。GWT 登录、XSRF 与网络配置读取均 200，证书指纹与升级前相同。[Main](evidence/r266-successor-main.log) · [会话](evidence/r266-successor-session-ready.log)

## 正式 REST 实测

三份批次都基于原配置并带 `takeSnapshot: true`，同时在同一批里改动 LAN 地址，用以证明拒绝时同批的端口配置也不落地。

| 批次 | 同批改动 | 畸形规则 | 实际结果 |
| --- | --- | --- | --- |
| `reject-v4` | LAN 地址 `192.0.2.71` | `firewall.nat` 两条规则被截断拼接为 `主;主备` | **400** `Malformed NAT rules in firewall.nat` |
| `reject-v6` | LAN 地址 `192.0.2.72` | `firewall.ipv6.nat` 备用 WAN 的伪装开关写成 `enabled` | **400** `Malformed NAT rules in firewall.ipv6.nat` |
| `admitted` | LAN 地址 `192.0.2.9` | 备用 WAN 关闭 IPv4 伪装，尾随分号 | **200**，规则与地址生效 |

两次拒绝的响应体已逐字核对。每次拒绝前后分别抓取内核两族 forward/postrouting 规则、`y266lan` 的 NM 连接与地址、三份快照、`kura-legacy-firewall` 下 44 份原件、三份 NM profile 的 SHA-256，以及 NetworkManager、Agent、Main 的 MainPID 与 InvocationID，三份抓取逐字节相同，证明整批无任何写入，也未生成快照。[IPv4 拒绝](evidence/r266-ipv4-malformed-rest.log) · [响应体](evidence/r266-write-fresh.json) · [IPv6 拒绝](evidence/r266-ipv6-malformed-rest.log) · [响应体](evidence/r266-write-reject.json) · [拒绝前](evidence/r266-before-rejection.log) · [IPv4 拒绝后](evidence/r266-after-ipv4-rejection.log) · [IPv6 拒绝后](evidence/r266-after-ipv6-rejection.log) · [请求原件](evidence/r266-request-reject-v4.json) · [请求原件](evidence/r266-request-reject-v6.json) · [请求原件](evidence/r266-request-admitted.json)

正确批次返回 200 后，NetworkManager 将 `y266lan` 置为 `192.0.2.9/24`，`iptables -t nat postrouting-kura-ipf` 只保留 `-o y266wan1` 的 MASQUERADE，`ip6tables` 两条保留，原三份快照与 NM、Agent 进程代保持。REST 读回收敛后 `firewall.nat` 为 `…wan1…,true,#;…wan2…,false,#`，IPv6 策略不变，与内核一致。该次写入新增快照 `snapshot_1796389651461.xml` SHA-256 `d46c8dd9c1eceaf25e49d9c076eb2d5b047f8bc9d0024975c8772a85b314e041`。[接受](evidence/r266-corrected-rest.log) · [内核](evidence/r266-corrected-driver.log) · [读回](evidence/r266-actual-http-readback-converged.log) · [终态原件](evidence/r266-final-material.log)

## 两处探针竞态与一处脚本错误

`successor-session` 首次在 Main 启动后立即探 GWT 得到 404。`/var/log/kura.log` 显示 443 连接器于 `23:14:42,934` 开启，`o.e.k.w.Console` 于 `23:14:45,527` 才激活，404 原件抓取于 `23:14:44.241`，落在两者之间；当前 `/` 返回 302，REST 会话端点返回 401。控制脚本的 GWT 探针改为有界等待后以独立标签重跑通过，原 404 原件与记录保留。[时序](evidence/r266-gwt-404-timing.log) · [404 原件](evidence/r266-gwt-ready-early-404.html) · [原记录](evidence/r266-successor-session.log)

`actual-http-readback` 在 PUT 后 0.75 秒读回，当时 `NetworkConfigurationService` 已是新地址而 `FirewallConfigurationService` 仍是旧规则。Core 的 `getComponentConfiguration` 对 ManagedService 直接读 Config Admin，对 `SelfConfiguringComponent` 则调用 `provider.getConfiguration()` 读组件内存配置，要等 Config Admin 异步派发后才更新。`corrected-driver` 已等待内核收敛，读回脚本未等待自配置组件；补有界等待后以独立标签重跑，首次轮询即收敛且与内核一致。[原记录](evidence/r266-actual-http-readback.log) · [收敛读回](evidence/r266-actual-http-readback-converged.log)

`actual-http-readback-settled` 的 rc=1 是本轮脚本对 base64 填充字符的错误断言，不涉及现场观察，记录保留。[记录](evidence/r266-actual-http-readback-settled.log) · [退出码](evidence/r266-exit-codes.tsv)

## 停机冷读、保护点与空间

R266 正常关机退出 0，Docker、OrbStack、Parallels 列表与建场前一致。从停机容器冷读 52 份原件，包括机器标识、四份快照、`kura-legacy-firewall` 44 份原件与三份 NM profile，摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 逐字节一致；R208 停机现场与 R229 原进程 PID 665273 保持。R21 仍为唯一运行测试 VM。[关机](evidence/r266-park.log) · [冷读](evidence/r266-cold-material.log) · [保护点](evidence/r266-protected-after.log) · [R208 与 R229](evidence/r266-other-protected-state) · [测试 VM](evidence/r266-only-running-test-vm)

按 r216、r226、r240 的惯例只清理 worktree 的 13 个 `target` 构建目录（可由 `aaffc4b` 加构建命令与限定符重建），目录减少 48,320 KiB，清理窗口宿主可用增加 30,168 KiB。整轮宿主可用从 78,146,884 KiB 变为 74,148,364 KiB，其中 R266 场景清理后约 20 MiB、停机容器可写层 845 MB，其余减少无法归属本轮输出。[清理](evidence/r266-cleanup.tsv) · [清理目录](evidence/r266-cleanup-targets.txt) · [宿主前](evidence/r266-host-before) · [宿主后](evidence/r266-host-after)

## 剩余验收

受托双栈多 WAN、其他报文、Wi-Fi、modem、unsupported 以及跨 Linux boot 的原历史合法恢复仍按冻结台账核证；R264 原待决只沿原围栏核定。畸形规则的拒绝已在正式 REST 入口实证，GWT 页面不直接构造此类请求。去敏证据和命令退出码可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/nm-nat-rest-batch-r266/`。
