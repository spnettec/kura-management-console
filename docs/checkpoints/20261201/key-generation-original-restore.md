# 2026-12-01 独立 Core 双代密钥发布、原快照重包与严格原钥恢复

本轮补父项 #1。以首轮登记的 API2 Core `0a47bc7e95`、GWT 和 Wires 后继制品，在新 Debian 13.7 ARM64 OrbStack 隔离机 `yofc-keys-r2-20261201`（ID `01M8QTJBNWMJV3HH2PEM55Q42R`、Root `45:257`）正式首装。三包均为 `ii`，`dpkg --audit` 空，Core 在 Agent 缺席时正常提供 HTTPS 和 Wires。制品摘要、原 UUID、回执和退出码见[本轮回执](key-generation-original-restore.json)。

1. 仅在新夹具启用快照加密，经正式 HTTPS session 在空图上建立一次合成 Timer→Logger。保留原加密快照 `1796096167822` 的摘要及已启用的 TLS 证书指纹。
2. 用已安装的 Root 控制入口及同一调用者的 sender reservation，准备双代，保存并重新提交加密备份，核对独立发布计划。从合法 Main 执行一次发布，旧 Main 停止，原代和新代都留在绑定集中。独立启动授权只发起一次，回执为 `SYSTEMD_JOB_ACCEPTED`。首次观察早于 Java Main 就绪而结束，后续只读确认实际 Main 就绪并交付原图。
3. 正常停 Main，调用正式快照重包入口，原位置替换成新活动代密文。原密文留档的 SHA-256 与重包前一致，重包原号只读确认 `SUCCEEDED`，合法 Main 复起后原图再次送达。
4. 正常停 Main，将本夹具的活动钥和 keyring 原文件停放到同文件系统的 Root 私有目录。正式读取核实两份 canonical 文件缺失、原备份与原回执匹配，再执行一次严格恢复。结果确认两份文件都恢复，双侧原文件和原 provisioning/generation 回执摘要一致。恢复后的合法 Main 仍使用同一 TLS 证书，原 Wires 配置摘要一致并继续送达。
5. 六个原密钥操作号经正式入口只读返回 `SUCCEEDED`。最终 Java Main UID 995、`CapEff=0x400`、`NoNewPrivs=1`，FD 9 持有 writer lease。Main 已正常停止并 disabled，测试机已停放。原合成凭据及加密备份留在其 Root 私有目录。

独立冷恢复 HTTPS 单元在此 OrbStack 实装中以 2 退出。有效的 OrbStack 全局 systemd 覆盖清空了 `LoadCredential`，9443 缺席，普通 Main 和 Root socket 均可用。此项仍为内部待验，应在支持原生 systemd 凭据的配对环境复验 HTTPS 与浏览器流程。该夹具没有初始化 `store.save`，保留跨代 provider 口令库重包及真实业务凭据验证缺口。此轮的 provider 证据范围为原 HTTPS 证书和实际 Wires 图。

去敏日志保存在 `.management-restart-20261201/key-lifecycle/evidence`。本轮保留仍有证据引用的工作文件，清理计量为 0。完整闭环仍为 **0/12**。
