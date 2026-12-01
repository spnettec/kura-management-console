# 父项 #1、#7、#12 固定交接撤销、授权到期及原启动号续期

## 实装及撤销

新 Debian 13 ARM64 OrbStack `yofc-publication-r23-20261201`，ID `01M8RP7CDM45RBADWNV2M8XPGV`，Root `158:257`，boot `36e5749a-c135-4902-bd1d-e836e8a35e35`。Core `6abcb4f9bd`、GWT `6e78516773`、Wires `78a8ddd27b` 使用 R22 已验证的配对制品，正式 APT 安装三包均为 `ii`，七项已安装载荷匹配，来宾 JDK 21.0.13.1。新的 Timer→Logger 图实际投递，原快照 `snapshot_1796125126455.xml` 含两个加密字段。 [测试机身份](authorization-r23/guest-id.txt) · [包摘要](authorization-r23/input.sha256) · [实装核对](authorization-r23/installed-payloads.txt) · [原 Wires 投递](authorization-r23/original-wires.txt)

在实装 GWT 生成、下载并上传核验双代备份后，管理员签发固定交接。独立恢复 HTTPS 只接收一次显式撤销；原授权显示 `GRANT_REVOKED`，使用旧授权的一次真实发布探针返回 HTTP 400、`UNRESOLVED_OPERATION`。Root 校验签名撤销回执，原发布和启动均无受理，原 Main PID、写租约、快照、AES key 和 provisioning 均保持。 [原五个操作号](authorization-r23/gwt-fixed-ids.json) · [撤销及拒绝](authorization-r23/browser-revoke.json) · [Root 原始证据](authorization-r23/native-revoked.json)

首次重新签发的观察器在异步回查完成前读到原号而退出 1。核对服务端没有签发新授权、Main 仍在运行、原快照摘要一致后，等待 GWT 完成读取并验证本地历史保留，再走正式重新签发。原准备和备份核验号保持，新的交接、发布和启动号各自独立；管理员重新核对并显式授权。新授权下原发布号 `00dd4195-18e5-4168-900e-b872efbef4e6` 在实际恢复 HTTPS 成功，原启动号 `197ccf88-5400-4483-9926-701b8eecfdf4` 未受理。实际 Main 停机一次。 [观察器失败留证](authorization-r23/reissue-first-native-read.txt) · [重签发身份](authorization-r23/gwt-reissued-ids.json) · [发布结果](authorization-r23/native-published.json)

## 真实到期、原号续期及启动

- 同一 boot 用来宾 `CLOCK_BOOTTIME` 观察完整 900 秒。保留原启动号，从未发送有效启动。实际 HTTPS 在原窗口过期后拒绝一次原启动探针，HTTP 400，`UNRESOLVED_OPERATION`。Root 保留原发布回执、ring 和写租约，Main 为 0，原启动无受理。 [真实倒计时](authorization-r23/expiry-live.tsv) · [HTTPS 到期拒绝](authorization-r23/browser-expired.json) · [Root 到期时点](authorization-r23/native-expired.json)
- 浏览器仅发送一次显式续期 `2e6712b3-59ea-4b4e-83d9-86d8e48f824c`。Root 签发 900 秒、`ORIGINAL_FIRST_START_ONLY` 的回执，仍引用原发布摘要和原启动号，`credentialsChanged=false`、`startRequested=false`。Main 继续为 0。原发布回执、ring 原件和写租约保持。 [续期截图](authorization-r23/browser-start-renew.png) · [Root 续期回执](authorization-r23/native-renewed.json)
- 新浏览器会话单独确认原启动号，Root 返回 `SYSTEMD_JOB_ACCEPTED`。实际 Main PID 13783，以 UID 995 运行、`NoNewPrivs=1`、`CapEff=0x400`，FD 9 持有写租约。原 HTTPS 证书、原加密快照与 Wires Timer→Logger 投递再次核对。浏览器另行确认两份原回执，保存完成记录 SHA-256 `00f341f5516a30ccf4049d849edf1cd432c25f5bce35f7e28002c51f55c1d666`。 [原启动](authorization-r23/browser-start.json) · [Wires 原业务](authorization-r23/wires-after-start.log) · [完成截图](authorization-r23/browser-complete.png) · [实际 Main](authorization-r23/native-finished.json)

本轮未更改产品实现。浏览器代理均随验收脚本关闭，测试机、原件、制品和独立数据保留。已补父项 #1、#7、#12 的真实授权证据，完整父项累计仍为 **1/12**，为已通过的 #2 单网关方案 A。 [命令退出码](authorization-r23/exit-codes.tsv)

仅清理已完成的观察器生成字节码，目录计量减少 20 KiB，宿主同次可用量变化 -8 KiB。 [磁盘计量](authorization-r23/disk-cleanup.tsv)
