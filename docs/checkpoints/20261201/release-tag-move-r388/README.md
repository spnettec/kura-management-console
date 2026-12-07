# R388 · 标签再移动：Networking 到 `3b40be2921`（R386），Agent 到 `23508cac83`（R335 的包，R387 实证）

用户 2026-12-08 的两项决定：恢复失败的启动改为放行并记录原因（取代同日早些时候的封闭规则）；Agent 不应强依赖 Kura 的 Networking，标签随之移动。两个仓库的 `v2026.12.0-yofc` 都是附注标签，移到各自分支的当前 HEAD，**只推送到 fork `heyoulin`**（kura-networking 的上游 `origin` 没有这个标签，推送后回读为空；kura-management-agent 没有上游）。其余五个组件的标签与制品不变。原件在 [evidence](evidence)（`python3 -B verify.py` 退出 0），脚本在 [control](control/move-tags.sh)。

| 仓库 | 原标签对象 → 原提交 | 新标签对象 → 新提交 | 新发行包（SHA-256） |
| --- | --- | --- | --- |
| kura-networking | `9744f7f0…` → `5f8d68f861` | `6a740b85…` → `3b40be2921` | `networking-r386.deb`（`6a984efe…`，R386 出的包，`…3b40be2-386`） |
| kura-management-agent | `0b8930cb…` → `017f79922f` | `75fa4ca7…` → `23508cac83` | `kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb`（`8018aa2e…`，R335 出的包） |

- **与原发行包逐文件对照**：Networking 52 个文件清单相同、32 个逐字节相同，10 个 jar 只差 `MANIFEST.MF` 的构建时间戳，`kura_firewall_boot.py` 是 R386 的改动，另有 9 份随包摘要（[networking-deb-compare](evidence/networking-deb-compare.txt)）；Agent 24 个文件清单相同、22 个逐字节相同，只有二进制 `yofc-management-agent` 与 `source-manifest.json` 不同（[agent-deb-compare](evidence/agent-deb-compare.txt)）。
- **Agent 的包就是从这个提交出来的**：R335 包内 source-manifest 的 322 个文件里 321 个与提交 `23508ca` 同路径逐字节相同，差的那一个 `Cargo.toml.staged` 是打包现场的暂存名、不在提交里；提交里 `src/`、`crates/`、`packaging/` 下没有一个源文件不在清单里（[agent-source-manifest-check](evidence/agent-source-manifest-check.txt)）。包的测试与构建记录在 R335：Linux 全量 860 通过、0 失败、54 忽略。
- **这组制品上的实证**：[R386](../firewall-refused-r386/README.md)（Core `1a23894` + Networking `3b40be2`：首装、冷启、两种恢复被拒的启动放行并记录、处置命令）、[R387](../agent-head-r387/README.md)（同上 + Agent `23508ca`：首装、冷启、清掉 Networking 后两次冷启 Agent 照常、装回、最后冷启）。四网关终验（R300）没有在这组制品上重跑。
- 七个仓库移动前后的标签对象、类型、指向的提交与 HEAD 都在 [tag-objects.txt](evidence/tag-objects.txt)；远端回读在 `remote-*.log`，上游回读（应为空）在 `upstream-networking.log`。console 的标签没有动，其后提交对镜像构建输入的影响重新核对了一次（只多一条 `#[ignore]` 的契约测试，[console-image-inputs-check](evidence/console-image-inputs-check.txt)）。`manifest.json`、发行记录与运维说明同步更正。

如实登记：移动时 console 仓库有未提交的新文件（R387 检查点与本记录），不影响标签；manifest 里 console 的 `commitsAhead` 按本次核对时的 `3b57dcc4` 记为 228。
