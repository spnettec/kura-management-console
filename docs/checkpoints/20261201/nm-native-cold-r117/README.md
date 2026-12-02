# R117 同 Root 冷读与 native firewall boot 候选

2026-12-02。父项 #3、#5、#6、#12 补证。完整验收 **3/12**。

只启动已正常关机的 R116 VM `d0b1ef1e-9086-4758-81c7-b5b136231c83`。原安装的 Core `27cdab1482`、Agent `80c9148` 和 Networking `3f065f7` 保持，新的 boot `67aa983f-9686-4df3-8824-a2e571b3a426`。核对实际 VM、机器 SHA-256、系统 Root `2050:2`、writer Root `2050:2884735`、原围栏和原接管 ID `6dbbe339-b320-46b9-9d92-8b30a1d98325`。查询原启动仍为 `COMMITTED / STARTUP_VERIFIED`，三笔历史及原租约 SHA-256 比对通过。NetworkManager 持久 UUID 和 .13 地址保持，R116 的配置为 autoconnect=no，实时隔离网卡成为 externally connected，主网路由相同，检查点 0。[身份](guest-identity.log) · [原记录](guest-retained.log)

冷启实际 Core Main `1570` 持有 FD9，Agent 与两只可选 socket 仍 disabled。正式启动这些本机单元后，第一笔探针在 socket 建立前采样，读到过渡 PID 并退出 1。原单元随后确认成功，按状态仅续跑观测。实际 Agent PID 2200，UID 995、CapEff 0、NNP 1，远程 OFF。JVM 已重新登记，归属审查为 `CURRENT_CORE_VERIFIED`，实际来源查询为 `CONFLICT`。冷启时 kernel ruleset 为 0，已安装旧版恢复 CLI 指向私有 legacy 状态目录，在本机报目录不存在。装载的服务清单也没有 native boot 单元。正式停止 Core 后，Agent 和 NM 持续运行，来源和当前归属均拒绝 `UNSUPPORTED`，原接管、原历史、主网路由及持久 NM 仍可读。[首次探针](guest-current.log) · [实际单元](guest-start-diagnosis.log) · [跨启动回读](guest-current-readback.log) · [停机态](guest-stopped.log) · [原启动布局](guest-boot-domain-layout.log)

Agent `fbe0161` 候选将正式 boot 恢复接入固定 native writer Root。复用原接管租约、代际校验、已结算事务门禁、Netlink 代际围栏、每 boot 一次意图与 metadata rebind。在同版本配套包加入显式启用的 systemd 前置单元。单元用 Root 固定主组及唯一 CAP_NET_ADMIN，只写 native firewall 子目录。R117 在保留原现场上只做冷读和正常停机。候选独立完成正式 ARM64 Rust 构建、126 项定向通过、5 项忽略、同版配套包和 systemd 单元校验。正式安装位置的 ELF 对缺失 Root 和非正式执行路径拒绝。工具首次选择的打包镜像不含 systemd-analyze，此后使用已有固定的 systemd 验证镜像。[制品](artifacts.tsv) · [回归](linux-tests.log) · [单元校验](package-unit-verification.log)

R116 来宾已再次正常关机，其他原始 Parallels、R37 快照、OrbStack 和 R35 Docker 容器前后比对。只移除本轮无消费者的可重建目录，源归档及正式制品保留。下一轮在独立现场验收新包冷启后的原号规则恢复、rebind、实际新 JVM 注册以及 broker 来源和写入导通。还需核证启动门禁、NAT、R017 和原号退役逆向。[正常关机](hypervisor-stop.log) · [清理](cleanup.tsv) · [退出码](exit-codes.tsv)
