# R340 · Raw MQTT 栈的失败与恢复：凭据错误、地址不可达都被拒绝且状态可见，修正后重连；broker 中断后不自动重连，需一次 `connect`

父项 #4（原第 1 组“云、Camel 与受限服务生命周期”的失败恢复），关联 #3/#12。承接 [R283](cloud-stack-r283/README.md)（Raw 三成员经产品 REST 建立并连上独立 Mosquitto）。本轮在发行集上用同一个产品入口（`/services/cloudconnection/v1`）走三类失败与恢复。完整父项仍 **6/12**。

## 现场

两个隔离 Debian 13.7 ARM64 系统容器（`yofc-cloud-recovery-r340-20261206`、`…-r340b-20261206`），发行集 Core `a04b2f5` / Networking `729c661` / Agent `b3dc4b7` + 本版 Cloud `6344527`（`fae9ac04…`）[输入清单](evidence/r340-input-pins.tsv)。对端 `eclipse-mosquitto:2`（2.1.2）共享网络命名空间，回环 28385，**口令认证**（`r340user`）[对端配置](evidence/r340-mosquitto.conf) · [对端身份](evidence/r340a-broker-identity.txt)。栈由产品 REST 建立：`cloudEndpoint` → `stackComponentPids` → `configurations`（broker-url、client-id、keep-alive、用户名/口令、重试间隔 3 s）→ `connect` / `isConnected` / `instances` [脚本](evidence/r340b-recovery.sh)。

## 结果

| 场景 | 产品表现 | 对端与日志 | 证据 |
| --- | --- | --- | --- |
| 建栈并连接（正确口令） | `connect` 200，`isConnected {"connected":true}`，实例 `CONNECTED` | Mosquitto：`New client connected … (p4, c1, k31, u'r340user')`、CONNACK (0,0) | [建栈](evidence/r340b-stack-create.log) · [对端](evidence/r340b-broker-after-create.log) |
| **口令错误**（改口令后 disconnect + connect） | `connect` **500** `Connection failed. Error connecting. Please review your configuration.`；`isConnected false`、实例 `DISCONNECTED` | Mosquitto：`Sending CONNACK … (0, 5)`、`disconnected: not authorised` ×2；Kura：`Error during re-connect after configuration update` | [日志](evidence/r340a-creds-bad.log) · [对端](evidence/r340a-broker-after-creds-bad.log) · [Kura 日志](evidence/r340a-kura-log-transport.txt) |
| 口令改回 | `connect` 200 → `CONNECTED` | 对端再见 `u'r340user'` 新连接 | [日志](evidence/r340a-recover-after-bad-creds.log) · [对端](evidence/r340a-broker-after-recover-bad-creds.log) |
| **broker 地址不可达**（`mqtt://127.0.0.1:1/`） | `connect` **500** `Connection failed…`；`isConnected false`、实例 `DISCONNECTED`（另一次同样 500，[首次](evidence/r340a-url-bad-first.log)） | — | [日志](evidence/r340a-url-bad.log) |
| 地址改回（同一次 PUT 恢复 broker-url 与口令） | `connect` 200 → `CONNECTED` | 对端再见 `u'r340user'` | [日志](evidence/r340a-recover-after-bad-creds.log) · [对端](evidence/r340a-broker-after-recover-bad-creds.log) · [早先一次地址修正后的连接](evidence/r340a-url-good.log) |
| **broker 中断**（停掉对端；以 b 轮为准） | `isConnected false`、实例 `DISCONNECTED`；Kura：`Connection Lost` / `connectionLost` | 对端消失 | [b](evidence/r340b-broker-down.log) · [Kura 日志](evidence/r340b-final-state.log) |
| **broker 恢复**（对端重新启动，不调用任何 REST） | 持续 `DISCONNECTED`：对端回来时与之后约 75 秒内 5 次读回全部未连接，**没有自动重连** | 对端起来后没有新连接 | [b-回来时](evidence/r340b-broker-up.log) · [+15 s](evidence/r340b-status-1.log) · [+30 s](evidence/r340b-status-2.log) · [+45 s](evidence/r340b-status-3.log) · [+60 s](evidence/r340b-status-4.log) · [b 对端](evidence/r340b-broker-after-up.log) |
| 中断后调用一次 `connect` | 200 → `CONNECTED` | Mosquitto：新客户端 `r340b-raw-fixture (… u'r340user')` | [日志](evidence/r340b-manual-reconnect.log) · [对端](evidence/r340b-broker-after-manual-reconnect.log) |

## 结论与登记

- 凭据错误、地址不可达两类失败：产品拒绝连接、给出明确消息，状态接口与实例列表一致可见，修正配置后一次 `connect` 即恢复——本组的“失败恢复”对 Raw 栈成立。
- **broker 中断后不自动重连**（传输没有自动重连选项，`connect.auto-on-startup` 只管启动），需要外部再调一次 `connect`（GWT 或 REST）。这是上游 DataService/传输的既有行为，不是本轮引入的回归；登记为产品说明（#4 第 1 组 / #7 远程管理的“受影响管理通道”）：中心或运维脚本需要在 broker 恢复后触发重连。
- 建栈过程中，产品先建出的传输成员在配置之前短暂报 `Invalid configuration … Service will not be able to connect until the configuration is updated`（[b 终态日志](evidence/r340b-final-state.log)），配置落地后消失，属建栈顺序的瞬态。
- 未覆盖：需要真实云账号的栈（外部延期）；Camel 栈的失败恢复未在本轮。

## 现场与说明

- 两个容器与两个对端容器用后删除，保留容器仍是原 8 个（[a](evidence/r340a-docker-inventory.log) · [b](evidence/r340b-docker-inventory.log)）；来宾请求/应答已打包（[a](evidence/r340a-guest-records.tgz) · [b](evidence/r340b-guest-records.tgz)）。
- a 轮也做了一遍“中断 → 恢复”的读回（[对端回来](evidence/r340a-broker-up.log) 起 90 秒 6 次），但那一段之前地址刚被改成不可达的端口、尚未改回，读回的 `DISCONNECTED` 不能归因于中断，**不作为证据**；中断场景只以 b 轮为准。
- a 轮的夹具问题：对端容器首次因口令文件未挂载而立即退出、建栈脚本一处参数错位把 URL 写成了口令（两次 `connect` 500 属夹具，[日志](evidence/r340a-exit-codes.tsv) 之前的 stale 文件未纳入）；修正后按上表重跑。a 轮“中断后手动重连”那一步实际没有执行（记录标签被占用），由 b 轮单独完成。两轮最终退出码全部为 0。
