# R260 · 混合 provider 口令库原子替换中断与冷续接

父项 #1，关联 #3、#4、#12。当前正式同 Root 上，Filesystem PKCS12 与 PKCS#11 软件令牌通过正式 keyring 发布、口令库原子换版中断和冷续接，原签名身份保持。快照重包在正式派发前拒绝，原因和原件留存见下文。完整父项 **3/12**。

## 实装和发布

Debian 13.7 ARM64 容器 `01969089c6d2529fc02d4c03ed11ceeaa96f65ceae23792b0b2a5f2f7173fcdb`，Root `1048735:13347787`，独占 network none、私有 cgroup、无宿主挂载。使用正式 Core `78cd3f2553`，版本 `6.0.0+api2~git20261203213932.78cd3f2-1`，SHA-256 `6ce9d054d037900e24975d059bdbf863f01b5d862dc0f09fb726196c468ce26f`。Agent 基于 `45cedea` 以 `native-nonroot-v1` 和原 loader SHA 正式 ARM64 打包。263 个编译输入、协议归档及其内文件与原发行一致，使用原经核对的 Rust ELF。六基础包共 265 份实装载荷匹配。[现场](scene-create.log) · [六包配对](input-pins.tsv) · [Agent 制品](agent-package.json) · [依赖制品](further-debs.sha256) · [载荷](baseline-payloads.log)

经正式 REST 创建一个 Filesystem 和一个 PKCS#11 工厂。使用 Debian 签名仓库中的 SoftHSM2 2.6.1-3。令牌私钥不可导出，正式 Core 通过两个 provider 分别签回 CSR，公钥相互独立。发布号 `d604542e-0caa-4767-a3dc-1f65e6f24aad` 按原准备和备份核定生成两代 keyring，单独签发授权启动 Main。发布后两个原公钥及原 PKCS12 inode 和摘要匹配。[原实际签名](original-provider-readback.log) · [正式发布](official-generation-publish.log) · [发布后实际签名](rotated-provider-use.log)

## 局部中断和原号续配

正式 `--provider-store-rewrap apply` 在真实 `store.save` 原子替换后、终态前，使用只跟踪指定命令的系统调用观察器和 PIDFD 中断。原号 `f71948d3-58c4-469b-bd1b-1cce967d0139` 读回 UNKNOWN。已发布 inode `13350758` 与签名意图一致，精确旧密文 SHA-256 `bf9859146ec76d07e08574152cb121f0f0c2527f2d8c3930141c021722c92ba7` 仍在原号下。[中断](interrupted-provider-store.log) · [停止时冷读](cold-original-proof.log)

正常停机后冷核原意图、pending、原密文与已替换的文件。新 PID 1 保持原 Root、machine-id 和 Linux boot。原号仍待决时普通启动退出 1、Main PID 0。正式 `continue` 只结算原号，新 inode 与摘要 `0428087154fc4abd632fb6676a2c23879e83f2a64c275e39ffa4c879501aec28` 保持。原号复读 SUCCEEDED，一份终态，pending 随正式结算撤下。合法 Main 恢复后两个原 provider 再次签名，独立 JDK 21 探针实证令牌私钥不可导出且签名可验。最终正常关机，原件冷读通过。[新 PID 1](cold-after.txt) · [启动挡板](ordinary-start-guard.log) · [正式续接](original-store-continue.log) · [业务回读](recovered-provider-use.log) · [不可导出验签](nonexportable-token-proof.log) · [终态冷读](cold-terminal-proof.log)

## 快照原件和失败控制

现行包的快照重包正式拒绝并返回 `AGENT_GENERATION_UNAVAILABLE`。同 Root 原号 `d02696eb-3bfa-421e-be12-b050ebc10404` 读为 NOT_FOUND，未建重包意图。现场逐字段核对表明原 Agent 实际二进制、运行身份和单元配对，唯一缺口是快照守卫未登记现行正式 ELF SHA-256。原加密快照 SHA-256 `8483c94183411b9b734deb133240a42cd94898071a1fbecf45a7b0206d586bf1` 保留，并在私有夹具另存原字节。原发布、口令库终态和该次拒绝保持可复核。[快照拒绝](original-snapshot-rewrap.log) · [原号读回](snapshot-refusal-review.log) · [实际配对](original-agent-pair-matrix.log) · [前驱原快照](preserve-for-reviewed-successor.json)

SoftHSM 的 Debian 默认目录最初拒绝 `kurad` 遍历，使用发行版 ACL 工具为该用户授予确切目录遍历权限。一次夹具脚本在初始化令牌后缺组变量，续用同一槽生成原钥。第一次 CSR 验证仅检查 OpenSSL 的 stderr，按已创建工厂检查 stdout 和 stderr 后正式读回。配置和令牌均沿原身份。R190 与 R21 原现场保持，无新增 VM。[退出码](exit-codes.tsv) · [目录核对](token-access-inspection.log) · [保护现场](protected-r260.log)
