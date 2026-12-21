# YOFC Kura 四网关部署操作手册

适用版本为正式发行 **v2026.12.1-yofc**。在一台 Apple Silicon Mac 上运行一个 Docker 管理中心和配套 PostgreSQL 16，接入三台 OrbStack Debian 13 ARM64 网关与一台 Parallels Ubuntu Server 26.04 ARM64 网关。后续 R409 中心增加了 SQLite，本手册使用发行时的 PostgreSQL 配置。

发行制品、首次配置和包升级的审查结论见 [部署审查](REVIEW.md)。

## 1. 核对制品与资源

管理员需要能操作 OrbStack、Docker、Parallels 的本机账号。安装 Bash、Python 3.11 或更高版本、Node 22 或更高版本、Chrome、SSH，并在 console 仓库的 frontend/react 安装锁文件对应的 Playwright 依赖。确认宿主可达 Ubuntu，四个来宾均能获取发行包并连接管理中心。预留宿主端口 18443（浏览器 HTTPS）、18444（Agent mTLS）、18999（安装期间分发文件）及三个本地 GWT 转发端口。本例每台 OrbStack 分配 2 vCPU、2 GiB，Ubuntu 分配 2 vCPU、4 GiB。

| 网关标识 | 运行环境 | 在网关填写的中心地址 |
|---|---|---|
| yofc-gw-1 至 yofc-gw-3 | 三台独立的 OrbStack Debian 13 | https://198.18.0.1:18444 |
| yofc-gw-4 | Parallels Ubuntu，共享网络 | https://10.211.55.2:18444 |

地址随宿主虚拟网络配置而变。换机时先核对宿主在两个子网的地址，再生成含这两个 IP 的中心证书。浏览器在宿主访问 https://localhost:18443 。

在工作空间根目录执行以下命令。发行说明中的 manifest.json 记录标签、制品来源及摘要。部署脚本读取的 gateway-manifest.json 使用另一种字段布局，须与同一发行版本逐项对应。

```bash
WS="$PWD"
export CONSOLE_REPO="$WS/kura-management-console"
S="$CONSOLE_REPO/docs/e2e-scripts-20261126"
export GATEWAY_MANIFEST="$WS/.management-restart-20261201/four-gateway-r408/gateway-manifest.json"
python3 - "$GATEWAY_MANIFEST" "$CONSOLE_REPO/docs/releases/v2026.12.1-yofc/manifest.json" <<'PY'
import hashlib, json, pathlib, sys
m, release = [json.loads(pathlib.Path(p).read_text()) for p in sys.argv[1:]]
for k in ('agent','core','networking','gwt','deployment','wires'):
    v = m[k]
    with open(v['deb'],'rb') as f:
        digest = hashlib.file_digest(f,'sha256').hexdigest()
    assert digest == v['sha256'] == release['components'][k]['deb']['sha256'], k
    assert v['revision'] == release['components'][k]['revision'], k
    print(k, digest)
print('Console image', m['console']['image'])
PY
docker context show
orbctl list
prlctl list -a
docker ps -a
df -h .
```

本发行的中心镜像 ID 为 `sha256:29ed5730a42b1a87100df9e4a4688c63d5c1c51ff5ee2a33c67d3b5c87c27a5e`。本机未保存制品时，先从归档取回六个 deb 和中心镜像，按实际制品路径更新部署清单，保留原摘要与构建提交。为新一轮选择空目录、空闲端口、未占用的网关名和 Docker 项目名。

## 2. 准备第四台网关

在 Parallels 创建具有独立空系统盘、共享网卡的 ARM64 Ubuntu Server VM。启用 OpenSSH，准备可使用 sudo 的专用管理账号。在标准脚本模式下安装 Parallels Tools，开机执行 `prlctl exec <VM> hostname` 验证宿主具备来宾命令通道。Ubuntu 中运行下列基线检查，保存成功输出后正常关机，并在 Parallels 创建关机快照。脚本会把**指定 VM** 恢复到指定关机快照。选择本轮专用 VM，保留其他网关及其磁盘。

```bash
bash vm-baseline.sh              # 在来宾执行 S/vm/vm-baseline.sh 的副本
sudo poweroff
# 返回宿主
prlctl list -a -i "<专用 VM 名>"
prlctl snapshot "<专用 VM 名>" --name before-kura-install
prlctl snapshot-list "<专用 VM 名>" -j
```

确认基线日志有 `BASELINE-CLEAN`，快照条目为 `state=poweroff`。保存 VM UUID、快照 UUID 和 .pvm 路径。本轮旧 Ubuntu 含保留的 Agent 身份，使用了另一块新系统盘安装 Ubuntu。

### Ubuntu Server 只提供 SSH 时

本次从 Ubuntu Server 安装介质创建空系统盘，安装 OpenSSH，给专用账号 gwadmin 配置公钥及免交互 sudo。宿主从 Parallels 的 DHCP 租约按 VM 网卡 MAC 确认 IP，首次连接记下主机密钥，之后使用 StrictHostKeyChecking=yes。客机 hostname、MAC、架构及 /etc/machine-id 均在做关机快照前记录。示例核验命令如下，yofc-live-parallels-ssh 为本机 SSH 配置中的主机别名。

```bash
prlctl list -i yofc-live-parallels
ssh yofc-live-parallels-ssh 'hostname; ip -br link; dpkg --print-architecture'
ssh yofc-live-parallels-ssh 'sudo -n bash -s' < "$S/vm/vm-baseline.sh"
```

在本轮部署脚本的工作副本里，来宾内命令通过 SSH 执行，远端用 sudo -n -- 传递原始命令及参数。磁盘快照、恢复、开机和虚拟机截图均走 prlctl。若需复核本机的确切调用，从工作空间根目录查看 `.management-restart-20261201/four-gateway-20261211-live/fourth.sh`、`runner/e2e-common.sh` 和 `ssh-guest.py`（后两项在同一现场目录下）。从原仓库直接使用下节的一键入口时，以 Parallels Tools 方式准备 VM。

## 3. 设置运行目录并部署

在 Bash 中运行。下列命令适用于**新的、空闲的**混合拓扑。在已部署环境检查状态时直接执行第 6 节的只读核验。

```bash
umask 077
export E2E_ROOT="$WS/.management-restart-20261201/mixed-$(date +%Y%m%d-%H%M%S)"
export COMPOSE_PROJECT="yofc-mixed-$(date +%s)"
export PG_CONTAINER="$COMPOSE_PROJECT-pg"
export GATEWAY_4_KIND=parallels GWT_LOCAL_PORT=18460
export PARALLELS_VM_UUID='{填入专用 VM UUID}'
export PARALLELS_SNAPSHOT='{填入其关机快照 UUID}'
export PARALLELS_VM_HOME='/实际路径/专用虚拟机.pvm'
export PKG_IMAGE=yofc-agent-packager:acceptance-r24-20261201
export ADMIN_USER=admin
read -rs -p '管理中心管理员口令: ' ADMIN_PASSWORD; echo
read -rs -p 'PostgreSQL 口令（建议随机十六进制）: ' PG_PASSWORD; echo
export ADMIN_PASSWORD PG_PASSWORD
cd "$S"
python3 deployment-preflight.py --vm-uuid "$PARALLELS_VM_UUID" \
    --snapshot "$PARALLELS_SNAPSHOT" --vm-home "$PARALLELS_VM_HOME"
set -o pipefail
mkdir -m 700 "$E2E_ROOT"
bash 00-run-all.sh 2>&1 | tee "${E2E_ROOT}.log"
```

脚本固定镜像 ID，检查资源归属，生成签发材料，启动中心并按顺序安装和登记四台网关。完整入口要求现场目录为空，因此日志先放在目录旁。任何一步失败，先读步骤日志和已生成的请求号。对已经提交的初始化或绑定操作，沿原请求核对结果。

## 4. 中心首次初始化

首次访问中心的 setup 页面。安装凭据由中心写入数据卷内的 setup/installation-credential.json。脚本通过本机 Docker 管理通道读取凭据，先调用 pair 取得设置会话，再提交 operations，内容包括对外 HTTPS origin、gRPC 监听地址、数据库连接、租户、管理员和 TLS 材料。管理员能通过正式 HTTPS 登录后再登记网关。签发端保管 CA 私钥，浏览器登记时只需公开证书。

![本轮中心的首次设置页面](images/setup.png)

![本轮完成初始化后显示的中心登录页面](images/login.png)

## 5. 安装网关并建立身份

1. 在每台网关以 root 安装依赖（Java 21、Python 3 及包声明的网络工具）。逐包核对文件 SHA-256、Debian 包名和架构。先装 Agent，再装 Core、Networking、GWT、Deployment、Wires。安装程序逐项回读包版本、JAR 和 Agent 程序字节。先核对恢复服务的 HTTPS 9443，再执行本机初始化。
2. 保留初始化请求号。服务停止时执行 runtime_setup.py 的 initialize、authorize-kura-peer、authorize-enrollment-reader 和 authorize-kura-remote-switch。最后一个操作引用同一初始化 ID。启动 enrollment sockets 和 Agent，再启动 kura.service。两项服务均应为 active。准确参数及 systemd 单元见 [来宾安装脚本](../../e2e-scripts-20261126/vm/vm-install.sh)。
3. 在网关的 HTTPS /admin/auth 登录，按首次登录提示改密。在 Settings → Remote management 填写唯一网关 ID，点击 **Generate key and CSR**，保存请求号并下载公开 CSR。私钥留在此网关。
4. 用本轮客户端 CA 签发 CSR，在中心登记对应 ID 和叶证书。核对登记回执上的 ID 和证书 SHA-256。回到原网关的同一请求，填写上表的中心地址，依次导入客户端叶证书、客户端签发 CA 和中心服务端 CA，点击 **Validate and stage certificates**。
5. 点击 **Read agent status** 和 **Read binding receipt**。确认请求号与指纹后勾选应用，点击 **Apply first identity to agent**。收到 Identity accepted locally 后，再确认远程开关并点 **Enable remote connection**。等待 Connected to management center。

![第一台网关生成本机 CSR](images/csr.png)

![第一台网关收到本机身份绑定回执](images/bound.png)

## 6. 签收、截图与故障定位

在同一运行环境中执行 `bash 06-verify.sh` 可再次核对中心状态（会追加一条核验记录）。只读查看当前网关列表用下列命令。完整入口成功后归档原始 transcript 并运行归档校验。

```bash
cd "$S"
export CONSOLE_ORIGIN=https://localhost:18443
python3 -B e2e-api.py --root "$E2E_ROOT" list
node "$CONSOLE_REPO/docs/manual/v2026.12.1-mixed-gateways/capture-overview.cjs"
cp "${E2E_ROOT}.log" "$E2E_ROOT/transcript.log"   # 仅针对上述完整入口产生的原始日志
python3 -B check-run.py "$E2E_ROOT" --manifest "$GATEWAY_MANIFEST"
```

| 观察结果 | 下一步 |
|---|---|
| 只见中心 healthy，列表为空 | 查逐机安装、CSR、中心登记和本机绑定四项回执。中心初始化单独签收。 |
| 来宾已启动，/admin/auth 返回 404 | 核对 kura.service 的 MainPID 与 GWT 包状态，等待该路径返回 200 后再登录。 |
| 已登记但离线 | 核对原请求的绑定回执、远程开关、来宾到 18444 的路由、证书 SAN 和 CA。 |
| 在线但 kuraAvailable=false | 查本机 Kura、Agent 服务、桥 bundle 与 UDS 授权。 |
| 安装后中断 | 在原 VM 查看 /tmp/e2e/install-网关ID.log、dpkg --audit 和 steps.tsv。核对实际安装版本与请求状态后从缺项续接。 |
| 旧 Agent 报 retained native profile | 保留原磁盘与回执；为全新部署准备干净系统盘，升级现有系统另走该版本维护流程。 |

四台均应有独立安装、登记、绑定和中心观察记录，列表应正好四行，均为 online=True 和 kuraAvailable=True。再用 orbctl list 与 prlctl list -a 对照 VM 身份。原始目录中的数据库口令、安装令牌、会话、GWT 口令和 CA 私钥由现场管理员保管。向其他人员交付本手册和选定的公开回执。

## 7. 运行维护

查看中心状态使用 `docker compose --project-name "$COMPOSE_PROJECT" ps`（在 console 仓库 docker 目录执行），查日志使用 `docker logs "${COMPOSE_PROJECT}-console-1"`。Ubuntu 或 Debian 中用 `systemctl status kura.service kura-management-agent-v2.service` 和 `journalctl -u kura.service -u kura-management-agent-v2.service -b`。重启中心使用 `docker restart "${COMPOSE_PROJECT}-console-1"`，待 healthy 后重新读取列表。停机维护时保留 PostgreSQL 的数据卷、console-data、逐机磁盘、证书和原始请求回执。正常运行只需要中心、数据库、四个网关和业务端口；安装用的文件服务可以在核对进程归属后关闭。

## 8. 本次实装与签收记录

2026-12-11 22:11:52（北京时间）中心终验通过。四台分别完成六包安装、证书登记、绑定与 mTLS 上线。中心容器健康，四台均为 online=True、kuraAvailable=True。随后分别派发只读 kura.inventory.summary，四个任务均返回 inventory。

| 网关 ID | 宿主平台与来宾系统 | GWT 地址 | 本轮 CSR 请求号 | 库存任务 |
|---|---|---|---|---|
| yofc-gw-1 | OrbStack Debian 13 | 192.168.139.17 | 49723a9f-d115-4616-97cc-0000c53cd1ec | SUCCEEDED |
| yofc-gw-2 | OrbStack Debian 13 | 192.168.139.154 | 55c078c1-0dfa-4d8a-8105-40e54edfd403 | SUCCEEDED |
| yofc-gw-3 | OrbStack Debian 13 | 192.168.139.40 | ed87b49d-6fa0-4acf-94dc-b05b89c4b985 | SUCCEEDED |
| yofc-gw-4 | Parallels Ubuntu 26.04.1 | 10.211.55.53 | 743cc609-af24-4326-8399-ae84c65476ad | SUCCEEDED |

![Parallels Ubuntu 客机控制台显示安装完成](images/ubuntu-install.png)

![管理中心显示四台网关均在线且 Kura 已连接](images/four-gateways.png)

**本机访问。** 管理员使用 https://localhost:18443 和账号 admin。随机口令在本机运行目录的 admin-password，权限为 0600。逐机 GWT 改密结果在 root/gw/对应网关/gwt-admin-password。验证中心证书使用 root/pki/server-ca.pem。无需打开安装文件服务。

**现场核对。** Docker 项目名为 yofc-dec11-live，数据库为 yofc-dec11-live-pg。第四台的 Parallels 名称为 yofc-live-parallels，UUID 为 {fb248976-7a99-492a-8d1d-44d374c935cb}，网卡 MAC 为 00:1c:42:08:4a:4d。原 Ubuntu 与中途尝试的链接克隆 yofc-gw-4 均已关机。后者与中心逻辑网关 ID 同名，运维时请按 UUID 选择活动 VM。原 R21 OrbStack 来宾属于另一个现场。

**归档结果。** 本轮先执行空闲资源预检，再分段部署。第一台 OrbStack 在 Core 安装期间发生宿主会话中断，续接时核实其 VM ID、包状态及尚未执行初始化，使用原机完成安装。steps.tsv 有 11 条成功记录。旧 check-run.py 确认中心镜像、六包、四个独立 CSR、绑定和在线状态均一致，因缺少名为 wipe 的成功步骤与总入口横幅而返回 1。分段运行的证据保存在原始日志中。

**现场异常。** Ubuntu 安装过程中一次提示 /etc/NetworkManager/system-connections 当时不存在。终验回查该目录已创建，NetworkManager、Kura 与 Agent 均 active，dpkg --audit 无输出。第一台 OrbStack 的额外完整 bundle 清单读取首次返回 TIMEOUT，复查成功并返回 244 个 bundle。旧截图脚本在 Chrome 退出时遇到 ENOTEMPTY，另一次等待登录超时。本手册附带的 [总览截图脚本](capture-overview.cjs) 使用固定的本轮服务端公钥，逐行等待四台在线并连接 Kura 后保存截图。本轮已执行成功。

本机证据目录为工作空间下的 `.management-restart-20261201/four-gateway-20261211-live/`。其中 final-verify.log 是中心终验，root/RESULT.md 是原始归档器报告，root/gw/各网关/inventory-task.json 记录对应任务 ID。root/logs/parallels-after-restore.json 保存第四台的 UUID 和关机快照核对结果。临时文件服务已关闭。两个已弃用的安装介质中间文件合计减少 6,021,280 KiB，同期宿主可用空间增加 6,021,272 KiB。正在使用的 VM、中心数据卷和原始保留现场均继续保留。
