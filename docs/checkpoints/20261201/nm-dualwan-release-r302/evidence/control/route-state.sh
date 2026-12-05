set -euo pipefail
cd /srv/yofc-r277
test "$(stat -c %d:%i /)" = "$(cat root)"
sha256sum --status -c machine.sha256
case "$1" in
    primary)
        profile=$(cat y277wan1.uuid)
        if ! test "$(nmcli -g GENERAL.CON-UUID device show y277wan1)" = "$profile"; then
            nmcli --wait 20 connection up uuid "$profile" ifname y277wan1 || printf 'Activation caller interrupted; inspect the existing activation before restoring routes\n'
        fi
        for attempt in {1..35}; do
            state=$(nmcli -g GENERAL.STATE device show y277wan1)
            if test "${state%% *}" = 100 && test "$(nmcli -g GENERAL.CON-UUID device show y277wan1)" = "$profile"; then break; fi
            sleep 0.5
        done
        test "${state%% *}" = 100
        test "$(nmcli -g GENERAL.CON-UUID device show y277wan1)" = "$profile"
        ipv4="203.0.113.77/32 198.51.100.2 100"
        ipv6="2001:db8:275:ff::77/128 2001:db8:275:2::2 100"
        if ! ip route show exact 203.0.113.77/32 | grep -Fq 'dev y277wan1'; then
            nmcli connection modify "$profile" ipv4.routes "$ipv4" ipv6.routes "$ipv6"
            nmcli device reapply y277wan1
            printf 'Fixture destination routes restored on original primary profile %s\n' "$profile"
        fi
        expect=y277wan1; source4=198.51.100.1; source6=2001:db8:275:2::1 ;;
    backup)
        # Withdraw the primary at layer 2 (its namespace peer), so the product's
        # enforcement handler cannot re-activate a merely disconnected WAN. The
        # fixture destination routes live in the kernel only: Kura owns the NM
        # profiles and rolls external profile edits back to its cached config.
        ip -n r277-wan1 link set server down
        for attempt in {1..40}; do
            case "$(nmcli -g GENERAL.STATE device show y277wan1)" in 100*) sleep 0.5 ;; *) break ;; esac
        done
        printf 'primary withdrawn: %s\n' "$(nmcli -g GENERAL.STATE device show y277wan1)"
        sleep 8   # let any enforcement pass settle before the fixture routes go in
        ip route replace 203.0.113.77/32 via 198.51.100.66 dev y277wan2 metric 100
        ip -6 route replace 2001:db8:275:ff::77/128 via 2001:db8:275:3::2 dev y277wan2 metric 100
        expect=y277wan2; source4=198.51.100.65; source6=2001:db8:275:3::1 ;;
    *) exit 2 ;;
esac
for attempt in {1..36}; do
    ipv4=$(ip route get 203.0.113.77 from 192.0.2.10 iif y277lan || true)
    ipv6=$(ip -6 route get 2001:db8:275:ff::77 from 2001:db8:275:1::10 iif y277lan || true)
    if grep -Fq "dev $expect" <<< "$ipv4" && grep -Fq "dev $expect" <<< "$ipv6"; then break; fi
    sleep 0.5
done
for attempt in {1..30}; do
    from4=$(ip route get 203.0.113.77 || true)
    from6=$(ip -6 route get 2001:db8:275:ff::77 || true)
    if grep -Fq "src $source4" <<< "$from4" && grep -Fq "src $source6" <<< "$from6"; then break; fi
    sleep 0.5
done
grep -Fq "src $source4" <<< "$from4"
grep -Fq "src $source6" <<< "$from6"
printf '%s\n' "$ipv4" "$ipv6" "$from4" "$from6"
ip -6 addr show dev "$expect" scope global
grep -Fq "dev $expect" <<< "$ipv4"
grep -Fq "dev $expect" <<< "$ipv6"
for fw in iptables ip6tables; do
    "$fw" -t nat -L postrouting-kura-ipf -nvx
done
for name in y277lan y277wan1 y277wan2; do
    nmcli -g GENERAL.DEVICE,GENERAL.CON-UUID,GENERAL.STATE device show "$name"
done
test "$(ip -j route show default)" = '[]'
test "$(ip -6 -j route show default)" = '[]'
