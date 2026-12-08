# R397 · 候选 Core 的四网关终验（现在就是标签所指制品的终验）

六个包里只有 Core 换成 `995be9ce0b` 的包（`kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb`，SHA-256 `7e45cb73…`），其余五个与中心镜像和 [R391](../../four-gateway-r391/README.md) 相同。**12 步 12 OK、一次 `00-run-all.sh` 跑完、`ALL STEPS PASSED`、没有人工干预（17:52:21 → 18:08:09）；4/4 台 `online=True` 且 `kuraAvailable=True`；日志扫描 0 行错误类命中（20 行警告全是第三方包维护脚本）；四份安装回执与六组件摘要一致；中心镜像配对；四个独立 CSR、证书、绑定回执和在线身份均已核对。** [RESULT](evidence/run/RESULT.md) · [总览截图](evidence/screenshots/gateways-overview.png) · 驱动与环境见 [R391](../../four-gateway-r391/README.md)

| 网关 | 方案 A 登记 |
| --- | --- |
| yofc-gw-1 | CSR `fb531e08…` · [原件](evidence/gateway-enrollment/yofc-gw-1/) |
| yofc-gw-2 | CSR `e1705a51…` · [原件](evidence/gateway-enrollment/yofc-gw-2/) |
| yofc-gw-3 | CSR `adb68539…` · [原件](evidence/gateway-enrollment/yofc-gw-3/) |
| yofc-gw-4 | CSR `489c8607…` · [原件](evidence/gateway-enrollment/yofc-gw-4/) |

这一轮在 [R399](../../release-tag-move-r399/README.md) 移动标签**之前**跑（R384、R385 的做法）；标签移动之后，它就是本版制品的四网关终验。四台来宾与中心资源跑完后删除，R21 不变，宿主容器清单与入场时相同；入档前按口令值扫描，没有命中。核对在本目录上一级的 `verify.py`。
