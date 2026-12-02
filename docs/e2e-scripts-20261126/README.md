# YOFC Kura 管理体系 E2E 部署脚本

3 台 OrbStack 虚拟机 + 1 台 Parallels 虚拟机作为 IoT 网关，管理中心运行在 Docker。
原脚本每台网关安装 `kura-core` 与 `kura-management-agent` 两个 deb。历史操作记录、截图与排错见
[`../manual/e2e-deployment-manual-20261127.html`](../manual/e2e-deployment-manual-20261127.html)。

## 用法

```bash
cd kura-management-console/docs/e2e-scripts-20261126
export GATEWAY_MANIFEST=<六组件发行清单的绝对路径> E2E_ROOT=<本轮独立的空目录>
export PKG_IMAGE='<已核对的本地 ARM64 OpenSSL 打包镜像 ID>'
export PARALLELS_VM_UUID='<测试 VM UUID>' PARALLELS_SNAPSHOT='<测试关机快照 UUID>'
export PARALLELS_VM_HOME='<测试 VM .pvm 绝对路径>'
bash 00-run-all.sh            # 01 只读核对 → 02 证书 → 03 管理中心 → 04 安装 + 05 登记 → 06 终验
bash 07-screenshots.sh        # 登录管理中心后截网关总览（需要 Node 22+ 与 Google Chrome）
python3 -B check-run.py "$E2E_ROOT" --manifest <release-manifest.json>   # 核对并留档：RESULT.md、scan.json
```

完整部署可在清单中登记 `"console": {"image": "sha256:<64 位镜像 ID>", "revision": "<40 位 Git 提交>"}`。仅含六个网关包的清单通过 `E2E_CONSOLE_IMAGE` 选择本机候选镜像，默认读取本机 `yofc-management-console:latest`。候选镜像须含 `org.opencontainers.image.revision` 构建标签。生成方式见 [中心镜像构建入口](build/README.md)。00 在预检前固定镜像 ID 和标签，03 按 ID 启动 ARM64 中心，06 比较实际容器与镜像。check-run 离线核对三个回执，历史报告按原范围复核。

六组件清单为 JSON，顶层字段为 `core`、`agent`、`networking`、`gwt`、`deployment`、`wires`。每项提供 `deb`、`sha256` 及构建提交的完整 `revision`。相对制品路径从清单所在目录解析。00 保存本轮清单和六份摘要，每台来宾先验证全部下载的摘要和 Debian 包名，再按 Agent、Core、Networking、GWT、Deployment、Wires 的顺序逐包安装。最终比对包内全部普通 JAR，以及 Agent 可执行文件和 runtime_setup.py 与实际安装字节。04 还要通过恢复服务 HTTPS 和后续启动门禁才能记录安装成功。

归档程序对照起始清单、四台网关各自的安装步骤、六组件载荷回执和指定清单的构建提交。完整部署需要六组件清单。单独执行 04 复查两包安装时，沿用原来的 `CORE_DEB`、`AGENT_DEB` 输入并取消 `GATEWAY_MANIFEST`。历史两包部署的成果可按原范围复核。

`00-run-all.sh` 任一步失败即停止并以非 0 退出。每步结果追加到 `$E2E_ROOT/steps.tsv`。
第 01 步按实际身份列出冲突的 VM、容器、卷和卷的消费者，并拒绝继续。
第 04 步只接受显式传入的测试 VM UUID、目录及其关机快照 UUID，还原前后各检查一次完全关机状态。
第 05 步通过原 GWT 让 Kura 后端为本机生成私钥和 CSR。宿主仅取公开 CSR，将外部签发的客户端证书登记到中心，读取登记回执与绑定前的离线状态，再在原请求中导入证书、绑定并打开中心通道。首次登录默认使用出厂管理员账号，已有初始口令可通过 `GWT_ADMIN_PASSWORD_FILE` 指定。首次改密的本机口令保存在权限为 0700 的逐机目录。中断后保留该目录和请求 ID，核对原请求状态再续接。05 在绑定前从原网关读取后端已完成的公开暂存清单，核对原请求号、端点、叶证书和双方信任根。06 和归档逐台比对 CSR、公钥、清单原始字节的 SHA-256、绑定回执及中心在线身份。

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

`E2E_ROOT` 下的 `pki/` 含 CA 私钥，`share/` 是虚拟机取文件的 httpd 根目录；签发端单独保管私钥，保留未决请求所需的签发现场。归档分享仅取公开材料和去敏回执。
