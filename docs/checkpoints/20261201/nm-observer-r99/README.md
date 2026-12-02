# R99 非 root Agent 的 NetworkManager 查读 broker

2026-12-02。父项 #3、#6、#12 增加实际发行证据。完整父项 **3/12**。

## 制品和权限

- Agent Git `39b6c30`，新原生 ARM64 Agent 和独立 `kura-management-nm-observer` 从同一校验清单构建，配套包依赖完全相同的 Agent Debian 版本。Rust 1.95 用正式发布的协议 crate 离线构建，Agent 包版本高于 R98，已装 ELF 与运行进程的可执行文件 SHA-256 相同。 [包、ELF 和版本](agent-package.log) · [配套包载荷摘要](observer-build.json) · [实机载荷](installed-runtime.txt)
- Agent 通过固定本机 socket 发送查读和提案预览。Broker 先核对对端的专用 Agent UID 和 systemd 服务 cgroup，之后才读取配置和访问系统 D-Bus。测试中直接使用 root、使用相同 Agent UID 但位于服务 cgroup 外的两个客户端都被拒绝。Worker 的 socket、配置路径和系统总线均固定，系统单元使用空 capability 集和 `NoNewPrivileges`。 [socket](broker-socket.txt) · [两种拒绝](peer-refusal.log) · [Agent 实机权限](agent-after.txt)

## 实机结果

独立 Debian 13 ARM64 OrbStack `01M8TDJ42NF4NBEP0ASWC1F4XB` 先正式安装和初始化 Agent，再安装配套包。Agent 本机运行、远程 OFF。配套包的 socket 初始禁用。显式启动但缺接口范围时返回 `UNSUPPORTED`。写入 Root 所有、权限 0600 的测试接口范围后，已安装 Agent 读取到实际 NetworkManager 1.52.1、D-Bus 所有者、接口、活动连接、配置来源 SHA-256 和版本。 [VM/Root](gateway-id.txt) · [配置未就绪](no-scope.json) · [实际 Agent 响应](live.json)

过期来源摘要被拒绝为 `CONFLICT`，未授权接口被拒绝为 `FORBIDDEN`。外部临时 veth 配置不符合持久有线配置预览准入，返回 `UNSUPPORTED`。另验收自定义总线地址及启用写入字段无法取得授权。实机的 `prepare` 接口仍返回 `UNSUPPORTED`。 [预览和写入结果](live.json) · [总线限制](custom-bus-refused.json) · [写权限限制](write-opt-in-refused.json)

单独 remove、同版本保留配置重装和独立 purge 均走正式包入口。remove 和 purge 撤掉 socket，Agent 本机继续工作。重装后由管理员显式启动，读取的来源摘要与移除前相同。管理员配置的 inode、权限及摘要保留，Agent 与 NetworkManager 的实际 PID、活动连接和主路由保持。 [移除后](removed.json) · [重装后](reinstalled.json) · [purge 后](purged.json) · [NetworkManager 前后](network-before.txt)

Rust broker 定向测试、原 NM 查读回归 18 项和 Python 119 项通过。首次 Python 回归误用已替换 Cargo 协议映射的发行暂存树，7 个来源契约返回拒绝。核对对应开发映射后，从同一 Git 归档跑回归，通过。真实持久有线配置的预览正向、NM 委托下的授权写入、确认、回滚及 R017 停机门禁仍待实装。 [测试与退出码](exit-codes.tsv)

R99 VM 正常停放。保留正式包、ELF、清单和管理员配置。R21 VM 及 R35 三容器继续运行。仅清理可从 Git 或工作区缓存重建的中间目录，另记宿主实际可用空间变化。 [停放](gateway-parked.txt) · [空间](cleanup.tsv)
