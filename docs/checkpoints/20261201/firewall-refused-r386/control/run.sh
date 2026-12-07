#!/bin/bash
# R386 host driver: the release set (Core at the moved tag 1a23894) with the Networking package built from the branch
# head 3b40be2: a refused boot restore leaves the gateway OPEN and records why (user decision of 2026-12-08);
# Root dispositions still end a pending restore.
#   (a)  R342 made at will: the last completed restore record written again as pending.json of another boot ->
#        a boot left open (Kura, the agent and every listener keep answering; the refusal is recorded)
#        -> complete-restore puts the site rules back at once; then again -> abandon-restore keeps the gateway
#        left open with the refusal recorded and the next boot restores.
#   (b)  R374 made at will: the complete publication history re-created under another directory identity (the
#        scope the product computes from it differs, as after a boot whose root device number changed) -> open with
#        the refusal recorded on every boot while the scope differs, a Networking package refused -> once the scope pairs again the
#        product recovers by itself and the package is accepted. There is no disposition for this case (R380,
#        attempts 2 and 3: the native worker refuses whatever Root could put next to such a history).
#   (c)  three more cold boots: what the product does by itself. The root device number of this overlay changes
#        under host load; a boot where it changed is left open with the refusal recorded until a boot pairs its
#        Root again (counted, re-booted).
set -euo pipefail
umask 077
cd /Users/heyoulin/iot-kura-develop/git
b=.management-restart-20261201; r="$b/firewall-refused-r386"
d=(docker --context orbstack); record() { "$r/control/record.sh" "$@"; }
record protected-before bash "$b/nm-handback-publication-r229/control/protected.sh"
df -k . > "$r/evidence/host-before"
record create bash "$r/control/scene.sh" create
id=$(cat "$r/evidence/id"); g=("${d[@]}" exec -i "$id")
record stage python3 "$r/control/stage.py"
for f in vm-install.sh fw.sh main.sh fwstate.sh disp.sh disp-neg.sh foreign-pending.sh foreign-scope.sh scope-restore.sh veth.sh putfw.py netup.sh; do "${d[@]}" cp "$r/control/$f" "$id:/srv/yofc-r386/$f"; done
record install "${g[@]}" bash -s < "$r/control/install.sh"
record identity-anchor "${g[@]}" bash -ec 'cd /srv/yofc-r386; test ! -e root; stat -c "%d:%i" / > root; cat root'
S=("${d[@]}" exec "$id" bash /srv/yofc-r386/fwstate.sh)
M=("${d[@]}" exec "$id" bash /srv/yofc-r386/main.sh)
F=("${d[@]}" exec "$id" bash /srv/yofc-r386/fw.sh)
D=("${d[@]}" exec "$id" bash /srv/yofc-r386/disp.sh)
C=("${d[@]}" exec "$id" bash /srv/yofc-r386/veth.sh)
putfw() { record "putfw-$1" "${d[@]}" exec "$id" python3 /srv/yofc-r386/putfw.py "$@"; }
wait_kura() { for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done; sleep 20; }
cold() {
    "${g[@]}" systemctl poweroff --no-block >/dev/null 2>&1 || true
    for attempt in $(seq 1 145); do test "$("${d[@]}" inspect -f '{{.State.Status}}' "$id")" = exited && break; sleep 1; done
    test "$("${d[@]}" inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$id")" = 'exited 0'
    "${d[@]}" start "$id" >/dev/null
    for attempt in $(seq 1 120); do "${g[@]}" systemctl is-active --quiet dbus 2>/dev/null && "${g[@]}" systemctl is-active --quiet kura 2>/dev/null && break; sleep 2; done
    wait_kura
}
kura_id() { record "kura-id-$1" "${g[@]}" bash -c 'systemctl show -p InvocationID -p ActiveEnterTimestamp -p NRestarts -p MainPID kura | paste -sd" "'; }
foreign_publication() { grep -q '"pendingPublication": true' "$r/evidence/disp-status-$1${2:-}.log"; }
cold_paired() {
    # R374 happens by itself when the overlay's root device number changes (R380 attempt 1: the very first cold
    # boot): that boot is refused and left open. Count it in the status readings, then boot again until the Root pairs.
    local n=0
    cold
    record "disp-status-$1" "${D[@]}" status
    while foreign_publication "$1" && test "$n" -lt 5; do
        n=$((n + 1)); cold
        record "disp-status-$1-reboot$n" "${D[@]}" status
    done
    test "$n" -lt 5 || { echo "the Root did not pair again in $n boots ($1)"; return 1; }
    echo "$1: $n boot(s) with a foreign publication history before this one"
}
wait_kura
record installed-main "${M[@]}"
record fw-install-boot "${F[@]}" install-boot
record state-install-boot "${S[@]}"
kura_id install-boot
record channel-install-boot "${C[@]}"            # a link appears on a running gateway
kura_id after-channel
putfw baseline 5352 add
kura_id after-putfw
# ---- (a) R342 at will
record foreign-pending-1 "${g[@]}" bash /srv/yofc-r386/foreign-pending.sh
cold_paired refused-a
record main-refused-a "${M[@]}"
record fw-refused-a "${F[@]}" refused-a
record state-refused-a "${S[@]}"
record channel-refused-a "${C[@]}"
putfw refused-a 5353 add
record disp-complete-restore "${D[@]}" complete-restore
record state-after-complete "${S[@]}"
record fw-after-complete "${F[@]}" after-complete
record channel-after-complete "${C[@]}"
putfw after-complete 5354 add
record disp-status-after-complete "${D[@]}" status
record disp-negative "${d[@]}" exec "$id" bash /srv/yofc-r386/disp-neg.sh
# ---- (a2) the other disposition of a pending restore
record foreign-pending-2 "${g[@]}" bash /srv/yofc-r386/foreign-pending.sh
cold_paired refused-a2
record state-refused-a2 "${S[@]}"
record channel-refused-a2 "${C[@]}"
record disp-abandon-restore "${D[@]}" abandon-restore
record state-after-abandon "${S[@]}"
record channel-after-abandon "${C[@]}"
cold_paired restored-by-boot
record state-restored-by-boot "${S[@]}"
record fw-restored-by-boot "${F[@]}" restored-by-boot
record main-restored-by-boot "${M[@]}"
# ---- (b) R374 at will
record foreign-scope "${g[@]}" bash /srv/yofc-r386/foreign-scope.sh
cold
record state-refused-b "${S[@]}"
record fw-refused-b "${F[@]}" refused-b
record channel-refused-b "${C[@]}"
record netup-refused "${g[@]}" bash /srv/yofc-r386/netup.sh expect-refused
cold
record state-refused-b2 "${S[@]}"
record scope-restored "${g[@]}" bash /srv/yofc-r386/scope-restore.sh
cold_paired paired-again
record state-paired-again "${S[@]}"
record fw-paired-again "${F[@]}" paired-again
record main-paired-again "${M[@]}"
putfw paired-again 5355 add
record netup-apply "${g[@]}" bash /srv/yofc-r386/netup.sh apply
record state-after-netup "${S[@]}"
record main-after-netup "${M[@]}"
record fw-after-netup "${F[@]}" after-netup
# ---- (c) what the product does by itself on the next boots
for n in 1 2 3; do
    cold_paired "final-$n"
    record "fw-final-$n" "${F[@]}" "final-$n"
    record "state-final-$n" "${S[@]}"
done
record main-final "${M[@]}"
"${g[@]}" bash -c 'journalctl --no-pager -o short-precise > /srv/yofc-r386/journal.txt; wc -l /srv/yofc-r386/journal.txt'
mkdir -p "$r/evidence/guest"
"${d[@]}" cp "$id:/var/log/kura.log" "$r/evidence/kura.log"
"${g[@]}" tar -cf - --exclude=./packages --exclude='./*.deb' --exclude='*password*' --exclude='https-*.pem' -C /srv/yofc-r386 . | tar -xf - -C "$r/evidence/guest"
record park bash "$r/control/scene.sh" park
record protected-after bash "$b/nm-handback-publication-r229/control/protected.sh"
test "$("${d[@]}" inspect -f '{{.State.Status}} {{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}' "$id")" = 'exited r386-firewall-refused []'
"${d[@]}" rm "$id"
if "${d[@]}" container inspect "$id" >/dev/null 2>&1; then echo "container still present" >&2; exit 1; fi
echo "removed container yofc-firewall-refused-r386-20261208 after the round; evidence archived" > "$r/evidence/container-removed.log"
orbctl list --running | diff "$r/evidence/before-orb" - && echo "orbstack VMs identical" | tee -a "$r/evidence/container-removed.log"
prlctl list -o uuid --no-header | diff "$r/evidence/before-parallels" - && echo "parallels VMs identical" | tee -a "$r/evidence/container-removed.log"
df -k . > "$r/evidence/host-after"
echo "=== r386 done $(date +%H:%M:%S)"
