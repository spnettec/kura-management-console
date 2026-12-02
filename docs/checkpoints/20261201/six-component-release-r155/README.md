# R155 六组件联合安装与同 Root 冷续配

父项 #3、#4、#12。独立 Debian 13.7 ARM64 系统容器，PID 1 为 systemd，Root 为 `191:11765066`，无宿主挂载，网络为 none。新容器已正常关停。入场和退场的 Docker、OrbStack、Parallels 运行清单相同，R21 保持原 boot。[现场身份及退出状态](park.txt)

| 组件 | 所用制品及来源 |
|---|---|
| Agent | R144b 正式 ARM64 Debian 包，提交 `3846d5d` |
| Core | R152 正式 ARM64 Debian 包，提交 `7cbf79b3dc`。与当前 `0491dee4d4` 的源码差异限于测试及其 Maven 测试依赖 |
| Networking | R121 正式包，当前提交 `017fe03` |
| GWT | R152 正式包，当前提交 `7880866` |
| Deployment | R37 正式包，当前提交 `411256d` |
| Wires | R151 `6e40ef4` 升级到 R154 `36b6aff`，dpkg 实测后继版本更高 |

每一包均从保留的原件复制到新 Root 并核对 SHA-256。输入清单最后一列是本轮读取的各仓 HEAD，制品的实际构建提交见上表。Agent 先装，随后配置 Core、Networking、GWT、Deployment 和 Wires。Deployment 的 preinst 首次以退出码 1 拒绝了宿主复制的 machine-id，实测文件属主为 501。核验原 Root 和 machine-id SHA-256 后修正该隔离文件的属主和模式，原机 ID 保留，正式 dpkg 安装继续通过。[制品路径与摘要](inputs.tsv) · [拒绝时状态](rejected-state.txt)

## 升级结果

1. 正式初始化非 root Agent，完成本机两项授权。Main 启动失败已记录。停止 Main，Agent 保持运行，正式解包后继 Wires，现场状态为 unpacked。
2. systemd 关机，Docker 观察到 exited 0。在同一容器重新启动 PID 1，dbus 的 InvocationID 已改变，Root 与 machine-id 相同，Wires 仍待配置。执行 dpkg --configure 和触发器后六包状态与所选版本一致，dpkg audit 为空。NetworkManager 和 Agent 均活跃，Agent 为 UID 996，CapEff 为零，NoNewPrivs 为 1。
3. 原快照、Agent 初始化记录、peer 与 material 指针，以及 Core provisioned.json 五份文件在解包前后和冷续配后逐一核对 SHA-256。Core 包级 READY 的 maintenanceId、Debian 版本、已装 postinst 及正式 manifest SHA-256 均已核定。
4. 从六个 deb 中逐项提取全部普通 JAR，以及 Agent 的 ELF 和 runtime_setup.py，与 dpkg 所属路径及实际磁盘字节比对。共 265 份通过。复用 R151 的 Java 探针，在独立 Equinox storage 中冷加载实际安装包，Core 校验器、Wires Filter 和 Conditional 都成功运行。

[解包回执](unpack.txt) · [关停回执](cold-stop.txt) · [冷续配与五份数据](cold-configure.txt) · [265 份安装载荷](installed.tsv) · [运行结果](runtime.txt)

## 正式 Main 仍待验

kura.service 的 check-loaded-managed 启动前检查退出 1，MainPID 为 0。kura-key-recovery.service 同期退出 2。在相同容器内，标准 systemd 瞬态单元用公开样本重试 LoadCredential，得到了 CREDENTIALS_DIRECTORY 路径，但单元进程实测该目录及样本均缺失。保留容器以便复核。本轮是容器 PID 1 冷启动，正式网关 Main、独立内核重启、启动租约和双浏览器仍待验证。[凭据交付探针](credential-details.txt)

## 四网关归档

R153 归档代码在历史安装步骤完全没有逐机摘要时提前返回成功，即使调用方指定了另一份发行清单。用 2026-11-27 的真实步骤和 verify 行、明确构造的成功横幅以及替换了摘要的清单复验，修复前退出 0。console 提交 `d0ce5b6` 后相同输入退出 1，单独回顾历史上线仍退出 0；相互矛盾的网关下载回执也会拒绝。此反例和原历史四网关上线均单独计证。[回归结果](report-tests.txt) · [命令退出码](exit-codes.tsv)

原始现场与日志在工作区 `.management-restart-20261201/six-component-release-r155/`。清理检查无法读取机内某个进程的文件描述符，九份包均保留；停机后原件及安装态均可复核。整机/当前候选四网关联验继续待办，完整父项 **3/12**。[保留项](guest-cleanup.txt) · [磁盘计量](disk.tsv)
