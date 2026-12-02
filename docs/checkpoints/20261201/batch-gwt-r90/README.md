# R90 实装 GWT 接受历史批次子回执并以第 2 代证书重连

2026-12-02。父项 #9 R017，#7 与 #12 增量。完整父项仍为 **3/12**。

## 现场和制品

新 Debian 13.8 ARM64 OrbStack `01M8T6E62B61QBE14A8V75RXCQ`，Root `202:257`，JDK 21.0.13.1。安装 Agent 后安装 Core、Networking、GWT、Deployment、Wires、Cloud，沿用 [R88](../tls-live-r88/README.md) 配对包。Core `4322e80`、GWT `789e6f9`、Agent `f57648b`，正式 `native-nonroot-v1`。七包摘要、API2、Core loader、Agent ELF／桥、GWT、Deployment 与 Cloud provider 的来宾载荷均核对通过。NetworkManager active。[制品 SHA-256](seven-candidate.sha256) · [来宾实装](installed.txt)

在独立状态卷、PostgreSQL 和签发目录中启动正式历史镜像 `f0f64c47`，先 `setup pair` 再 `operations`。通过正式 `create-user` 建立第二管理员。客户端签发 CA 与服务端 CA 独立，CA 私钥保留在隔离签发端。实机网关的两份私钥和 CSR 均由已安装 GWT 的后端在客机生成。批次第二个条目 `r90-witness` 的两份 CSR 由真实 GWT 后端类在独立本机夹具生成。它参与批次和回执核验，实机通道验收使用 `r90-gateway`。[历史镜像](historical-image.tsv) · [当前镜像](current-image.tsv) · [实际账号](accounts.csv)

## 真实续期与新通道

1. 先在历史中心登记首份公开叶证书，再由 GWT 按原 CSR 在本机绑定。显式开启通道后，第 1 代实际 mTLS 在线，首次 `agent.status` 成功。GWT 显式关闭通道，Agent 和 Main 保持运行，再由 GWT 生成新 CSR `55d59052-fd85-47bf-983d-0468561156ac`。[首装回执](gwt-scheme-a-bind-receipt.txt) · [停通道读回](before-renewal-guest.txt)
2. 历史中心按测试批次 `68187e77-63c0-46f8-ae0c-ed1764df1c52` 下载公开 CSR 包，外部签发后在历史中心以同一编号提交，两位管理员批准。旧中心停妥，当前 `80897d59` 镜像复用同一中心 Root 和独立 PostgreSQL，按原编号读回批次及两个真实 v2 子回执。公开 tar 逐字节相同，升级前、读取前后中心 Root 以及批次、签发、审批、证书、回执、相关审计的数据库摘要均一致。[当前批次](current-batch.json) · [原 v2 子回执](r90-gateway-current-receipt.json) · [数据库摘要](current-after-read-database.sha256)
3. 实装 GWT 暂存新公开证书，导入原 v2 子回执 `34b4202f-32f6-4c46-a001-7470028ac39a`。界面核对两代指纹后提交一次，按原操作 `256e3472-6451-4d80-852c-8c78c22b7c78` 读回 APPLIED。Root、boot、Agent PID 13626、Java Main PID 13656 和写租约保持。身份与远程决策文件随代际更新，续期前后通道均 OFF，且无 Agent 中心连接。[原号 APPLIED 截图](gwt-scheme-a-renewed.png) · [同 Root 实际状态](applied-guest.txt)
4. 另行开启远程后，原 Agent PID 以第 2 代证书重连。套接字 inode 和独立库中的连接纪元更新，中心收到 `online=true`、`kuraAvailable=true`，实际 `agent.status` 成功。两次任务的 dispatch_epoch 与各自连接一致，两代证书均和相应 CSR 的公钥匹配。[两代任务](tasks-pg.csv) · [第 2 代上线](gateway-renewed-online.json) · [可复核断言](verify.py)

## 失败、停放和剩余

历史中心首次启动引用错误镜像标签，网关首次安装拒绝输入的预期 VM 名。核证当时尚未创建中心容器、网关尚未建安装目录后，按准确身份从正式入口继续。历史批次第一次提交用了逻辑 ID 充当已登记显示名，中心返回 409。核证同一申请号在签发和批次表各为 0、两条登记仍为第 1 代且离线后，使用登记显示名按原号提交通过。原 2026-11 的批次和 Root 仍按 [R89](../batch-read-r89/README.md) 保留历史及缺口，本轮仅使用独立新编号。[错误和修复](corrections.txt) · [命令退出码](exit-codes.tsv)

通过 GWT 关闭远程并确认本机没有中心套接字，随后正常停放测试 VM、当前中心和 PostgreSQL。关停前最后一笔中心采样仍记录上一心跳的 `online_reported=true`，本机 OFF 和停放状态已核证。历史容器、两个数据卷、制品与现场都保留，R21 和 R35 保持运行。本轮目录删除 0 KiB，停止容器前后宿主可用空间增加 984 KiB。[现场停放](center-parked.txt) · [空间计量](cleanup.txt)

R017 的历史 v2 子回执授权读取、实装 GWT 提交和新证书通道已补齐。继续按 [维护界面合同](../../../provisioning-ui-design-v1.md#agent-的安装与维护顺序r017) 核证停机前的持久原意图及未决事务审查。当前 Cockpit 本机授权页显示五个单元的状态，再指引管理员到通用「服务」页停止，授权原号在停服后提交。该入口仍缺停服前的持久维护编号与执行库、各事务未决状态的审查。
