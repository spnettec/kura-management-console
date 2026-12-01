set -euo pipefail
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
job=$3
safe=/srv/yofc-r36
work=/opt/eclipse/kura/data/system-update-r36
verification=/opt/eclipse/kura/data/persistance/verification
id=$(cat "$safe/publication-id")
source "$safe/check-main.sh"
check_main
old_pid=$p
for _ in $(seq 1 25); do
    if test -e "$verification/.execution-$id-update.sh.success"; then break; fi
    sleep 1
done
test -f "$work/update.witness"
test "$(awk '/^PPid:/{print $2}' "$work/update.witness")" = "$p"
test "$(awk '/^Uid:/{print $2}' "$work/update.witness")" = "$uid"
test "$(awk '/^CapEff:/{print $2}' "$work/update.witness")" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' "$work/update.witness")" = 1
test ! -e "$work/verify.witness"
for record in claim success; do
    path="$verification/.execution-$id-update.sh.$record"
    printf '%s\n%s\n' "$id" "$job" | cmp - "$path"
    sha256sum "$path"
done
test ! -e "$verification/.execution-$id-verify.sh.claim"
cat "$work/update.witness"
sha256sum -c "$safe/committed.sha256"
metadata=/opt/eclipse/kura/data/persistance/r36-update-1.0.sh_persistance
test "$(sed -n 's/^notification.publisher.endpoint=//p' "$metadata")" = yofc-r36-cloud
grep -E '^(publisherpid|notification.publisher.endpoint|client.id|requester.client.id|job.id)=' "$metadata"
snapshot=$(cat "$work/snapshot.id")
snapshot_file=/opt/eclipse/kura/user/snapshots/snapshot_"$snapshot".xml
test -f "$snapshot_file"
sha256sum "$snapshot_file" "$metadata" > "$safe/snapshot-and-metadata.sha256"
mv "$work/ready" "$work/ready.before-install-restart"
systemctl restart kura.service
for _ in $(seq 1 60); do
    if test -s "$work/ready"; then break; fi
    if test -s "$work/configuration-error"; then cat "$work/configuration-error"; exit 49; fi
    sleep 1
done
test -s "$work/ready"
grep -Fx 'Configuration=persisted' "$work/ready"
grep -Fx "Snapshot=$snapshot" "$work/ready"
cat "$work/ready"
check_main
test "$p" != "$old_pid"
sha256sum -c "$safe/snapshot-and-metadata.sha256"
for _ in $(seq 1 15); do
    if test -e "$verification/.execution-$id-verify.sh.success"; then break; fi
    sleep 1
done
for record in claim success; do
    path="$verification/.execution-$id-verify.sh.$record"
    printf '%s\n%s\n' "$id" "$job" | cmp - "$path"
    sha256sum "$path"
done
test "$(awk '/^PPid:/{print $2}' "$work/verify.witness")" = "$p"
test "$(awk '/^Uid:/{print $2}' "$work/verify.witness")" = "$uid"
test "$(awk '/^CapEff:/{print $2}' "$work/verify.witness")" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' "$work/verify.witness")" = 1
cat "$work/verify.witness"
sha256sum -c "$safe/committed.sha256" "$safe/ready.sha256"
