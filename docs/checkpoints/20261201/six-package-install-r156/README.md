# R156 六组件正式部署入口和逐机回执

父项 #3、#12。R155 使用独立安装步骤验证了六包联合配置，原四网关脚本只固定 Core 和 Agent。Console 本地提交 `ffc8324` 将同一套六组件接入 00、04、来宾安装脚本和发行归档。已从实际构建提交及留存制品登记[可直接读取的网关清单](gateway-manifest.json)。六个 deb 路径相对清单解析，SHA-256 和 Git 提交逐项列出。清单仅覆盖网关侧。

## 发行门禁

- 00 在只读资源预检之前登记并固定六个包和构建提交。缺 GWT 的清单退出 1，未进入资源步骤。完整清单登记成功；在现有资源预检处按约停止。
- 来宾下载全部 deb、校验 SHA-256 及 Debian 包名，再依次安装 Agent、Core、Networking、GWT、Deployment、Wires。把 Deployment 的真实下载地址和匹配摘要填到 Wires 位置时，下载核验成功，包名核验退出 1，当时 Core 和 Agent 均未安装。[错包回执](rejected-role.txt)
- 四网关归档要求四个指定身份各有一条成功安装步骤、对应的六组件日志回执、初始发行清单和一致的摘要。指定另一份清单时也逐项核对构建提交。回归覆盖单组件换包、构建提交变化、丢失起始记录、矛盾回执，以及原两包历史的独立复查。[回归结果](regression.txt)

## ARM64 来宾实测

独立 Debian 13.7 ARM64 systemd 容器 `yofc-six-package-install-r156-20261203`，Root `191:11767012`。它具有独立 machine-id、私有 cgroup 和网络命名空间，无宿主挂载。机内 HTTP 仅监听 loopback，APT 使用预装依赖和本地包；运行的是部署入口调用的完整 vm-install.sh。

正确清单下六包均为 installed，dpkg audit 为空。程序逐字节核对了 263 个普通 JAR、Agent ELF 和 runtime_setup.py，共 265 份，并生成了匹配的 PACKAGE-SET 和 PACKAGE-PAIR。[实测回执](install-receipts.txt) · [安装态](dpkg-readback.txt)

## 同版本不同载荷

在同一隔离 Root，用前一版已实装过的 Wires 脚本组件 JAR 替换重包输入的对应 JAR，保留当前 Debian 版本，然后正式装入这份测试包。重新运行 vm-install.sh 时，六个原始下载摘要仍正确，dpkg 仍报告目标版本已安装。当前 Wires 的实际 JAR 与候选包不符，检查退出 1，未签发 PACKAGE-SET。随后用原候选包通过 apt --reinstall 恢复，265 项载荷重新通过，原快照摘要一致。[失败与恢复](same-version.txt) · [构造同版本对照](same-version.sh) · [正式恢复检查](recover.sh)

## 尚待验收

正确六包的完整 vm-install.sh 随后在恢复服务 HTTPS 门禁退出 7，9443 在本容器内未就绪。主机侧 04 只有来宾全过程退出 0 才记录安装 OK。本轮没有正式 Main、登记或四机上线成功回执。R21 原 boot 继续保留，独立容器已关停。下一步是具备 systemd 凭据交付能力的合法现场完成恢复服务、Main 和会话检查，随后验证四个独立网关。完整父项 **3/12**。[退出码](exit-codes.tsv) · [关机身份](park.txt)

原始日志位于工作区 `.management-restart-20261201/six-package-install-r156/evidence/`。关机后仅清除两份宿主 HTTP 暂存集合，六个发行原件逐项重新验过 SHA-256。目录减少 502048 KiB，同时段宿主可用空间增加 502044 KiB。[磁盘计量](cleanup.txt)
