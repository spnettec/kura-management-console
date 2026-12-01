# R38 Core 私有 JAR 可重现打包

补父项 #12 正式发行门禁及 #1 的恢复载荷绑定。Core 本地提交 `8c063090c3443b22e37d18b83411f360de426d62`，以 R37 使用的 Core `6abcb4f9bdda497fdbfa30c4d39d7f2aafdf399e` 为前代。

用 JDK 21 从相同 Git 提交在独立目录分别以 `umask 022`、`umask 077` 重新构建 `kura-key-crypto` 和 `kura-offline-recovery`。四次 Maven 均退出 0。两份 `022` 输出与 R24 和 R37 已发版 JAR 逐字节相同。`077` 改变 JAR 中央目录的常规文件和目录权限，导致 R37 首次正式绑定失败。 [两种构建摘要](private-jar-build-r38/umask-build-sha256.tsv) · [R37 的成员差异](release-r37/core-private-jar-members.tsv)

正式打包在将这两份 JAR 放入 Core 的私有目录时固定常规 Unix 文件和目录的 ZIP 权限字段。Maven 源制品、压缩数据、时间戳和其他 ZIP 字段继续保留。原摘要和前代校验照常执行，实际内容变化仍会被拒绝。macOS 和 Linux ARM64 各通过 8 项打包输入测试及 26 项真实 JAR 代际配对测试。 [测试简报](private-jar-build-r38/test-summary.txt) · [退出码](private-jar-build-r38/exit-codes.tsv)

从登记提交的干净独立工作树以 `umask 077` 走正式 Maven `:gateway -am`，生成 ARM64 包 `6.0.0+api2~git20261201153459.8c06309-1`。Debian 版本顺序核对高于 R37。双份 API2 JAR 字节相同，前代清单逐份哈希后纳入新包。对包内 720 个条目和 655 个常规文件逐项比较，路径、类型、权限、UID、GID 和链接目标相同。唯一载荷内容变化是 manifest 增加了精确的 R37 前代摘要。 [制品 SHA-256](private-jar-build-r38/kura-core.sha256) · [六份前代](private-jar-build-r38/predecessor-manifest.sha256) · [包内清单](private-jar-build-r38/bound-debian-manifest.json) · [Linux ARM64 冷读](private-jar-build-r38/payload-cold-verification.log)

本轮完成正式打包与离线载荷核证。R38 包保存在工作区隔离目录，未部署到正在进行 R37 联合验收的网关。后续继续在新场景验收真实后继升级和完整发行门禁。完整父项累计仍为 **1/12**。

清理已被正式登记制品替代、经 `lsof` 核对无消费者的预提交包副本。目录减少 200,536 KiB，宿主即时可用空间增加 200,532 KiB。 [磁盘实测](private-jar-build-r38/disk-accounting.tsv)
