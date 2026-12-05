# 父项 #12 正式源码/发行门禁 · 本版签收核对（2026-12-05）

依据 2026-11-24 [冻结台账](../20261116/OPEN-TASKS.md#冻结完整台账) 第 12 条：“WIP 已保存完整447候选并不等于原 guarded apply/正式发布通过。继续以新源码执行必要范围验证和全盘 review，不把旧报告、green manifest 或已闭环写操作重新跑一遍当作证明。”以及[父项台账](current-parent-audit.md) #12 尚需的“其他后继和组件生命周期场景的原数据及全盘门禁复核”。正式发布标签名 `v2026.12.0-yofc` 由用户核定。**结论：#12 按本版范围签收，累计 5/12（#2、#5、#10、#11、#12）。**

| 冻结条件 | 本版证据 |
| --- | --- |
| 新源码的必要范围验证（不沿用旧报告） | R300 以含 R297 修复的 Networking `729c661` 对 R294 同组 Core `a04b2f5`／Agent `017f799`／GWT `e03c807`／Deployment `a893fa5`／Wires `36b6aff`／中心镜像 `fd1f9063` 重跑四机终验：12/12 步 OK、4/4 online + kuraAvailable、0 条错误日志、四份安装回执与六组件摘要逐项一致 [R300](release-tag-r300/README.md)。R294 为上一轮（Networking `9ef768b`）[R294](four-gateway-r294/README.md) |
| 正式 VM 安装链 | R277 三包在新 VM 经正式 `vm-install.sh` 首装、跨 boot 无干预恢复 [R277](nm-vm-boot-fresh-r277/README.md)；R274 六包真实 VM 首装、重启后合法 Main 与原快照恢复 [R274](nm-vm-boot-r274/README.md) |
| 其他后继/组件生命周期原数据 | Triton `7642e95` 与 yofc-runtime `b48f7ea` [R271](triton-retention-r271/README.md)；Camel `9ec44ad` [R278](camel-retention-r278/README.md)；OPC UA `31c6363` [R279](opcua-retention-r279/README.md)；Cloud `6344527` [R280](cloud-retention-r280/README.md)；Container `f5e7571` [R281](container-retention-r281/README.md)；Artemis `29af8b9` [R296](artemis-retention-r296/README.md)；各包首装、直接 purge、包缺席 PID 1 冷启、保留重装后载荷逐文件相同。Agent ARM64 打包测试 40/40（`8e71fd3`） |
| 全盘门禁复核 | R293 从已提交树冷读 190 个检查点目录（SHA256SUMS 全通过）与 86 个 `verify.py`（全通过），0 失败 [R293](cold-recheck-r293/README.md)；本轮再冷读 R300 检查点（[verify.py](release-tag-r300/verify.py)） |
| 正式发布标识 | 七仓附注 tag `v2026.12.0-yofc` 已推送到 fork 并逐一回读（[tags-readback.txt](release-tag-r300/evidence/tags-readback.txt)）；发行清单 [docs/releases/v2026.12.0-yofc](../../releases/v2026.12.0-yofc/README.md)；六份 deb SHA-256 重新计算一致（[deb-sha256.txt](release-tag-r300/evidence/deb-sha256.txt)） |

## 本版范围与登记（不影响签收）

- 四机终验环境为用户核定的 OrbStack 来宾（R286）；原验收条件中的 Parallels 第四台因无“干净且装有 Tools”的基线未执行，留作登记，不主张通过。
- 宿主到 OrbStack 网段被企业路由覆盖，GWT 登记经 `ssh <gw>@orb -L` 转发；来宾内 443 正常。gw-1 首次不经转发登记 `#login-user` 超时 180 s，原件保留在 [attempts](release-tag-r300/evidence/attempts/)。
- 中心镜像配对提交 `fd1f9063` 之后 console 仓 110 个提交只改 `docs/` 与 `packaging/`（宿主侧安装器，不进入镜像）。
- Agent 发布后修复 `757e120`（removal allowance 识别两种 Networking drop-in 摘要）不在本版内，待下一版打包。
- 已做包生命周期实证的七个 sibling（Artemis、Container、Cloud、OPC UA、Camel、Triton、yofc-runtime）不在四机安装集内，本版未打标签。
- 转入其他父项的登记项：产品未在接管时启用开机 companion 单元、Core ≤`265e788` 的受困退役网关无原位续接（R290/R291，#3/#6）；#1/#3/#4/#6/#7/#8/#9 其余格子按[父项台账](current-parent-audit.md)继续。
