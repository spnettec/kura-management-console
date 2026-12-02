# R175 · 正式 GWT 驱动、设备与 OPC UA 通道读写

父项 #4 原第 3、5 组，关联 #3、#12 的制品配对。在新的 Debian 13.7 ARM64 systemd 容器安装七包。Root 为 `240:12093673`，网关容器以 `6acf6544e16b` 开头。独立 asyncua 2.1.0 服务共享该容器的回环网络，监听 `127.0.0.1:17500`，没有外部网络连接。使用当前留存的配对发行件、JDK 21，按 Agent 在前的顺序实装。六包核对 265 件载荷，另核对 OPC UA 正式包 6 件 JAR；OPC UA 源提交 `31c6363c` 以包文件名和 R148 登记为准，SHA-256 为 `f42c821289fc8c0fc1db0335ab0cdc770d0d332f340497989ab953cdd6fed530`。[现场](create.log) · [包及源码](live-inputs.tsv) · [实装版本](installed-packages.tsv) · [六包载荷](installed-six-payload-counts.txt) · [OPC UA 载荷](installed-opcua.tsv)

1. 在实装英文 GWT 选择 OPC UA 工厂创建 Driver。配置真实端口，按正式 RPC 应用并读回。通过 Driver 创建关联 Asset。在专用入口以替换方式导入 `READ_WRITE` 和 `READ` 两条 INTEGER 通道，单次应用，重新导出并逐字段核对节点、命名空间和类型。[Driver](driver-configured.png) · [Asset](asset-created.png) · [导入](channels-imported.png) · [导出](channels-exported.csv)
2. 上传把命名空间索引改为非数字的 CSV。已装 servlet 返回 HTTP 500，服务端记录 CSV 校验异常，浏览器出现通用 Warning，未显示字段诊断。没有应用请求，原两条通道继续提供实际读写。数据页实际读取 `17511` 和 `17512`，只读行无写入控件。通过正式确认写入样本值 `17521`，独立 OPC UA 客户端读取样本 `17521`、只读值 `17512`。[错误原件](invalid-csv-server.log) · [浏览器写入](channel-data-written.png) · [独立客户端](peer-after-browser.json)
3. 正常重启同一 Root 的 Core Main。Java PID `4235` 变为 `5799`，systemd InvocationID 更新，合法 Main 的租约 FD、Agent 常驻和同一份快照摘要均核对通过。从新英文和中文 GWT 会话分别刷新数据，两条通道及业务值仍可读，独立客户端再次确认。[重启前](main-before-fixture-restart.log) · [重启后](main-after-fixture-restart.log) · [英文](channels-cold.png) · [中文](channels-cold-zh.png) · [独立客户端](peer-after-restart.json)

首次 Driver 探针遇到菜单定位器和追加包后仍在运行的旧 Main。先核对实际页面及 dpkg 状态，补齐已装 OPC UA 包的正常 Main 切换后只有一次 Driver 创建。Asset 创建已提交，但首轮断言漏了列表前缀。新会话只读确认，创建未重复。CSV 第一轮浏览器脚本误等待下载路由，上传暂存后没有应用。新会话使用实际上传路由，最终只有一次有效通道配置应用。原动作轨迹和退出码保留。[派发轨迹](browser-dispatch.jsonl) · [退出码](command-exits.tsv)

本轮源码改动为零。验证的是正式包正常安装后的独立业务链和同 Root Main 重启。中文保留实测读回证据，其他双语路径、克隆以及其他 provider 的专用入口仍按原表验收。[原 14 组](../original-groups-current.md)

验证结束后正常停放当前网关，容器退出 0。独立 OPC UA 服务收到停止请求后超过 8 秒未退出，Docker 终止它，容器退出 137。此前已读完业务数据，两只容器和原件均保留。运行 VM 清单相同，R21 继续运行。目录删除 0 KiB，宿主可用空间实测从 158,030,000 KiB 变为 158,029,616 KiB。用 `python3 -B verify.py` 和 `shasum -a 256 -c SHA256SUMS` 做离线复核。仓内 CSV 和 Main 日志统一换行及行尾空白，原始脚本、CSV 和诊断位于工作空间 `.management-restart-20261201/asset-ui-r175/`。[最终现场](final-scene.log) · [空间变化](storage.txt)
