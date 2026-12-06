# R326 · #3 只读冷核：本版发行集 Core 的 privileged broker 文件与既有逐 broker 核证的字节对应关系

父项 #3（“完整 privileged broker”），只读盘点，不改变任何状态；完整父项仍 **5/12**。2026-11-17～11-26 对每个 typed broker 做过逐项核证，回执（`docs/checkpoints/20261116/*checkpoint*.json`）记录了当时包内文件的 SHA-256。本轮把本版发行集 Core（`a04b2f5`，`kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb`）里 13 类 broker 的 60 个文件逐一与 `kura-management-console/docs` 下全部 JSON 回执比对：**摘要相同 = 该文件自那次核证以来未变，核证可按字节沿用；摘要不同 = 此后改过，旧核证不能直接沿用到本版。**[逐文件表](evidence/broker-files.tsv) · [输入](evidence/input.json)

| broker | 文件数 | 与某份回执字节相同 | 本版已改的文件 |
| --- | --- | --- | --- |
| bind | 8 | 0 | socket、@.service、`kura_bind_{config,outcomes,service}.py`、三个 LAN profile |
| dhcp | 8 | 0 | socket、@.service、`kura-dhcp.service`、NNP drop-in、`kura_dhcp_{configuration,listeners,service}.py` |
| command-executor | 3 | 1（socket） | @.service、`kura_command_executor.py` |
| firewall-publish | 3 | 2（socket、`kura_firewall_publish.py`） | @.service |
| firewall-tables | 4 | 3（socket、`kura_firewall_tables.py`、`kura_ownership_markers.py`） | `kura-firewall-tables.service` |
| icmp-probe | 2 | 0 | socket、@.service |
| journal-export | 3 | 1（socket） | @.service、`kura_journal_export.py` |
| main-generation-proof | 2 | 0 | service、socket |
| modem-driver | 3 | 1（`kura_modem_cohort.py`） | @.service、`kura_modem_driver.py` |
| modem-reset | 3 | 0 | socket、@.service、`kura_modem_reset.py` |
| ownership-markers | 3 | 2（socket、`kura_ownership_markers.py`） | `kura-ownership-markers.service` |
| clock（broker、chrony-config/step、rtc-devices） | 9 | 4（四个 socket） | 四个 service、NNP drop-in |
| reboot | 2 | 1（socket） | `kura-reboot-broker.service` |
| 共用基座（每个 broker 目录各一份拷贝，此处取 command-executor 目录） | 7 | 1（`kura_reboot_journal.py`） | `kura_clock_broker.py`、`kura_clock_journal.py`、`kura_reboot_broker.py`、`kura_reboot_protocol.py`、`kura_journal_export.py`、`cohort.json` |

合计 **16/60 字节相同、44/60 已改**。最关键的一行是共用基座：`kura_clock_broker.py`（全部 broker 的公共实现）、`kura_reboot_broker.py`、`kura_reboot_protocol.py`、`kura_journal_export.py` 自 11 月核证后都改过，而这些文件在每个 broker 目录里都有一份。

## 分层结论

- **A. 可按字节沿用旧核证**：firewall-publish/tables 的 socket 与实现脚本、ownership-markers 的 socket 与实现脚本、command-executor 与 journal-export 的 socket、clock 四个 socket、reboot socket 与 journal、modem cohort。
- **B. 文件已改，但本版 Core `a04b2f5` 上有功能性实证（无字节级回执）**：bind 与 dhcp——R309、R317、R318/R319、R321（发行集 Core，R321 仅换 Agent）实际经 broker 起 DHCP/named 并通过报文；firewall 的 @.service / `kura-firewall-tables.service`——R292 的受托与普通冷启恢复实际走过发布与读表。R228、R274–R277 用的是更早的 Core，不计入。
- **C. 文件已改，且本版发行集上没有实证**：icmp-probe、journal-export（脚本与 @.service）、command-executor（脚本与 @.service）、modem-driver、modem-reset、main-generation-proof、clock 四个 service、reboot service，以及共用基座的五个文件。

## 对 #3 的含义与下一步

“完整 privileged broker”在本版上**尚未闭合**：C 类是需要重做的格子，B 类需要补一份本版的字节级回执（或在验收记录里写明“以功能实证计入、不要求字节回执”，由用户核定）。建议顺序（由易到难）：

1. main-generation-proof、clock/reboot service、command-executor：容器内即可做（R323 现场的 Core 即本版），复用 11 月各场景的夹具思路。
2. journal-export：需 GWT 登录与下载。
3. icmp-probe：需网络夹具（netns/veth）。
4. modem-driver / modem-reset：11 月登记的是 `nativePositiveReset: false` 与 ModemManager 厂商限制，属外部/硬件延期项，沿用原登记。

局限：本比对只覆盖 `docs` 下 JSON 回执里的文件摘要；R 编号各轮若未把文件摘要写入 JSON，这里记为“已改”，不代表没验证过（B 类即此情形）。modem 的 `scope.nativePositiveReset=false` 等原登记不在本轮范围。
