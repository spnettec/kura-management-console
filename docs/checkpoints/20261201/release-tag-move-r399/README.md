# R399 · 标签第三次移动：Core 到 `995be9ce0b`（暂存恢复输入在全新安装上可用的修复）

用户 2026-12-08 决定（“需要移”）。kura 的 `v2026.12.0-yofc` 是附注标签，从 `1a23894fa9` 移到分支当前 HEAD `995be9ce0b`，**只推送到 fork `heyoulin`**（上游 `origin` 没有这个标签，推送后回读为空）。其余六个组件的标签与制品不变。原件在 [evidence](evidence)（`python3 -B verify.py` 退出 0），脚本在 [control](control/move-tags.sh)。

| 仓库 | 原标签对象 → 原提交 | 新标签对象 → 新提交 | 新发行包（SHA-256） |
| --- | --- | --- | --- |
| kura | `2710be49…` → `1a23894fa9` | `2cfce507…` → `995be9ce0b` | `kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb`（`7e45cb73…`，[R396 出的包](../recovery-input-r392/build-4-995be9ce)） |

- **移动的四个提交**（`3da3c864d4`、`13e0897d76`、`4cbff53e81`、`995be9ce0b`）：`kura-recovery-input.service` 以自己才创建的目录为启动条件，全新安装的网关上 Agent 第一次读或暂存恢复输入得到 `UNKNOWN`，一次请求后 socket 单元 `failed (trigger-limit-hit)`；现在服务启动前由 systemd 建好状态目录，目录不存在时未授权的读写答 `FORBIDDEN`；`kura-recovery-main.service` 按发行原样。[R392–R396](../recovery-input-r392/README.md)
- **与原发行包逐文件对照**：659 个文件清单相同、610 个逐字节相同；45 个 jar 只差 `MANIFEST.MF` 的构建时间戳；非 jar 的不同只有 `bin/kura_native_recovery_input.py`、`install/kura-recovery-input.service` 和两份随包摘要（[对照](../recovery-input-r392/build-4-995be9ce/evidence/core-deb-compare.txt)）。
- **这组制品上的实证**：R396（恢复输入路径 33 步全过）与 **[R397](../recovery-input-r392/four-gateway-r397/README.md)（四网关终验：12 步一次过、`ALL STEPS PASSED`、4/4 在线且 Kura 可用）**——R397 在移动之前跑，现在它就是标签所指制品的终验。
- 七个仓库移动前后的标签对象、类型、指向的提交与 HEAD 都在 [tag-objects.txt](evidence/tag-objects.txt)；远端回读在 `remote-kura.log`，上游回读（应为空）在 `upstream-kura.log`。`manifest.json`（core 块、amendments、`verification.currentReleaseSet` → R397）、发行记录、运维说明（新增第 10 节：暂存恢复输入）同步更正。

如实登记：console 仓库在移动时没有未提交的改动。
