# R158 六组件同 Root 冷续配、正式 Main 与 GWT 数据连续性

父项 #3、#4、#12。本轮在新的 Debian 13.7 ARM64 系统容器打通 R155/R156 缺失的恢复 HTTPS、正式 Main 和 GWT 冷续链。R21 仍是唯一运行的测试 VM。完整通过仍为 #2、#10、#11，共 3/12。

## 为什么 R156 的恢复页没有启动

使用相同基础镜像 `sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643` 和默认 Docker 安全配置，测试容器限定 private cgroup namespace、network none、无宿主挂载，显式使用 SYS_ADMIN、NET_ADMIN。在专用探针 Root，systemd 257.13 将公开样本下发给 root 和 nobody，两次都设置了凭据目录路径，但服务内读取失败，退出 2。只将容器自有的 /run tmpfs 设为 shared，同一非 root 测试服务读回完整公开样本，退出 0。随后新建正式安装 Root，启动 PID 1 前仅对该 /run 应用同一设置，根挂载为 private。Kura、Agent、systemd 产品单元与凭据文件权限均使用原包。[失败观测](private-run.txt) · [成功对照](shared-run.txt) · [启动脚本](control/scene.sh)

## 正式安装和后继换版

- 原 Root 标识 `194:11794193`，容器 `d9624adc1d260246cc20926fae6e424d38c7b74b9b319b77b08ca968a0635bec`。按正式 vm-install.sh 经 apt 先装 Agent，再装 Core、Networking、GWT、Deployment 和前代 Wires。Core 包提交为 `7cbf79b3dc`，与当前 HEAD 的差异限于引擎测试和测试依赖。Wires 前代 `6e40ef4`，后继 `36b6aff`，dpkg 比较后继版本更高。六组件的构建提交、当前 HEAD、制品位置和 SHA-256 均已逐项核对。[发行输入](inputs.tsv) · [正式安装](install.txt)
- 前代 MainPID 3023，从正式 GWT 登录后，由后端生成本轮唯一 CSR。记录原 UUID，在另一个浏览器会话选择同一请求并读回相同 CSR。恢复站点按真实监听端口 9443 访问并显示恢复页。[原网关 CSR](gateway.csr) · [前代 Main](predecessor-main.txt) · [前代 GWT](predecessor-gwt.png) · [前代恢复页](predecessor-recovery.png)
- 正式停止 Main，Agent 保持 active，执行 dpkg --unpack 后继 Wires，确认 unpacked 后通过 systemd 关机，容器正常退出 0。原容器再次启动时 dbus InvocationID 改变，Root、machine-id 保持。原 Root 执行 dpkg --configure、处理触发器，dpkg audit 为空。原快照、Agent 初始化和两份指针、Core 配备回执全部逐字节一致。原网关密钥留在后端，原请求目录五个文件的本机摘要均一致。[解包](unpack.txt) · [关机](cold-stop.txt) · [冷续配](cold-configure.txt) · [身份连续性](identity-after.txt)
- 后继 MainPID 724 属于 kura.service 的 cgroup 和 kurad，运行 Java 21，fd 9 持有正式租约，同一进程监听 443 并打开 Core 的 script.provider。恢复 TLS 按 CA 校验返回 200。Agent 常驻，UID 996，CapEff 为零，NoNewPrivs 为 1。新浏览器再次选回相同请求，CSR 字节与前代一致。隔离浏览器使用仅连本次容器环回端口的转发，恢复页面保留原 Host 和 :9443。[后继 Main](successor-main.txt) · [GWT](successor-gwt.png) · [恢复页](successor-recovery.png) · [浏览器回执](browser.txt)
- 六包 265 份实际安装载荷逐个对照 deb、dpkg 归属和磁盘 SHA-256。Core 的 ready.json 经版本、maintenanceId、已装 postinst 和 manifest 摘要验证。在独立 Equinox storage 加载同一安装树的 bundle，执行 Core 脚本校验、Filter 和 Conditional。此探针和上述正式 Main 的进程取证分别记录。[安装载荷和 READY](installed.tsv) · [实际 provider](provider.txt)

## 修复和边界

console `2be15e4` 修复网关 GWT 端点探测。轮询同一个已取得租约的 Java Main 和 443 监听者，取出公有 TLS 证书后再复核 PID 和监听者。在容器 root 缺少跨用户 proc 读取权限时，以实际服务用户和受限的 NET_BIND_SERVICE 能力核对。前代和后继探测均通过。

初次浏览器已成功生成 CSR，随后通过宿主随机端口访问恢复页，服务按 Host 检查返回 400。两次读回尝试把新浏览器中的原请求引用框误当成历史选择回显，断言失败。保留原 UUID，仅调整探针，按已选请求、网关 ID 和完整 CSR 字节读回；恢复页按真实 Host 访问成功。首次独立 provider 探针因沿用 R155 的主机名断言退出 1；核实容器 ID 后修正探针，复验成功。[全部退出码](exit-codes.tsv)

本轮为容器内 PID 1 冷启动，底层内核 boot ID 保持。当前独立 Debian VM 的同链验收、实际登记绑定和候选四网关同时上线继续待办。两只新容器均已停机，原 VM、原 UNKNOWN 和卷未动。清理检查有六个进程无法完整读取，诊断框架缓存保留；目录删除 0 KiB。清理窗口宿主可用空间增加 76 KiB，整轮包含两只新现场的宿主可用空间净减少 775,392 KiB。[停机](park.txt) · [清理](cleanup.txt) · [计量](disk.tsv)

原始日志和复验现场分别在工作区 `.management-restart-20261201/main-credentials-r158/` 和 `.management-restart-20261201/main-cold-r158/`。本目录保存去敏回执、浏览器截图及复验脚本。可运行 `shasum -a 256 -c SHA256SUMS` 冷核完整性。
