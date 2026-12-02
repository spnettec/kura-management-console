# 管理协议 crate 发行

中心和 Agent 使用同一个 `yofc-management-protocol`。发行记录使用中心 Git 提交、Cargo 包版本和归档 SHA-256 将两者配对。Cargo 包版本 `0.1.0` 与 Protobuf 线上主版本 `1` 各自独立。中心旧 Debian 包的维护协议也有自己的版本。

## 生成和核验归档

在中心 Git 仓指定已经审阅的完整提交，准备已登记的 Rust 工具链和由 `Cargo.lock` 指定的依赖缓存。发行命令从本机 Git 创建独立检出，使用 `cargo package --frozen` 并保留 Cargo 的归档编译校验。命令检查归档的 Git 元数据、成员及每个协议源文件的字节，写出 `.crate`、`SHA256SUMS` 和 `protocol-release.json`。在新目录生成发行结果。 [Cargo package](https://doc.rust-lang.org/cargo/commands/cargo-package.html)

```sh
python3 -B packaging/build.py protocol-release \
  --revision FULL_CONSOLE_COMMIT --destination /new/release/protocol
cd /new/release/protocol
shasum -a 256 -c SHA256SUMS
```

留存 Git 对象、归档和同行评审的 `protocol-release.json`。归档进入选定的 Cargo 仓库后，独立消费方应核对 Cargo 解析结果中的仓库来源、版本和校验和。Cargo 的仓库索引在 `cksum` 中记录 `.crate` 的 SHA-256。同一个仓库的同一个版本只对应一份归档。 [Cargo registry index](https://doc.rust-lang.org/cargo/reference/registry-index.html)

## Agent 正式配对

从登记的 Agent 提交运行以下命令。暂存检查发行记录、归档和归档内的中心 Git 提交，将依赖路径固定到归档 SHA-256，并在 Agent 源码记录中保留 `consoleRevision`。随后在目标 Linux 架构使用这个自包含暂存目录构建，并按已登记 runtime profile 打 Debian 包。

```sh
python3.12 -B packaging/build.py source \
  --protocol /new/release/protocol/yofc-management-protocol-0.1.0.crate \
  --protocol-release /new/release/protocol/protocol-release.json \
  --destination /new/release/agent-source
cd /new/release/agent-source
cargo build --release --locked --offline
```

配对验收前核对 Agent 暂存记录、Debian 包中的源码清单和已安装 ELF 摘要。用独立 PostgreSQL 及真实 mTLS 流验证登记、心跳和实际任务返还。外部仓库发布需要由发行人员在正式门禁核定后执行。

R174 已逐文件核对两版中心所用协议源流，并实证同一网关和数据库在中心先换、Agent 再换时的三组版本组合。协议文件相同的候选继续引用已登记归档和原发行提交。两部件运行制品各自保留实际 Git 与 SHA-256。[R174 联合换版](checkpoints/20261201/protocol-lineage-r174/README.md)
