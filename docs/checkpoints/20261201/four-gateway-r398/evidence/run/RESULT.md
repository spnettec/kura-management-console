# 最终一轮结果

- 运行目录：`/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/four-gateway-r398/root-run1`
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
| 18:24:45 | OK | wipe | 目标资源未占用，Parallels 关机基线已核验 |
| 18:24:45 | OK | ca | 证书体系已生成 |
| 18:24:59 | OK | console | 初始化完成，管理员可登录 consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |
| 18:28:14 | OK | install-yofc-gw-1 | coreSha256=fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 18:28:34 | OK | enroll-yofc-gw-1 | Kura CSR b3c0f004-f6c5-418a-9b42-339ca94bde0b · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · b3c0f004-f6c5-418a-9b42-339ca94bde0b · f6855a76f0244176d33201ba14d5c4358c671e878638c280c36fa8663bd881d8 · 74ecd6ec66a64d1af87934d91a35580a64bc0cdfd4059476fcbbffd19a530b20 |
| 18:31:11 | OK | install-yofc-gw-2 | coreSha256=fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 18:31:27 | OK | enroll-yofc-gw-2 | Kura CSR 4ed0906d-8d08-478b-8a75-0f8cf878963b · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · 4ed0906d-8d08-478b-8a75-0f8cf878963b · 8b0878bcb084b12da3f747b98bc840da057280186dabb4a6bdee6c5e41937f76 · f67104905f19ff1fcc8f154383605b27f3ff9b4e22207981597cc01a08c4a874 |
| 18:34:49 | OK | install-yofc-gw-3 | coreSha256=fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 18:35:06 | OK | enroll-yofc-gw-3 | Kura CSR c074fc26-bb27-49b1-a8b6-821edb7b7085 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · c074fc26-bb27-49b1-a8b6-821edb7b7085 · 60fb7723ed548c81cdf7f046888fe572465f9dde65e162da7f9ea2c591b20907 · d6e488a91070790269a180e676f41674a641cd406cce88ed10f74103d4b64709 |
| 18:36:55 | OK | install-yofc-gw-4 | coreSha256=fcf4e2fc96c678d4d614e87bd3e4f63e06d2bd450ce34a0df1aac02bf0417535 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 18:37:13 | OK | enroll-yofc-gw-4 | Kura CSR f7edb4bc-a301-406b-98f9-e52b902c4578 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · f7edb4bc-a301-406b-98f9-e52b902c4578 · 40e86d801b124a30ba634e113257f00eaad179c37acf6a7e25dc05299c469af0 · 1b2b122278073aab21390565683e662556b72177ee3ca1bd3cfefe2a377fb3e7 |
| 18:37:14 | OK | verify | 4/4 online + kuraAvailable consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |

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
