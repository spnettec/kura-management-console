# R378 · #8“不兼容直接报错”的实证：协议主版本不符的 Agent 被中心以 `PROTOCOL_MISMATCH` 拒绝

用户 2026-12-07 决定（#8）：不需要兼容旧中心，不兼容直接报错。本文件补这一条的实测。不改签收，完整父项仍 **8/12**。

## 做法

- 用四网关终验的同一套脚本（`02-ca.sh`、`03-console.sh`）在隔离的 compose 项目里起**发行标签的中心镜像** `sha256:1263304717f8…`（`yofc-console-arm64:r201-selector-fd1f9063b59f`，与 [manifest](../../../releases/v2026.12.0-yofc/manifest.json) 相同）和一个独立的 PostgreSQL 16，完成首次配置（pair → operations → 管理员登录）。[steps](evidence/steps.tsv) · [镜像配对](evidence/console-release.json)
- 用 E2E 的 client CA 给一张新签的网关叶子证书（`CN=yofc-gw-1`，仅 clientAuth、`CA:FALSE`）签发，经中心的 REST 以 cert-only 方式登记：`bindingGeneration=1`。[登记回执](evidence/gw-registration.json)
- 用中心仓库里新加的一条契约测试（`crates/console/tests/mtls.rs`，`a_hello_with_another_protocol_major_is_refused_as_protocol_mismatch`，`#[ignore]`，只在有隔离中心时跑）以这张证书建立 mTLS gRPC 连接：
  - Hello 的 `protocol_major = 2`：中心回 **`FailedPrecondition` / `PROTOCOL_MISMATCH`**，不发 Welcome；
  - 对照：同一张证书、`protocol_major = 1`：中心接受这条流（之后才是 Welcome 与心跳）。
- [测试输出](evidence/probe-test.log)：1 passed。

## 结论与观察

- **中心侧**：“不兼容直接报错”成立——主版本不符在握手的第一个帧就被拒绝，错误码固定、可诊断（`crates/console/src/grpc.rs`：`hello.protocol_major != PROTOCOL_MAJOR → Status::failed_precondition("PROTOCOL_MISMATCH")`）。
- **Agent 侧（代码核对，未实测）**：Agent 固定发 `protocol_major: 1`（`src/transport.rs`），连接被拒时记 `control disconnected; reconnect scheduled` 并按退避重连，不会到 `control connected`；没有用改过主版本的 Agent 做实机。
- **可诊断性的一条观察**：中心容器默认日志级别下，这次拒绝**没有留下任何日志行**（`docker logs` 全程为空，[记录](evidence/center-log-tail.txt)）。现场只能从 Agent 一侧看到 `PROTOCOL_MISMATCH`。
- 没有改任何产品代码；新增的只是一个测试。中心与 PostgreSQL 容器、卷、网络用后删除；测试 CA 的私钥与管理员会话留在工作区现场（`.management-restart-20261201/protocol-mismatch-r378/`，不入库）。
