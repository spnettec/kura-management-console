#!/bin/bash
# R359 guest. The two H2 factories shipped in the release Core are exercised through the product REST and from
# outside the Kura JVM with the H2 Shell tool that ships in the same Core package.
set -euo pipefail
umask 077
cd /srv/yofc-r359
test "$(hostname)" = yofc-h2-factories-r359-20261207
base=https://127.0.0.1
session=/services/session/v1
config=/services/configuration/v2
h2jar=/opt/eclipse/kura/plugins/3s/h2-2.3.232.jar
url=jdbc:h2:tcp://127.0.0.1:9123/mem:r359
phase=$1

login() {
    systemctl is-active --quiet kura
    pid="$(systemctl show -p MainPID --value kura)"; test "$pid" -gt 1
    for attempt in $(seq 1 45); do
        if openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null | openssl x509 -out "$PWD/https.pem" 2>/dev/null; then break; fi
        sleep 2
    done
    pin="$(openssl x509 -in "$PWD/https.pem" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 | tr -d '\n')"
    ss -ltnp '( sport = :443 )' | grep -F "pid=$pid,"
    curl=(curl --silent --show-error --max-time 40 --insecure --pinnedpubkey "sha256//$pin")
    cookie="$PWD/rest-cookie"; header="$PWD/rest-xsrf-header"
    read_xsrf() {
        status="$("${curl[@]}" -o "$PWD/xsrf-$phase.json" -w '%{http_code}' -b "$cookie" "$base$session/xsrfToken")"; test "$status" = 200
        printf 'X-XSRF-Token: %s\n' "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["xsrfToken"])' "$PWD/xsrf-$phase.json")" > "$header"
    }
    password_login() {
        if test -e "$PWD/fixture-password"; then value=$(cat "$PWD/fixture-password"); else value=admin; fi
        printf '{"username":"admin","password":"%s"}' "$value" > "$PWD/login-input"
        status="$("${curl[@]}" -o "$PWD/login-$phase.json" -w '%{http_code}' -c "$cookie" -H 'Content-Type: application/json' --data-binary "@$PWD/login-input" "$base$session/login/password")"
        test "$status" = 200
    }
    password_login
    read_xsrf
    if python3 -c 'import json,sys; sys.exit(not json.load(open(sys.argv[1]))["passwordChangeNeeded"])' "$PWD/login-$phase.json"; then
        test ! -e "$PWD/fixture-password"
        new="FixtureA9!$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
        printf '%s' "$new" > "$PWD/fixture-password"
        printf '{"currentPassword":"admin","newPassword":"%s"}' "$new" > "$PWD/password-input"
        status="$("${curl[@]}" -o "$PWD/password-changed.json" -w '%{http_code}' -b "$cookie" -c "$cookie" -H "@$header" -H 'Content-Type: application/json' --data-binary "@$PWD/password-input" "$base$session/changePassword")"
        test "$status" = 200 || test "$status" = 204
        password_login
        read_xsrf
        echo "first password change applied"
    fi
    echo "logged in"
}
call() { # label method url [data-file]
    local label=$1 method=$2 url=$3 data=${4:-} status
    if test -n "$data"; then
        status="$("${curl[@]}" -o "$PWD/$label.json" -w '%{http_code}' -b "$cookie" -H "@$header" -H 'Content-Type: application/json' -X "$method" --data-binary "@$data" "$base$url")"
    else
        status="$("${curl[@]}" -o "$PWD/$label.json" -w '%{http_code}' -b "$cookie" -H "@$header" -X "$method" "$base$url")"
    fi
    printf '%s\t%s\n' "$label" "$status"
    test "$status" = 200
}
main_invocation() { systemctl show -p InvocationID --value kura; }
listening() { # port
    local pid; pid=$(systemctl show -p MainPID --value kura); test "$pid" -gt 1
    for attempt in $(seq 1 45); do ss -ltnp "( sport = :$1 )" | grep -F "pid=$pid," > "$PWD/listen-$1-$phase.txt" && break; sleep 2; done
    grep -F "pid=$pid," "$PWD/listen-$1-$phase.txt"
    printf 'port %s is listened on by the Kura JVM (pid %s)\n' "$1" "$pid"
}
shell() { # label url sql
    java -cp "$h2jar" org.h2.tools.Shell -url "$2" -user sa -password "" -sql "$3" > "$PWD/$1-$phase.txt" 2>&1 || true
    cat "$PWD/$1-$phase.txt"
}
case "$phase" in
login) login ;;
create)
    login
    cat > "$PWD/create-input" <<'JSON'
{"configs":[
 {"factoryPid":"org.eclipse.kura.core.db.H2DbService","pid":"r359-mem","properties":{"db.connector.url":{"value":"jdbc:h2:mem:r359","type":"STRING"}}},
 {"factoryPid":"org.eclipse.kura.core.db.H2DbServer","pid":"r359-server","properties":{"db.server.enabled":{"value":true,"type":"BOOLEAN"}}}
],"takeSnapshot":true}
JSON
    call create POST "$config/factoryComponents" "$PWD/create-input"
    call read-created GET "$config/configurableComponents/configurations"
    ;;
verify-created)
    login
    call read-verified GET "$config/configurableComponents/configurations"
    call tracked GET "$config/configurableComponents"
    python3 - "$PWD/read-verified.json" "$PWD/tracked.json" <<'PYX'
import json, sys
rows = json.load(open(sys.argv[1]))["configs"]
by = {r['pid']: r for r in rows}
assert 'r359-mem' in by and 'r359-server' in by, sorted(by)
props = {k: v['value'] for k, v in by['r359-mem']['properties'].items()}
assert props['db.connector.url'] == 'jdbc:h2:mem:r359' and props['db.user'] == 'SA', props
server = {k: v['value'] for k, v in by['r359-server']['properties'].items()}
assert server['db.server.enabled'] is True and server['db.server.type'] == 'TCP' and '9123' in server['db.server.commandline'], server
tracked = set(json.load(open(sys.argv[2]))["pids"])
assert {'r359-mem', 'r359-server'} <= tracked, sorted(tracked)
print('both instances are registered with the submitted and default values, and tracked as ConfigurableComponents')
print('r359-mem   :', props)
print('r359-server:', server)
PYX
    echo "--- server start in the Kura log before the host-name mapping existed:"
    grep -A1 "Starting DB server" /var/log/kura.log | grep -E "Failed to start server|UnknownHostException" | head -2 | cut -c1-200
    n=$(grep -c "Opening database with url: jdbc:h2:mem:r359" /var/log/kura.log || true)
    echo "activations of the in-memory instance so far: $n (0 means no consumer has requested its service)"
    ;;
hosts)
    # A Debian or Ubuntu gateway keeps its own host name in /etc/hosts. This Docker scene (network none, --hostname)
    # did not, so H2 could not resolve the host name when starting its TCP server.
    grep -qw "$(hostname)" /etc/hosts || printf '127.0.1.1\t%s\n' "$(hostname)" >> /etc/hosts
    getent hosts "$(hostname)"
    ;;
touch-server)
    login
    printf '{"configs":[{"pid":"r359-server","factoryPid":"org.eclipse.kura.core.db.H2DbServer","properties":{"db.server.enabled":{"value":true,"type":"BOOLEAN"}}}],"takeSnapshot":false}\n' > "$PWD/touch-input"
    call touch-server PUT "$config/configurableComponents/configurations/_update" "$PWD/touch-input"
    listening 9123
    echo "--- last server starts in the Kura log:"
    grep -n "DB server" /var/log/kura.log | tail -4 | cut -c1-200
    ;;
fixture)
    test -f "$PWD/h2-probe.jar"
    install -d -m 0755 -o root -g root /opt/eclipse/kura/siblings/r359-fixture/6s
    install -m 0644 -o root -g root "$PWD/h2-probe.jar" /opt/eclipse/kura/siblings/r359-fixture/6s/h2-probe.jar
    install -d -m 0755 -o kurad -g kurad /opt/eclipse/kura/data/r359-probe
    echo "probe bundle installed as a fixture sibling; restart Kura to load it"
    ;;
verify-fixture)
    login
    call bundles GET /services/inventory/v1/bundles
    python3 -c 'import json,sys; b=[x for x in json.load(open(sys.argv[1]))["bundles"] if x["name"]=="test.r359.h2-probe"]; assert b and b[0]["state"]=="ACTIVE", b; print("probe bundle", b[0])' "$PWD/bundles.json"
    listening 9123
    ;;
inproc) # operation label
    op=$2; label=$3
    dir=/opt/eclipse/kura/data/r359-probe
    # The probe runs as kurad and polls for *.request: stage the file under another name with the right owner and
    # mode, then rename it so the probe never sees a root-only request file.
    printf 'r359-mem %s\n' "$op" > "$dir/$label.staging"
    chown kurad:kurad "$dir/$label.staging"; chmod 0644 "$dir/$label.staging"
    mv "$dir/$label.staging" "$dir/$label.request"
    for attempt in $(seq 1 90); do if test -e "$dir/$label.passed" || test -e "$dir/$label.failed"; then break; fi; sleep 1; done
    if test -e "$dir/$label.failed"; then cat "$dir/$label.failed"; exit 4; fi
    test -e "$dir/$label.passed"
    cat "$dir/$label.passed"
    echo "--- H2DbService activation in the Kura log:"
    grep "Opening database with url" /var/log/kura.log | tail -2 | cut -c1-200
    ;;
tcp)
    listening 9123
    shell outside-select "$url" "SELECT ID, NOTE FROM R359_INPROC ORDER BY ID;"
    grep -q "written inside the JVM via H2DbService" "$PWD/outside-select-$phase.txt"
    shell outside-insert "$url" "INSERT INTO R359_INPROC VALUES (3, 'written from outside the JVM over TCP'); SELECT ID, NOTE FROM R359_INPROC ORDER BY ID;"
    grep -q "written from outside the JVM over TCP" "$PWD/outside-insert-$phase.txt"
    shell negative "jdbc:h2:tcp://127.0.0.1:9123/mem:r359-not-created" "SELECT 1;"
    grep -qi "not found" "$PWD/negative-$phase.txt"
    echo "a client outside the JVM read the row written inside, added one of its own, and was refused for a database the instance never opened (-ifExists)"
    ;;
select-empty)
    listening 9123
    shell select-empty "$url" "SELECT * FROM R359_INPROC;"
    cat "$PWD/select-empty-$phase.txt"
    grep -qi "not found" "$PWD/select-empty-$phase.txt"
    echo "the in-memory database of the instance exists and is empty: the table written before the restart is gone"
    ;;
after-restart) # what
    what=$2
    login
    call read-$what GET "$config/configurableComponents/configurations"
    python3 -c 'import json,sys; rows=json.load(open(sys.argv[1]))["configs"]; by={r["pid"] for r in rows}; assert {"r359-mem","r359-server"} <= by, sorted(by); print("both instances are still registered")' "$PWD/read-$what.json"
    listening 9123
    shell select-$what "$url" "SELECT * FROM R359_INPROC;"
    grep -qi "not found" "$PWD/select-$what-$phase.txt"
    echo "after $what the server is back; the in-memory database is not there until the instance is activated, and it is empty"
    ;;
delete)
    login
    printf '{"pids":["r359-mem","r359-server"],"takeSnapshot":true}' > "$PWD/delete-input"
    call delete DELETE "$config/factoryComponents/byPid" "$PWD/delete-input"
    call read-deleted GET "$config/configurableComponents/configurations"
    python3 -c 'import json,sys; rows=json.load(open(sys.argv[1]))["configs"]; by={r["pid"] for r in rows}; assert not ({"r359-mem","r359-server"} & by), sorted(by); print("both instances are gone")' "$PWD/read-deleted.json"
    sleep 5
    if ss -ltn '( sport = :9123 )' | grep -q 9123; then echo "port 9123 still listening" >&2; exit 3; fi
    echo "port 9123 is closed"
    ;;
esac
