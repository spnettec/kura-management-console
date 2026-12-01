# R70 本机开关授权中断后的同号界面补全

父项 #9 的 R017 中断分支，兼补 #3、#7。新 Debian 13.8 ARM64 隔离 VM，Root 154:257。安装已登记的 Core 4322e80、Agent 96c493f（native-nonroot-v1）及由 console c7d012d 正式打包的 Cockpit 工具。安装时 Agent 先于 Core。[三包版本、SHA-256、实装读回](final.log)

界面复核后、正式补全派发前，控制层此前只检查原号和 PENDING。新增回归测试复现三种状态变化：服务重新运行、socket 已有连接、systemd 新增 job。修复后，补全与首次授权都在派发前重新读取五个单元；原号状态仍可查询。Linux Root 上 17 项控制层测试和 23 项 Agent 测试全部通过。

先经正式入口初始化并授权基础 peer、reader，再在新 Root 上通过 Python 跟踪器执行已装 Agent 的授权入口，在其首次持久写入全局意图返回时退出 75。待补全的私有索引目录尚未创建，原环境保持未授权。原号 d758f183-06c0-43c7-99ca-9b7934b79729 返回 UNKNOWN。重新启动一个材料 socket 后尝试补全被拒，原意图摘要保持。首次观测器期待内部错误文本，实际入口只返回通用错误；随后只读核对原状态并停妥 socket。[中断入口](interrupt.py) · [原状态](pending.log) · [复核](pending-readback.log)

用新 PAM 管理员和新的浏览器上下文进入真实 Cockpit，通过提权、读取本机、核对原授权，浏览器从原 Root 取得 OBSERVED 原号。点击补全后刷新，再次核对同号 APPLIED/READY。首次授权与补全按钮均禁用；界面日志和后端记录一致。结果目录唯一，pending 消失，初始身份、连续性记录、计划钥摘要保持，远程开关仍关闭，服务未被启动。测试只截断授权进程，VM 已正常关机。[补全前截图](pending.png) · [补全后截图](completed.png) · [刷新后原号](browser-result.json)

第一次构建缺 Python，第二次输入缺手册，传输已登记的完整源码后从独立输出目录构建通过。第一次 SSH 控制套接字路径过长，使用临时短路径后，仅在回环开放验收隧道。终验后端口无监听。停放现场及去敏读回保留。[退出码](exit-codes.tsv) · [清理计量](cleanup.txt)

本轮覆盖本机开关授权的全局意图先于私有索引落盘这一边界。父项 #9 仍需历史 inactive 导入、CSR 升级、TLS reload 和公开证书材料界面核证。12 个父项完整闭环仍为 3。
