# 最终一轮结果

- 运行目录：`/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/four-gateway-r391/root-run5`
- 步骤：12 步，12 步 OK，0 步失败；transcript 末尾 有 `ALL STEPS PASSED`
- 管理中心终验：4/4 台 online=True 且 kuraAvailable=True
- 日志扫描：0 行命中错误类模式，40 行命中警告类模式，逐条判断
- 制品核对：四份网关下载回执与安装配对一致
- 六组件核对：四台网关的六组件安装回执与本轮摘要一致
- 中心运行镜像与源码已核对：`sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` @ `fd1f9063b59f96f3baedf08ea8475eaa8f3db881`
- 方案 A 登记核对：四个独立 CSR、证书、绑定回执和在线身份均已核对

## 提供的发行清单

- core：`kura_6.0.0+api2~git20261207121054.1a23894-1_arm64.deb`  SHA-256 `fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535`  源码 1a23894fa9
- agent：`kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb`  SHA-256 `8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3`  源码 23508cac83
- networking：`networking-r386.deb`  SHA-256 `6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68`  源码 3b40be2921
- gwt：`kura-management-ui_3.0.0+api2~git20261203075433.e03c807-1_all.deb`  SHA-256 `6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176`  源码 e03c807426
- deployment：`deployment-successor.deb`  SHA-256 `38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9`  源码 a893fa5dfc
- wires：`kura-wires_3.0.0+api2~git20261202191014.36b6aff-1_all.deb`  SHA-256 `55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706`  源码 36b6aff110
- 管理中心镜像：`sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e`  源码 fd1f9063b5

## 步骤（steps.tsv 原文）

| 时间 | 结果 | 步骤 | 说明 |
|---|---|---|---|
| 07:18:02 | OK | wipe | 目标资源未占用，Parallels 关机基线已核验 |
| 07:18:02 | OK | ca | 证书体系已生成 |
| 07:18:16 | OK | console | 初始化完成，管理员可登录 consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |
| 07:19:54 | OK | install-yofc-gw-1 | coreSha256=fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 07:20:10 | OK | enroll-yofc-gw-1 | Kura CSR 77642e79-a912-48db-aa87-e95be7bd1b39 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · 77642e79-a912-48db-aa87-e95be7bd1b39 · 26236831764ac070773cb2acd4961aa2ffa4fade21516dabbb73fcfc2610505e · e955da97b1d6eb606891c17c32dcc3717b76a18811b3d13005100312a6c180a9 |
| 07:21:46 | OK | install-yofc-gw-2 | coreSha256=fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 07:22:01 | OK | enroll-yofc-gw-2 | Kura CSR 003f1b75-a7d9-486b-a037-187bf2bf8389 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · 003f1b75-a7d9-486b-a037-187bf2bf8389 · ace13cdc991305b919b218682d25739539e5483f855bd6604e3e9004e5fad465 · e179c918d771b8794fc7cf62ddf02e7dd57d8ee3edc2b9fed35d7d20bf530193 |
| 07:23:41 | OK | install-yofc-gw-3 | coreSha256=fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 07:23:58 | OK | enroll-yofc-gw-3 | Kura CSR f228d336-e92c-470a-924a-d164b5b14a10 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · f228d336-e92c-470a-924a-d164b5b14a10 · 485196a83ff859d0347f47c8ac628f33df95fdefa0005bdcb5faee0be4e2327d · faeb3a8f863eceb41a66d180f522a6970a9a0f22b2192329ce284d68fe353acb |
| 07:25:33 | OK | install-yofc-gw-4 | coreSha256=fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 07:25:50 | OK | enroll-yofc-gw-4 | Kura CSR 9abed98b-9c6b-4de0-b6d7-4aa0a6274f30 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · 9abed98b-9c6b-4de0-b6d7-4aa0a6274f30 · a8a4e121f8d3481060140da0217bbd1e194b72d675aded7ed2d5b65b6bfb7cb0 · 239cabc40698e8cfbc32391564af9ffbfdf78baf2d7fadb999cf0cfccc13bcbc |
| 07:25:51 | OK | verify | 4/4 online + kuraAvailable consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |

## 管理中心终验（verify.txt 原文）

```
yofc-gw-1    online=True  kuraAvailable=True  agent=0.1.0
yofc-gw-2    online=True  kuraAvailable=True  agent=0.1.0
yofc-gw-3    online=True  kuraAvailable=True  agent=0.1.0
yofc-gw-4    online=True  kuraAvailable=True  agent=0.1.0
total=4 online=4 kura_available=4
```

## 日志扫描命中（错误类，逐条判断）

（没有命中）

## 截图

- `01-console-setup-wizard.png`
- `02-console-login.png`
- `gateways-overview.png`
