# R190 · 实装交接凭据满额与元数据归档

父项 #7，关联 #1、#12。测试针对 32 份固定交接凭据的活动配额，关闭授权与归档释放配额使用不同的正式步骤。两轮独立 Debian 13.7 ARM64 systemd 场景没有宿主挂载或外网，R21 仍是唯一运行中的测试 VM。

## 正式输入

用同一提交基线的七个 Debian 包。Core 为 `c9f65134ed33331de984ccedeb85c6e77539c398`，Agent 为 `30d02f5`，GWT 为 `8b28a4b4327cb65e21cb6e305e704ee4dbf89841`，GWT SHA-256 为 `bf76fb3c772d5db8767ff7e59a45bbc0b61a260e94ce74f799cce085acb059f7`。其它正式包摘要和来源按原输入清单读取。第二个场景完整容器 ID 为 `55cae5919ce2ad4fcd81069901b24156631415fecc2b6178d49b3a17864bdead`，Root `246:12555351`。先安装 Agent 后安装 Core，Agent 正式授权 READY 后进入 GWT。[现场](scene.log) · [七包与依赖](package-inputs.tsv)

第一个场景初次安装因测试镜像导入的 machine-id 继承宿主 UID 而被 Deployment 拒绝。核对原身份字节后只校正文件所有权，沿原安装步骤继续。第一份授权后，自动化对独立 HTTPS 选择了不被允许的域名，未派发撤销。用原凭据从允许的本机 authority 查询并正式撤销成功。新浏览器试图另建准备时，原准备仍开放，Root 保持只记录原成功准备及原验证。该场景保留其原记录并已正常停机。第二个场景来自独立新 Root，重新生成了自己的测试身份、备份和原号。第一次重发准备后的验收脚本在客户端异步写入未结束前读取编号，断言退出。查明没有后续发放后，采用实际保存的浏览器状态和原已撤销凭据继续。[两次尝试和停放](first-attempts.txt)

## 正式界面结果

1. 同一份准备和验证上，GWT 签发 32 份独立授权。通过独立 HTTPS 逐号撤销，并检查发布和启动均未记录。第 33 份的 Root 原号查询显示未生成授权、发布或启动回执。实装的 Root 准入计算对同一输入返回 `CAPACITY`。GWT 显示结果不确定，留下绑定原 namespace 的本地发送意图。Root 无该 ID 对应的预留，公开关闭入口需要可核定的 Root 预留，保留该原号待核。[浏览器结果](browser-fill-resume.json) · [满额计算](native-full-projection.json) · [原号回执](rejected-original-root-read.json) · [界面截图](capacity-refused.png)
2. 正式独立 HTTPS 归档原撤销号 `04a86687-8dc8-462c-b531-f659555ac523`，归档号为 `6050b10e-066f-4056-90a0-6144295ecd44`。活动配额由 32 降为 31。32 份原授权及原撤销文件的摘要和文件身份一致。GWT 管理员通过正式界面确认同一份 Root 归档证明，第一次未生成本地标记，核对后从新会话完成确认。GWT 标记保留原撤销号、归档号及禁止续接。独立 HTTPS 新会话只读检出原撤销和同一归档证明。[原证明](root-archive-reference.json) · [GWT 标记](gwt-adopted-marker.json) · [原号回读](browser-cold-read.json) · [界面截图](same-root-original-archive.png)
3. Root 归档后和 GWT 确认证明后各验证一次补位，两个新号都没有生成 GWT 授权意图、Root 预留或授权回执，客户端凭据读取均保持禁用。Root 仍有 31 个活动项和 32 份物理回执。两次补位的具体拒绝原因尚待定位。安装后 273 件载荷与七包逐件相符。现场 Root、boot、Main、写租约、源凭据和 Agent invocation 保持。[原号核对](original-sender-read.json) · [最终状态](native-after-reissue-attempt.json) · [已安装载荷](installed-payload.tsv) · [退出码](exit-codes.tsv)

R190 的补位和跨重启归档读回尚待核。签发和撤销间隔随历史增加，从第 3 份附近 8.5 秒增至第 31 份附近 42.3 秒，包含浏览器及两端流程耗时。先复用现有满额与归档场景，在当前保留 Root 上针对具名原号核对发放阻断点，修复后只增补容量边界需要的操作。源、私有会话和未决原号现场保留。第一处容器已停，第二处容器保留原 boot，R21 继续独占测试 VM 名额。本轮清理删除 0 项，目录因清理减少 0 KiB。保留样本期间宿主可用空间由 143794336 KiB 变为 143780476 KiB。[时序](observed-issue-intervals.tsv)

## #7 原条件冷核

八组既有归档共 285 个 SHA-256 条目全部通过。历史 CSR 继续采用 Debian R97 和 Ubuntu R163 的正式界面原号。首次 TLS 的 R55 原件支持现行同 Root 只读，早于 R55 的对应原现场缺口仍独立保留。R56 支持发布前暂存续接和已发布半凭据拒绝。中心地址、正式本机或具名实例维护及 Docker 原号核定分别沿 R172、R183、R188 和 R189 回执核证。[旧原件校验](parent7-cold-evidence.tsv) · [父项台账](../current-parent-audit.md)
