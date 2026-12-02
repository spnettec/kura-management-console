# R92 Cockpit 持久维护停机与单独激活

2026-12-02。父项 #9 R017 的原生网关授权维护链和 #12 发行证据增量。完整通过 **3/12**。

## 现场和制品

独立 Debian 13 ARM64 OrbStack `01M8T8T5D63NDPGG80J1MDN6W6`，Root `170:257`，初始化号 `d2a3820e-1a51-47d4-a592-64dade6ecec5`，JDK 21.0.13.1。先装 Agent `b5e0b86` 的 `native-nonroot-v1`，再装 Core、Networking、GWT、Deployment、Wires、Cloud。使用已有登记 Java 配对包，核对来宾 API2、桥、Core loader、四个 JAR、Agent ELF 和合法 Java Main。新 Cockpit 安装器由 Git `08740f1` 的正式源码清单生成，Debian 版本高于 R91，包内控制器与 Git 内容一致。[源码](lineage.tsv) · [制品 SHA-256](seven-candidate.sha256) · [安装器 SHA-256](console-package.log) · [已装载荷](installed.txt)

## 实际浏览器维护链

- 普通登录无法读取维护详情和进入停机。管理员须先复查本机身份、远程决定、执行库、事务和服务。尝试在未勾选确认时提交，焦点移至必选项，实际服务和记录目录保持初态。[初态](before.txt) · [未确认复验](unchecked.txt)
- 明确确认后，Root 先持久化审查摘要、原安装、机器、boot 与固定单元清单，再调用 systemd。维护 `a79ff945-6b73-4be0-957e-04df5463e86d` 保存原停机回执及意图摘要。两个服务 PID 为 0，两个 socket inactive 且连接为 0。刷新浏览器在宿主读取同号回执。[停机记录](stopped.txt) · [截图](gateway-stopped.png)
- 在同一已核定维护操作下生成独立授权号 `56ecc7cc-d670-429b-87df-770581f9282e`，原生授权读回 GRANTED，四个单元仍停妥。单独明确激活后恢复原先运行的单元，Agent READY，Java Main 持有写租约。执行库和明确 OFF 的远程决定文件摘要、四个单元的开机策略在各阶段一致。[授权](granted.txt) · [激活](activated.txt) · [浏览器记录](browser.json) · [截图](gateway-activated.png)

## 原停机回执丢失

同一测试 Root 使用了新的维护号 `b427b7b9-c2a7-4b3e-8667-0d0b3b1dfda6`。故障挂钩只用于测试，在已装控制器读回持久原意图、实际 systemd 停机返回 0 并观察到 inactive 后，以 75 退出，切在停机回执写入前。正式只读按原 UUID 返回 UNKNOWN，现场为 inactive。同号再次提交及激活均只返回原 UNKNOWN，新号与授权调用均以 1 拒绝，原记录摘要保持。新浏览器会话仍显示同一个 UNKNOWN，并禁用新停机、授权与激活。[故障与命令输出](interrupted.log) · [原记录和来宾状态](unknown.txt) · [浏览器断言](browser-unknown.json) · [截图](gateway-unknown.png)

首次契约复验中，旧测试仍按曾经允许无维护编号直接授权的接口断言。改为核对三类固定参数与原维护编号后，71 项通过。启动、解包、页面、故障与停放退出码均记录。独立来宾仍有 Chrony 和 debugfs 失败单元，保留在原矩阵继续核证。[测试](contracts.log) · [退出码](exit-codes.tsv) · [验收断言](verify.py) · [停放前核对](pre-park.txt)

R92 VM 正常停放并保留原 UNKNOWN。R21 VM 和 R35 三个运行容器均核对原身份。清理无消费者的源码导出 90,004 KiB，宿主可用空间同期增加 91,772 KiB。[停放](gateway-parked.txt) · [清理](cleanup.tsv)

R017 接下来继续核证有真实未决执行或网络事务的停机拒绝，以及旧身份材料导入、历史 CSR 和原有现场的适用范围。原 UNKNOWN 需要原编号和可核实的原权威材料才能正式处置。
