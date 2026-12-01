# 父项 #1 原生 ARM64 冷恢复界面与原 Wires 数据复验

2026-12-01 用当前 Core、GWT 和 Wires 在独立 Ubuntu 26.04.1 ARM64 VM 完成单钥加密备份下载、冷恢复上传核验、原编号确认、独立启动和真实业务续跑。本轮补父项 #1、#3、#9、#12，完整父项累计 **1/12**。已完成父项为 [#2 单网关方案 A](client-ca-release-scope.md)。

## 两个实装现场

- 对 [R017 的原 OrbStack 现场](r017-native-gateway-current.md) `77:257` 冷启只读核对。实际 `/run/systemd/system/service.d/zzz-lxc-service.conf` 清空了已装 vendor unit 的 `LoadCredential`，运行凭据目录和 9443 监听均缺失，`kura-key-recovery.service` 退出 `2`，Root `kura-key-service.socket` 仍 active。首个观察早于单元启动，退出 `1`，同一 boot 稳定后核对退出 `0`，随后正常停放。 [有效配置与真实状态](recovery-ui-r12/r11-orbstack-recovery-diagnosis-final.txt)
- 先核实运行中 CA 测试网关和已验证的 poweroff 快照 `{61254ade-fe03-4129-a77e-590894776825}`。Parallels 拒绝从运行中的源 VM 建立 linked clone，退出 `255`。改用原官方 Ubuntu ISO、独立自动安装配置和一张全新 24 GiB 虚拟盘。来宾安装完正常关机后切换为仅硬盘启动，以该机专属 SSH 主机密钥、MAC 和文件系统 UUID 复核身份。保留运行中网关，前后其快照清单一致。 [Parallels 快照克隆参数](https://download.parallels.com/desktop/v20/docs/en_US/Parallels%20Desktop%20Command-Line%20Reference.pdf#page=18) · [Ubuntu 自动安装说明](https://canonical-subiquity.readthedocs-hosted.com/en/latest/tutorial/providing-autoinstall.html)
- 新 VM `YOFC Recovery ARM64 R12 20261201`，UUID `3b8c696d-4ba3-43e3-b422-635a8384499a`，Root `66306:2`，根文件系统 UUID `8258b753-4359-4c95-81bf-0b7cb1c2c9f9`，boot `1e04f84e-64d0-4008-bce5-2c6696bd6c84`，machine-id SHA-256 `f4027765074de54ffb741e9d94f29e18dde6ffb7921bbe813e11ab0d22723a95`。2 vCPU、3 GiB，无宿主目录共享，systemd `259.5-0ubuntu3.4`，JDK `21.0.13.1`。

## 当前配对制品

| 制品 | Git 或 SHA-256 |
| --- | --- |
| Core ARM64 `6.0.0+api2~git20261201055029.228e0f2-1` | `228e0f2e4d62dec9c1b72dbe99195031a6def657`，`0d63c4fcb95afb1bf1057099f21531f9adffb19c07488143f7df6716e54c8463` |
| GWT `3.0.0+api2~git20261201031958.7143fe7-1` | `7143fe728f47a85421c733312e3ea0eb9465110f`，`fbea556ac6123aacfb63ef16706df63c9f3cf43b0adcb5313340dd5269c918cc` |
| Wires `3.0.0+api2~git20261201031850.78a8ddd-1` | `78a8ddd27bfd38795f9ff9c1de62f069e57f7cb5`，`82d475032515ebaf8930d3ca4b2e8bf3325cab9f5f93c0fd4033c2b952363b7d` |
| 本轮下载的加密密钥备份 | `5b67afc639c29878412809eece8ddc44b1637b1298053ec6e755ae780a607f54` |

沿用 [当前协议配对制品](protocol-release-current.md)。Guest `sha256sum -c`、正式 apt、三个包 `ii` 和 `dpkg --audit` 均通过。恢复 Python 服务、vendor unit、HTML 和 JS 的 Git、deb 归档、实装摘要一致。恢复 HTTPS 服务 PID `4697`，UID `994`，`CapEff=0`、`CapBnd=0`、`NoNewPrivs=1`，实际 `DropInPaths` 为空；systemd 交付两个 TLS 凭据。使用证书声明的 `localhost` 实测 9443 HTTP `200`。GWT 下载的公开恢复证书与实装 TLS 证书一致，SHA-256 `585c079593edc944e3778127dd28a7ed7ca88226eb8a1ef08959b88a9eb76b31`。本场景独立运行 Kura，Agent 缺席。 [包摘要](recovery-ui-r12/gateway-input.sha256) · [源码与载荷摘要](recovery-ui-r12/core-recovery-source-payload.sha256)

## 原编号与实际数据结果

1. GWT 首次密码更改后用新密码重新登录。在 Security 下载公开恢复证书、指引和本机单钥加密备份。备份原号 `5e85cd85-e4db-4169-93bf-f628a3193515`，Root `SUCCEEDED`。首次观测在重复的下载控件上报错，查询 Root 后只通过 GWT 读取同一原号取得可下载的原件。本轮专用快照启用加密后，经正式 Wires REST 加入一套合成 `Timer→Logger` 图，实测投递成功。 [GWT 按原号下载](recovery-ui-r12/gwt-original-backup.png)
2. 恢复页在原密钥完好时禁用核验、恢复和启动。备份对应指纹与当前密钥一致后，正常停止新夹具 Main，将其原钥存放在同一文件系统的 Root 私有目录，保留原 provisioning 回执。PID 为 0 时，在实际 9443 恢复页上传原备份，输入一次口令，核对指纹并明确确认。浏览器持久保存恢复原号 `47ce1e14-3709-426b-95b9-25d9209e6f85` 并显示结果待确认。Root 同一编号实际 `SUCCEEDED`，仅一份恢复受理原件。新浏览器用保存的原号查询获得 `ROOT_ORIGINAL`、`keyChanged=true`、`existingReceiptPreserved=true`；恢复出的钥与暂存原件逐字节一致，仍保留同一 provisioning 回执。核对时 Main 仍为 PID 0。 [完好时的界面门禁](recovery-ui-r12/recovery-healthy-gate.png) · [原编号回查](recovery-ui-r12/recovery-original-after-browser-reload.png)
3. 从恢复页单独提交启动，原号 `ae0a30d8-3a5d-4754-bc13-3f6e6ff7de2b`，Root 回执为 `SYSTEMD_JOB_ACCEPTED`。独立确认实际 Java Main PID `13578`、UID `995`、`CapEff=0x400`、`NoNewPrivs=1`，实际 HTTPS 证书一致，新会话登录 GWT 可读原密钥状态。原 Wires 图、两个 provider 和定时器间隔均保持，新的 Main 继续投递 `Timer→Logger`。原加密快照 `snapshot_1796110153992.xml` 保持 SHA-256 `3c5aa1d8300451ca7743f6618dd1e685bfa6514e4efb147b7f9861b5c5c25d48`。最后从恢复页确认同一启动回执并结束，Root 保存两条原号，pending 标记消失，Main PID 保持。 [单独启动](recovery-ui-r12/recovery-separate-start.png) · [恢复后 GWT](recovery-ui-r12/gwt-after-original-recovery.png) · [实装与数据连续性](recovery-ui-r12/live-native-recovery.json)

## 失败、现场保留和下一步

- 新建 VM 时手填带花括号 UUID 被拒绝，使用自动分配的新 UUID 成功。实装载荷首次对照了归档里的 unit 路径，补查已发布的 `/usr/lib/systemd/system/` 实际路径后通过。首次 GWT 浏览器观察对首次改密框的角色与请求地址判断有误，实际新密码可重新登录。第一次选中备份字段前客户端报告重复控件，下一次提交已实际完成，随后按原号下载。
- 第一次恢复观测的转发客户端在 TLS 握手拒绝自签证书。原 Root 证实没有该场景恢复受理、原钥仍缺失，备份原号仍在。改用限定恢复证书 SPKI 的 Chrome 真正提交后出现待确认，故障注入的响应级观测器退出 `1`。原号持久化、同 Root 已受理以及浏览器同号只读恢复的结果都已核实。精确丢失响应的位置仍待核证。本次后续查询、启动、真实业务与结束恢复确认均通过。 [脱敏诊断](recovery-ui-r12/first-restore-transport-redacted.txt) · [退出码](recovery-ui-r12/exit-codes.tsv)
- 新测试机已正常停放，原运行中的 CA 网关及快照继续保留。保留新 VM、原钥副本、私有备份和口令、构建输入、原回执及截图。清理已解除挂载且无进程使用的可重建测试 ISO，目录减少 `3,008,320 KiB`，同次宿主 `df -k` 可用空间增加 `3,008,336 KiB`。 [私有原始证据与制品](../../../../.management-restart-20261201/recovery-ui-r12/)
- 继续多代密钥经用户界面的恢复与轮换交接、中断矩阵、其余 provider 原数据和全平台正式发行验证。OrbStack 的系统覆盖仍需在平台验收矩阵内单独解决。 [已有多代原钥恢复与 Wires 回执](key-generation-original-restore.md)
