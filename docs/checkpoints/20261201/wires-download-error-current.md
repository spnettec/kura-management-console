# Wires 服务缺席时的 GWT 下载反馈

父项 #7 实装通过。R60 在新建隔离 Debian 13 ARM64 网关运行 Core、Deployment、Wires 和 GWT。Root 为 `148:257`，VM ID 为 `01M8SQWEN92YFRYH97VT6EESDQ`。原 R53 核到了 503 端点，本轮从实际下载按钮核到用户可见提示。

原 GWT 下载完成处理器引用了没有赋值的回调。第一候选 `c5f09d5` 改为读取隐藏表单响应，实装虽收到 503，页面仍未显示提示。后继 `af38b5a` 直接读取同源 POST 响应，继续通过原 XSRF 入口取得令牌。旧 GWT 编译器拒绝 Promise 点号形式的 catch，`789e6f9` 调整语法后在 JDK 21 下完成 Maven 五模块打包。本次跳过 JVM 单测，验证目标为生产 GWT 编译及实装 Chrome 操作。后继 DEB 的 Debian 版本高于首个候选，在同 Root 用 APT 正式升级，包内 GWT 与实装 JAR 摘要一致。 [制品 SHA-256](wires-download-r60/all-inputs.sha256) · [首次实装失败](wires-download-r60/browser-wires-first.json) · [编译错误](wires-download-r60/gwt-compile-error.log) · [构建结果](wires-download-r60/gwt-build-summary.txt)

同一英文管理员会话先下载 925 字节 Wire Graph XML，随后在该网关停用真实 graph SCR 服务。点击下载按钮得到 HTTP 503，界面提示 Wires 服务恢复后可重新下载。恢复原服务后，从同页成功下载 505 字节 JSON。两份下载均保留服务器文件名，内容有 graph PID，摘要分别与 R53 实测相同。整个服务切换过程保持同一个 GWT bundle 和 servlet。 [浏览器原始结果](wires-download-r60/browser-wires-visible.json) · [提示截图](wires-download-r60/wires-visible-503.png) · [实装状态及 JAR](wires-download-r60/final-readback.txt)

首次观察后继包的两次浏览器操作卡在测试脚本读取失败响应正文，结束测试浏览器时记录为退出 1。核对现场后恢复 graph 服务并保留两份夹具历史，再从正式按钮验证 HTTP 状态、界面和恢复下载。最终运行退出 0。本轮浏览器覆盖英文界面。 [退出码](wires-download-r60/exit-codes.tsv)

R60 已关机，观测用 JAR 已移出自动装入目录。宿主正式包仍在，清理六份无打开消费者的来宾中转文件，目录减少 384,224 KiB，同段宿主可用空间减少 8 KiB。R21 和 R35 原现场保留。完整父项累计 **3/12**。新 GWT 候选仍需随最终发行组合进行四网关复验。 [停机身份](wires-download-r60/parked.txt) · [空间计量](wires-download-r60/cleanup-space.txt) · [原始现场及制品](../../../../.management-restart-20261201/wires-download-r60/)
