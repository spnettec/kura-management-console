# R272 · 中心在 PostgreSQL 中断与启动时数据库不可达下的就绪状态

推进父项 #7，关联 #12。用当前正式中心镜像（`r201-selector-fd1f9063b59f`，`fd1f9063b59f96f3baedf08ea8475eaa8f3db881`，源码与 HEAD 一致）与独立 PostgreSQL 容器，经真实浏览器完成首次配置后，实测三类数据库故障：运行中停库、停库后恢复、以及**数据库停机状态下重启中心**。运行中中断时中心降级为未就绪并在数据库恢复后不重启自愈；启动时数据库不可达时中心 **fail-fast 以退出码 1 结束**，数据库恢复后需再次启动中心。完整父项仍为 **3/12**。[R200 中心故障夹具](../console-tls-receipt-r200/README.md) · [R55 首次配置与数据库](../console-tls-first-current.md)

## 现场与首次配置

新隔离 Docker 内部网络 `10.246.72.0/28` 上的中心容器 `4b4a1f813837202c6dc73f70d007eb3f4b6b6f343afb5b67dae948b8d9087624`（卷 `yofc-r272-pg-outage-state`）与 PostgreSQL 容器 `c7912e5b8eb7fcdb1b9015092679831104e61781b1a2c83554a2611f691e24c9`（卷 `yofc-r272-pg-outage-db`），均 `--restart no`。中心通过本机回环中继对外暴露，浏览器以安装凭据指纹解锁首设页，填写控制台地址 `https://localhost:<中继端口>`、数据库主机 `yofc-r272-pg-outage-pg`、5432、`r272_console` 库与账号、组织与管理员，并导入由本轮 CA 签发的服务器证书；`pair` 与 `operations` 各派发一次，初始化 HTTP 成功。[镜像谱系](evidence/r272-image-lineage.tsv) · [场景](evidence/r272-scene.tsv) · [首设回执](evidence/r272-browser-recovered-setup.json) · [首设日志](evidence/r272-configure.log)

## 故障序列

| 步骤 | 观察 | 退出码 |
| --- | --- | --- |
| 基线 | `/health/ready` 200，中心 `running pid=1380931`，public 业务表 22 张 | — |
| 运行中停 PostgreSQL | 首次采样（0 秒）`/health/ready` 即为 **503**，`/health/live` 保持 200，中心进程与启动时间不变 | [采样](evidence/r272-outage-samples.tsv) · [状态](evidence/r272-outage-center-state.txt) |
| 启 PostgreSQL | `pg_isready` 通过后首次采样（0 秒）`/health/ready` 即为 **200**，中心进程不变，就绪体与基线逐字节相同 | [采样](evidence/r272-recovered-samples.tsv) · [状态](evidence/r272-recovered-center-state.txt) |
| 停 PostgreSQL 后重启中心 | 中心于 `21:15:59.916` 启动、`21:15:59.976` 结束，**退出码 1**，非 OOM；日志 `ERROR yofc_management_console::http: database operation failed … Temporary failure in name resolution` 与 `Error: error communicating with database`。容器保持 `exited`，`restart=no` 下无自愈 | [状态](evidence/r272-db-down-center-state.txt) · [日志](evidence/r272-db-down-center-logs.txt) |
| 启 PostgreSQL 后再启中心 | 首次采样（0 秒）`/health/ready` 与 `/health/live` 均为 200，就绪体与基线逐字节相同，public 业务表仍为 22 张，新进程 `pid=1382495` | [采样](evidence/r272-recovered-after-restart-samples.tsv) · [状态](evidence/r272-recovered-after-restart-center-state.txt) · [表数](evidence/r272-after-public-tables.txt) |

中心随后经 `docker stop` 优雅退出 0，PostgreSQL 退出 0，中继已停止；两容器与卷保留供冷读。R190 原 PID 29706 与 Root `246:12555351`、R21 Root `96:257` 与原 boot 保持；R21 仍为唯一运行测试 VM。[停放](evidence/r272-center-park.txt) · [保护点](evidence/r272-protected-after.log) · [测试 VM](evidence/r272-only-running-test-vm) · [退出码](evidence/r272-exit-codes.tsv)

## 结论与待定

运行中数据库中断的就绪降级与无重启自愈已实证，符合"未就绪时不冒充 READY"的要求。**启动时数据库不可达的 fail-fast 是本轮新记录的部署故障状态**：进程在约 60 毫秒内以明确错误退出，依赖部署单元的重启策略在数据库恢复后拉起（本现场 `restart=no`，故需人工再次启动）。该行为是否为合同预期（fail-fast + 单元重启策略，而非进程内等待）需按 #7 的部署故障范围核定；本轮不据此判定缺陷。[当前父项台账](../current-parent-audit.md)

## 剩余验收

首次 TLS UNKNOWN、容器卷权限、中心镜像换版中断等其余部署故障沿原台账核证；四机 GUI 终验需 VM。去敏证据可用 `shasum -a 256 -c SHA256SUMS` 与 `python3 verify.py` 核验。原始记录与脚本位于工作空间 `.management-restart-20261201/console-pg-outage-r272/`。
