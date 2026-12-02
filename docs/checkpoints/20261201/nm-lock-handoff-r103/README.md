# R103 写入 broker 的原锁交接

2026-12-02。父项 #3、#6、#12 补证，完整验收 **3/12**。Agent `25baff377917c027b5b4359f5aee5c3f3036a2cf` 沿用 R102 的统一系统变更锁。Linux 现在从对应描述符的内核 `fdinfo` 验证整文件独占 `FLOCK`，核对设备和 inode，验证过程中无需再次申请锁或转换锁模式。路径的归属、权限和 inode 检查仍覆盖派发边界。[Linux 内核 FD 信息](https://kernel.org/doc/html/v7.2/filesystems/proc.html#proc-pid-fdinfo-fd-information-about-opened-file)

- ARM64 验证器使用 Unix socket 把锁描述符交给独立进程。接收方验证原独占锁，发送方关闭后其他进程仍无法取得共享锁，最后一份描述关闭后重新取得独占锁。共享锁、另行打开同一 inode 的描述符和替换锁均被拒绝。锁套件并行 8 项通过，换锁拒绝回归通过。R102 首次并行测试所遇到的释放后立即取得锁，调整为测试内有界等待。[锁和交接回归](linux-lock.log) · [ARM64 协调器回归](linux-coordinator.txt)
- 在独立 ARM64 容器另做跨 UID 验证。发送方使用专用 UID，持有位于其 0700 私有目录中的 0600 锁文件。接收进程的 Root 缺少 DAC 读取覆盖能力，尝试按路径读取被拒绝。接收描述符后能核对文件归属、模式、确切路径和独占锁，发送方退出后仍成立。[跨 UID 试验](no-dac-fd-check.log)
- Rust 1.95 从登记的 Git 归档构建 `native-nonroot-v1` ARM64 Agent 和同版观察包 `0.1.0~r103.1.25baff3-1`，核对高于 R102、包内 ELF、Java bridge、维护脚本与各制品摘要。本轮验证运行在 Docker ARM64，R102 及其他原 VM 保持原状态。保留制品、验证器与源码归档，仅清理可重建且无消费者的构建目录。[制品摘要](artifacts.tsv) · [退出码](exit-codes.tsv) · [空间](cleanup.tsv)

该增量验证了写入 broker 所需的锁交接与校验机制。正式 broker 的接收入口、实际 Kura 接管凭据校验、五种后端动作的派发和真实 NAT/R017 仍须在正式入口核证。R102 未决用例保留原号和原 Root。
