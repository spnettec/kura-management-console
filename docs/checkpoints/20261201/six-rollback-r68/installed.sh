#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/native-id")
orbctl list -f json | jq -e --arg id "$id" 'any(.[]; .id==$id and .name=="yofc-six-rollback-r68-20261202" and .state=="running")' >/dev/null
guest(){ orbctl run -m "$id" -u root "$@"; }
checked=0
while IFS=$'\t' read -r role pkg version arch commit digest path; do
    case "$role" in role|predecessor) continue;; esac
    observed=$(guest dpkg-query -W -f='${db:Status-Status} ${Version} ${Architecture}' "$pkg" </dev/null)
    test "$observed" = "installed $version $arch"
    echo "$pkg $observed"
    if [[ "$role" == successor ]]; then
        awk '/org.eclipse.kura.api-.*jar$|org.eclipse.kura.core.configuration-.*jar$|libexec\/key-backup\/manifest.json$/' "$r/evidence/$role.sha256"
    else
        awk '/\.jar$|\/usr\/bin\/yofc-management-agent$/' "$r/evidence/$role.sha256"
    fi | guest sha256sum --strict -c -
    checked=$((checked+1))
done < "$r/evidence/cohort.tsv"
test "$checked" = 6
guest sh -ec 'systemctl is-active NetworkManager kura-management-agent-v2 kura; systemctl show -p User -p MainPID kura-management-agent-v2; dpkg --audit'
