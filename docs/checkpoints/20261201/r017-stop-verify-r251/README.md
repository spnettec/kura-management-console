# R251 · R017 原停机回执丢失后的界面核定

父项 #9，关联 #3 和 #12。R017 实际停机成功、原核定证据已落盘而最终停机回执缺失时，正式 Cockpit 可核定原号，随后允许管理员单独确认激活。完整父项为 **3/12**，已签收 #2、#10、#11。旧 R92 的原号及历史缺证保留其原结论。[R92 原件](../maintenance-stop-r92/README.md) · [R250 启服侧](../r017-activation-verify-r250/README.md)

## 原号与停机证据

安装器提交 `f86bb17d8fb95a65e66ee2f25a164957565a95e2`。停机命令返回 0 后，同一 native system-change lock 范围内核对原 Root、Linux boot、身份、事务审查和服务。以实际 systemd 单元进入 inactive 的单调时钟时间、启用状态及原意图摘要耐久记录原停机证据，再写原停机终态回执。

显式核定只接受同一原号、同一原 Root 和 boot、原变更锁、相同审查和相同的已停单元代际。所有受管服务仍 inactive、PID 或连接数为 0 且无挂起 job。缺证、boot 或单元代际变化时保持原 UNKNOWN。原先的只读状态入口保持独立。ARM64 安装器、代理控制和维护回归 41 项通过，覆盖缺证、跨 boot、单元代际变化、同号完成及终态幂等。[回归](regression-summary.log)

## 真实 dpkg 与 Cockpit 复验

Debian 13.7 ARM64、Cockpit 337 隔离容器 `34a97f1cd50a671be8da8e0cf43402c5db2b666fc8c9a5a63a4c434bbf1310ff`，Root `1048735:13227667`，网络 none、独立 cgroup、无宿主挂载。采用 Core `195823bc22`、Agent `fe43055` 和固定 Networking、GWT、Deployment、Wires。网关按正式入口先装 Agent，再装 Core。安装器在 Linux ARM64 上经正式 `installer-deb` 产出 `0.1.0~r251.f86bb17-1`，SHA-256 `d8e6a5e92ab64cc45c8711abd4c2900b08e413edec7d05be2dad0d989d422944`。实际 PAM 管理员与普通账号经本次独立证书的公钥校验登录。[现场](create.log) · [输入](input-pins.tsv) · [安装器](installer-package.json)

夹具通过已装正式入口向隔离 Root 发出原号 `f9681460-ec9f-4d1f-b987-9f98546fd628` 的停机。在实际停机成功、原观测证据已耐久而终态 `stopReceipt` 原子替换前截断，实际命令被 SIGKILL。通过正式状态入口按原号只读得到 `UNKNOWN`，四个原单元实测已停妥，激活按钮不可用。[真实中断](r017-stop-real-receipt-interruption.log) · [UNKNOWN 界面](stop-unknown.png)

新 Cockpit 管理员会话核定同一原号，通过 Enter 执行后读到 `STOPPED`，焦点回到原维护查看按钮。普通用户无核定入口。四个已停单元代际、原审查及 native lock 证据、Root、boot、执行库和远程 OFF 均一致；唯一新增业务记录为同号终态回执。再次核定读回相同字节和 inode。管理员随后在独立的新会话按原号显式激活一次，原停止证据和回执不变，远程保持 OFF。正常 Main PID 8820 持写租约，恢复 HTTPS 实测返回 200，Agent PID 8828 启动。[停机核定](browser-stop-verified.json) · [STOPPED 截图](stop-verified.png) · [原停机状态对比](original-stop-continuity.log) · [显式激活](activated-original.png) · [正常 Main](healthy-activated-main.log)

## 停放与剩余范围

R251 正常停放退出 130、PID 0、无 OOM。原号的终态文件逐字节冷读匹配，保留本轮原件。收尾首次宿主包装命令缺少 Docker stdin 转发，终态观测空输出；修正后同一 Root 只读复核通过，前序用户操作保持原次数。R190、R21、R229 原现场均核对保留。R21 仍是唯一运行测试 VM。[终态保全](final-cold-original-record.log) · [夹具记录](terminal-observation-wrapper.log) · [退出码](exit-codes.tsv) · [运行盘点](final-running-inventory.log)

清理已核对的基础包暂存 250,432 KiB、Cockpit 依赖暂存 37,836 KiB 及可重建宿主源码与打包目录 158,324 KiB。各清理窗口的宿主实测独立登记。[清理](cleanup-summary.log)

当前原生网关这两种已留有先行证据的启停回执补全均已核证。历史 v1 防火墙原 Root 续接和无先行证据的历史原号仍保留缺口，其余 launcher、跨平台及当前候选四网关终验按原台账继续。完整原件位于工作空间 `.management-restart-20261201/r017-stop-verify-r251/`，本目录以 `shasum -a 256 -c SHA256SUMS` 验证。
