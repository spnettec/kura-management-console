# R312 · 决定性对照：完成中心登记（方案 A，remote enabled/bound/CONNECTED）后评审仍通过——登记排除

父项 #6（受托接管）。承接 R311（差异指向中心登记）。本轮在全新 VM（临时命名 `yofc-gw-4`，原停放的 `yofc-gw-4` 改名 `yofc-gw-4-r310`，`yofc-gw-3` 改名 `yofc-gw-3-r308`，均为保留现场的改名）上：R297 链首装 + 前置（observer、`/etc/kura-startup`、writer root）→ **评审通过** → 启动全新中心（compose `yofc-r312`、`yofc-r312-pg`，E2E_ROOT `four-gateway-r300/root-run3`：复制 R300 的 pki/manifest，去掉旧登记产物）→ 执行 E2E `05-gateway-enroll.sh`（`Identity accepted locally`，`remote.status` = enabled/bound/**CONNECTED**）→ **复评仍通过**。**结论：中心登记不是受托接管评审被拒的原因。** 完整父项仍 **5/12**。

| 时点 | `review` | 证据 |
| --- | --- | --- |
| 首装 + 前置后、登记前 | result（`UNMANAGED`） | [日志](evidence/review-before-enroll.log) |
| 中心 `yofc-r312` 初始化（admin 登录 ok） | — | [日志](evidence/console2.log) |
| `05-gateway-enroll`：Kura CSR `6c9cbfef…` → 中心签发 → 导入 → Identity accepted locally | — | [日志](evidence/enroll8.log) |
| 登记后（remote enabled/bound/CONNECTED） | **result（`UNMANAGED`）** | [日志](evidence/review-after-enroll.log) |

## 与被拒现场的剩余差异

R312（通过）与 gw-1/2/3/4、R277b（被拒）现在只剩**前置的先后顺序**：被拒现场都是 Kura 带着网络配置（及登记）运行之后，才由我的脚本事后补 `/etc/kura-startup` 参数、观察包与 writer root 供给；通过的现场都是 observer → lan-fixture → 网络配置 → writer root → 评审。最可疑的是 **writer root 在网络配置之前 provision**（`system-change.lock`/基线早于配置）。R313 尝试做该顺序对照时误先跑了标准链（已停放，未得到结论）。

## 登记过程中修正的夹具问题（均已处理）

- `vm-gwt-endpoint.sh` 需要到宿主的默认路由：R297 的 lan-fixture 设 `no-auto-default=*`，eth0 无地址 → 为 eth0 建独立 `e2e-uplink` profile。
- GWT 口令不是 `admin`：`session.sh before` 已把首登口令改为 `/srv/<scene>/fixture-password`，需 `GWT_ADMIN_PASSWORD_FILE`。
- `enroll-gwt.mjs` 登录后等待 `Settings`/`newPassword` 仅 25 s → 本地副本改为 180 s 并在失败时截图、打印页面文本（未改仓库文件）。
- 中心 409：R300 的 PostgreSQL 已登记 `yofc-gw-4` → 用新 compose 项目与新 PG；`03-console.sh` 的占用预检因停放的 `yofc-gw-1..3` 拒绝 → 本地副本跳过预检；`pki/` 与 `gw/` 下的旧产物按 noclobber 挪开（原件保留在 `root-run2`）。

## 现场

- 新 VM `yofc-gw-4`（R312，已登记到中心 `yofc-r312`，评审通过，接管未开始）已停放；`yofc-r313`（标准顺序，误跑）已停放；中心 `yofc-r312-*` 容器已停；R21 仍唯一运行 VM。改名：`yofc-gw-4-r310`（原 R300 gw-4/R310 现场）、`yofc-gw-3-r308`（原 gw-3，Agent 启动被拒）。
