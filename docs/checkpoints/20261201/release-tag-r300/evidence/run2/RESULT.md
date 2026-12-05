# 最终一轮结果

- 运行目录：`/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/four-gateway-r300/root-run2`
- 步骤：12 步，12 步 OK，0 步失败；transcript 末尾 没有 `ALL STEPS PASSED`
- 管理中心终验：4/4 台 online=True 且 kuraAvailable=True
- 日志扫描：0 行命中错误类模式，20 行命中警告类模式，逐条判断
- 制品核对：四份网关下载回执与安装配对一致
- 六组件核对：四台网关的六组件安装回执与本轮摘要一致
- 中心运行镜像与源码已核对：`sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` @ `fd1f9063b59f96f3baedf08ea8475eaa8f3db881`
- 方案 A 登记核对：四个独立 CSR、证书、绑定回执和在线身份均已核对

## 提供的发行清单

- core：`kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb`  SHA-256 `563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa`  源码 a04b2f533a
- agent：`kura-management-agent_0.1.0~r289.017f799-1_arm64.deb`  SHA-256 `8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a`  源码 017f79922f
- networking：`networking-r297.deb`  SHA-256 `ba1e18b5dd10c285d8e8c91ef7ae38e5a8ef573be08960342af787b862ff36d3`  源码 729c66146d
- gwt：`kura-management-ui_3.0.0+api2~git20261203075433.e03c807-1_all.deb`  SHA-256 `6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176`  源码 e03c807426
- deployment：`deployment-successor.deb`  SHA-256 `38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9`  源码 a893fa5dfc
- wires：`kura-wires_3.0.0+api2~git20261202191014.36b6aff-1_all.deb`  SHA-256 `55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706`  源码 36b6aff110
- 管理中心镜像：`sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e`  源码 fd1f9063b5

## 步骤（steps.tsv 原文）

| 时间 | 结果 | 步骤 | 说明 |
|---|---|---|---|
| 19:19:11 | OK | wipe | 目标资源未占用，Parallels 关机基线已核验 |
| 19:19:12 | OK | ca | 证书体系已生成 |
| 19:19:26 | OK | console | 初始化完成，管理员可登录 consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |
| 19:21:42 | OK | install-yofc-gw-1 | coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agentSha256=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a addonSha256=ba1e18b5dd10c285d8e8c91ef7ae38e5a8ef573be08960342af787b862ff36d3,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 19:25:06 | OK | enroll-yofc-gw-1 | Kura CSR f6de87ca-2256-44f1-b72a-28f2b7a3c925 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · f6de87ca-2256-44f1-b72a-28f2b7a3c925 · 10c03700670ed5099f32393e6908d567d88daa87de98d700df5c230b2318f000 · 69fd53e98f0372fc1b7195945f328e29abae95e9b9b323ec93f5f2973bafb186 |
| 19:35:32 | OK | install-yofc-gw-2 | coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agentSha256=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a addonSha256=ba1e18b5dd10c285d8e8c91ef7ae38e5a8ef573be08960342af787b862ff36d3,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 19:36:42 | OK | enroll-yofc-gw-2 | Kura CSR a8a5740b-865b-446e-b810-d18b646ace21 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · a8a5740b-865b-446e-b810-d18b646ace21 · 56798cb3ce34cc97dc2e15c3a530afe19ea2138b0597972aad348544634fb099 · d7eb62ab2a4a2af69055436680b50e3efc6c69a8c6e62a5c6d8afe29ef98b010 |
| 19:38:36 | OK | install-yofc-gw-3 | coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agentSha256=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a addonSha256=ba1e18b5dd10c285d8e8c91ef7ae38e5a8ef573be08960342af787b862ff36d3,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 19:39:46 | OK | enroll-yofc-gw-3 | Kura CSR 235a3111-1234-461a-b020-1a52d0c63fbe · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · 235a3111-1234-461a-b020-1a52d0c63fbe · 2fc5880eb3c9cbcec59c29274deddbf63c1dfb18c0a8e575fc39fa9ccff2e70e · c3de76119a81a4a8ec9829d48521acbb087c506ea6a040cf49dd3bab32a63179 |
| 19:41:44 | OK | install-yofc-gw-4 | coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agentSha256=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a addonSha256=ba1e18b5dd10c285d8e8c91ef7ae38e5a8ef573be08960342af787b862ff36d3,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 19:42:54 | OK | enroll-yofc-gw-4 | Kura CSR a1898e7c-63b9-444f-9747-964ca6857254 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · a1898e7c-63b9-444f-9747-964ca6857254 · beeace87c13091ca471f94ba916b9bf7b686f43bc8b8e1a5fd08495331e6b824 · ada029df4062fdda2293d6c71eb10c4002210e153021633279de8422d5ac55e6 |
| 19:42:55 | OK | verify | 4/4 online + kuraAvailable consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |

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
