# R197 生成代准备的派发前拒绝与正式续接

父项 #7，关联 #1、#3、#12。开始补生成代业务历史容量时，实装发现连续准备在 Root 派发前检查的缺陷。本轮完成旧版复现、修复、正式 ARM64 制品及独立新 Root 的拒绝、取消、再准备、归档和冷读。64 条业务历史全量容量仍按原台账验收。

## 原始现场

旧现场容器 `e1681262d2f3dcea31e99513c8137461b02f13d19e78bc01673637fd88948d95`，Root `1048610:12596117`，正式 Core `5a188710ed` 配 GWT `e03c807`。第一个准备 `60e59076-b7b0-4f6e-a475-c60a58eb20c9` 成功且仍有效。Chrome 第二个新号 `7d0e3cf9-e173-4881-9cb0-ee9b4304e602` 返回 `UNKNOWN`。原 Root 的预约 `bc600f04-a2d3-42cd-91e4-428d0234f429` 已为 `INTAKE`，但没有对应业务记录。本机读取原件确认阻塞原因为 `PREPARATION_PENDING`。原回执、两笔私有意图和场景正常关机保留。 [原浏览器响应](original-preparation-dispatches.tsv) · [原 Root 证据](incident-original.json) · [原现场关机](original-park.log)

## 修复与配对制品

Core `e15d27c9aec5f07c1a75a77b963f01fcca53718e` 在 Root 预约及进入 `INTAKE` 前检查是否还有未关闭的准备。已有准备时，只对这次新号在确认无原业务记录后持久化 `NOT_ADMITTED`。已进 `INTAKE` 的旧号继续按原规则处理。

旧版两条新增回归复现失败，修复后 Linux ARM64/JDK 21 共 71 项回归通过。首次运行没有给历史用例装配 cipher 夹具，重新按实装原包核对过的 cipher JAR 挂载后全通过。使用隔离 Maven 写缓存、JDK 21、正式 Core reactor 和 Debian ARM64 打包入口，构建 `kura_6.0.0+api2~git20261203080604.e15d27c-1_arm64.deb`，SHA-256 `9ef02780a165f1f7c2030e1cbc4123545a5d9f30ca39ffcca2bdcd2f5909dbeb`。配对 GWT `e03c807`；先装 Agent，再正式安装 Core 与 sibling，Debian 版本顺序、七包 273 件载荷、实装 Core 服务源码摘要均核验通过。 [旧版回归](unit-baseline.log) · [ARM64 回归](unit-candidate.log) · [打包结果](core-deb-summary.txt) · [包与 Git 源流](input-pins.tsv) · [实装版本](installed-versions.tsv) · [实装载荷](installed-payload.tsv)

## 后继候选实装

独立容器 `51e2db71943bd05233b194a92bcf5b82105eeaac70bdba2308c9009535444e3e`，Debian 13.7 ARM64，Root `1048610:12598814`。通过只绑定回环的测试转发访问产品 GWT，容器没有外部网络和挂载。 [现场](scene.log)

| 条件 | 实测 |
| --- | --- |
| 已有准备时明确拒绝新号 | GWT 第一份准备 `4f46aabe-7389-4175-b590-f63df2752de0` 成功。第二个新号 `d4593dac-1cb3-4dc0-b27a-5cb166111f72` 返回 `NOT_DISPATCHED / SERVER_NO_DISPATCH`，Root 原预约 `25e87a6a-1f42-476a-b813-fea6de58b116` 为 `NOT_ADMITTED`，没有第二份业务记录或生成代私有业务意图。 [逐次派发](preparation-dispatches.tsv) · [拒绝界面](generation-pending-refusal.png) · [Root 原件](refusal-native.json) |
| 正式取消原准备后准入新号 | 以原准备号、原历史摘要和原 keyring 摘要通过已安装 Root 套接字执行签名取消 `bbcf774b-4284-4bf1-93e1-bf496798cbca`。GWT 独立第三号 `56ed7ce6-a1fb-4b28-8b34-653ae425cef6` 准备成功，当前活跃密钥不变。 [Root 原取消](cancel-original.jsonl) · [GWT 新准备](browser-readmit.json) |
| 归档与同 Root 冷读 | GWT 正式归档第一份已取消准备，归档号 `cea71b57-8266-4cbc-adce-2c29c6c3b0d8`。Main 3049 重启为 4327，原 boot、FD 9 写租约、Agent invocation、原 keyring、取消、归档和拒绝都保持。新浏览器只读确认原拒绝、归档和第三份准备。 [归档](generation-signed-archive.png) · [新浏览器](browser-cold.json) · [原件](cold-native.json) |

## 余项与资源

生成代 64 条活动业务历史的正式填充、满额原号和签名归档后补位尚待执行。后续填充应对每笔准备走正式取消，再创建独立新号。R197 旧 `INTAKE` 与 R195 历史 `UNKNOWN` 都保留原件。完整父项 **3/12**。 [父项台账](../current-parent-audit.md)

两个独占容器均已正常关机，R190 原容器进程与 Root、R21 原 boot 和 R196 停机现场核对保留，未新增 VM。仅清理本轮后继场景可重建中转包和独占构建缓存。来宾目录减少 255,376 KiB，该段宿主可用减少 100 KiB。宿主构建目录减少 1,717,856 KiB，清理窗口宿主可用增加 1,083,892 KiB。后继场景净变化 −774,952 KiB。 [后继停机](park.log) · [既有场景](preserved-after.txt) · [磁盘](space-deltas.tsv) · [退出码](exit-codes.tsv)

运行 `shasum -a 256 -c SHA256SUMS` 和 `python3 verify.py` 复核证据。
