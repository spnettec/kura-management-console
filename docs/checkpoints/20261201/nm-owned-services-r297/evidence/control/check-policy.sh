set -euo pipefail
cd /srv/yofc-r297
test "$(stat -c %d:%i /)" = "$(cat root)"
sha256sum --status -c machine.sha256
mode="$1"
for spec in 'iptables wan1' 'ip6tables wan2'; do
    read -r fw mixed_port <<< "$spec"
    for attempt in {1..44}; do
        nat=$("$fw" -t nat -S postrouting-kura-ipf)
        forwarding=$("$fw" -S forward-kura-ipf)
        if grep -Fq -- '-o y289wan1' <<< "$forwarding" &&
          grep -Fq -- '-o y289wan2' <<< "$forwarding"; then
            count=$(grep -c -- '-j MASQUERADE' <<< "$nat" || true)
            if test "$mode" = all && test "$count" = 2; then break; fi
            if test "$mode" = mixed && test "$count" = 1 &&
                grep -E -- "-o y289$mixed_port.*-j MASQUERADE" <<< "$nat" >/dev/null; then break; fi
        fi
        sleep 0.5
    done
    printf '%s\n%s\n%s\n' "$fw" "$forwarding" "$nat"
    case "$mode" in
      all)
        for wan in wan1 wan2; do
            grep -E -- "-o y289$wan.*-j MASQUERADE" <<< "$nat" >/dev/null
        done ;;
      mixed)
        grep -E -- "-o y289$mixed_port.*-j MASQUERADE" <<< "$nat" >/dev/null
        test "$count" = 1 ;;
      *) exit 2 ;;
    esac
done
test "$(cat /proc/sys/net/ipv4/ip_forward)" = 1
test "$(cat /proc/sys/net/ipv6/conf/all/forwarding)" = 1
