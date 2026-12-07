# R369 · 发行集上经部署 REST 安装正式 DP（AB PLC）：加载、建实例、卸载、冷启、再装、清理通过

父项 #4（DP 安装运行场景），关联 #3、#12。审计表 #4 的“尚需”里有一项“DP 安装运行场景”，而此前 AB PLC 的 DP 证据（R208、R209）都是标签前的包上做的。本轮在发行集上用产品自己的部署 REST 装 R208 留下的那份正式 DP，走完装、用、卸、冷启、再装、清理。**产品行为的每一步都与 R209 在标签前记录的相同**。没有 PLC 模拟器，所以只核到“加载并激活”，不读设备。不改签收，完整父项仍 **6/12**。

## 现场与制品

容器 `yofc-dp-install-r369-20261207`，Root `54:14898224`，发行集六包。DP：`yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp`，版本 `0.0.1.20261203134722`，SHA-256 `e67d47fb8a58cc0fec469bd95cd8ecebb6ceb16f5dd3ce8355247c70fe4c1ecc`——R208 的“正式修复 DP”，由 yofc-iot `1d0a3d2` 这一代源码构建（含应用层修复 `9752a779`）。里面只有一个 bundle `com.yofc.iot.yofc-iot-apps-abplc`：AB PLC 的 EtherNet/IP 驱动，自带协议实现（只依赖 Netty 与 Kura 的 driver/channel API），不依赖 PLC4X。

## 顺序与结果

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 基线 | 没有部署包；244 个 bundle 里没有它；驱动工厂未登记 | [dp-before](evidence/dp-before.log) |
| **上传安装**（`POST /services/deploy/v2/_upload`） | 200 `REQUEST_RECEIVED` → 包列入清单（版本同上）→ bundle `ACTIVE` → 驱动工厂 `etherip.driver.ABPlcDriver` 登记（DeploymentAgent 线程登记了它的元数据）→ `Posting deployment package INSTALLED event: successful` | [dp-install](evidence/dp-install.log) |
| **建实例**（配置 REST） | Driver `r369-ab`（`127.0.0.1:44818`）与 Asset `r369-ab-asset` 200；两者都被跟踪；Kura 日志 `Activating AB-PLC Driver... Done`；最新快照里有这两份配置 | [dp-instantiate](evidence/dp-instantiate.log) |
| **卸载**（`DELETE /services/deploy/v2/yofc-iot-apps-abplc`） | 200 → 包、bundle、工厂都没了；Driver 的组件随包注销（不再被跟踪），Asset（Core 自带的组件）仍在；**两份配置都还在快照里** | [dp-uninstall](evidence/dp-uninstall.log) |
| 冷启（两次，见“如实登记”） | 包缺席；工厂未登记；两份配置仍在快照里，两个 pid 都在跟踪表里（配置在、组件不在）；合法 Main | [dp-cold-3](evidence/dp-cold-3.log) · [Main](evidence/main-after-cold.log) |
| **再装**（同一份 DP） | 包回来、bundle `ACTIVE`、工厂登记；**两个实例按保留的配置自动回来**并被跟踪；驱动再次 `Activating ... Done` | [dp-reinstall-2](evidence/dp-reinstall-2.log) |
| 清理 | 删除两个实例 200（快照里不再有）；卸载包；合法 Main | [dp-cleanup](evidence/dp-cleanup.log) |
| Main | 安装后、建实例后、卸载后、冷启后、再装后、清理后六次检查都是合法 Main | [例](evidence/main-after-reinstall.log) |

来宾里拷出的原件：[evidence/guest](evidence/guest)（各步 dp.py 的 JSON、Kura 日志）。[退出码](evidence/exit-codes.tsv)25 条，23 条为 0。

## 这说明什么

- **发行 Core 能装、能加载下游的正式 DP**：部署 REST、Deployment Admin、元数据登记、组件激活这条链在标签版本上是通的。
- **卸载不清配置、再装按配置恢复**：与 R209 的结论一致，现在是在发行集上。
- 没有模拟器，驱动激活后连不上设备是预期；**没有核实际读写**，那一部分仍以 R208/R209 的标签前证据为准。

## 如实登记

- 两条非 0 退出码：一次是冷启后立刻读部署 REST，它的 servlet 还没登记（404）；一次是我续跑脚本的一行被拼接错了（多重启了一次、在 servlet 登记前重传，404，没有副作用）。因此冷启做了两次。前两次驱动把数组写成了函数，容器只建了一次、包的安装按记录只有两次（一次首装、一次再装）。
- **本场景两次冷启后的启动里，防火墙与 NAT 的发布失败了**（`Incomplete firewall publication response`：特权发布端在回应前关了连接；`Failed to replace all NAT rules`）。R361、R367 的冷启里没有这两条。与本轮的 DP 无关（DP 只是驱动）。[R370](../firewall-boot-r370/README.md)、[R371](../firewall-dp-boot-r371/README.md) 没有复现，[R372](../firewall-cold-stress-r372/README.md) 复现，[R374](../firewall-cold-catch-r374/README.md) 定位：**根文件系统设备号变化的那次启动被当成另一个 Root**——本轮的记录都写在设备号 54 下（安装启动与第一个生命周期），两次冷启都是 44。

## 环境

容器用后删除，其余环境不变。完整 **6/12**。
