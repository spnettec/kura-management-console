# 已装 PKCS12 与密码存储跨代核证

父项 #1。新 Debian 13 ARM64 OrbStack 机器 `yofc-provider-r3-20261201`，ID `01M8QV2XQCS65PZY4TGC0W4YHJ`，Root `49:257`，machine-id SHA-256 `adea8cac233e23e58e0a8767785cd81ae25bae1e406331bc867774bb4ac52646`。Core `0a47bc7` 和 GWT `7143fe7` 沿用[首轮登记构建](wires-cold-resume.md)，实装包为 `6.0.0+api2~git20261201032141.0a47bc7-1` 与 `3.0.0+api2~git20261201031958.7143fe7-1`。SHA-256 分别为 `d4df8e107ef41383bb5086a8666fb5d08c98fa8a354cc76fe5b89caaa127f17c` 与 `fbea556ac6123aacfb63ef16706df63c9f3cf43b0adcb5313340dd5269c918cc`。

- 已装 HTTPS 配置服务创建随机密码的 `FilesystemKeystoreServiceImpl` 测试实例，已装 keystore REST 写合成 RSA 钥并签新 CSR。证书固定至同一 HTTPS 实例。已装本地 Root sender 完成双代准备、备份验证、发布和独立启动授权，发布号 `d2422e86-6e6a-4fe6-b421-5f47b77a412a`。Main 实际打开原 PKCS12 并生成第二份 CSR 后正常停机。
- 第一次预检退出 1，发现初始运行时 `store.save` 与停机时摘要不同，尚未分配重加密编号。继续按停机原件核对，产品返回 `GENERATION_START_REQUIRED`，退出 1。原号 `65a19721-f621-4b10-b4e9-c0cc6736b45b` 只读为 `NOT_FOUND`，产品历史槽位缺席。补正式独立启动后正常停机，再从已验证的新原件发起一次符合条件的操作。中间观察器误比较尚未生成的 `after` 证书文件，退出 2，更正只读取证；启动授权未重发。
- `kura_key_service.py --provider-store-rewrap apply` 和 `read` 都退出 0，原号 `f48820d0-7c42-4d9c-8957-792b9f579d5a` 一致 `SUCCEEDED`。停机原密文和正式留存副本均为 `f89a6baccc43f80221918b52b8469fc8ac4dbbabfb1405a5855a96562861d0ce`，新密文 `0fd60b31ed13da4d75fc7a73da24cb806412419c079f62c433d02280d64bd9c8`。合法 Main 重启后再次读取原 PKCS12，三份不同主题 CSR 自签名验证通过，SPKI 均为 `21742d02d85fd602b4b7f39de05bd2ecb4729feb8b66fda88e0d58f834bcada1`。PKCS12 inode `49:31191` 和 SHA-256 `bd6df9412e5db744568f06ae50e9a52f60df53d730e9b8bc087f4c80a6b21c2a` 保持。Main `NoNewPrivs=1`、实际及上限 capability `0x400`，停机后原号再读成功，`dpkg --audit` 为空，VM 正常停放。

[去敏日志、命令及退出码](../../../../.management-restart-20261201/provider-store/evidence)。本轮沿用已归档制品，减少目录 0 字节，保留数据、加密原件和现场。完整 provider 矩阵和原生 systemd 独立冷恢复仍内部待核，完整父项 **0/12**。
