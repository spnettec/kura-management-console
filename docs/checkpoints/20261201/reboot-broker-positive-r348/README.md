# R348 · reboot broker 正向核证（本版 Core）：Main 内的真实调用方经 typed broker 让网关真实重启，回执 ACCEPTED

父项 #3（“完整 privileged broker”）。[R331](reboot-broker-r331/README.md) 核了 reboot broker 的拒绝路径，当时判断正向需要云命令调用方、未做。本轮读源码发现 Main 进程内还有第二个调用方：**WatchdogService** 在“看门狗设备不可用且 `failOnUnavailableDevice=true`”时，宽限期（固定 5 分钟）满后直接经同一个 `RebootBrokerClient` 请求重启（`kura/kura/org.eclipse.kura.linux.watchdog/.../WatchdogServiceImpl.java`，发行包 `plugins/4/org.eclipse.kura.linux.watchdog-2.0.0-SNAPSHOT.jar`）。这给出一条完全本机、可重复的触发路径，不需要云命令夹具。用户 2026-12-06 决定做这项核证。现场：OrbStack Debian 13 `yofc-gw-20`，只装发行标签内的 Core `a04b2f5` 与 Networking `729c661`，不装 Agent 与管理台。完整父项仍 **6/12**。

## 结果

| 时间（来宾，CST） | 发生了什么 | 证据 |
| --- | --- | --- |
| 23:16 | 独立 Kura 启动；`WatchdogService` 已登记、默认关闭；`kura-reboot-broker.socket` 监听、service 未起；Main 仅 `net_bind_service`（`CapEff 0000000000000400`、NNP=1）；`/var/lib/kura-reboot-broker/operations` 为空；本机没有 `/dev/watchdog` | [基线](evidence/r348-baseline.log) |
| 23:18:25 | 经正式 REST PUT `enabled=true`、`failOnUnavailableDevice=true`（200）。Kura：`Watchdog device '/dev/watchdog' does not exist` → `…fail on unavailable device property is enabled. Checking for device recovery for 300000 ms` | [武装](evidence/r348-arm.log) |
| 23:23:25 | `Watchdog device is still unavailable after the grace period. Requesting reboot`；写重启原因文件 | [上一次 boot](evidence/r348-previous-boot.log) |
| 23:23:26 | `Started kura-reboot-broker.service`——对端校验通过（R331 记录的 Main 子进程/cgroup/命令行校验），请求被接受 | [产品触发的重启](evidence/r348-product-reboot.log) |
| 23:23:35 | `systemd-logind: The system will reboot now!` `System is rebooting.`，开始停服务；broker 随之停止 | 同上 |
| **23:23:37** | 来宾以**新 boot id `02fb9bca…`** 起来（原 `1fca8aec…`）；23:23:38 Kura 启动；该 boot 持续 16 分钟、**没有第二次重启请求** | 同上 · [journal 的 boot 列表](evidence/r348-previous-boot.log) |
| 之后 | 耐久回执：`operations/fef591a5…/intent.json`（`action: reboot`、绑定原 boot）与 `result.json`：**`state: ACCEPTED`、`reason: MANAGER_ACCEPTED`**；重启原因文件 `Watchdog device '/dev/watchdog' does not exist` | [解除武装后的读回](evidence/r348-disarm.log) |
| 收尾 | 经 REST 关回看门狗（200）并存快照；Kura active，`dpkg --audit` 空 | [解除武装](evidence/r348-disarm.log) · [最终状态](evidence/r348-final-state.log) |

**防重启循环的夹具**：武装时 PUT 用 `takeSnapshot: false`，并事先装了一个开机先于 Kura 运行的守护单元，把实验前的快照复制成最新的一份（`guard: copied snapshot_1796570292529.xml -> snapshot_1796570617748.xml`）。来宾重启后的那次 boot 里 Kura 加载的就是这份（`Loading init configurations from: 1796570617748`），看门狗为关闭状态。全程日志里 `Requesting reboot` 只出现 1 次。

## 对 #3 的含义

- reboot broker 的正反两面在本版都有实证：拒绝路径（R331，冒用身份在任何请求发出前被拒）与正向（本轮，Main 内的真实调用方 → broker → `systemctl reboot` 被系统管理器接受 → 真实重启 → `ACCEPTED` 回执跨重启保留）。
- 回执语义要说清：`ACCEPTED / MANAGER_ACCEPTED` 表示系统管理器已接受重启作业，不是“已重启完成”；broker 自己无法在重启后补写结果。是否重启完成由 boot id 变化证明。
- 更正 R331 的一处表述：正向调用方不止云命令一处，WatchdogService 也走同一个 broker。
- 云命令（`CloudDeploymentHandlerV2`）那条路径本轮没有做；它经同一个 `SystemAdminService.reboot()` → `RebootBrokerClient`，差别只在调用方。
- #3 剩余：modem（厂商限制）、新服务跨 Linux boot 的核证（R224 登记项）、组合矩阵的范围。

## 现场与说明

- **OrbStack 的问题，不是产品的**：来宾自己重启成功后，OrbStack 的管理代理没有跟着回来（[宿主侧时间线](evidence/r348-orbstack-host-timeline.txt)：`agent stopped unexpectedly, stopping container` → `failed to stop container … timeout`），`orbctl run` 此后连不上。16 分钟后手动 `orbctl stop` / `orbctl start` 才重新连上，这产生了第三个 boot（`ffb7e545…`）。产品触发的重启是第二次 boot，两次都有 journal 记录；解除武装与回执读回是在第三个 boot 里做的。
- 因此退出码里 `after-reboot` 为 1：`wait` 步骤的轮询在 OrbStack 失联期间一直取不到 boot id，超时退出，空日志未收录。
- 退出码非 0 的另两次是夹具错误，保留为 `r348-stale-*`：`standalone-install` 127（`run.sh` 把 shell 函数名传给了子脚本）、`arm` 首次（守护单元的安装片段没推进来宾；在 PUT 之前就退出，没有武装）。守护单元第一版是 static 的、不会被开机拉起，在宽限期内改成了 `WantedBy=multi-user.target`（[记录](evidence/r348-guard-enabled.txt)），改完才到重启时刻。
- broker 单元本身：`User=root`、capability 集为空、`NoNewPrivileges=no`——它靠 root 身份经系统管理器执行固定的 `systemctl … reboot`，自己不持有 `CAP_SYS_BOOT`。与 R327 的清单一致。
- 本机没有 `/dev/watchdog`，触发用的是“设备缺失”分支；硬件看门狗超时与关键组件超时两个分支没有单独触发（它们调用同一个 `requestReboot`）。
- `yofc-gw-20` 用后删除，只留 R21（[清单](evidence/r348-vm-inventory.log)）。来宾记录（broker 回执、`kura.log`、会话文件）留在场景的 `private/guest-records.tgz`（不入库）。[空间](evidence/r348-space.tsv)：宿主可用 402,479,348 → 400,767,444 KiB（本轮为 R346/R348 拉取的容器镜像与 OrbStack 缓存）。
