# R333 · 六个 sibling 包的 `unpacked` 状态跨同 Root 冷启（Core 推迟其 bundle）、续配与原位降级（Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）

父项 #3（purge/安装/降级组合、unpacked 门禁），承接 R323–R325。同一台 Debian 13 ARM64 systemd 容器（发行集六组件，Agent `017f799`），六个包依次各做一轮。**六轮全部通过。** 完整父项仍 **5/12**。

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 | 已装原包；R325 的同提交后继包经 `dpkg --compare-versions` 确认更新；停 Kura 记录载荷、登记表与原件 | [日志](evidence/camel-baseline.log) |
| 干净 purge | `dpkg --purge` 退出 0，audit 空，登记表无本包 | [日志](evidence/camel-purge-clean.log) |
| **只解包** | `dpkg --unpack`：`install ok unpacked`。文件已在盘上且与配置完成后的包逐一相同；登记表无本包；`dpkg --audit` 列出；原件不变。启动 Kura：启动器日志 `Debian sibling '<name>' is not configured; deferring its bundles`，Main 合法（audit 行来自未配置包本身） | [日志](evidence/camel-unpack.log) · [Main](evidence/camel-unpacked-main.log) |
| **同 Root 冷启** | poweroff 退出 0 后启动同一容器：仍为 `unpacked`、载荷不变、登记表无本包、Kura active 且启动器仍推迟、Agent READY、合法 Main | [核对](evidence/camel-cold-check.log) · [Main](evidence/camel-cold-main.log) |
| 续配 | 停 Kura，`dpkg --configure` 退出 0：`install ok installed`、audit 空、登记表条目集合与基线相同、载荷相同、合法 Main | [日志](evidence/camel-configure.log) · [Main](evidence/camel-configured-main.log) |
| **原位降级** | 先装后继包，再 `dpkg -i` 原包：dpkg 记 `warning: downgrading`，退出 0；回到原版本 `installed`、audit 空、登记表不变、载荷与原包相同、合法 Main | [日志](evidence/camel-downgrade.log) · [Main](evidence/camel-downgraded-main.log) |

[退出码](evidence/exit-codes.tsv)（全部 0） · [终态](evidence/final-state.log) · [停机](evidence/park-state.txt)

## 说明

- 本轮用 `dpkg --unpack` 进入 `unpacked`（文件在盘、postinst 未执行），与“解包后、postinst 前被杀”是同一个 dpkg 状态；没有做进程注入。
- 降级回退没有做冷启；降级后的冷启与 R325 换版后冷启是同一条路径（同版本 `installed`）。
- Triton 首轮在“未配置态跑 `main.sh`”处因脚本末尾的 `dpkg --audit` 断言中止一次，改用不含该行的核对脚本后从同一步续跑（基线记录沿首轮）；`lists-after` 里多出的 `strange_darwin` 是宿主上与本项目无关的容器，非本轮创建。

R21 仍常驻；容器停机。
