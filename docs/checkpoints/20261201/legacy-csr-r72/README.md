# R72 历史 Agent 的 inactive 约束、原 CSR 续配与冷升级

父项 #3、#9、#12 增量。历史 profile 为 legacy-root-v1。当前方案 A 的新网关仍经 Kura 后端生成私钥和 CSR。R72 复现历史包在拒绝错误签回证书后留下第二份持久私钥 activate.key。Agent 847744d 改为在受限临时目录中校验并向导入流程传递同一份材料，同时更正错误信息中删除原请求的指引。修复前针对错误签回的回归测试退出 1；修复后 IdentityTests 81 项通过。

前代 96c493f、后继 847744d 各自从带协议摘要的独立源码清单走正式 Debian 打包。两代显式指定 legacy-root-v1。两提交间 Rust、Cargo 和 Java 源码无差异，复用 R37 已登记的 ARM64 ELF 和桥，并逐包校验 ELF、桥与 Core 加载器绑定。新 Debian 13 ARM64 VM 使用独立 Root。首装旧包启动本地服务，远程关闭。实际包装命令在运行时分别拒绝 CSR 和身份导入；均在读入材料前停止。显式停服并暂时关闭自启，解包为 iU，正常关机并冷启原 Root，正式配置后保持 inactive/PID 0，原设置、包标记和远程决定保持。显式 activate 后 Agent 与 NetworkManager 均 active。[制品](artifacts.sha256) · [原服务状态](before.txt) · [冷续配](after.log)

另在这台机器的独立离线目录，由已安装前代工具生成合成历史待签请求。外部签发端验证其自签名，签回 clientAuth 叶证书；只有公开材料进入来宾。冷启后使用已安装后继的 Setup 读取同一离线目录。错误签回被拒，原目录三份文件集合及各自摘要均保持；匹配签回后保留原私钥并导入匹配证书，绑定代为 1。运行中网关保持未绑定，业务目录无私钥。此项证明跨版本的历史数据处理，历史管理界面的导入和 CSR 操作仍需验收。[原 CSR](original.csr) · [签回](signed.pem) · [实装载荷](installed.txt)

VM 已正常关机。旧版本原失败和本轮合成现场均保留。仅在宿主删除可重建的本轮源码暂存，未删除虚拟盘。完整闭环仍为 3/12。[退出码](exit-codes.tsv) · [磁盘计量](cleanup.txt)
