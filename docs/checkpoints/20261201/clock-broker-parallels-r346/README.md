# R346 · 时钟 broker 正向核证（Parallels Ubuntu 26.04，本版 Core）：真实 NTP 样本经 typed broker 把系统时钟拨快 3 秒，回执 APPLIED

父项 #3（“完整 privileged broker”）。承接 [R328](../clock-broker-r328/README.md)：时钟 broker 的失败路径在 OrbStack 来宾上成立（内核拒绝 `clock_settime`），正向只能在 Parallels 上核；用户于 2026-12-05 明确允许用 Parallels 做这项核证。本轮在**全新安装的 Ubuntu 26.04.1 LTS（Parallels，aarch64）**上、装**发行标签内的 Core `a04b2f5` 与 Networking `729c661`、不装 Agent 与管理台**，完成正向。完整父项仍 **6/12**。

## 结果

| 步骤 | 结果 | 证据 |
| --- | --- | --- |
| 环境 | Ubuntu 26.04.1 LTS，内核 `7.0.0-44-generic`，`systemd-detect-virt=parallels`，`/dev/rtc0` 存在；本机没有 timesyncd/chrony，测试期间没有别的东西改时钟 | [身份](evidence/r346-guest-identity.log) · [基线](evidence/r346-guest-baseline.log) |
| 对照 | **测试前**由 root 直接调 `clock_settime`（+0.5 s）：rc 0、errno 0——这台 VM 的内核允许改时钟 | [时钟](evidence/r346-guest-clock.log) |
| 配置 | 经正式 REST 把 `ClockService` 设为 `java-ntp`、主机 `127.0.0.1:123`（来宾内的静态 NTP 夹具，应答 = 系统时间 +3 s）、不写 RTC；PUT 200 | 同上 |
| **生效** | Kura：`Clock update. Offset: 3000`；**墙钟相对单调时钟跳了 2.990 s**；全程日志里没有 `Clock sample was not applied` | 同上 |
| broker 进程 | 运行中抓到的进程状态：`Uid 993`（kura-clock），CapInh/Prm/Eff/Bnd/Amb **全部恰为 `0x2000000`（仅 CAP_SYS_TIME）**，`NoNewPrivs 1`；单元 `CapabilityBoundingSet=CAP_SYS_TIME`、`AmbientCapabilities=CAP_SYS_TIME`、`NoNewPrivileges=yes`、`ExecStart=setpriv --no-new-privs … python3 -I -B` | [时钟](evidence/r346-guest-clock.log) · [回执与进程](evidence/r346-guest-broker-records.log) |
| **耐久回执** | `/var/lib/kura-clock-broker/operations/<requestId>/`：`intent.json`（`adjust-realtime`、`correctionMillis: 3000`）→ `prepared-context.json`（绑定本次 boot）→ `commit-intent.json` → **`result.json`：`state: APPLIED`、`errno: 0`、`reason: CLOCK_SET_RETURNED`** | [回执](evidence/r346-guest-broker-records.log) |
| Main 的权限 | Kura 主进程 `CapEff 0000000000000400`（仅 net_bind_service）、`NoNewPrivs 1`——它自己没有 `CAP_SYS_TIME`，改时钟确实只能经 broker | [基线](evidence/r346-guest-baseline.log) |
| 还原 | `enabled=false`（PUT 200），停夹具；Kura、NetworkManager 正常，`dpkg --audit` 为空，全程同一个 boot | [还原](evidence/r346-guest-restore.log) · [最终状态](evidence/r346-guest-final.log) |

## 对 #3 的含义

- 时钟 broker 的整条链在本版上**正反两面都有实证**：请求 → 最小权限进程 → 耐久意图 → 内核调用 → 回执。失败路径见 R328（OrbStack 来宾 EPERM，`FAILED/OS_ERROR`，Kura 不谎报），成功路径见本轮（Parallels，`APPLIED`，时钟实际被拨快 3 秒）。两台机器跑的是同一对包（Core `563cf2f1…`、Networking `ba1e18b5…`）。
- 顺带：这是发行标签包在 **Ubuntu 26.04 + Parallels** 上不装 Agent/管理台的独立安装实证（apt 从 Ubuntu 源拉 `openjdk-21-jre-headless 21.0.13.1`，`dpkg --audit` 空），与 [R343](../boundary-gate-r343/README.md) 的边界门禁同向。
- #3 其余空白格不变：reboot service 的正向（需要云命令调用方）、modem（原厂商限制）、新服务的跨 Linux boot 核证（R224 登记项），以及完整组合矩阵。

## 现场与说明

- VM `YOFC Clock Broker ARM64 R346 20261206` 用后删除，只留用户自己的两台（[清单](evidence/r346-vm-inventory.log)）；重刻的 ISO 用后删除。[空间](evidence/r346-space.tsv)：宿主可用 399,471,252 → 402,432,216 KiB。来宾记录（broker 回执、`kura.log`、会话文件）留在场景的 `private/guest-records.tgz`（不入库）。
- **建机方式**：R37 的源 VM 已在之前的清理中删除，本轮按 R37 的配方从保留的源 ISO 重刻自动安装盘（`xorriso`，在 Debian 容器里跑），全新建机。重刻盘里的 `autoinstall.yaml` 与 `grub.cfg` 已从 ISO 里抽回逐字节比对（[读回](evidence/r346-iso-readback.txt)）；源 ISO 的 SHA-256 见 [输入](evidence/r346-input-iso.sha256)。
- **第一次建机作废**（[记录](evidence/r346-attempt1-exit-codes.tsv)）：沿用 R37 配方时只改了 sudoers 文件名、没改里面的用户名，新用户拿不到 sudo；原配方的口令明文没有保留，于是删掉该 VM、修正配方后重装。另有一次重刻因输出位置留着上一版 ISO 而失败（rc 32，[日志](evidence/r346-attempt1-stale-remaster-32.log)；该行当时已从退出码表移走），VM 曾用旧盘启动，立即停掉、重刻后再启动；旧盘启动的那次不计入任何判定。
- **主机密钥是首次连接时固定的**，不是从安装器控制台读到的：安装器打印指纹的那一行没能从控制台截图里读出来。固定依据是 Parallels 共享网络（仅主机可达的 10.211.55.0/24）上按 VM 的 MAC 匹配到地址，[记录](evidence/r346-host-key-pinned.txt)。这是本轮唯一一处没有带外核对的身份固定。
- 退出码非 0：`guest-identity`（安装前查询尚未安装的包，`dpkg-query` 返回 1，属预期）；`parallels-remaster` 32（见上，第一次建机期间）。三次夹具返工保留为 `r346-stale-*`：会话脚本原要求根路径 200/302，而本机没装 Web 控制台包，根路径是 404（REST 服务在 Core 包里，实际可用），脚本放宽后重跑；还原步骤第一次用了会话脚本未列入的阶段名，补上后重跑；最终状态在还原前取过一次，还原后重取。
- `/dev/rtc0` 在本机存在，但本轮 `clock.set.hwclock=false`，没有核 RTC 写入。
