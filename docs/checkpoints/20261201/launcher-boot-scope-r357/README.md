# R357 · 未配置的包跨冷启后，启动器在**当前这次启动**里推迟其 bundle：十一个包按启动实例归属的日志证据

父项 #3（unpacked 与 half-configured 门禁）。做 R356 时发现：R324、R333、R355、R356 里“冷启后启动器仍在推迟”的日志都是用 `journalctl -b` 取的，而这些容器里 `-b` 返回的是容器**整个生命期**的记录（宿主 boot ID 不变，容器重启不算新的一届），所以那些行不能证明是在新的一次启动里打的。本轮改用 `_SYSTEMD_INVOCATION_ID` 只取当前这次 Main 启动自己的日志，对十一个 sibling 包各核一次。**十一个全部通过。** 不改签收，完整父项仍 **6/12**。

## 做法

两个现场，都是本版发行集的 Debian 13.7 ARM64 systemd 容器：第一个装 GWT、Deployment、Wires 外加 Position 和 Artemis，第二个装另外六个 sibling（Triton、yofc-runtime、Camel、OPC UA、Cloud、Container）。对每个包：

1. 停 Kura，干净 `dpkg --purge`，再 `dpkg --unpack`（`install ok unpacked`，登记表无本包），记下 D-Bus 标识。
2. 容器 poweroff 后启动（脚本断言退出码 0；来宾里显式比较 D-Bus 标识，不变即失败）。
3. 取证：包仍是 `unpacked`；Kura 已重新起来；读 `systemctl show -p InvocationID kura`，只取这个启动实例的日志。
4. `dpkg --configure`，合法 Main。

## 结果

| 包 | 冷启后当前这次启动的日志 |
| --- | --- |
| GWT（`management-ui`）、Wires、Position、Artemis、Triton、yofc-runtime、Camel、OPC UA、Cloud、Container | 恰有一行 `Debian sibling '<包>' is not configured; deferring its bundles`，且是该次启动里唯一一行推迟日志；Main 合法（不做 audit 断言）；Agent READY |
| Deployment | 不启动 Main：生成器断言 `AssertPathExists=!/` 仍在，启动任务被拒，`enabled、inactive`，MainPID、ControlPID、NRestarts 都是 0 |

续配后十个包都是 `install ok installed`、audit 空、合法 Main；两个现场的终态全部包 `installed`、audit 空。

[第一现场记录](evidence) · [第二现场记录](evidence-six) · 脚本：[control](control)、[control-six](control-six)

## 这改变了对先前记录的读法

- **R324、R333、R355、R356 里“冷启后启动器仍推迟”的日志依据不成立**（取日志的范围是容器生命期）。那些轮次的其余证据不受影响：包状态跨冷启未变、Kura 在新启动里重新起来（新的 MainPID 与 InvocationID）、续配通过，都有独立记录；Deployment 的门禁一直是按状态取证的。
- 启动器的判定在 `kura_framework_config.py`：`dpkg-query` 里状态不是 `installed` 的 `kura-*` 包都算未配置，为其中在 `siblings/` 下有目录的打印那一行并跳过它的 bundle。所以状态证据本身已经蕴含“该包的 bundle 没有被加载”；本轮补的是这一次启动的日志原件。
- 这条不涉及产品缺陷：三个专门诊断的现场里，Artemis 升级并冷启之后没有任何推迟行（R356 的说明里有原始行与时间）。

## 边界

- 只核了 `unpacked` 一种状态；`half-configured` 走同一个判定（状态不是 `installed`），R355 有它的状态证据，但按启动归属的日志只在本轮对 `unpacked` 取过。
- 没有在 OSGi 运行时逐 bundle 核对类可见性；证据是启动器日志加状态。
- 容器冷启指 PID 1 换代，宿主 boot ID 不变。

## 环境

两个容器各建各删（[一](evidence/container-removed.log)、[二](evidence-six/container-removed.log)）。运行中的容器、OrbStack 虚拟机、Parallels 虚拟机与建场前逐一相同（两个现场的排序差异都是 0 行）。第一现场的驱动脚本第一次因一处引号写错在安装完成后中止，修正后从循环处续跑，没有重复安装。
