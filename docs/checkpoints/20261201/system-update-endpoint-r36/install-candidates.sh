#!/bin/bash
set -euo pipefail
s="$PWD/.management-restart-20261201/system-update-mqtt-r36"
b="$PWD/.management-restart-20261201/system-update-endpoint-r36"
prior="$PWD/.management-restart-20261201/system-update-mqtt-r35"
source "$s/control/identity.sh"
test "$(cat "$s/evidence/predecessor-install.exit")" = 0
for repo in cloud deployment; do
    test "$(cat "$b/evidence/$repo-build.exit")" = 0
    test "$(git -C "kura-$repo" rev-parse HEAD)" = "$(cat "$b/evidence/$repo-head.txt")"
    test -z "$(git -C "$b/$repo" status --porcelain)"
    git -C "kura-$repo" merge-base --is-ancestor \
        "$(git -C "kura-$repo" rev-parse "$([ "$repo" = cloud ] && printf 0f42bd4 || printf f2eb5fb)")" HEAD
    v=$(cat "$b/evidence/$repo-version.txt")
    cp "$b/$repo/distrib/target/deb/kura-${repo}_${v}_all.deb" "$s/control/kura-$repo-candidate.deb"
    docker cp "$s/control/kura-$repo-candidate.deb" "$container:/srv/yofc-r36/"
done
(
    cd "$s/control"
    shasum -a 256 kura-cloud-{predecessor,candidate}.deb kura-deployment-{predecessor,candidate}.deb
) > "$s/evidence/joint-debs.sha256"
{ cat "$s/evidence/joint-debs.sha256"; cat "$s/evidence/core-and-ssh.sha256"; } > "$s/evidence/deb-inputs.sha256"
docker cp "$s/evidence/deb-inputs.sha256" "$container:/srv/yofc-r36/"
for k in org.eclipse.kura.core.deployment org.eclipse.kura.hook.file.move.provider; do
  shasum -a 256 "$b/deployment/bundles/$k/target/$k-2.0.0-SNAPSHOT.jar"
done > "$s/evidence/deployment-reactor-jars.sha256"
for repo in cloud deployment; do
    cut -d ' ' -f1 "$s/evidence/$repo-reactor-jars.sha256" | docker exec -i "$container" sh -c 'cat > /srv/yofc-r36/"$1-reactor-jars.txt"' sh "$repo"
done
rc=0
docker exec -i "$container" /bin/bash -s -- "$expected_root" "$expected_machine" "$(cat "$b/evidence/cloud-version.txt")" "$(cat "$b/evidence/deployment-version.txt")" > "$s/evidence/joint-upgrade.log" 2>&1 <<'GUEST' || rc=$?
set -euo pipefail
test "$(stat -c %d:%i /)" = "$1"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$2"
cd /srv/yofc-r36
printf 'Root=%s\nMachineSHA=%s\n' "$1" "$2"
sha256sum --strict -c ready.sha256 deb-inputs.sha256
dpkg-query -W -f='${Provides}\n' kura-core | tr ',' '\n' | grep -Fx 'kura-core-osgi-api2'
for repo in cloud deployment; do
    file=kura-$repo-candidate.deb
    old=$(dpkg-query -W -f='${Version}' "kura-$repo")
    new=$(dpkg-deb -f "$file" Version)
    if test "$repo" = cloud; then test "$new" = "$3"; else test "$new" = "$4"; fi
    dpkg --compare-versions "$old" lt "$new"
    printf 'kura-%s %s < %s\n' "$repo" "$old" "$new"
    test "$(dpkg-deb -f "$file" Pre-Depends)" = 'kura-core-osgi-api2'
    : > "$repo-candidate-installed.sha256"
    while read -r _ path; do
        actual=$(dpkg-deb --fsys-tarfile "$file" | tar -xOf - ".$path" | sha256sum | cut -d' ' -f1)
        printf '%s  %s\n' "$actual" "$path" >> "$repo-candidate-installed.sha256"
    done < "$repo-predecessor.sha256"
    cut -d ' ' -f1 "$repo-candidate-installed.sha256" | head -2 | cmp - "$repo-reactor-jars.txt"
    printf '%s candidate embedded JARs match reactor output\n' "$repo"
done
systemctl stop kura.service
test "$(systemctl show -p MainPID --value kura.service)" = 0
dpkg --unpack /srv/yofc-r36/kura-cloud-candidate.deb /srv/yofc-r36/kura-deployment-candidate.deb
for repo in cloud deployment; do
    test "$(dpkg-query -W -f='${db:Status-Status}' "kura-$repo")" = unpacked
done
test "$(systemctl show -p MainPID --value kura.service)" = 0
dpkg --configure kura-cloud kura-deployment
test -z "$(dpkg --audit)"
dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Status}\n' kura-cloud kura-deployment
sha256sum --strict -c ready.sha256 core-installed-expected.sha256 cloud-candidate-installed.sha256 deployment-candidate-installed.sha256
test "$(curl -ksS -o /dev/null -w '%{http_code}' https://127.0.0.1:9443/)" = 200
printf 'Recovery endpoint HTTPS 200\n'
GUEST
printf '%s\n' "$rc" > "$s/evidence/joint-upgrade.exit"
tail -36 "$s/evidence/joint-upgrade.log"
if test "$rc" = 0; then
    for repo in cloud deployment; do docker cp "$container:/srv/yofc-r36/$repo-candidate-installed.sha256" "$s/evidence/"; done
fi
exit "$rc"
