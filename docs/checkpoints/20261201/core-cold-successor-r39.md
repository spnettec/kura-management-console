# R39 Debian ARM64 Core 后继冷续配

本轮补父项 #1、#3、#12。新建隔离的 Debian 13 ARM64 OrbStack `yofc-core-successor-r39-20261201`，Orb ID `01M8S4M4AMK4HRV4JVSFAEF1HV`，限 2 GiB。初始 Root `141:257`，使用自己的系统盘和测试数据。原 R21、R35 及历史 UNKNOWN 未用于复验。 [基线身份](core-r39/baseline-identity.txt)

## 源码与配对制品

| 工件 | Git 来源 | Debian 版本 |
| --- | --- | --- |
| R37 Core | `6abcb4f9bdda497fdbfa30c4d39d7f2aafdf399e` | `6.0.0+api2~git20261201150930.6abcb4f-1` |
| R38 Core | `8c063090c3443b22e37d18b83411f360de426d62` | `6.0.0+api2~git20261201153459.8c06309-1` |

按 R37 清单验证七包和 R38 Core 的 SHA-256。来宾另用自己的签名 Debian APT 索引核验复制的操作系统依赖。通过正式入口依次安装 Agent、Core、Networking、GWT、Deployment、Wires、Cloud。Agent 隔离初始化并常驻，远程频道关闭。使用实际受控组件在 Wires 创建唯一的 Timer 到 Logger 数据流，确认投递。 [18 仓源流](release-r37/source-lineage.tsv) · [七包摘要](release-r37/seven-candidate.sha256) · [Core 两版摘要](core-r39/core-artifacts.sha256) · [系统依赖摘要](core-r39/signed-dependencies.sha256) · [R38 打包](private-jar-reproducibility-current.md)

## 正式原号续配

Debian 版本比较确认 R38 高于 R37。停止 Main，经 `dpkg --unpack` 进入 `iU`，原维护号为 `4391834c-099d-4717-bab3-b4032e5ce57c`。记录原维护栅、保留副本及发行载荷记录摘要，正常关机，确认同一 Orb ID 已停止，再开机。Root、机器身份、保留目录身份和三份原记录摘要一致，boot 由 `6d75fcfd-39e8-47f4-b66e-f28f6316d8ae` 换成 `8b5efc06-e79d-4230-b023-68c2ce70f6f2`。Main 仍停止。只执行一次 `dpkg --configure kura-core`，进入 `ii`，`dpkg --audit` 为空。 [解包](core-r39/dpkg-unpack.txt) · [停机身份](core-r39/stopped-state.txt) · [停机前原围栏](core-r39/fence-before.txt) · [冷启原围栏](core-r39/fence-after.txt) · [原号配置](core-r39/dpkg-configure.txt)

在来宾原 Root 就地验证 READY 和 CONFIGURED HMAC，两份回执与原号、R38 包版本、清单摘要、原保留目录和 R37 前驱号相符。原 canonical key、预配回执和活动 Wires 快照逐字节一致。恢复 HTTPS 返回 200。Java 21 Main 以 `kurad` 运行，生效能力为 `0x400`，`NoNewPrivs=1`，FD 9 持写租约。Agent 生效能力为零，NetworkManager 继续运行。原 GWT HTTPS 证书逐字节相同，旧凭据通过，REST 只读取原图并核对与升版前相同。对同一 PID 的新日志确认原 Timer 连续向 Logger 投递。已安装的 Deployment、FileMove、Kapua 三份关键载荷摘要与 R37 发行清单一致。 [READY 和 Main](core-r39/ready-main.txt) · [实际 provider 投递和载荷](core-r39/provider-readback.txt)

两个停机观察因 Bash 局部变量遮蔽预期名而退出 1，实际停机命令只执行一次，修正读取后继续。首次 Main 观察落在进程就绪之前，首轮 Wires 观察已读回图但未完成投递断言。修正后只读取同一活动 Main、日志和原图，未重放 `dpkg`、Main 启动或 Wires 写入。 [退出码](core-r39/exit-codes.tsv)

该联合链覆盖一个 Core 后继升级。后续仍需其他组件、typed broker、provider 和 launcher 的换版、移除、独立 purge 和中断组合。完整父项累计 **1/12**。

验收后按原 Orb ID 正常停放，保留 Root 数据。确认无消费者后仅清理三份可重建 APT 中间文件。 [停放状态](release-r37/four/parking/operations.tsv) · [独立磁盘计量](core-r39/cleanup-disk.tsv)
