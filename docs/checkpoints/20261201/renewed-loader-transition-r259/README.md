# R259 · 第二代绑定网关跨 Core loader 摘要冷续配

父项 #3、#4、#8、#12，关联 #7。正式复验通过。第二代证书及两代续期原件随 Core 与 Agent 跨 loader 摘要冷续配保留，原中心两笔任务保持，恢复后新状态与快照列表均成功。完整父项 **3/12**，已签收 #2、#10、#11。

## 原失败与修复

[R258](../renewed-loader-transition-r258/README.md) 已完成第二代证书实际上线、Core 冷续配及 Agent 解包，后继 Agent 续配时正式检查器因旧公开 peer 和新适配器元数据不匹配而拒绝。Agent `45cedea44dc0f1d4b09e54f166fbcbfe3baa07f1` 使准备和包准入通过原低权限检查器核证续期历史，并写入不可变意图。在新载荷已解包、公开 peer 尚未发布时，按原意图重新核对全部续期回执、两代候选、材料指纹、原业务库存和签名 Core 交接。新回归验证了该阶段可读回原历史，以及变更终态回执时的拒绝。第一次扩大回归范围时，普通端点路径的测试替身无法接收新增 loader 参数。只在实际 loader 维护时传该参数，151 项 ARM64 回归通过。[首次扩大回归](earlier-regression-failure.log) · [正式回归](arm64-regression.log)

## 现场和正式制品

Debian 13.7 ARM64 网关 `d7b7b000adc671e471ea660525c6ee9e5b065644465e8888fb61fc5e735ec46e`，Root `1048742:13323519`，Linux boot `0a772a86-c508-404d-8e6a-5f2abbf021ce`。正式中心 `fd1f9063b59f96f3baedf08ea8475eaa8f3db881` 镜像 `sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e`，数据库使用独立 PostgreSQL 容器与独占卷。网关先安装 Agent，再安装 Core、Networking、GWT、Deployment 和 Wires。网关、中心、数据库共享本场景专用的回环命名空间，网关停机时中心与数据库保有原进程及原卷。[场景](scene-create.log) · [前继制品](stage.log) · [中心和数据库](center-identity.txt) · [子仓及 SHA](successor-pins.tsv)

| 制品 | Debian 版本 | SHA-256 |
| --- | --- | --- |
| Core 前继 | `6.0.0+api2~git20261203204759.195823b-1` | `18d131189976f610f29060c4f5e7b95be3752a45c7e0752f1d2b263a44b7f633` |
| Core 后继 | `6.0.0+api2~git20261203212718.fda2db7-1` | `4b143b5651e12e449baa7613bf704a72a5616804a0a57c65fadd1e77cf567cfc` |
| Agent 前继 | `0.1.0~r248.fe43055-1` | `870aa1f5907cfb06d2339d3baf3d1d8cc2a0122ae99ab9be7446372c0d1a61e4` |
| Agent 后继 | `0.1.0~r259.45cedea-1` | `63d5cfc4b84bdecfb8ba738303ec17387abf1605c8465966ca353776a9c2cf3e` |

Core 使用登记的跨摘要 R253 制品。Agent 从当前提交正式以 `native-nonroot-v1` 打包，前后 263 个 Rust 编译输入和正式协议归档相同，沿用已核对的 ARM64 ELF。实际 Core loader 摘要从 `547a54ef690cb38f4895bfd659883c32a0003addb53bd633a236daffc706b033` 变为 `935e56987e9104e56a9a0476729147f2c22ce89da2f6a7e3053e01c6b4a8b0fa`。Java bridge 相同，两份 Debian 升序比较通过。[Agent 制品](agent-package.json) · [源清单](agent-source-manifest.json) · [编译输入](agent-binary-lineage.txt) · [后继配对](stage-formal-successors.log)

## 实装结果

1. 由 Kura GWT 后端生成两份独立 CSR。独立外部测试 CA 签发各自的公开证书，中心先登记后绑定。首份 CSR `53b0cc81-180f-41e9-861c-0fcdc5c8898a`，续期 CSR `2477c7fe-162b-45cb-98cb-d4e103aadf9e`。正式中心与 GWT 保留续期原号，从实际 mTLS 观察绑定代 2 及证书 SHA `c9d42bdfc25804c9170805012bcad9f820ec51583424c9def8a2be409c558ba0`。两代各产生一笔成功的真实状态任务，再关闭远程通道并排空停机。[中心续期](center-original-renewal-approval.json) · [GWT 原号](gwt-renewal-original-observation.json) · [第二代上线](renewed-before-center.json) · [原任务](before-task-rows.txt)
2. 正式入口拒绝已被取代的首代 UUID，退出 1，未创建意图或 mask。当前第二代进入原联合号 `ecee30d3-11b5-4bcc-9491-f13a25c9daaa`，Core 子维护号 `42f5ef19-8eae-43bb-bb99-f9918514ef59`。Core 解包后正常停机，冷读原意图、签名 capture、维护围栏和 Agent mask。新 PID 1 与原 Root、machine-id、Linux boot 和回环命名空间匹配，中心与 PostgreSQL 原进程保持。排空两材料 socket 后，正式 Core 续配、Agent 解包和续配均退出 0。原号两次查询均为 APPLIED，70 份原文件、两代历史、两笔 SUCCEEDED 的原 SQLite/WAL 库存和四份签名 Core 证明都匹配。[准备](joint-prepare.log) · [停机证明](cold-original-proof.log) · [原 Root 冷启动](cold-after-site.txt) · [Core 续配](joint-core-configure.log) · [Agent 正式续配](joint-agent-configure.log) · [去敏证明](retention-summary.json)
3. 显式先启 Agent 再启 Core。合法 Main 真实持写租约、恢复 HTTPS 9443 返回 200，并加载 Core 脚本 provider。Agent UID 996、NNP 1、有效能力为零。六包 265 件实装载荷匹配。通道初始仍 OFF，经 GWT 显式打开后用同一第二代证书复连，中心连接纪元更新。两笔原 PostgreSQL 任务逐字段保持，新的状态和快照列表均 SUCCEEDED。两代 CSR、公钥、证书配对及原 CSR 读回通过，中心和 PostgreSQL 进程及配置、数据钥保持。[合法 Main](legal-main.log) · [载荷](installed-payload.log) · [通道关闭](restored-off-center.json) · [复连](restored-on-center.json) · [R259 四笔任务](after-task-rows.txt) · [任务截图](after-browser.png)
4. 核对卷标签和实际挂载后，网关、中心、PostgreSQL 与回环保持容器全部正常退出 0，无 OOM。冷读原维护三份回执、四件签名 Core 文件、原机器标识和两件安装载荷。R258 的原 UNKNOWN、mask、两份回执和 70 个原文件再次冷读相符。R190、R21、R229 与早期原现场保持，R21 仍为唯一运行测试 VM。只清理已核可重建打包目录，目录减少 7,216 KiB，清理窗口宿主实际可用空间增加 7,380 KiB。[停放](park.log) · [终态冷读](stopped-readback.log) · [R258 原件](original-r258-unchanged.log) · [保护现场](protected-after.log) · [空间计量](cleanup.json)

本轮验证了两个 systemd PID 1 生命周期内的同 Root 联合续配。真实 Linux 跨 boot 及当前候选四网关保持待验。R258 的原号不变，已通过的 R208 和 R257 沿原证。完整原件和发行包在工作空间 `.management-restart-20261201/renewed-loader-transition-r258/` 和 `.management-restart-20261201/renewed-loader-transition-r259/`。本目录可用 `python3 -B verify.py`、`shasum -a 256 -c SHA256SUMS` 冷核。[全轮退出码](exit-codes.tsv)
