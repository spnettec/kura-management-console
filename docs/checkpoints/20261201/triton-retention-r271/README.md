# R271 · Triton 包正式实装、直接 purge、包缺席冷启与保留重装

推进父项 #3、#12，关联 #4。本轮台账中 `kura-triton` 从未实装。沿用 R270 的流程：从登记提交 `7642e95` 以限定符 `20261204142426` 正式构建，在新 Debian 13.7 ARM64 六包现场实装，随后从已装态直接 purge、同 Root 换 PID 1 冷启（包缺席）、原包保留重装，每一步核对 dpkg 载荷、`dpkg --audit`、合法 Main 与原快照。本轮所有记录退出码为 0。完整父项仍为 **3/12**。[R270](../yofc-runtime-retention-r270/README.md)

## 现场与制品

新隔离 Debian 13.7 ARM64 容器 `ec181f3b880632f8d0db74335e0c3c50487b8e968f1234e148ab2d661da92e98`，六包来源沿用输入清单（原 Networking `64909a7`），Agent 先于 Core 安装。[输入清单](evidence/input-pins.tsv) · [建场](evidence/r271-create.log) · [原 REST](evidence/r271-original-rest.log) · [原 Main](evidence/r271-original-main.log)

`kura-triton` HEAD `7642e95` 独立 worktree 正式构建 `kura-triton_2.0.0~git20261204142426.7642e95-271_all.deb`，SHA-256 `2bb434d1d556ba0a29ceec4e2c7e430459c6e07b7554f9138291da5de7e74939`。4 个普通文件：`siblings/triton/6s/org.eclipse.kura.ai.triton.server-2.0.0-SNAPSHOT.jar` 与 `libexec/addons/triton/` 下安装、登记、卸载脚本。[提交谱系](evidence/r271-triton-lineage) · [构建命令](evidence/r271-build.command) · [摘要](evidence/r271-deb-sha256s.txt)

## 生命周期

| 步骤 | 核对 | 退出码 |
| --- | --- | --- |
| 实装 `dpkg -i` | `installed 2.0.0~git20261204142426.7642e95-271`，4 文件逐一 SHA，`dpkg --audit` 为空，原三份快照不变；Main 合法 | [载荷](evidence/r271-installed-payload-check.log) · [Main](evidence/r271-installed-main.log) |
| 已装态直接 `dpkg --purge` | 包条目与目录消失，audit 为空；Main 合法 | [purge](evidence/r271-purge-direct.log) · [Main](evidence/r271-purged-main.log) |
| 包缺席冷启 | `poweroff` 退出 0 后重启：同 Root、同 Linux boot、新 PID 1，包仍缺席，audit 为空，原快照不变，Main 合法 | [冷启核对](evidence/r271-cold-absent-check.log) · [Main](evidence/r271-cold-absent-main.log) |
| 原包保留重装 | 同版本，4 文件 SHA 与首次逐一相同，audit 为空；Main 合法 | [重装](evidence/r271-reinstall-retained.log) · [载荷](evidence/r271-reinstalled-payload-check.log) · [Main](evidence/r271-reinstalled-main.log) |

停机冷读 9 份原件（机器标识、deb、三快照、四载荷文件）。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot `f7c94e53-d6a3-4405-82fc-0a2c9cf187db` 逐字节一致；R208 停机现场与 R229 原进程 PID 665273 保持；R21 仍为唯一运行测试 VM。只清理 worktree 的 2 个 `target` 目录，目录减少 71,500 KiB，清理窗口宿主可用增加 34,416 KiB；整轮宿主可用从 71,080,372 KiB 变为 70,172,608 KiB。[关机](evidence/r271-park.log) · [冷读](evidence/r271-cold-material.log) · [保护点](evidence/r271-protected-after.log) · [R208 与 R229](evidence/r271-other-protected-state) · [测试 VM](evidence/r271-only-running-test-vm) · [清理](evidence/r271-cleanup.tsv) · [宿主前](evidence/r271-host-before) · [宿主后](evidence/r271-host-after) · [退出码](evidence/r271-exit-codes.tsv)

## 剩余验收

Triton 服务本身需要 Triton 引擎二进制，本轮只核证包生命周期。Camel、OPC UA、Cloud、Container 的直接 purge/保留重装/包缺席冷启仍是 #3/#12 矩阵的空白格，各自需要业务夹具。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/triton-retention-r271/`。
