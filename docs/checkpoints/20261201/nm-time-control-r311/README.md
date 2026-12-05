# R311 · 对照二：Kura 先空跑约 6 分钟再接夹具，R309 链仍通过——“运行时长”排除，剩余差异指向中心登记

父项 #6（受托接管）。承接 R309/R310。E2E 安装脚本与 `vm-install.sh` 实质相同（diff 只差一行 `initialization.id` 路径），所以“安装路径”不是差异；E2E 网关与 R309 的其余不同是 Kura 在夹具/网络配置之前带空配置运行了很久并完成了中心登记（`05-gateway-enroll`）。本轮新建 `yofc-nm-time-r311-20261206`，按 R309 链首装后**先让 Kura 空跑 00:35→00:41（约 6 分钟，快照 1 份、无登记）**，再跑 companion-install → lan-fixture → … → commission。**结果仍通过**：评审 `UNMANAGED` → PREPARED → FENCED → nativeApply APPLIED（163/120）→ initialize COMMITTED（`086c1e0b…`）。完整父项仍 **5/12**。

## 对照表（发行集、同 SHA-256 的包）

| 现场 | Kura 空跑 | 中心登记/绑定 | 评审 |
| --- | --- | --- | --- |
| R309 | 无 | 无 | 通过 |
| R311 | 约 6 分钟 | 无 | **通过** [日志](evidence/commission.log) |
| gw-1/2/3/4、R277b | 数小时～一天 | 已登记（remote bound） | `UNSUPPORTED`（远程开关关闭后仍 `UNSUPPORTED`，R310） |

剩余差异：中心登记（`05-gateway-enroll`：Kura CSR → 中心签发 → 导入客户端证书 → `Identity accepted locally`）及其后的绑定材料；以及 E2E 网关上 Kura 曾带空配置运行并经中心写入配置/快照。远程开关本身已排除（R310），但登记后的**身份材料**（kura-peer、enrollment、客户端证书）未变。

## 下一步（决定性对照）

在 R311 同款全新 VM 上：先做一次评审（应通过），再启动中心（`yofc-r300` compose）对它执行 `05-gateway-enroll`，然后复评——若翻转为 `UNSUPPORTED`，即登记为产品缺口“完成中心登记的网关无法被受托接管”；若不变，再逐项核对 E2E 的 `06-verify` 写入与快照。

## 现场

`yofc-nm-time-r311-20261206` 停放于接管中间态：operation `086c1e0b…` FENCED、initialize COMMITTED、**未 handover、无 lease**，两个 owner 标记已写入；再开机需 `relink-boot.sh` + `resolver-fixture.sh`，继续则从 handover 起。R21 仍唯一运行 VM。
