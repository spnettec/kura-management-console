# R42 PLC4X 上游依赖及 BACnet 分段接收

2026-12-02。在 macOS ARM64 的隔离 Git 工作树核证父项 #11，并增补 #10、#12 的构建和下游载荷证据。起始 PLC4X 提交为 `aaff1d794a30e893d14057451a0e6ca76da05a5a`。运行中的 R21、R35 原现场及停放资源的身份和状态前后相同。完整父项累计 **2/12**。 [命令与退出码](upstream-r42/exit-codes.tsv) · [原始记录及制品](../../../../.management-restart-20261201/upstream-bacnet-r42/)

## 上游处置与本地源码

| 上游提交 | 本轮处置 |
| --- | --- |
| `5c007dfaa2` 和 `517a9499f9` | 移植 PLC4Go BACnet 分段读取修复。请求与接收采用同一配置所声明的分段上限，接收器同时约束累计字节，超限向调用者返回错误并结束该次读取。三个生产文件和三个相关上游测试源文件与对应 Git 对象逐字节一致。保留原有 discovery 和数值解码实现。威胁模型同步，发行说明登记默认分段数 16。 |
| `21b08e4594`、`9a607f97ea` | 前驱虽是本地 Git 祖先，但锁文件缺其变化。按前驱、后继顺序应用，并按已发布的 Go 模块校验 gopacket 1.8.1、x/net 0.63.0、x/tools 0.53.0、x/mod 0.43.0。 |
| `384aaf2a0d` | 当前 Maven 3 兼容 POM 保留原结构。Awaitility 4.4.0、Groovy 6.0.1、Karaf 4.5.0、Mockito 5.25.0 均有解析和实际入口验证。Karaf 4.5.0 覆盖前序 `a8c0d57922` 的 Karaf 4.4.13，当前 Enforcer rules 版本沿用原值。 |

Go 通过的隔离源码为 `db9255d2b6aff14ecb997dbbd2f08475f7f6092d`。Java 的隔离构建提交为 `5f463f92df631920748a557c7313a7d2eef3c3d5`。集成到 `heyoulin-kura` 后逐路径比对 Go、Java、协议和构建配置的已测输入，最终本地提交为 `657e1de4af7c0bd8927d27f2dbbe0a70e505953f`。 [四个本地提交](upstream-r42/applied-commits.tsv)

## 构建、测试和产物

- Go 1.27.4 全量 build、默认 vet、全模块短测退出 0，**14,467** 个测试通过事件，72 个跳过。BACnet Reader 的 codec 替身验证与请求声明一致的接收边界和正式失败结果，独立原生测试二进制再次通过 10 项相关回归。PCAP 二进制的构建元数据实含 gopacket 1.8.1，并加载系统 libpcap，完整 PCAP 包测试通过。 [Go 测试汇总](upstream-r42/go-test-summary.json) · [两个二进制 SHA-256](upstream-r42/go-artifact.sha256) · [PCAP 模块](upstream-r42/go-pcap-artifact-buildinfo.txt)
- JDK 21.0.13.1、Maven 3.10.2、私有仓库执行串行 `install --fail-at-end`。97 个模块全部成功，Surefire 通过 11,668 项、Failsafe 通过 177 项，共 104 项跳过。21 个 Karaf feature 运行实际解析验证。Maven 4.0.0-rc-5 Wrapper 的 97 模块 `validate` 亦通过。 [Java 构建与测试](upstream-r42/maven-test-summary.json) · [Karaf 入口](upstream-r42/karaf-goals.txt) · [Maven 4](upstream-r42/maven4-validation-summary.json) · [四个 JAR 和 SLMP KAR](upstream-r42/plc4j-artifacts.sha256)
- 从 `yofc-iot` 的 `60d5ec26858b2ce352922cefa10beea72873b248` 用同一私有 Maven 仓库正式打包，继续使用登记过的 R37 Kura API。OPC UA Server 模块 18 项测试通过。按 DP manifest 解析实际 bundle，独立 OSGi JAR 与 DP 内 bundle 字节一致，37 个嵌入 PLC4J JAR 按 Bundle-ClassPath、实际 reactor 输出及私有 Maven 安装件逐件核对。Bnd 保留三条导出包引用内嵌私有包的警告。本轮下游验收覆盖构建、测试和载荷。 [37 个实际载荷](upstream-r42/yofc-consumer-artifacts.json) · [JAR 和 DP SHA-256](upstream-r42/yofc-carriers.sha256)

Maven 4 首次离线检查遇到本地插件缓存的远端来源标识不匹配。按同一 Wrapper 正常在线解析后，97 模块验证通过。首次 DP 检查按独立 JAR 文件名查找，实际 DP 按 bundle 符号名及版本命名。读取真实部署清单后复验通过。各次失败的退出码和修正均已登记。只删除确认无消费者的可重建 Maven 副本，目录计量减少 17,410,156 KiB，宿主同次实际可用增加 124,784 KiB。 [退出码](upstream-r42/exit-codes.tsv) · [磁盘计量](upstream-r42/disk-accounting.tsv) · [证据 SHA-256](upstream-r42/evidence.sha256)

## 父项剩余范围

11 个 fork 的实际 `develop` 引用与 R41 一致。七个 nonfork 的实际来源已核对，Cloud 和 Container 用已配置的 `heyoulin` 别名；首次按 `origin` 查找两仓失败后按实际别名更正。冻结删除的 Core 模块守卫通过。 [18 仓及远端](upstream-r42/origin-audit.tsv)

CloudCat 的迁移来源是独立的 Eclipse Kura Apps。首次抓取误用 shell 引用写法，修正 refspec 后取得指定 Git 对象。2026-11-12 的源码游标 `61a0fd53f4` 已前移至 `019199c19c`。CloudCat 相关两项中，`f548a23898` 是独立示例聚合器部署规则；`ed5861f674` 改为 CloudEndpoint 并沿用同一批配置键，但将两侧控制订阅默认值从空改为 `#;1`。当前 Core 同时导出旧 Cloud 和 CloudEndpoint API，本地 CloudCat 源码仍依赖 CloudService。应先核对已有配置及 provider 的旧隐式订阅，再以实际双向流量和停用后解绑验证迁移。跨仓兼容与正式组合发行继续按原台账核证。 [独立来源提交](upstream-r42/cloudcat-upstream-commits.tsv) · [当前 API 与配置差异](upstream-r42/cloudcat-contract-delta.json)
