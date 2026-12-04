# R270 · yofc-runtime 库包正式实装、直接 purge、包缺席冷启与保留重装

推进父项 #3、#12，关联 #4。本轮台账中 `kura-yofc-runtime` 从未实装。用当前六件正式包建新 Debian 13.7 ARM64 现场，从登记提交 `b48f7ea` 以限定符 `20261204141751` 正式构建库包并实装，随后从已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装，每一步核对 dpkg 载荷、`dpkg --audit`、合法 Main 与原快照。完整父项仍为 **3/12**。[R252 Position 矩阵](../position-native-r252/README.md) · [R210 Wires 直接 purge](../wires-direct-purge-r210/README.md)

## 现场与制品

新隔离 Debian 13.7 ARM64 容器 `81d84dc6adb83fc020195d1dc8bac177d054027084376e41b25b8bd09e4fc136`，六包来源沿用输入清单（Core `b72be74ee2`、Networking `64909a7`、Agent `45cedea`、GWT `e03c8074`、Deployment `a893fa5d`、Wires `36b6aff1`），Agent 先于 Core 安装，首次登录改密并写入 LAN/WAN 配置后合法 Main 启动。[输入清单](evidence/input-pins.tsv) · [建场](evidence/r270-create.log) · [安装](evidence/r270-install.log) · [原 REST](evidence/r270-original-rest.log) · [原 Main](evidence/r270-original-main.log)

库包由 `kura-yofc-runtime` HEAD `b48f7ead90ca399b47077d9306ccd26bcd7a95ba` 的独立 worktree 正式构建：`kura-yofc-runtime_1.0.0~git20261204141751.b48f7ea-270_all.deb`，SHA-256 `2007fd4b736c11de2b21cd39c6d34d05358177036fdd7120af4f82b4df2a7342`（与 11-28 本地旧构建 `7568450e…` 仅限定符不同）。dpkg 记录 13 个条目，其中 4 个普通文件：`siblings/yofc-runtime/6/yofc-iot-runtime-0.0.1-SNAPSHOT.jar` 与 `libexec/addons/yofc-runtime/` 下三份安装、登记、卸载脚本，其余为目录。[提交谱系](evidence/r270-runtime-lineage) · [构建命令](evidence/r270-build.command) · [摘要](evidence/r270-deb-sha256s.txt)

## 生命周期

| 步骤 | 核对 | 退出码 |
| --- | --- | --- |
| 实装 `dpkg -i` | `installed 1.0.0~git20261204141751.b48f7ea-270`，13 条目全部存在、4 文件逐一 SHA，`dpkg --audit` 为空，原三份快照不变；重启 Main 为合法 kurad 写租约进程，恢复 HTTPS 200 | [载荷](evidence/r270-installed-payload-check-3.log) · [Main](evidence/r270-installed-main.log) |
| 从已装态直接 `dpkg --purge` | 包条目消失、`/opt/eclipse/kura/siblings/yofc-runtime` 不存在、`dpkg --audit` 为空；重启 Main 合法 | [purge](evidence/r270-purge-direct.log) · [Main](evidence/r270-purged-main.log) |
| 包缺席冷启 | `systemctl poweroff` 退出 0 后重新启动：同 Root、同 Linux boot，新 PID 1（14:19:46），包仍缺席，`dpkg --audit` 为空，原快照不变，Main PID 646 合法 | [冷启核对](evidence/r270-cold-absent-check.log) · [Main](evidence/r270-cold-absent-main.log) |
| 原包保留重装 `dpkg -i` | 同一 deb，`installed` 同版本，4 文件 SHA 与首次实装逐一相同，`dpkg --audit` 为空；重启 Main 合法 | [重装](evidence/r270-reinstall-retained.log) · [载荷](evidence/r270-reinstalled-payload-check.log) · [Main](evidence/r270-reinstalled-main.log) |

两条 rc≠0 记录均为本轮脚本错误且发生在任何客户机操作之前：`installed-payload-check` 把 shell 函数传给子进程（127），`installed-payload-check-2` 在 `bash -s` 下让 bash 展开了 dpkg 模板变量（1）。记录保留，以独立标签完成核对。[记录一](evidence/r270-installed-payload-check.log) · [记录二](evidence/r270-installed-payload-check-2.log) · [退出码](evidence/r270-exit-codes.tsv)

## 停机冷读、保护点与空间

R270 正常关机退出 0，三类 VM 列表与建场前一致。从停机容器冷读 9 份原件（机器标识、实装 deb、三份快照、四份载荷文件），摘要全部匹配终态记录。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 逐字节一致；R208 停机现场与 R229 原进程 PID 665273 保持。R21 仍为唯一运行测试 VM。只清理 worktree 的 2 个 `target` 构建目录，目录减少 30,896 KiB，清理窗口宿主可用增加 20,604 KiB；整轮宿主可用从 71,921,644 KiB 变为 71,058,944 KiB，主要为新停机容器与 10.5 MB 库包的可写层。[关机](evidence/r270-park.log) · [冷读](evidence/r270-cold-material.log) · [保护点](evidence/r270-protected-after.log) · [R208 与 R229](evidence/r270-other-protected-state) · [测试 VM](evidence/r270-only-running-test-vm) · [清理](evidence/r270-cleanup.tsv) · [宿主前](evidence/r270-host-before) · [宿主后](evidence/r270-host-after)

## 剩余验收

本轮未做 unpacked/half-configured 门禁与 dpkg 中断注入（库包无独立服务，R253/R210 的相应路径沿各自原件）；未安装依赖该库包的 yofc-iot DP。Camel、OPC UA、Cloud、Container 的直接 purge/保留重装/包缺席冷启仍是 #3/#12 矩阵的空白格。去敏证据和命令退出码可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/yofc-runtime-retention-r270/`。
