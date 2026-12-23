#!/bin/sh
# The final invocation is intentionally last. A truncated download must not install anything.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
umask 077

die() { printf '%s\n' "$*" >&2; exit 1; }
version() { dpkg-query -W -f='${db:Status-Status} ${Version}' "$1" 2>/dev/null || :; }
release_key() {
    pin="$config/agent-update.pem"
    [ ! -L "$pin" ] || die 'Unexpected signing key link'
    if [ -e "$pin" ]; then
        [ -f "$pin" ] && [ -s "$pin" ] || die 'Invalid pinned signing key'
        [ -n '@UPDATE_KEY@' ] || die 'Signed Agent release required'
    fi
    [ -n '@UPDATE_KEY@' ] || return 0
    printf '%s' '@UPDATE_KEY@' | base64 -d >"$tmp/agent-update.pem"
    if [ -e "$pin" ]; then
        cmp -s "$tmp/agent-update.pem" "$pin" || die 'Agent signing key changed'
    fi
}
fetch() {
    curl -q -fsS --proto '=https' --connect-timeout 15 --max-time 300 --cacert "$tmp/ca.pem" \
        "$origin/installer/$1.deb" -o "$tmp/$1.deb"
    printf '%s  %s\n' "$2" "$tmp/$1.deb" | sha256sum -c -
    # Verify both root-installed packages before inspecting their control data.
    if [ -n '@UPDATE_KEY@' ]; then
        curl -qfsS --proto '=https' --connect-timeout 15 --max-time 30 --max-filesize 4096 \
            --cacert "$tmp/ca.pem" "$origin/installer/$1.sig" -o "$tmp/$1.sig"
        openssl dgst -sha256 -verify "$tmp/agent-update.pem" -signature "$tmp/$1.sig" \
            "$tmp/$1.deb" || die "Invalid $1 signature"
    fi
    [ "$(dpkg-deb -f "$tmp/$1.deb" Package)" = "$3" ] || die 'Unexpected package'
    [ "$(dpkg-deb -f "$tmp/$1.deb" Architecture)" = '@ARCH@' ] || die 'Unexpected architecture'
}
# The standalone bridge's prerm disables and stops its units when dpkg
# replaces it with the integrated Agent. Capture them before stopping the
# Agent, since the observer is also stopped via BindsTo.
remember_bridge() {
    case "$(version kura-management-agent-bridge)" in installed\ *) ;; *) return 0 ;; esac
    [ ! -e "$admin/.source-update-pending.json" ] || die 'Resolve pending upgrade first'
    install -d -m700 "$config"
    : >"$tmp/bridge.units"
    for unit in yofc-agent-bridge.path yofc-agent-bridge.timer yofc-agent-bridge-observer.service; do
        load=$(systemctl show -p LoadState --value "$unit")
        [ "$load" != not-found ] || continue
        mode=$(systemctl show -p UnitFileState --value "$unit")
        case "$mode" in
            enabled|enabled-runtime|disabled|masked|masked-runtime) ;;
            *) die "Cannot determine bridge startup policy for $unit ($mode)" ;;
        esac
        state=$(systemctl show -p ActiveState --value "$unit")
        case "$state" in
            active|reloading) running=yes ;;
            inactive|failed) running=no ;;
            *) die "Cannot determine bridge activity for $unit ($state)" ;;
        esac
        printf '%s %s %s\n' "$unit" "$mode" "$running" >>"$tmp/bridge.units"
    done
    # Commit the plan before dpkg can run the old prerm. A retry while
    # the old package is still installed takes a fresh snapshot.
    plan_tmp=$(mktemp "$config/.bridge-upgrade.XXXXXXXX")
    cat "$tmp/bridge.units" >"$plan_tmp"
    mv -fT "$plan_tmp" "$bridge_plan"
}
restore_bridge() {
    # No migration on a fresh install or an ordinary integrated Agent upgrade.
    [ -f "$bridge_plan" ] || return 0
    [ ! -e "$admin/.source-update-pending.json" ] || die 'Resolve pending upgrade first'
    # Keep the plan until every unit is verified. A same-version upgrade
    # can finish an interrupted restore without re-running dpkg.
    while read -r unit mode running; do
        case "$unit" in
            yofc-agent-bridge.path|yofc-agent-bridge.timer|yofc-agent-bridge-observer.service) ;;
            *) die 'Invalid bridge upgrade unit' ;;
        esac
        actual=$(systemctl show -p UnitFileState --value "$unit")
        if [ "$actual" != "$mode" ]; then
            case "$mode" in
                enabled) systemctl enable "$unit" ;;
                enabled-runtime) systemctl enable --runtime "$unit" ;;
                disabled) systemctl disable "$unit" ;;
                masked) systemctl mask "$unit" ;;
                masked-runtime) systemctl mask --runtime "$unit" ;;
                *) die 'Invalid bridge upgrade policy' ;;
            esac
        fi
        [ "$(systemctl show -p UnitFileState --value "$unit")" = "$mode" ] || die "Failed to restore $unit"
        case "$mode" in masked*) continue ;; esac
        # Starting a previously running disabled unit must not enable it.
        if [ "$running" = yes ]; then
            systemctl start "$unit"
            systemctl is-active --quiet "$unit" || die "Failed to start $unit"
        fi
    done <"$bridge_plan"
    rm -f -- "$bridge_plan"
}
restore_units() {
    if [ "$resume" = yes ] && [ ! -e "$admin/.source-update-pending.json" ]; then
        [ "$agent" = no ] || systemctl start kura-management-agent-v2.service
        [ "$core" = no ] || systemctl start kura.service
        resume=no
    fi
}
cleanup() {
    if [ -e "$admin/.source-update-pending.json" ]; then
        echo "Unfinished Agent upgrade. Preserve $tmp and the original maintenance request." >&2
    else
        restore_units
        rm -rf -- "$tmp"
    fi
}
# dpkg also triggers the bridge path unit. Its read of the newly
# installed source pair can briefly hold the setup lock. Only retry
# the read-only check, never prepare-source-update or dpkg.
verify_native() {
    check_attempt=0
    until kura-agent-setup check 2>"$tmp/check.err"; do
        check_attempt=$((check_attempt + 1))
        if [ "$check_attempt" -ge 10 ] || ! grep -q 'BUSY: preserve the original native setup operation' "$tmp/check.err"; then
            cat "$tmp/check.err" >&2
            return 1
        fi
        sleep 1
    done
}
upgrade_native() {
    # Use the authenticated incoming controller for the native dpkg hand-off.
    # Never delete state, overwrite a pending request or force package scripts.
    [ ! -e "$admin/.source-update-pending.json" ] || die 'Resolve pending upgrade first'
    dpkg-deb -x "$tmp/agent.deb" "$tmp/incoming"
    controller="$tmp/incoming/usr/lib/kura-management-agent/yofc-agent-admin"
    [ -f "$controller" ] && [ -x "$controller" ] && [ ! -L "$controller" ] || die 'A native Agent administrator is required'
    init=$("$controller" native initialization-id)
    [ -n "$init" ] || die 'Missing original Agent initialization'
    op=$(cat /proc/sys/kernel/random/uuid)
    echo "Upgrade request $op"
    cmd=prepare-source-update
    [ ! -e /etc/kura-management-runtime/kura-peer.json ] || cmd=prepare-local-kura-source-update
    set -- "$cmd" --initialization-id "$init" --request-id "$op" --package "$tmp/agent.deb" --sha256 '@AGENT@'
    [ ! -e /etc/yofc-agent-pair/pair.json ] || set -- "$@" --paired-agent
    [ -z "$(systemctl list-units --no-legend --state=active,activating,deactivating 'kura-management-package-updater@*.service')" ] || die 'Package task in progress'
    agent=no; core=no
    systemctl is-active --quiet kura-management-agent-v2.service && agent=yes
    systemctl is-active --quiet kura.service && core=yes
    resume=yes
    [ "$core" = no ] || systemctl stop kura.service
    [ "$agent" = no ] || systemctl stop kura-management-agent-v2.service
    "$controller" native "$@"
    dpkg -i "$tmp/agent.deb"
    verify_native
    restore_units
}
main() {
    [ "$#" -le 1 ] || die 'Expected install or upgrade'
    action=${1:-install}
    case "$action" in install|upgrade) ;; *) die 'Expected install or upgrade';; esac
    [ "$(id -u)" = 0 ] || die 'Run the installer with sudo sh'
    [ -d /run/systemd/system ] && command -v apt-get >/dev/null || die 'Requires Debian/Ubuntu with systemd'
    [ "$(dpkg --print-architecture)" = '@ARCH@' ] || die 'No matching Agent build for this architecture'
    exec 9>/run/yofcgw.lock
    flock -n 9 || die 'Another installation or registration is active'
    origin='@ORIGIN@'
    config=/etc/yofc-gateway
    admin=/var/lib/kura-management-agent-admin
    [ ! -L "$config" ] || die 'Unexpected configuration path'
    if [ -f "$config/origin" ] && [ "$(cat "$config/origin")" != "$origin" ]; then
        die 'Already installed. Use sudo yofcgw start with the new key to register at another center.'
    fi
    current=$(version kura-management-agent)
    case "$current" in
        installed\ *) current=${current#installed };;
        ''|config-files\ *) current=;;
        *) die 'Agent package maintenance is pending';;
    esac
    if [ "$action" = upgrade ] && [ -z "$current" ]; then die 'Install the Agent first'; fi
    tmp=$(mktemp -d /var/lib/yofc-install.XXXXXXXX)
    resume=no
    trap cleanup EXIT
    trap 'exit 1' INT TERM HUP
    release_key
    printf '%s' '@CA@' | base64 -d >"$tmp/ca.pem"
    fetch agent '@AGENT@' kura-management-agent
    fetch logs '@LOGS@' kura-management-agent-logs
    incoming=$(dpkg-deb -f "$tmp/agent.deb" Version)
    bridge_plan="$config/bridge-upgrade-$incoming"
    if [ -n '@UPDATE_KEY@' ]; then
        install -d -m700 "$config"
        if [ ! -e "$pin" ]; then install -m600 "$tmp/agent-update.pem" "$pin"; fi
        printf '%s\n' "$origin" >"$config/origin"
    fi
    if [ -z "$current" ]; then
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq
        apt-get -y --no-remove install "$tmp/agent.deb"
    elif [ "$incoming" != "$current" ]; then
        [ "$action" = upgrade ] || die 'Agent already installed. Use upgrade to change versions.'
        dpkg --compare-versions "$incoming" gt "$current" || die 'Downgrade refused'
        remember_bridge
        if [ -e "$admin/initialization.json" ]; then upgrade_native; else dpkg -i "$tmp/agent.deb"; fi
    else
        echo "Agent $incoming already installed"
    fi
    [ "$(version kura-management-agent)" = "installed $incoming" ] || die 'Agent version mismatch'
    if [ "$action" = upgrade ]; then restore_bridge; fi
    logs=$(version kura-management-agent-logs)
    if [ "$logs" != "installed $(dpkg-deb -f "$tmp/logs.deb" Version)" ]; then
        dpkg --refuse-downgrade -i "$tmp/logs.deb"
        systemctl try-restart yofc-agent-logs.service
    fi
    systemctl enable yofc-agent-logs.service
    install -d -m700 "$config"
    install -m600 "$tmp/ca.pem" "$config/server-ca.pem"
    printf '%s\n' "$origin" >"$config/origin"
    if [ -f /etc/yofc-agent-pair/pair.json ]; then
        echo 'Agent ready. Original registration retained.'
    else
        echo 'Agent ready. Register with sudo yofcgw start'
    fi
}
main "$@"
