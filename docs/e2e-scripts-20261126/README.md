# YOFC Kura 管理体系 E2E 部署脚本

3 台 OrbStack 虚拟机 + 1 台 Parallels 虚拟机作为 IoT 网关，管理中心运行在 Docker。
原脚本每台网关安装 `kura-core` 与 `kura-management-agent` 两个 deb。历史操作记录、截图与排错见
[`../manual/e2e-deployment-manual-20261127.html`](../manual/e2e-deployment-manual-20261127.html)。

## 用法

```bash
cd kura-management-console/docs/e2e-scripts-20261126
export CORE_DEB=<arm64 kura-core deb> AGENT_DEB=<arm64 kura-management-agent deb> E2E_ROOT=<本轮的工作目录>
export PARALLELS_VM_UUID='<测试 VM UUID>' PARALLELS_SNAPSHOT='<测试关机快照 UUID>'
export PARALLELS_VM_HOME='<测试 VM .pvm 绝对路径>'
bash 00-run-all.sh            # 01 只读核对 → 02 证书 → 03 管理中心 → 04 安装 + 05 登记 → 06 终验
bash 07-screenshots.sh        # 登录管理中心后截网关总览（需要 Node 22+ 与 Google Chrome）
python3 -B check-run.py "$E2E_ROOT" --manifest <release-manifest.json>   # 核对并留档：RESULT.md、scan.json
```

每轮开始时按所选 Core 和 Agent 文件内容固定配对，摘要写入 `release-pair.txt`。网关下载后核对 SHA-256，按 Agent、Core 顺序分别安装，逐包确认 dpkg 状态与候选版本。新版回执对照四台网关的安装日志、步骤和指定的发行清单；旧现场仍可按留存的网关身份与在线状态复查。部署六组件时等 Core 配置完成，再安装 GWT 等附加组件。R152 的同 Root 升级和中间状态续装见[正式包回执](../checkpoints/20261201/recorded-plan-audit-r152/README.md)。

`00-run-all.sh` 任一步失败即停止并以非 0 退出。每步结果追加到 `$E2E_ROOT/steps.tsv`。
第 01 步按实际身份列出冲突的 VM、容器、卷和卷的消费者，并拒绝继续。
第 04 步只接受显式传入的测试 VM UUID、目录及其关机快照 UUID，还原前后各检查一次完全关机状态。
四网关当前方案 A 的正式 GWT CSR、六组件和独立中心部署流程见 [R37 实装](../checkpoints/20261201/current-release-e2e-r37.md)。
在新一轮创建专用资源前，可运行 `deployment-preflight.py --help` 查看待核对的精确资源参数。


## 文件

| 文件 | 作用 |
|------|------|
| `e2e-common.sh` | 配置（均可用环境变量覆盖）与公共函数 |
| `deployment-preflight.py` | 只读核对 OrbStack、Docker、数据卷消费者、Parallels VM 和关机快照 |
| `00-run-all.sh` … `07-screenshots.sh` | 按编号顺序的各步 |
| `console-shots.mjs` | 无头 Chrome 经 DevTools 协议登录后截图，只依赖 Node 内置模块 |
| `check-run.py` | 核对最终一轮：步骤全 OK、4/4 在线、扫描日志里的错误与警告行 |
| `e2e-api.py`、`e2e-console-setup.py` | 管理中心 REST（严格校验服务端证书）与首次配置 |
| `pki/` | 在 OpenSSL 容器里生成与签发证书 |
| `vm/` | 在网关内以 root 执行的步骤脚本 |
| `build/` | 三个交付物的构建驱动与缺陷对照实验；按“工作目录”布局书写，见其中说明 |

`E2E_ROOT` 下的 `pki/` 含 CA 私钥，`share/` 是虚拟机取文件的 httpd 根目录；两者都是每轮的中间产物。
