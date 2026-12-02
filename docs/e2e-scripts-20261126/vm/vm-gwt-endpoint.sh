#!/bin/bash
# Read the public HTTPS identity of the current, leased Kura Main.
set -euo pipefail
destination=${1:?expected gateway route destination}

main_identity() {
    local pid=$1 reader=()
    if ! readlink "/proc/$pid/exe" >/dev/null 2>&1; then
        # In a private PID namespace root may lack ptrace. Inspect as the installed service.
        [ "$(systemctl show --value -p User kura.service)" = kurad ] || return 1
        reader=(setpriv --reuid=kurad --regid=kurad --init-groups
            --bounding-set=-all,+net_bind_service --inh-caps=-all,+net_bind_service
            --ambient-caps=-all,+net_bind_service --no-new-privs)
    fi
    local exe lease
    exe=$("${reader[@]}" readlink "/proc/$pid/exe") || return 1
    lease=$("${reader[@]}" readlink "/proc/$pid/fd/9") || return 1
    [ "${exe##*/}" = java ] && [ "$lease" = /run/kura-key-service/writers/lease.lock ] || return 1
    "${reader[@]}" ss -H -ltnp '( sport = :443 )' | grep -F "pid=$pid," >/dev/null
}

address=$(ip -4 route get "$destination" | awk '{for(i=1;i<NF;i++) if($i=="src"){print $(i+1); exit}}')
test -n "$address"
for ((attempt=0; attempt<90; attempt++)); do
    pid=$(systemctl show -p MainPID --value kura.service)
    if [ "$pid" -gt 1 ] && main_identity "$pid"; then
        if certs=$(timeout 5 openssl s_client -connect 127.0.0.1:443 -showcerts </dev/null 2>/dev/null) &&
                cert=$(openssl x509 -outform PEM <<< "$certs") &&
                [ "$(systemctl show -p MainPID --value kura.service)" = "$pid" ] && main_identity "$pid"; then
            printf '%s\nGWT-ADDRESS %s\nGWT-MAIN %s\n' "$cert" "$address" "$pid"
            printf 'GWT-MACHINE %s\n' "$(sha256sum /etc/machine-id | cut -d' ' -f1)"
            exit 0
        fi
    fi
    sleep 1
done
echo "Timed out waiting for the leased Kura Main to serve HTTPS on port 443" >&2
exit 1
