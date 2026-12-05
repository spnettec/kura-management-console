# 最终一轮结果

- 运行目录：`/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/four-gateway-r294/root-run4`
- 步骤：12 步，12 步 OK，0 步失败；transcript 末尾 没有 `ALL STEPS PASSED`
- 管理中心终验：4/4 台 online=True 且 kuraAvailable=True
- 日志扫描：1 行命中错误类模式，20 行命中警告类模式，逐条判断
- 制品核对：四份网关下载回执与安装配对一致
- 六组件核对：四台网关的六组件安装回执与本轮摘要一致
- 中心运行镜像与源码已核对：`sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e` @ `fd1f9063b59f96f3baedf08ea8475eaa8f3db881`
- 方案 A 登记核对：四个独立 CSR、证书、绑定回执和在线身份均已核对

## 提供的发行清单

- core：`kura_6.0.0+api2~git20261205025458.a04b2f5-1_arm64.deb`  SHA-256 `563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa`  源码 a04b2f533a
- agent：`kura-management-agent_0.1.0~r289.017f799-1_arm64.deb`  SHA-256 `8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a`  源码 017f79922f
- networking：`networking-r275.deb`  SHA-256 `dc1b022a9b82be2b804199dfbf4c0a0f3bc9bb366c89ed9e30df9741256bd4b8`  源码 9ef768b4d9
- gwt：`kura-management-ui_3.0.0+api2~git20261203075433.e03c807-1_all.deb`  SHA-256 `6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176`  源码 e03c807426
- deployment：`deployment-successor.deb`  SHA-256 `38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9`  源码 a893fa5dfc
- wires：`kura-wires_3.0.0+api2~git20261202191014.36b6aff-1_all.deb`  SHA-256 `55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706`  源码 36b6aff110
- 管理中心镜像：`sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e`  源码 fd1f9063b5

## 步骤（steps.tsv 原文）

| 时间 | 结果 | 步骤 | 说明 |
|---|---|---|---|
| 16:10:59 | OK | wipe | 目标资源未占用，Parallels 关机基线已核验 |
| 16:10:59 | OK | ca | 证书体系已生成 |
| 16:11:14 | OK | console | 初始化完成，管理员可登录 consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |
| 16:13:13 | OK | install-yofc-gw-1 | coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agentSha256=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a addonSha256=dc1b022a9b82be2b804199dfbf4c0a0f3bc9bb366c89ed9e30df9741256bd4b8,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 16:18:26 | OK | enroll-yofc-gw-1 | Kura CSR 90d674a9-4c26-4cb0-8358-2614d35710b9 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · 90d674a9-4c26-4cb0-8358-2614d35710b9 · 9423241f2a21b641d08ab4186713f48c3265d5de25c8ce39662818b373d2fee1 · d96da50f59e5e1f3faa62050073f26c9b0fe0159bc011504d0e8e95a7ec09857 |
| 16:20:18 | OK | install-yofc-gw-2 | coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agentSha256=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a addonSha256=dc1b022a9b82be2b804199dfbf4c0a0f3bc9bb366c89ed9e30df9741256bd4b8,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 16:30:25 | OK | install-yofc-gw-3 | coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agentSha256=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a addonSha256=dc1b022a9b82be2b804199dfbf4c0a0f3bc9bb366c89ed9e30df9741256bd4b8,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 16:31:24 | OK | enroll-yofc-gw-2 | Kura CSR 610ecec9-c998-446d-b5e1-45822fde2419 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · 610ecec9-c998-446d-b5e1-45822fde2419 · ad63027f7faf0a2255a8fad6c0fe56411334317b570867ad19712295bcfe64d9 · c28a8fec815fa24c679dc207adf1708b70270545584358cbaee16c8d7b926ce6 |
| 16:31:32 | OK | enroll-yofc-gw-3 | Kura CSR ebbcb9c0-e48f-4b66-8311-4b1c551370f9 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · ebbcb9c0-e48f-4b66-8311-4b1c551370f9 · d39dfa0a0f33e3ad10898e058fffb16a0cb8a89d64d4c87a1558c849b7a0ac97 · 445335f5c856c4f55c47b55000930613a4956896e71e96934882c9b9b05b645d |
| 16:57:24 | OK | install-yofc-gw-4 | coreSha256=563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa agentSha256=8810f8721669bab6e3703280d4a7ddc199a170aedaa3de8457d558ecde46350a addonSha256=dc1b022a9b82be2b804199dfbf4c0a0f3bc9bb366c89ed9e30df9741256bd4b8,6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176,38a8dc7f073f29a845ce2647e25804be38d9a19feb6ccaf9c671be44a6171ff9,55bf27ddc9e02ab323266b13783078ec10b0ff8d5093f7e8216ee232e8c6b706 active active  |
| 17:01:07 | OK | enroll-yofc-gw-4 | Kura CSR edd020c9-cba5-4fe3-bbf5-bd1df3cc28a2 · Identity accepted locally (request / staged material SHA256 / client certificate SHA256) · edd020c9-cba5-4fe3-bbf5-bd1df3cc28a2 · c9714c68d770ad9752b138399398aa988501f5ba1b150546ea05f6d62020282e · 5d6823fbfd7ce7f65a0ec8a6f0580e0244ec6b227d46ef3cb0696c4d2bb122fb |
| 17:01:14 | OK | verify | 4/4 online + kuraAvailable consoleImage=sha256:1263304717f839d1c402990bc950ca9774fa90820117e81c587b1c3456ca1c1e |

## 管理中心终验（verify.txt 原文）

```
yofc-gw-1    online=True  kuraAvailable=True  agent=0.1.0
yofc-gw-2    online=True  kuraAvailable=True  agent=0.1.0
yofc-gw-3    online=True  kuraAvailable=True  agent=0.1.0
yofc-gw-4    online=True  kuraAvailable=True  agent=0.1.0
total=4 online=4 kura_available=4
```

## 日志扫描命中（错误类，逐条判断）

```
logs/baseline-yofc-gw-4.log:7: E2E-EXIT 1
```

## 截图

- `01-console-setup-wizard.png`
- `02-console-login.png`
