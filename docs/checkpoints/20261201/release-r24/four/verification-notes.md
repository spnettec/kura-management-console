# R24 四网关核验与恢复

Parallels 的交互安装画面在可选的代理设置页。使用经过校验的 Ubuntu 26.04.1 ARM64 ISO，生成绑定本次测试机网卡和系统盘的自动安装介质。真实安装器获取内核归档时重新请求一次，下载完成后正常关机。从系统盘启动后，初始观察器选择了随引导瞬态上报的地址。通过目标 VM UUID、MAC、可达 IPv4 和控制台显示的 Ed25519 指纹共同定位。有一版观察器把 SSH 版本提示计为第二个密钥，修复后只计 Ed25519 公钥行。校验在原测试盘继续，SSH 密码认证关闭。

由该新系统执行 `systemctl poweroff --no-wall`。确认 Parallels 监测结果为 stopped 后创建基线，检查快照为 poweroff，再使用 `prlctl snapshot-switch <VM UUID> --id <快照 UUID> --skip-resume`。还原后确认仍是 stopped 才启动。文件系统 UUID、Root 和机器标识相同，boot ID 更新。相关身份及命令退出结果同目录保留。

Ubuntu 实装先 `apt-get install -y ./kura-management-agent.deb`，确认 Agent 已装且 Core 未装。随后 Core、Networking、GWT、Deployment、Wires 从同份候选安装，`dpkg --audit` 为空。恢复 HTTPS 返回 200。正式 Kura 本地权限入口初始化并分配 peer、reader 和远程开关权限，随后检查实际 Main 和写租约。通过原 GWT 生成 CSR，外部 CA 签发后核对叶公钥，再从中心登记并回原 GWT 以原号绑定及启用。

第一次中心截图的自动化定位器退出 1，此时 API 和 PostgreSQL 已对上四行。短时间连续使用独立会话触发中心 HTTP 429，存储的旧浏览器会话随后也返回 401。最终在一次新的正常登录会话内对四个中心 API 逐行回读，以及核对界面 Online 和 Connected 两列。独立 PostgreSQL 读回四条实际记录。期间继续沿用四台的原申请和原绑定。

HTML 在 1440 和 390 CSS 像素的 Chrome 中通过布局、图片和可滚动表格检查。PPTX 草稿修正了中文字体、文本位置和 GWT 回执截图裁切，使用现行验证器和渲染器通过六页逐页复核。完整 GWT 原图与中心原图同本证据存放。

清理前确认两个从同一 ISO 提取的临时回读文件与保留原件逐字节相同且无打开句柄。目录计量减少 8 KiB，同期宿主可用空间减少 12 KiB。保留候选制品、两份 ISO、测试机、快照、独立中心数据库、原始回执和仍使用的构建缓存。
