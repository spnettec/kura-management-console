# 冻结 GWT 上游条目的现行处置

R51 补父项 #4、#7、#11、#12。现行 GWT 将服务发现从 Console 启动阶段移到请求阶段。Wire Graph 和 Drivers and Assets 的 RPC 路径在原鉴权上下文注册，Wires 查图同时核对 graph 与 definition 两个 OSGi 服务。服务缺席时，Wires 与驱动发现的相关请求先完成权限与 XSRF 验证，再返回 `SERVICE_NOT_ENABLED`。Wires 快照下载在同样的验证后返回 HTTP 503。原号 Driver/Asset 操作回执、回查和撤销仍走 Core 原记录入口。 [源码登记](gwt-frozen-r51/source-lineage.txt) · [回归](gwt-frozen-r51/candidate-build-summary.txt)

Wires 附加配置在进入转换和条件写入前，核对与读取修订成对的原厂商 PID。空值和不同厂商都由正式入口拒绝，原配置和 revision 保持。有合法替换意图的图节点继续按原受管路径更换，不继承原厂商私有字段。上一代 GWT 的构建 JAR 在同一厂商核对用例中曾失败，候选回归证明错误分支零条件写入且无旧入口回退。 [旧件失败](gwt-frozen-r51/baseline-factory-diagnostic.txt) · [候选测试](gwt-frozen-r51/candidate-build-summary.txt)

| 上游登记 | 现行处置 |
| --- | --- |
| `05b1613` | 只处理已移除的 Command 页面。按 YOFC 既有功能边界结案。 |
| `23de647` | 同一页面已有 RequestQueue 和一次安装的排序 handler，保持等待与异步读取生命周期。 |
| `9495468` | 路由关闭时仍读 DHCP 的已存配置。现行 DHCP 构建回归 4 项通过。 |
| `9301b1c` | 现行 FileServlet 对包、快照和资产 CSV 使用同一个 UploadGuard。限量返回 413，竞争返回 429，安装期异步持有 permit。当前四组上传相关测试共 20 项通过。实装上传边界纳入部署 GUI 后续场景。 |
| `1c51246` | 现行发现依据厂商 PID，driver 8 项、pub/sub 9 项测试全过。 |
| `f2c9f3e` | 本地 `3bd6d48` 适配按请求发现与现有鉴权，实装两个 provider 完成缺席、恢复回读。 |
| `79659e4` | 本地 `7ae1817` 已适配会话，R44 原生浏览器验收保留。 [R44](core-gwt-session-current.md) |
| `039252d` | 本地 `8cf40c1` 适配成对的只读投影和条件更新，覆盖同一逻辑边界。 |
| `a326038` | 保留现行 CloudConnectionManager 与旧 CloudService 双路契约。当前消费及状态发现有旧 caller，双入口实装基线已有证据。 [Cloud 兼容实装](cloudcat-endpoint-current.md) |
| `4c9b9b8` | 现行状态行测试 7 项通过。ARM64 软件 watchdog 另有 Main 恢复与本机配对实证。 [R49](core-watchdog-companion-current.md) |
| `b6f1c91` | 依赖 DriverDescriptorService，Driver 和 Channel 导入均为 API2，包内实际 manifest 已检查。 |
| `6c63867` | 针对 Eclipse CI Maven 镜像对 OSGi prefs 的 workaround。现行构建用隔离 Central 配置，正式 GWT reactor 编译了登录及控制台的两个六排列并产出 Debian 包。 |

## 实装与页面

JDK 21、Maven 3.10.2，使用 R50 独立 Maven 缓存的 APFS 副本。保留 API JAR SHA-256 `5e95306f762aff2d260069608a671b6a3ba3edc7759b4844d5c6d0a1fe9682c6`，构建前后比对通过。GWT 主 bundle 43 项和测试模块 505 项均通过。首次候选构建的驱动 servlet spy 因测试类路径缺少 JSON 类型在建模时失败，测试改用同类现有模式的子类，正式 clean install 重跑退出 0。 [构建和工具链](gwt-frozen-r51/candidate-build-summary.txt) · [首次测试诊断](gwt-frozen-r51/first-build-test-fixture-diagnostic.txt) · [退出码](gwt-frozen-r51/exit-codes.tsv)

独立 Debian 13 ARM64 OrbStack，实例 `01M8SH1N1R0R27FS5P2QCEJF9A`，Root `63:257`，boot `4a47237c-6470-40f6-97a5-7ff3d37ca30f`。APT 正式安装 Core、Deployment、GWT 和 Wires 四包。GWT 实装版本 `3.0.0+api2~git20261201192309.c2e6320-1` 高于原 R44 包。发布件 SHA-256 `26660d658c2cef3bf01c31409aa2ffe42c682f8cc9397f920e4579b835ef3381`，Web2 JAR `ab33a5f7533bce1d558c9f87c39023f8ae7753e6bf7f4273759bbf8465242620` 与 reactor、Maven 缓存、DEB 内载荷及已装文件逐字节一致。 [四包与探针摘要](gwt-frozen-r51/native-inputs.sha256) · [实装读回](gwt-frozen-r51/native-final-readback.txt) · [JAR 核对](gwt-frozen-r51/native-final-installed-gwt.txt)

实际 SCR 只控制这个测试 Root 上两个已安装的 provider。浏览器先使用正式 GWT 登录和首轮改密，然后打开 Wire Graph 与 Drivers and Assets。服务缺席时两个入口分别隐藏，使用原授权路径/有效 XSRF 的只读调用均返回 GWT `//EX`。provider 回注册后两页重新可用，实际调用均返回 `//OK`。Main 始终为 PID 15302，持同 Root 写租约。Web2 bundle 218 与三个 servlet 注册 ID 196、198、197 在五个状态中保持。NetworkManager 在线，READY 与 configured 的签名验证通过。 [浏览器结果](gwt-frozen-r51/gwt-browser-results-resume-wires-off.json) · [实装 provider 转换](gwt-frozen-r51/native-provider-transitions.tsv) · [Wire Graph 截图](gwt-frozen-r51/r51-wires-restored.png) · [Drivers and Assets 截图](gwt-frozen-r51/r51-drivers-restored.png)

首轮探针等候超时，浏览器误用页面标签，未发送服务切换命令。第二次浏览器真实读取 Wire Graph，探针在发出 SCR 停用前因缺少 `BundleDTO` 导入退出。改为完整探针后 Wires 停用已成功，浏览器 JS 用错响应状态读取方式。检查原 Main 和原 OSGi 服务状态，补齐浏览器观察后从已停用状态继续，原停用只有一次。 [首次现场](gwt-frozen-r51/native-first-attempt-readback.log) · [DTO 阶段](gwt-frozen-r51/native-dto-attempt-readback.log) · [原 Main 续接](gwt-frozen-r51/native-resume-wires-disabled.log)

测试 VM 与专用浏览器隧道已正常停放。候选 GWT 已进入本地 `c2e6320`。构建和运行原件保留在工作区隔离目录。完整父项仍为 **2/12**。冻结 GWT 条目的源流归类及两处实际适配完成，继续补部署 GUI 的上传与下载边界、Core JWT 的实际发行场景和联合发行门禁。 [停放身份](gwt-frozen-r51/native-stopped.json) · [磁盘计量](gwt-frozen-r51/disk-accounting.tsv) · [本机原件](../../../../.management-restart-20261201/gwt-frozen-r51/) · [12 父项现状](current-parent-audit.md)
