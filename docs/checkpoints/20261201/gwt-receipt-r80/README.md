# R80 续期回执与当前 R017 门禁核对

2026-12-02。父项 #9，引用已通过的 #2 单网关范围。原 12 个父项仍为 3/12。

**范围更正**　[12 月 1 日的本版决策](../client-ca-release-scope.md)明确单网关外部 CA 登记和续期，保留信任根换代双人审批，退役批量 CSR、批量登记与续期写入。旧批次原号的授权只读、原现场围栏和原回执兼容仍在范围内。R74–R79 交接中的“GWT 批量续期回执”须按此口径理解。当前 Rust 路由通过 deferred_ca_writes 统一拦截六个旧写入，已发布中心的 R4 实测见 live-api-scope.json；本轮读取当前 OpenAPI 确认旧批次和保管提案路径未公布 POST。未发起新的批次。

**留存原件**　R4 单网关现场为 Parallels e88fb086-5c0d-443f-a0b8-c43a7bbafaa3，原 Root 64512:2；本轮未启动。五份原观察文件对 R4 留存哈希核验通过，见 historical-checks.txt。中心原 API 对象与 React 导出对象在剔除包装 schema、原响应空 rejectionCode 后全部业务字段一致。GWT 实装观察为 APPLIED；两代中心 mTLS 记录均为 online 和 kuraAvailable，网关、指纹及代际逐一对应。这些是单网关原操作，不冒充批次子回执。

**当前读取**　用 JDK 21 从 gwt.rev 指明的真实仓库提交编译 RenewalProtocol.java，其他依赖及 R65 web2 JAR 的哈希见 inputs.sha256。以保留的两份原始 JSON 分别调用生产 review，得到同一中心原号与网关请求号；开启远程、代际过期和网关不符分别遭拒。验证器退出 0，见 Verify.java 和 check.txt。此处输入的预备状态中，归档材料未提供的 stage 摘要、revision 和当前回执摘要使用测试值；本轮没有重发 RPC 或执行 Agent 提交。[R4 真实浏览器与两代 mTLS 交接](../client-ca-release-acceptance.md)。

**历史边界**　2026-11-25 的冻结台账另记录 GWT 实装导入批次子回执和二代 mTLS。cafc758 到本轮 HEAD 的四个续期类（协议、界面、服务、日志）无源差异，git diff --exit-code 退出 0。旧 .management-close-20261116 原现场已清理，批次子回执字节及现场缺失，无法按原号重查；保留当时的结论及证据缺口。R4 原件与该历史批次属于不同操作。

**后续**　已配置中心叶证书的 HTTPS/gRPC 热切换与重启读回已有 [R71](../tls-reload-r71/README.md) 证据。下一步按原台账核对其他 TLS 情形与初始授权中断的原号补全。宿主仅清理可再编译的本轮 class 输出，见 cleanup.txt。
