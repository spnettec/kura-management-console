# 已完成验收现场的停放

2026-12-01 R37 并行装机后，首台 Debian 的 Main 多次被 OOM 终止。按当轮指示盘点运行资源，并核对运行身份、容器归属及证据状态，正常停放已完成验收的闲置现场。

| 正常停放 | 数量 | 依据 |
| --- | ---: | --- |
| R24 Debian OrbStack 与 Ubuntu Parallels | 4 台 | 四网关部署已完成 4/4，终验和关机基线已归档 |
| R22、R23 Debian OrbStack | 2 台 | 原号启动、写租约、持久化回执和原 Wires 投递已验收 |
| R24 Docker 中心与独立 PostgreSQL | 2 个 | 专用网络只有这两个容器，数据库只有四条 R24 网关登记，任务、证书轮换和审批表为空 |

六台 VM 均核对为 `stopped`，两只容器退出状态为 0。R24 Parallels 通过已核对公钥的来宾 SSH 请求正常关机，原关机快照清单逐字节保持。两只 R24 专用卷仍存在。保留已停止的 VM 磁盘和容器实例，可按原身份恢复。 [逐项身份和退出码](release-r37/resource-parking/parked-all.tsv) · [数据库只读盘点](release-r37/resource-parking/r24-pg-readonly-before.txt) · [R24 快照](release-r37/resource-parking/r24-parallels-snapshot-after.json) · [数据卷](release-r37/resource-parking/r24-volumes-retained.tsv)

停放前后的 OrbStack 可用内存为 342 MiB 和 5,351 MiB。macOS 的可用内存比例从 37% 到 52%，交换空间已用量从 11,214.62 MiB 到 6,856.81 MiB。宿主可用磁盘同段从 309,683,708 KiB 到 313,871,164 KiB，停放操作的目录减少量为 0，该差值包含同期系统活动和交换空间变化。 [停放前](release-r37/resource-parking/before-memory.txt) · [停放后](release-r37/resource-parking/after-all-memory.txt)

R37 正在验收的网关、中心和数据库继续使用。R21 的原 Root、boot、UNKNOWN 围栏，R35 原三容器和保留数据，方案 A CA 现场和个人服务均保留。内存释放后，首台 R37 沿原绑定启用中心通道并实际在线，随后依次启动另外两台 Debian。 [OrbStack](release-r37/resource-parking/preserved-orb.tsv) · [Docker](release-r37/resource-parking/preserved-docker.tsv) · [Parallels](release-r37/resource-parking/preserved-parallels.txt)

## 四网关终验后的停放

R37 四网关经中心、React 和独立 PostgreSQL 完成 4/4 终验。R39 的 Core 冷续配及 Wires 投递也通过。按各自原身份正常停止 R37 的三台 OrbStack、一台 Parallels 和 R39 的一台 OrbStack。专用 Docker 中心与 PostgreSQL 顺序停止，两只容器退出 0。两个数据卷逐一核对保留，Parallels 的关机快照清单逐字节一致。个人 VM、MariaDB、Redis、先前专用现场及未决证据继续保留。 [逐项身份、退出和状态](release-r37/four/parking/operations.tsv) · [独立网络归属](release-r37/four/parking/docker-before-network.tsv) · [保留卷](release-r37/four/parking/retained-volumes.tsv) · [保留快照](release-r37/four/parking/prl-snapshots-after.json)

该段 macOS 可用内存比例从 37% 到 60%，OrbStack 可用内存从 2,788 MiB 到 7,171 MiB。宿主观察到可用空间从 303,886,596 KiB 到 304,942,236 KiB，同时交换空间发生变化。虚拟磁盘、快照、容器实例和卷均保留。另在核对无打开消费者后删除 R39 的三份可重建 APT 中间文件，目录减少 222,864 KiB，宿主在该清理段实增 222,836 KiB。 [停放前](release-r37/four/parking/before-memory.txt) · [停放后](release-r37/four/parking/after-memory.txt) · [独立磁盘计量](core-r39/cleanup-disk.tsv)
