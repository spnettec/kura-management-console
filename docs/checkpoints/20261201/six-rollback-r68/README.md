# R68 六组件冷升级与 Wires 原值回滚

父项 #1、#3、#4、#12 增量，完整闭环仍为 3/12。新 Debian 13 ARM64 OrbStack 实例 01M8SV995F3DM9XZ6Q3JF17X4E，Root 152:257。只使用本轮独立标识和数据。宿主按 R65 登记的 18 仓构建、R67 的 Core 正向转换和 R37 的 native-nonroot-v1 Agent 记录核验七份归档。四个 sibling 的 SHA-256 均匹配构建生成的 .changes。实际拆包验了 Agent ELF、桥和两代 Core 内的加载器。[提交、版本与制品](cohort.tsv)

通过 APT 先装 Agent，再装 Core 和四个 sibling。在已安装 Java Main 内用 ConfigurationService 创建独立 Wires Logger，保存 QUIET 快照并实际改为 VERBOSE。正式解包 R67 后停机，原 Root 换 boot，在原维护号 100abd3a-c93f-4a88-985f-6905a4b22121 上续配。READY 与 configured 的 HMAC、代际关系、原快照与密钥连续性均通过。后继读回 27 个 PID 的原快照，回滚前后均从实际注册的 WireComponent 和配置服务读取值，回到 QUIET，同一会话收到一次事件。六个已装包及 37 件选定载荷逐件通过，包含两处 API 与配置服务 JAR。首次 installed 检查命令读取了循环输入，只覆盖 Core；修正为独立标准输入并断言包数后，整组六包重验通过。[冷续配](cold.txt) · [前代](baseline-provider.log) · [后继](successor-provider.log) · [实装核验](installed.log)

本轮 Agent 在 Core 冷升级后以新原号正式初始化，远程关闭。首次启动测得 active、disabled，随后用 systemctl enable --now kura-management-agent-v2，原机完全停止并重新启动，读得 enabled、active，实际 ELF、UID 500、CapEff 0、NoNewPrivs 1。冷启后再次核对原数据。该次补测覆盖 Agent 自启，升级中已初始化 Agent 的状态连续性另行验收。已正常关机保留现场。[Agent 初始化](agent-runtime.log) · [冷启读回](agent-boot.log) · [退出码](exit-codes.tsv) · [清理](cleanup.txt)

下一项核对已初始化且开机启用的 Agent 伴随 Core 换版时的本地身份、远程关闭状态与实际通道连续性。组件独立 purge、保留重装、中断矩阵和全发行门禁继续按原父项验收。
