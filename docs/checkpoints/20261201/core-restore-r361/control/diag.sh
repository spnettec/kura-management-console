#!/bin/bash
# R361 diagnostic, run after the restore round. The H2 provider bundle has a lazy activation policy and stays
# STARTING until a consumer takes its service. Before that its two metatype definitions are not registered, and
# REST _update on an H2 instance answers 200 without applying. This repeats the update before and after a consumer
# (the R359 probe bundle) activates the provider.
set -euo pipefail
umask 077
cd /srv/yofc-r361
test "$(hostname)" = yofc-core-restore-r361-20261207
base=https://127.0.0.1
session=/services/session/v1
config=/services/configuration/v2
KURA=/opt/eclipse/kura
phase=$1

login() {
    systemctl is-active --quiet kura
    local pid attempt pin value status new
    pid="$(systemctl show -p MainPID --value kura)"; test "$pid" -gt 1
    for attempt in $(seq 1 60); do
        if openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null | openssl x509 -out "$PWD/https-diag-$phase.pem" 2>/dev/null; then break; fi
        sleep 2
    done
    pin="$(openssl x509 -in "$PWD/https-diag-$phase.pem" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64 | tr -d '\n')"
    curl=(curl --silent --show-error --max-time 40 --insecure --pinnedpubkey "sha256//$pin")
    cookie="$PWD/diag-cookie-$phase"; header="$PWD/diag-xsrf-$phase"
    value=$(cat "$PWD/fixture-password")
    status="$("${curl[@]}" -o "$PWD/diag-login-$phase.json" -w '%{http_code}' -c "$cookie" -H 'Content-Type: application/json' --data-binary "$(printf '{"username":"admin","password":"%s"}' "$value")" "$base$session/login/password")"
    echo "login with the fixture password: HTTP $status"; test "$status" = 200
    status="$("${curl[@]}" -o "$PWD/diag-xsrf-$phase.json" -w '%{http_code}' -b "$cookie" -c "$cookie" "$base$session/xsrfToken")"; test "$status" = 200
    printf 'X-XSRF-Token: %s\n' "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["xsrfToken"])' "$PWD/diag-xsrf-$phase.json")" > "$header"
}
call() { # label method url [data-file]
    local label=$1 method=$2 url=$3 data=${4:-} status
    if test -n "$data"; then
        status="$("${curl[@]}" -o "$PWD/$label-$phase.json" -w '%{http_code}' -b "$cookie" -c "$cookie" -H "@$header" -H 'Content-Type: application/json' -X "$method" --data-binary "@$data" "$base$url")"
    else
        status="$("${curl[@]}" -o "$PWD/$label-$phase.json" -w '%{http_code}' -b "$cookie" -c "$cookie" -H "@$header" -X "$method" "$base$url")"
    fi
    printf '%s\t%s\n' "$label" "$status"
    test "$status" = 200
}
state() {
    python3 -c 'import json,sys; b=[x for x in json.load(open(sys.argv[1]))["bundles"] if x["name"]=="org.eclipse.kura.db.h2db.provider"]; print("H2 provider bundle state:", b[0]["state"]); open("h2-state-'$phase'.txt","w").write(b[0]["state"]+"\n")' "$PWD/bundles-$phase.json"
}
factories() {
    python3 -c 'import json,sys; p=json.load(open(sys.argv[1]))["pids"]; h=[x for x in p if "h2db" in x.lower() or "H2" in x]; print("factory pids tracked:", len(p), "; H2 factories:", h)' "$PWD/factories-$phase.json"
}
update() {
    cat > "$PWD/diag-update-input" <<'JSON'
{"configs":[
 {"factoryPid":"org.eclipse.kura.core.db.H2DbService","pid":"r361-mem","properties":{"db.connector.url":{"value":"jdbc:h2:mem:r361-changed","type":"STRING"}}}
],"takeSnapshot":true}
JSON
    call update PUT "$config/configurableComponents/configurations/_update" "$PWD/diag-update-input"
    sleep 2
    call read GET "$config/configurableComponents/configurations"
    python3 -c 'import json,sys; rows=json.load(open(sys.argv[1]))["configs"]; by={r["pid"]:r for r in rows}; p=by["r361-mem"]; print("r361-mem after the update:", {k:v["value"] for k,v in p["properties"].items()}, "; definition returned:", bool(p.get("definition")))' "$PWD/read-$phase.json"
    echo "snapshots now: $(ls "$KURA"/user/snapshots | paste -sd,)"
    echo "Kura log lines for this update:"; grep -n "r361-mem" /var/log/kura.log | tail -3 | cut -c1-200
}
case "$phase" in
before)
    login
    call bundles GET /services/inventory/v1/bundles; state
    call factories GET "$config/factoryComponents"; factories
    update
    test "$(cat "$PWD/h2-state-before.txt")" = STARTING
    ;;
fixture)
    test -f "$PWD/h2-probe.jar"
    install -d -m 0755 -o root -g root "$KURA"/siblings/r361-diag/6s
    install -m 0644 -o root -g root "$PWD/h2-probe.jar" "$KURA"/siblings/r361-diag/6s/h2-probe.jar
    install -d -m 0755 -o kurad -g kurad "$KURA"/data/r359-probe
    wc -l /var/log/kura.log | cut -d' ' -f1 > "$PWD/kura-log-lines-before-restart"
    echo "probe bundle installed as a fixture sibling ($(sha256sum "$PWD/h2-probe.jar" | cut -c1-16)…); Kura restarts to load it"
    ;;
request)
    systemctl is-active --quiet kura
    printf 'r361-mem activate\n' | install -m 0644 -o kurad -g kurad /dev/stdin "$KURA"/data/r359-probe/diag-activate.staged
    mv "$KURA"/data/r359-probe/diag-activate.staged "$KURA"/data/r359-probe/diag-activate.request
    for attempt in $(seq 1 120); do test -e "$KURA"/data/r359-probe/diag-activate.passed && break; sleep 1; done
    test -e "$KURA"/data/r359-probe/diag-activate.passed
    echo "probe report:"; cat "$KURA"/data/r359-probe/diag-activate.passed
    ;;
after)
    login
    call bundles GET /services/inventory/v1/bundles; state
    python3 -c 'import json,sys; b=[x for x in json.load(open(sys.argv[1]))["bundles"] if x["name"]=="test.r359.h2-probe"]; print("probe bundle:", b[0]["state"])' "$PWD/bundles-$phase.json"
    echo "--- metatype registrations since the restart:"
    n=$(cat "$PWD/kura-log-lines-before-restart")
    tail -n +"$((n + 1))" /var/log/kura.log | grep "Registering metatype pid" | sed 's/.*Registering metatype pid: //; s/ \.\.\.//' | sort | paste -sd,
    test "$(tail -n +"$((n + 1))" /var/log/kura.log | grep -c "Registering metatype pid: org.eclipse.kura.core.db.H2DbService")" -ge 1
    test "$(tail -n +"$((n + 1))" /var/log/kura.log | grep -c "Registering metatype pid: org.eclipse.kura.core.db.H2DbServer")" -ge 1
    echo "both H2 metatype definitions were registered once the provider bundle became ACTIVE"
    call factories GET "$config/factoryComponents"; factories
    update
    test "$(cat "$PWD/h2-state-after.txt")" = ACTIVE
    ;;
esac
