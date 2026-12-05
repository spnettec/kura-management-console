#!/bin/bash
# 03 部署管理中心：compose 启动控制台与 PostgreSQL，完成首次初始化（pair → operations），
#    核对管理员可以登录。
set -uo pipefail
. "$(dirname "$0")/e2e-common.sh"

step "03 部署管理中心"
require_fresh_legacy_resources > "$LOG_DIR/console-preflight.json" || {
    cat "$LOG_DIR/console-preflight.json"; die "中心部署目标已占用或清单读取失败"
}
image_detail=""
compose_options=()
if [ -n "${GATEWAY_MANIFEST:-}" ]; then
    YOFC_CONSOLE_IMAGE=$(python3 -B "$SCRIPT_DIR/console_release.py" "$E2E_ROOT" pin "$GATEWAY_MANIFEST") || die "中心镜像核对失败"
    export YOFC_CONSOLE_IMAGE
    compose_options=(--no-build --pull never)
    image_detail=" consoleImage=$YOFC_CONSOLE_IMAGE"
fi
(cd "$CONSOLE_REPO/docker" && docker --context orbstack compose --project-name "$COMPOSE_PROJECT" up -d ${compose_options[@]+"${compose_options[@]}"}) || die "compose up 失败"
docker --context orbstack run -d --name "$PG_CONTAINER" --network "${COMPOSE_PROJECT}_default" \
    -e POSTGRES_USER=console -e POSTGRES_PASSWORD="$PG_PASSWORD" -e POSTGRES_DB=console \
    postgres:16-alpine >/dev/null || die "PostgreSQL 启动失败"

for i in $(seq 1 90); do
    health=$(docker --context orbstack inspect -f '{{.State.Health.Status}}' "${COMPOSE_PROJECT}-console-1" 2>/dev/null)
    docker --context orbstack exec "$PG_CONTAINER" pg_isready -U console -d console >/dev/null 2>&1 && ready=yes || ready=no
    [ "$health" = healthy ] && [ "$ready" = yes ] && break
    sleep 2
done
[ "$health" = healthy ] && [ "$ready" = yes ] || die "管理中心未就绪：console=$health postgres=$ready"
if [ -n "$image_detail" ]; then
    python3 -B "$SCRIPT_DIR/console_release.py" "$E2E_ROOT" started "${COMPOSE_PROJECT}-console-1" || die "中心容器与发行镜像不匹配"
fi
note "console healthy, postgres ready"

# 首次初始化向导页面（配对之前才看得到）
shot 01-console-setup-wizard "$CONSOLE_ORIGIN/setup"

install -d -m 0700 "$E2E_ROOT/console"
umask 077
docker --context orbstack exec -u 0 "${COMPOSE_PROJECT}-console-1" cat /var/lib/kura-management-console/setup/installation-credential.json \
    > "$E2E_ROOT/console/credential.json" || die "读取安装凭据失败"
note "installation $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["installationId"])' "$E2E_ROOT/console/credential.json")"
python3 -B "$SCRIPT_DIR/e2e-console-setup.py" --root "$E2E_ROOT" \
    --db-url "postgres://console:${PG_PASSWORD}@${PG_CONTAINER}:5432/console" || die "控制台初始化失败"
sleep 3
shot 02-console-login "$CONSOLE_ORIGIN/"
api login || die "管理员登录失败"
record OK console "初始化完成，管理员可登录$image_detail"
