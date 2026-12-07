# R385 · 标签移动：Core 到 `1a23894fa9`（R379），Networking 到 `5f8d68f861`（R380）

用户 2026-12-08 决定：“要移”。两个仓库的 `v2026.12.0-yofc` 都是附注标签，从原提交移到各自分支的当前 HEAD，**只推送到 fork `heyoulin`**（上游 `origin` 没有这个标签，推送后核对为空）。其余五个组件的标签与制品不变。原件在 [evidence](evidence)（`python3 -B verify.py` 退出 0），脚本在 [control](control/move-tags.sh)。

| 仓库 | 原标签对象 → 原提交 | 新标签对象 → 新提交 | 新发行包（SHA-256） |
| --- | --- | --- | --- |
| kura | `ce94e3dd…` → `9b62139d88` | `2710be49…` → `1a23894fa9` | `kura_6.0.0+api2~git20261207121054.1a23894-1_arm64.deb`（`fcf4e2fc…`，R379 出的包） |
| kura-networking | `0b009e5b…` → `729c66146d` | `9744f7f0…` → `5f8d68f861` | `networking-r380.deb`（`b0dbb2d8…`，R380 出的包，`…5f8d68f-380`） |

- **与原发行包逐文件对照**：Core 659 个文件清单相同、612 个逐字节相同，45 个 jar 里 42 个只差 `MANIFEST.MF` 的构建时间戳，只有配置 bundle（含 key-recovery 里那份）的 `ConfigurationServiceImpl` 与 REST 配置入口的 `ConfigurationRestService` 不同，另有随包摘要两份（[core-deb-compare](evidence/core-deb-compare.txt)）；Networking 52 个文件清单相同、31 个逐字节相同，10 个 jar 里 8 个只差构建时间戳，网络配置 REST 与防火墙配置两个 bundle 各有一个 class 不同，启动器与启动脚本是 R380 的改动，另有 9 份随包摘要（[networking-deb-compare](evidence/networking-deb-compare.txt)）。
- **这组制品上的实证**：[R384](../release-set-r384/README.md)（全新首装、冷启、两项新行为在位）。四网关终验（R300）没有在这组制品上重跑。
- 七个仓库移动前后的标签对象、类型、指向的提交与 HEAD 都在 [tag-objects.txt](evidence/tag-objects.txt)；远端回读在 `remote-*.log`，上游回读（应为空）在 `upstream-*.log`。`manifest.json`、发行记录与运维说明同步更正。

如实登记：console 仓库在移动时有一个未提交的新检查点目录（R384，随本提交入库），不影响标签；agent 的标签仍在 `017f799`（分支头 `23508ca` 之后的三个提交不在本版），本记录不涉及。
