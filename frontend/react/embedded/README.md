# 同一套 React 代码的两个入口

[设计依据](../../../docs/react-embedded-console-design-20261219.md) · 本机部署及实测手册位于相邻仓库 `kura-management-ui/docs/react-console-20261220/`。

| 层次 | 中心 | 本机 |
| --- | --- | --- |
| 入口 | `src/main.tsx`，HTTP API 和中心会话，路由包含网关 ID | `embedded/index.html` 和 `embedded/main.tsx`，网关同源 HTTPS 或快照允许的 HTTP，使用 `/console/#/configuration` 等深链接 |
| 业务能力 | 中心身份、网关状态和已协商的 Agent 能力 | `embedded/api.ts` 访问 Kura 会话及服务，结合身份和 `local/v1/features` 决定菜单 |
| 配置 | `src/features/configuration/centerReader.ts` 提交任务并查询同一任务 | `embedded/localReader.ts` 查询当前配置或指定历史版本，修改时校验预期修订 |
| 快照 | `src/features/snapshots/centerSnapshots.ts` | `embedded/Snapshots.tsx`，含历史组件查询和文件交换 |
| 工作区 | `WorkspaceEditor.tsx` 通过任务执行变更，通过专用读接口获取活动流、采样和导出分页 | `embedded/api.ts` 直连本机工作区和资产服务 |
| 专有操作 | 注册、监控、服务日志、系统包、Agent 与审计 | 旧版批量文件交换、网关身份、独立密钥服务和已安装的业务模块 |

共用 `Drivers`、`Wires`、`FileExchange`、`WriteButton`、`src/features/gateways/GatewayWorkspace.tsx`、设备概况、OSGi 和部署包清单、组件列表、配置详情和编辑器、快照列表以及中英文文案。调用方负责过滤可见功能、绑定目标、创建读写接口、处理路由和清除过期会话。工具页只接受该入口已经绑定的操作。前端菜单不能替代服务端授权。

## 组件与设备

网关管理员从 `/console/#/services` 选择服务。按名称、实例 PID 或工厂过滤，属性行的“修改”只选中该字段。“修改配置”仍支持批量编辑。布尔值和枚举在标签下选择。普通配置浏览和历史快照的 PID 输入框只用于筛选，按方向键和回车选择，Esc 收起。

本机 `/console/#/inventory` 根据可用事件增量刷新清单。中心通过已配对网关的任务刷新。两个入口共用组件，授权与请求仍由各自的适配器负责。详见[按操作对照 Web2 及中心权限](../../../docs/react-console-parity-20261227.md)。

## 本机登录

推荐使用 HTTPS。普通登录页在密码按钮下方列出 REST 返回的客户端证书端口。点击链接会切换到同一主机的 HTTPS 地址，保留页面路由。浏览器完成客户端证书握手后，点击“使用客户端证书登录”建立本机会话，证书私钥由浏览器管理。

启用 HTTP 监听即可打开页面。页面先匿名读取 `/services/session/v1/authenticationInfo`，仅在 Core 明确返回 `X-Kura-HTTP-Session: allowed` 后尝试恢复会话。提交密码前会复查许可。HTTP 密码登录需要 `RestService.allowed.ports` 明确列出当前端口，同时启用会话及密码认证。此时密码与管理请求为明文，主密钥操作仍需 HTTPS。

## 本机的实例和文件操作

`InstanceControls.tsx` 按当前工厂和服务提供创建、删除、上图和移出。`LegacyFiles.tsx` 处理快照的 PID 选择、Web2 XML / JSON 和旧 CSV。`ChangeReview.tsx` 负责预览、确认和按原 ID 查询结果。组件名、权限和可写范围由网关决定，浏览器不重试写请求。批量导入需要新的 Core 快照服务。保留带版本的单组件、通道和布局编辑路径。运行说明见同一工作空间 `kura-management-ui/docs/react-console-20261220/migration.md`。

## 本机运维页面

- `maintenance/Ssl.tsx` 读取 SSL 实例，按当前修订提交预览。确认和回执复用 `ChangeReview.tsx`。
- `maintenance/Logs.tsx` 使用运行日志或审计日志，按文件游标或事件序号分页。`LogWindow.ts` 从与阅读方向相反的一端淘汰整页。`LogWatch.tsx` 在操作员勾选时先取当前位置，再执行一次提交并只看新增记录。
- `maintenance/Scripts.tsx` 按网关实际注册的语言服务校验。独立页面、配置副本和 Wires 脚本使用同一编辑器。共享配置面板的 `textEditor` 和 `observer` 参数均可省略，中心不传这两项。
- 这三个页面分别用 `ssl`、`logs`、`scripts` 能力控制，均走本机管理服务。中心的 Agent 日志及任务 API 保持原状。图文说明见同一工作空间 `kura-management-ui/docs/react-console-20261220/services.md`。

## 脱离 Web2 的本机操作

`operations/` 在网关原有会话内访问 `local/v1` 及各自业务 REST。设备诊断、系统事件、写点、密钥库服务、远程管理及安全维护使用分开的权限和能力。可选网络、云连接、容器及部署功能在服务缺失时隐藏或提示不可用。外观配置仅来自同源的 `/console/skin/theme.json`。共享配置面板提供 PID 和字段信息给本机引用选择器，云连接表单通过 `localReader.ts` 绑定连接栈版本。中心无需这些本机接口。

`operations/CsrReference.ts` 复用原网关同源的证书请求编号和 Web Locks 锁名。标识包含 `/admin/denali/` 以兼容原标签页，React 不会访问该路径。请求仅在核对本地存储成功后发送。响应丢失时读取原记录，禁止自动重发。浏览器中确认清除提示前再次核对上下文、原编号、网关和公开申请信息。此锁仅在同一浏览器的同源存储范围内有效。

开发和现场核对见同一工作空间的 `kura-management-ui/docs/react-console-20261220/operations.md` 与 `compatibility.md`。首次授权、切换管理中心、注销仍由网关决定。本机页面不依赖多网关中心进程。

## 修改约定

1. 普通配置的两种实现都遵循 `ComponentReader`。先列 PID，再取单个组件。历史读只使用历史值。数组、不可安全显示的值、口令和空值按 `model.ts` 的类型契约处理。不要用当前值填补过去的缺失项。
2. 编辑器只提交已选择的修改。先校验预期修订号，区分已受理、已提交、已读回、冲突、失败和结果待核实。断网或超时后核对原操作，禁止切到另一条链路重发。网络和防火墙操作使用专用事务。
3. 新的本机功能通过 `embedded/main.tsx` 的按需加载入口接入，显式处理未安装、未就绪、权限不足与过期。更换目标或退出时取消读取、清除草稿和详情缓存、释放 SSE 订阅。避免把中心的连接信息和凭据带入本机页面。

## 本地检查

在 `frontend/react` 下运行。需要 Node.js 24.15 和测试浏览器。

```sh
npm ci
npm run build
KURA_BROWSER_CHANNEL=chrome npm run test:embedded
npm run build:embedded -- --out "$(mktemp -d)"
```

如需运行中心浏览器套件，请先准备独立的测试中心、Chrome、相应账号和 HTTPS 证书，按 `playwright.config.ts` 指定 `KURA_BROWSER_BASE_URL` 及 `KURA_BROWSER_TLS_CERT` 后执行 `npm run test:browser`。有状态的专用测试按各自的夹具单独运行。

中心构建输出由中心后端提供。本机构建生成 `yofc-console-*.zip` 和 SHA-256 文件。UI 仓库从受信任的摘要验证 ZIP 及逐文件清单，再装入静态 Bundle。两个入口的发布文件不能混用。

`npm run check:embedded -- --url https://网关地址` 默认验证纯 React，双入口兼容包需加 `--mode dual`。业务页面验证可增加 `--username` 和 `--password-file`。检查会核对 Web2 能力、原控制台链接和请求路径。`--check-migration` 用管理员会话只读核对实例目录、操作回执入口和文件导入控件。`--check-maintenance` 读取 SSL、设备日志及脚本服务，不下发配置或执行脚本。`--check-parity` 核对诊断、线程、事件、安全、密钥库和可用的远程管理、通道定义控件。在安装了 Wires 且可以编辑的现场加 `--expect-graph 1000-750`，同时检查节点管理和 Wires 快照入口。仅在已有演示流量时加 `--check-push`。

## 本机服务和语言资源

`/console/#/services` 在管理员会话、组件管理和配置能力可用时显示。`Configuration.tsx` 读取当前网关注册的服务。选择服务后复用配置面板，只读取当前 PID。列表和详情显示完整的 `kura.service.pid`，复制时保留原值。服务页可手填固定 PID 或留空生成。普通服务不需要预先配置 PID 白名单，是否可写仍由服务端按实例返回。`InstanceControls.tsx` 与原实例管理共用预览、确认、查询回执，不新增写入路径。带部署服务的站点可从此页转到「部署包」。

- 本机菜单、按钮和提示按功能分散在 `embedded/i18n/*.ts`。`language.ts` 用带类型的中英文资源对、命名参数和 `Intl` 格式化。语言偏好存于 `kura.embedded.language`，默认简体中文。中心与本机共用的配置、快照等界面继续复用 `src/i18n`。
- 组件、驱动、资产和通道元数据由网关提供。请求显式传 `locale=zh` 或 `locale=en`，不使用前端静态表反向翻译 PID、属性或用户别名。切换语言按修订重新读取本页，只合并回显文本。通道预取、缓存和在途请求按语言隔离。编辑器保留原始 ID、枚举值和输入草稿。
- `npm run test:embedded` 检查资源完整性、占位符、草稿和服务交互。实机的只读检查 `npm run check:embedded -- --check-migration …` 会打开新建组件并关闭，不向网关写入配置。
