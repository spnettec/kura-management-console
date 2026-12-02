# R141 · R139 的三代 Core 换版载荷与 R140 已装核验

父项 #3、#12 增量。现场以 2026-12-03 的本机复核为准。原 R21 是唯一运行的测试 VM。R139（4497cfca-66e2-4da5-a41f-906f6d3d770d）保持关机。R140 的 Debian 13 ARM64 容器 5f69a2703e34127c7a6751e0ad1e8f8ae7f3f7eed690198d71dc28f76e064eb9 在读取前后均为 exited 0、无挂载。本轮从该容器读取正式安装的文件，未启动其服务。

| Core Git | Debian 版本 | DEB SHA-256 |
|---|---|---|
| 9f73769264 | 6.0.0+api2~git20261202154905.9f73769-1 | 003aaf5dea6bf615d931ffa940458204f50223466ffbe864a1c5a53522fd5f84 |
| ee09d8166b | 6.0.0+api2~git20261202161350.ee09d81-1 | 77fb1411b74227b72ab67c196010f7d7d1509a7948761c44a4b17ecde7b48ed8 |
| 5774072581 | 6.0.0+api2~git20261202164200.5774072-1 | 17dc35675d72014811c9014c48bb960feb52c974e21dbb14535599f845b7546b |

1. R139 原输入目录的三个 Core 包、Networking、Agent 和 observer 均匹配登记摘要。三代 Core 构成 Git 祖先链，经隔离只读 Debian ARM64 容器的 dpkg 核定为严格升序。各代都提供 API2 和 Networking 所需的虚拟包。observer 钉住相同 Agent 版本，所选 Agent b58b456 包含 R102 的 69765de。[六包登记](lineage.tsv) · [原清单核验](pins.log)
2. 逐代核对 DEB 的 730 个控制和数据成员及 233 份 JAR。两个换版步骤中各 45 份 JAR 字节不同，逐项解开后均只有 MANIFEST.MF 的 Bundle-Version 递增，类、资源和内嵌归档内容保持。每步另有七个成员变化，涉及 Debian 控制文件、两个配套清单及一个运行时 Python 文件。前一步改变 kura_key_service_lifecycle.py，后一步改变 kura_nm_handback.py。成员路径、类型、模式与数字属主保持。[第一步逐项差分](kura-core-to-kura-core-successor.json) · [第二步逐项差分](kura-core-successor-to-kura-core-handback.json) · [差异验收](delta.log)
3. 三代各核对 21 份 broker 和密钥恢复清单，每代 326 次摘要匹配。R140 已装载荷从停止的容器按正式部署路径只读导出。去重后 561 个文件与发行包逐字节一致，含 233 份 JAR。所查文件属主均为 root，均无组或其他用户写权限、setuid 或 setgid 位。各 /usr/libexec broker 文件的属主、组与模式另与包逐件相符。[清单](cohorts.log) · [已装 SHA、UID、GID 和模式](installed.tsv)
4. 两次初验退出 1。首次按 Core 私有清单目录查找防火墙 worker，POM 将原生 ELF 单独安装在 /usr/libexec/kura-firewall-publish/worker，正式 broker 也从此路径验摘要。第二次尝试读取安装暂存目录，正式 postinst 已在安装 unit 后移除该目录。验证程序更正到已部署的系统 unit 路径，两次均从相同的原包或停止容器重新读取。完整初验输出留在工作空间私有目录 .management-restart-20261201/nm-release-lineage-r141/evidence。[退出码](exit-codes.tsv)

复核时将下列命令中的 inputs 指向保留的 .management-restart-20261201/nm-native-handoff-r139/inputs。输出使用新目录。lineage.py 从工作空间根目录运行，installed.py 使用本机保留的 R140 容器。各步骤均可独立读取。

```bash
python3 compare.py "$out" "$inputs/kura-core.deb" "$inputs/kura-core-successor.deb" "$inputs/kura-core-handback.deb"
python3 check_delta.py "$out"
python3 verify_cohorts.py "$inputs/kura-core.deb" "$inputs/kura-core-successor.deb" "$inputs/kura-core-handback.deb"
python3 -B installed.py "$inputs/kura-core-handback.deb"
python3 "$verifiers/lineage.py" "$inputs"
```

完整父项 3/12。R139 的真实 NM 原号、交还发布、跨 boot 续接和合法 Main 冷启仍待实机。下一项可在一台 VM 上限内继续其余组件和发行验收。本轮没有新留用的构建缓存、VM 或容器。
