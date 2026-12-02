# R140 交还候选摘要与原号续接

父项 #3、#5、#6、#12 增量，完整 3/12。R139 实机仍关机。

## 候选与中断回归

Core 在确认已暂存候选与已归档 NM 编辑一致后，会再次读取同格式候选作为发布载荷。原回归允许第二次读到的同长度不同内容通过。提交 5774072581c5c176ca8f48d27a05f75c6544ef5d 将最后一次读取的长度、SHA-256 与原计划比对，失败在落发布意图之前。需转换格式的分支继续通过转换器传入明确的原始 SHA-256。

Linux ARM64 私有目录测试使用真实 Core 计划投影、普通快照目录、rename 和落盘回执，模拟 Agent 的来源证明和系统服务准入。测试覆盖候选变更、READY 未发布时物理来源变更、相同字节但 inode 替换后的 UNKNOWN、已重命名未落回执后以原批准摘要和原 inode 续接。拒绝错误批准摘要和归档事务摘要。源码修复前 6 项中 1 项失败，最终登记提交 116 项通过。一次宿主绑定目录读到不完整的测试文件，改从登记提交的 Git 归档在容器内解包运行。[修复前](first.log) · [绑定目录读取失败](bind-mount-read.log) · [最终源码回归](committed-tests.log)

## 正式包与实装

JDK 21，登记提交经 build-support、Core reactor 和正式 ARM64 Debian 打包完成。本轮复用 R137 的独立 Maven 缓存。上一次会话中断时 build-support 未记录退出码，确认构建进程已结束后从 clean install 重新构建三个阶段。Core 版本 `6.0.0+api2~git20261202164200.5774072-1`，SHA-256 为 `17dc35675d72014811c9014c48bb960feb52c974e21dbb14535599f845b7546b`。版本高于 R138，继承其 framework 原围栏修复。核对 API2、私有 Maven API JAR、恢复工具内置 API 与插件 API、provider、SPI Fly、恢复工具、配对 loader、实际发布器和控制脚本。Agent 沿用 b58b456，正式 ARM64 包与同版本观察包已先于 Core 安装。[构建](build-summary.log) · [正式包](run-audit.log) · [JAR 清单](deb-java.sha256) · [实装 JAR 核验](installed-java.log) · [实装 SHA](checked-payload.tsv) · [安装记录](install.log)

新建独立 Debian 13.7 ARM64 systemd 容器 5f69a2703e34127c7a6751e0ad1e8f8ae7f3f7eed690198d71dc28f76e064eb9，Root 191:11719556。发现初始镜像的 machine-id 摘要与前一容器相同，安装前正常关机，在本容器中设置新身份并重启核对。最终 machine-id 摘要为 bf2f4878555bddbfdf891a437ca18e6b0845184aa3c49c17a438518d36a86dab。Core 正式解包到 iU、配置到 ii，包审计通过。[初始观察](create.log) · [独立机器身份](unique-machine.log)

安装版命令在新恢复号 rec-59696fd1-419f-4a7b-8212-db7c067c5e5f 上使用本机普通快照。首轮工具为工厂 XML 选择 logical-v1，Core 拒绝。核对原 XML 编码声明后按 authenticated 策略同号正式 stage 和 prepare-main，通过 inspect-main 确认已准备。以全新接管号和 NM 事务号申请 review，因缺少退役来源而退出 1。前后状态均为 NM_HANDBACK_ABSENT，原普通快照 inode 及字节连续，Main 选择文件缺席。没有签发接管回执。[首次拒绝](live.log) · [正式续验](live-repeat.log) · [命令脚本](check-live.py)

直接加载已安装模块在临时 Root 上运行 8 项专项测试。容器的 exec umask 为 0000，初次运行有四项因测试目录权限过宽而被 Core 拒绝。纯测试提交 4b67a3b78c45b003f364a07bf214410849ef0593 让测试自己创建私有目录，重跑 8/8 全部通过，正式包的载荷仍为 5774072581。[初次测试](installed-regression.log) · [安装模块与复跑](installed-repeat.log) · [加载脚本](installed-tests.py) · [退出码](exit-codes.tsv)

R139 目录已独立登记并校验本轮 Core，R137、R138 的前后继包亦保留。下一项为 R139 以真实 NM 事务、正式交还、内核换启动代、原号续接和合法 Main 完成实机联验。容器已正常关机，退出码 0。原 R21、R35 运行集和 R133 失败现场均保留。[停机](park.log) · [回收目录与宿主空间](cleanup.tsv)
