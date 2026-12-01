# 实装 GWT 暂存中心地址与原申请恢复

R54 补父项 #7、#9、#12。新建 Debian 13 ARM64 OrbStack `01M8SKRHR58CW4NGEE976TRMV3`，Root `72:257`。APT 先装 Agent `96c493f` 的 `native-nonroot-v1`，再装 Core `9b76757599` 和原 GWT `c2e6320`。Agent ELF、Java bridge、两份 Core API JAR 和 Web2 JAR 与登记的包及构建输出一致。原生 Core READY 和 configured 同号验签通过。正式初始化、本机 peer、材料读取与远程开关四笔授权均有原回执。Agent 和 Main 最初 PID 为 12869 与 12857，分别以 UID 500 与 995、`NoNewPrivs=1`、capability 0 与 0x400 运行，NetworkManager 在线。 [现场](gwt-center-address-r54/native-identity.log) · [三包版本、Git 和 SHA-256](gwt-center-address-r54/lineage.tsv) · [已装载荷](gwt-center-address-r54/installed-payload.log) · [实际授权和进程](gwt-center-address-r54/native-ready.log)

| 实装浏览器步骤 | 结果 |
| --- | --- |
| 网关端生成并下载 CSR | Kura 后端生成原申请 `856820ac-c6c7-4bf4-a532-8501a4ea2e49`，提交一次。外部签发端验证 CSR 签名，用专用客户端 CA 签回，并核对叶证书与 CSR 同一公钥。独立中心 CA 有不同摘要，网关私钥留在原 Root，UID 995、0600。 |
| 材料不全及地址输入拒绝 | 有地址、客户端证书和签发 CA，但缺中心信任 CA 时，暂存与绑定不可点击，实际暂存 RPC 数为零，原目录无暂存。填齐后提交非 HTTPS 地址，实际返回 HTTP 200 的 GWT typed rejection，界面提示复核材料，没有生成暂存。 |
| 合法地址与后续草稿 | 同一 CSR 的合法 HTTPS 地址和三项公开材料成功暂存。另填合规的新地址时界面标为未保存，绑定同意及提交被禁用。重新提交不同地址仍被拒绝，原证书材料清单与完整标记摘要一致。通过「Refresh saved requests」读回同号、同地址、同摘要，Agent 保持未绑定。 |
| 同 Root 冷启动 | Core 和显式启用的 Agent 由 PID 1 自动启动。新 boot、JDK 21 Main、写租约和 Agent 最小权限已确认。远程通道仍关闭，HTTPS 叶证书和暂存文件逐字节一致。新浏览器会话从正式界面选中原申请，读回同一地址，并从下载文件名核对完整 UUID。下载的公开 CSR 与首次字节一致。 |

[正式浏览器 CSR](gwt-center-address-r54/csr-formal.json) · [实际浏览器矩阵](gwt-center-address-r54/matrix-formal.json) · [原生暂存与 READY 验签](gwt-center-address-r54/native-immutable-stage-readback.log) · [冷启实装观察](gwt-center-address-r54/cold-platform.log) · [冷启界面读回](gwt-center-address-r54/cold-retained.json) · [原地址界面](gwt-center-address-r54/r54-cold-saved-address.png)

首次浏览器定位点到登录文字，未进入改密步骤；确认网关无申请后用正式登录按钮完成首登改密。首次地址测试里的子路径已进入拒绝分支，测试没有关闭 Warning 弹窗，合法提交观察超时。核对原 CSR 和无暂存的实际状态后，正式复验改用非 HTTPS 反例并按界面关闭 Warning，合法暂存与原号回查通过。第一次冷启动时 Agent 单元为 disabled，本轮初始化时只启动当前进程。保留该状态后，在四笔授权完成的原 Root 显式启用已核定单元。再次冷启后，宿主只读脚本漏传申请号；沿实际同 boot 补上原申请号并完成核对。新浏览器没有原本地引用，原请求输入框为空。改用已保存申请列表和公开 CSR 下载核对完整 UUID，整个冷读未派发 CSR、暂存或绑定。 [首次登录观察](gwt-center-address-r54/csr-first.json) · [首次地址观察](gwt-center-address-r54/browser-matrix-first.log) · [原申请核对](gwt-center-address-r54/recovery-before-valid-stage.log) · [首次冷启动实态](gwt-center-address-r54/first-cold-agent-disabled.log) · [显式启用](gwt-center-address-r54/authorized-agent-autostart-enable.log) · [首次冷读定位](gwt-center-address-r54/cold-formal.json) · [退出码](gwt-center-address-r54/exit-codes.tsv)

本轮地址使用隔离的 `.test` 域名，验收范围为绑定前的公开材料校验、原暂存保护和冷读。已绑定网关的地址迁移、中心自身发布地址维护、落盘半凭据恢复和历史首次 TLS UNKNOWN 仍按原台账核证。R54 VM 正常停放，保留原申请、原暂存和测试签发原件；Agent 与 Core 的开机单元保持启用。归档仅含去敏观察和公开测试材料摘要。 [停机](gwt-center-address-r54/native-final-stop.log) · [宿主磁盘采样](gwt-center-address-r54/disk-accounting.tsv) · [本机原件](../../../../.management-restart-20261201/gwt-center-address-r54/) · [12 父项台账](current-parent-audit.md)
