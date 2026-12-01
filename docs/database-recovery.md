# 中心 PostgreSQL 备份与恢复

`yofc-management-console serve-database-recovery` 启动独立的 HTTPS 维护页面 `/database-recovery`。安装主机操作员在中心停机窗口使用此页面。页面沿用同一安装当前生效的 HTTPS 证书，并持有原状态目录的独占租约。普通中心的活动会话和租户角色无法进入此维护入口。

## 启动维护页面

1. 核对原中心、其状态卷与原数据库。结清已有安装、TLS、任务密钥和派发操作，停止该安装的全部正常中心实例。保持原状态卷、数据库和证据可读。
2. 用同一状态卷、新中心进程和原 HTTPS 地址启动 `serve-database-recovery`。Docker 发行镜像已包含 PostgreSQL 16 客户端。原安装若通过 `DATABASE_URL` 指向原数据库，维护进程也要继承这个设置。
3. 以中心运行用户从状态目录中的 `database-recovery/access.token` 读取当前维护进程的令牌，在页面中输入。令牌随维护进程每次启动重新生成。

在 Docker 中，为维护容器加入原 PostgreSQL 所在网络，挂载原中心状态卷，采用原中心证书覆盖的 HTTPS 地址。以下示例在宿主的回环端口 `18443` 提供维护页面，环境文件由部署管理员放在非公开位置。

```sh
docker run -d --name console-db-recovery \
  --network console-net --mount type=volume,source=console-data,target=/var/lib/kura-management-console \
  --publish 127.0.0.1:18443:18443 --env CONSOLE_HTTP_ADDR=0.0.0.0:18443 \
  --env-file ./console-db-recovery.env yofc-management-console:release serve-database-recovery
docker exec --user console console-db-recovery \
  cat /var/lib/kura-management-console/database-recovery/access.token
```

## 备份原数据库

点击 **下载数据库归档**。中心核对安装身份、库中任务密钥及派发状态，然后以 `pg_dump` 创建一致的 PostgreSQL 自定义归档。`QUEUED`、`RUNNING` 或 `UNKNOWN` 任务会阻止生成归档。下载文件限 1 GiB，通过原状态目录内 `database-recovery/archive.key` 对内容进行认证。将归档、对应的原状态目录、任务密钥备份分别存入受控备份位置。归档含业务数据，需要按原数据库的数据级别存放。 [PostgreSQL 16 pg_dump](https://www.postgresql.org/docs/16/app-pgdump.html)

## 恢复到独立数据库

1. 准备空 PostgreSQL 数据库。让专用登录角色拥有该库，撤销 `PUBLIC` 的 `CONNECT`，保持目标库只有库主可登录。角色使用 `NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS`，且无服务器文件或命令权限。维护进程通过 `CONSOLE_DATABASE_RESTORE_URL` 接收目标连接串，浏览器只显示目标库名。原库及目标库使用直接的单主机 `postgres` 或 `postgresql` URL。查询参数支持 `sslmode`、`application_name` 和 `connect_timeout`。
2. 在页面上传 `.yofcdb`，核对目标库后提交。页面保存原操作编号。后端在验证归档认证、原安装和任务密钥后落盘恢复意图，使用 `pg_restore` 单事务恢复。目标库必须继续独占。恢复后的库通过身份、任务密钥和未决任务检查后清除复制过来的登录会话，再写入 `APPLIED` 回执。库角色、连接授权和外部数据库设置由部署操作员管理。 [PostgreSQL 16 pg_restore](https://www.postgresql.org/docs/16/app-pgrestore.html)
3. 页面显示 `APPLIED` 后，停止维护进程。将正常中心的 `DATABASE_URL` 设为恢复库连接串，用原状态卷启动。正常启动再次检查数据库绑定、任务密钥和原恢复回执。重新登录，核对恢复数据，再按现场步骤恢复服务。

如果请求中断，重新进入页面后按原编号查询。`PENDING` 表示原进程仍在处理。`UNKNOWN` 表示需要保留原状态目录、编号、归档和目标库，由现场操作员核定。维护入口禁止在未决恢复期间另起恢复操作。原数据库仍可用于受控回退，回退前先核对切换后写入的数据。

维护 API 由独立 HTTPS 进程提供。`GET /api/database-recovery/status` 返回安装标识、目标库名及归档限制，`POST /api/database-recovery/backup` 下载归档，`POST /api/database-recovery/operations/{id}` 接收归档，`GET /api/database-recovery/operations/{id}` 查询原编号。请求使用 `Authorization: Bearer` 令牌，写请求校验原 HTTPS `Origin`。
