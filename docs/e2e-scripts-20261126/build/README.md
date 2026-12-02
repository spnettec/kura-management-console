# 构建与证据脚本

历史重编和 Agent 证据脚本按“工作目录”的布局书写（路径相对脚本自身的位置），不是放在本目录就能运行。
工作目录需要与下面两个历史目录同级，并照这样摆放：

```
<父目录>/
  configuration-capability-20261120/linux-agent-cargo/          cargo 缓存（挂进容器作 CARGO_HOME）
  core-networking-agent-peer-20261120/rust/protocol-target/package/yofc-management-protocol-0.1.0.crate
  <工作目录>/
    rebuild-all.sh          创建 rebuild.XXXXXXXX → Core deb → agent deb → 管理中心镜像 → release-manifest.json
    source-revisions.txt    每行 "<仓库> <提交> tree=<树>"：kura、kura-management-agent、kura-management-console
    agent/build-agent.py    agent deb：stage → test → build → package
    agent/collect-evidence.py   ETXTBSY 缺陷的修复前/后对照实验，日志留档在 agent/evidence/
```

每次重编创建独立的 `rebuild.XXXXXXXX/`，其中保存日志、Agent 输出和 release-manifest.json。沿用现有工作目录中的 source-revisions.txt，重编时调用 console 仓内的当前构建驱动。同一工作目录的多轮重编共享 `arm64-cargo-target`；可用 `YOFC_ARM64_AGENT_TARGET` 指定已核对的 ARM64 目标缓存。构建驱动持有排他锁至 Debian 打包结束。历史运行的 PKI、共享目录、worktree、缓存及发行包各自保留。

单独构建中心时可从仓库内执行 `bash docs/e2e-scripts-20261126/build/build-console.sh "$PWD" "$(git rev-parse HEAD)" /绝对路径/新镜像目录`。构建输入取自指定提交的 Git 归档，输出本地 ARM64 镜像 ID，并校验源码标签。将这两项写入部署清单的 `console.image` 与 `console.revision`。
