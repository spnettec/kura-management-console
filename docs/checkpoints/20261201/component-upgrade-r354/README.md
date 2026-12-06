# R354 · 四个组件包在发行集上的原位换版（同提交后继包）与换版后冷启（GWT、Deployment、Wires、Position）

父项 #3（安装升级卸载、包配对），关联 #12。承接 [R353](../component-purge-interrupt-r353/README.md) 的同一台容器。为四个包各从**发行提交**以新限定符、修订号 354 正式构建后继包，在已装原包的现场原位 `dpkg -i` 换版，再做一次冷启。**四轮全部通过。** 完整父项仍 **6/12**。

## 后继包

每包在自己的仓库里用分离工作树构建（工作树在构建后删除，提交号留在 `evidence/build-<包>-revision`）。先离线构建，依赖取自两条保留的公共缓存加 `~/.m2`。

| 包 | 提交 | 原包（发行） | 后继包 | SHA-256 前 8 位 | 构建用时 |
| --- | --- | --- | --- | --- | --- |
| GWT | `e03c807` | `3.0.0+api2~git20261203075433.e03c807-1` | `3.0.0+api2~git20261206171747.e03c807-354` | `aff36426` | 51 s |
| Deployment | `a893fa5` | `2.0.0+api2~git20261203142658.a893fa5-1` | `2.0.0+api2~git20261206171743.a893fa5-354` | `6e02ed61` | 3 s |
| Wires | `36b6aff` | `3.0.0+api2~git20261202191014.36b6aff-1` | `3.0.0+api2~git20261206171917.36b6aff-354` | `e4c9c0d6` | 6 s |
| Position | `9a6c0ea` | `2.0.0+api2~git20261203211353.9a6c0ea-1` | `2.0.0+api2~git20261206171735.9a6c0ea-354` | `914cbefd` | 2 s |

四个后继版本经 `dpkg --compare-versions` 确认高于已装版本；暂存后来宾里的文件与宿主构建摘要逐一一致（[严格复核](evidence/staged-digests-recheck-3.log)）。构建命令、提交与摘要：[build.sh](control/build.sh) · `build-<包>-{command,revision,qualifier,sha256,offline.log}`。后继 deb 留在工作区现场 `.management-restart-20261201/component-upgrade-r354/artifacts/`，不进仓库。

## 每个包的一轮

| 步骤 | 结果 |
| --- | --- |
| 基线 | 已装原包；后继版本更高；停 Kura 后记录载荷路径与哈希、登记表、快照与 Agent 授权原件 |
| 原位换版 | 停 Kura，`dpkg -i` 后继包：`Unpacking … over (原版本)`、addon 安装完成、Core trigger 受理，退出 0。状态为新版本、audit 空、登记表条目集合不变；**载荷路径与链接完全相同**，只有 jar 的字节不同；原件不变；启动器没有推迟行；重启 Kura 后 Agent READY、合法 Main |

| 包 | 文件与链接 | 字节相同的文件 | 不同的文件 |
| --- | --- | --- | --- |
| GWT | 9 + 1 | 8 | `org.eclipse.kura.web2` jar |
| Deployment | 11 + 1 | 7 | 4 个 jar |
| Wires | 16 + 1 | 4 | 12 个 jar |
| Position | 7 + 1 | 4 | 3 个 jar |

不同的全部是 jar（构建时间戳），非 jar 文件逐一相同。升级后的合法 Main：GWT 1875、Deployment 3083、Wires 4160、Position 5222。

## 换版后冷启

四个包全部换版后 poweroff 退出 0 再启动：四个新版本均 `installed`、audit 空、登记表条目不变、四个包的原件不变、**载荷与升级后那一刻逐项相同**、启动器本次启动没有推迟行、同 Root `44:13966159`、合法 Main（PID 848）。

[退出码](evidence/exit-codes.tsv) · [终态](evidence/cold-final.log) · [来宾内清单](evidence/guest) · 控制脚本在 [control](control)

## 需要说明

- **Wires 的第一次离线构建失败**（[日志](evidence/build-kura-wires-offline.retained-first-failed.log)）：`wire.script.tools` 找不到 `org.eclipse.kura.script.wire`。这个包在 Core 的 `script.provider` 模块里，两条保留缓存中的那版没有，`~/.m2` 里 12-03 的那版才有（时间正好在发行 Wires 包构建前一分钟）。把 `~/.m2` 排到缓存顺序最前后离线构建通过。发行集自身是自洽的：发行 Core 包内的 `script.provider` 含 `org/eclipse/kura/script/wire`。
- **后继包与原包源码相同**，只验证了包管理路径（版本比较、原位升级、载荷、登记、配置连续、冷启），没有源码变化带来的行为差异可核。没有做降级回退和换版中断。
- **升级后没有逐个做业务回读**（GWT 页面、Wires 图、部署包功能、定位），只核了载荷路径、合法 Main 与原件。
- **我的三条瑕疵记录**：`build-kura-wires-offline-retained-first` 退出 1 是上面说的缓存顺序问题；`staged-digests-recheck` 我把 GWT 的暂存文件名写错，命令退出码是 0 但检查实际失败（已在退出码表里注明）；`staged-digests-recheck-2` 我在 zsh 里拼命令没分词，退出 1。正确的复核是 `staged-digests-recheck-3`。原记录都保留；`container-removed` 是删除命令的引号写错，未执行。
- **容器冷启**指 PID 1 换代，宿主 boot ID 不变，与 R323、R353 相同。

## 清理与环境

四个构建工作树（共 444 MiB）已用 `git worktree remove` 删除，四个仓库各自回到单一工作树、无改动；宿主可用空间增加 321 MiB（[记录](evidence/cleanup.tsv)）。保留四个后继 deb（33 MiB）供冷读复核。

容器 `yofc-component-purge-interrupt-r353-20261207` 在本轮收尾时删除（[记录](evidence/container-removed-2.log)），R353 的证据在此之前已全部拷出并归档。删除后运行中的容器、OrbStack 虚拟机和 Parallels 虚拟机与开始前逐一相同。第一次删除命令因引号嵌套写错在解析阶段失败，没有执行任何动作（`container-removed`，退出码 2）。其它容器、OrbStack 虚拟机和 Parallels 虚拟机与开始前一致（三项差异均为 0 行）。
