# 最终一轮结果

- 运行目录：`/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/four-gateway-r397/root-run1`
- 步骤：12 步，12 步 OK，0 步失败；transcript 末尾 有 `ALL STEPS PASSED`
- 管理中心终验：4/4 台 online=True 且 kuraAvailable=True
- 日志扫描：0 行命中错误类模式，40 行命中警告类模式，逐条判断
- 制品核对：四份网关下载回执与安装配对一致
- 六组件核对：四台网关的六组件安装回执与本轮摘要一致
- 中心运行镜像与源码已核对：`sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` @ `fd1f9063b59f96f3baedf08ea8475eaa8f3db881`
- 方案 A 登记核对：四个独立 CSR、证书、绑定回执和在线身份均已核对

## 提供的发行清单

- core：`kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb`  SHA-256 `7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9`  源码 995be9ce0b
- agent：`kura-management-agent_0.1.0~r335.23508ca-1_arm64.deb`  SHA-256 `8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3`  源码 23508cac83
- networking：`networking-r386.deb`  SHA-256 `6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68`  源码 3b40be2921
- gwt：`kura-management-ui_3.0.0+api2~git20261203075433.e03c807-1_all.deb`  SHA-256 `6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176`  源码 e03c807426
- deployment：`deployment-successor.deb`  SHA-256 `38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9`  源码 a893fa5dfc
- wires：`kura-wires_3.0.0+api2~git20261202191014.36b6aff-1_all.deb`  SHA-256 `55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706`  源码 36b6aff110
- 管理中心镜像：`sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e`  源码 fd1f9063b5

## 步骤（steps.tsv 原文）

| 时间 | 结果 | 步骤 | 说明 |
|---|---|---|---|
| 17:52:21 | OK | wipe | 目标资源未占用，Parallels 关机基线已核验 |
| 17:52:21 | OK | ca | 证书体系已生成 |
| 17:52:36 | OK | console | 初始化完成，管理员可登录 consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |
| 17:56:41 | OK | install-yofc-gw-1 | coreSha256=7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 17:56:56 | OK | enroll-yofc-gw-1 | Kura CSR fb531e08-fbe2-44d0-ab25-c2f49c721cbe · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · fb531e08-fbe2-44d0-ab25-c2f49c721cbe · 541273529897627020cc5074faebb09d97f250f3a72fbcb79bf60a109d7322f8 · 870e03129be585030656491f8b8ac6c2be2170622855c533d61d56e6bec4d486 |
| 18:00:48 | OK | install-yofc-gw-2 | coreSha256=7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 18:01:04 | OK | enroll-yofc-gw-2 | Kura CSR e1705a51-59a0-400e-bbfa-91552466a7b4 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · e1705a51-59a0-400e-bbfa-91552466a7b4 · 9c72c62f9b6cd159cd650b50d91b4dc4799cc533372b57a6bd0bdb868094a20b · 17f4cdbaf45e5eac692d636eca1ccb3d62f65cd8aba8fce2f7067063b1a50f76 |
| 18:05:07 | OK | install-yofc-gw-3 | coreSha256=7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 18:05:22 | OK | enroll-yofc-gw-3 | Kura CSR adb68539-fe62-479c-ac41-64ff1c550678 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · adb68539-fe62-479c-ac41-64ff1c550678 · 6cc8a105eb9c8e245fdfbae4d3e10b0fd8925b1737022b8e9d82152d6a0b295f · ab38740125fc42553adb4f9ae737772a3402273ac5b1d193f8ab35f3d8c022e0 |
| 18:07:52 | OK | install-yofc-gw-4 | coreSha256=7e45cb73af34c860af1dd7f339ebe6b5eac6dc9f9458681d5f4729c6ab66a2e9 agentSha256=8018aa2e215f9f3efdbacdb06e9f155fb18959d6e3cd7f8406d921a392cbf3e3 addonSha256=6a984efe62d61ba7ce6c37a19f0aefca62016dbbde360a55026e3baef3a95a68,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 18:08:08 | OK | enroll-yofc-gw-4 | Kura CSR 489c8607-ed19-4cc4-956d-c460353d73a6 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · 489c8607-ed19-4cc4-956d-c460353d73a6 · 7b5cb38adf13aa879d461d3367c1f547d369ec7895324ba990e68b33268ba931 · bc339b690274b7f1791f8026ab79d5fe602185655e123f39d033fb49be0353ce |
| 18:08:09 | OK | verify | 4/4 online + kuraAvailable consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |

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
