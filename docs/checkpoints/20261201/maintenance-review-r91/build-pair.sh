#!/bin/bash
set -euo pipefail
umask 077
b="$PWD/.management-restart-20261201/maintenance-review-r91"
prior="$PWD/.management-restart-20261201/tls-live-r88/deb"
protocol_revision=f4ad90a01c89851e3fe858b403fc252361fab1d8
protocol="$PWD/.management-restart-20261201/protocol-release-r9/artifacts/$protocol_revision/yofc-management-protocol-0.1.0.crate"
img=sha256:18ffb323c2f32d8aa17cdc07bf06be60ca3c307e44f1ed794861d5247fe24618
case "${1:?assembly}" in agent|console) component=$1 ;; *) exit 2 ;; esac
git -C "kura-management-$component" diff --check
test -z "$(git -C "kura-management-$component" status --porcelain -- packaging)"
head=$(git -C "kura-management-$component" rev-parse HEAD)
epoch=1
test "$component" != console || epoch=2
if test "${2:-}" = generation; then
    prior="$b/agent-deb"
    b="$b/generation-pair"
    epoch=3
fi
checkout="$b/$component-checkout"
version="0.1.0~r91.$epoch.${head:0:7}-1"
mkdir "$checkout"
git -C "kura-management-$component" archive "$head" | tar -xf - -C "$checkout"
printf '%s\n' "$head" > "$b/evidence/$component-revision"
mounts=(--mount "type=bind,src=$b,dst=/work")
if test "$component" = agent; then
    git -C kura-management-agent diff --exit-code e7918db "$head" -- . ':(exclude)packaging'
    mounts+=(--mount "type=bind,src=$protocol,dst=/input/yofc-management-protocol-0.1.0.crate,readonly"
            --mount "type=bind,src=$(dirname "$protocol")/protocol-release.json,dst=/input/protocol-release.json,readonly"
            --mount "type=bind,src=$(cd "$b/agent-target/release" && pwd -P)/yofc-management-agent,dst=/input/agent,readonly"
            --mount "type=bind,src=$prior,dst=/prior,readonly")
fi
docker --context orbstack run --rm -i --network none --memory 390m --cpus 1 --label com.yofc.acceptance.run=r91-build "${mounts[@]}" --entrypoint /bin/bash "$img" -se -- "$component" "$version" <<'GUEST'
set -euo pipefail
umask 022
component=$1 version=$2
cd /work
hash() { sha256sum "$1" | cut -d' ' -f1; }
extract() { dpkg-deb --fsys-tarfile "$1" | tar -xOf - "$2"; }
if test "$component" = agent; then
    python3 -B agent-checkout/packaging/build.py source --protocol /input/yofc-management-protocol-0.1.0.crate --protocol-release /input/protocol-release.json --destination /work/agent-source >/dev/null
    python3 -B agent-source/packaging/build.py deb --binary /input/agent --sha256 "$(hash /input/agent)" --architecture arm64 --version "$version" --destination /work/agent-deb --source-manifest /work/agent-source/source-manifest.json --bridge-bundle /work/verification/bridge.jar --bridge-sha256 "$(hash verification/bridge.jar)" --core-loader-sha256 "$(hash verification/gen_config_ini.sh)" --runtime-profile native-nonroot-v1 > evidence/agent-build.json
    deb=$(find agent-deb -maxdepth 1 -name '*.deb')
    old=$(find /prior -maxdepth 1 -name '*.deb')
    dpkg --compare-versions "$(dpkg-deb -f "$deb" Version)" gt "$(dpkg-deb -f "$old" Version)"
    extract "$old" ./usr/bin/yofc-management-agent | cmp - /input/agent
    extract "$deb" ./usr/bin/yofc-management-agent | cmp - /input/agent
    extract "$deb" ./usr/lib/kura-management-agent/runtime_setup.py | cmp - agent-checkout/packaging/runtime_setup.py
    extract "$deb" ./usr/share/kura-management-agent/java/org.eclipse.kura.management.bridge.jar | cmp - verification/bridge.jar
    cp "$deb" verification/deploy/kura-management-agent.deb
    (cd verification/deploy && sha256sum *.deb) > evidence/seven-candidate.sha256
else
    python3 -B console-checkout/packaging/build.py source --destination /work/console-source >/dev/null
    python3 -B console-source/packaging/build.py installer-deb --version "$version" --destination /work/console-deb --source-manifest /work/console-source/source-manifest.json > evidence/console-build.json
    deb=$(find console-deb -maxdepth 1 -name '*.deb')
    extract "$deb" ./usr/lib/kura-management-console/agent_control.py | cmp - console-checkout/packaging/agent_control.py
    extract "$deb" ./usr/share/cockpit/yofc-console-setup/agent-control.js | cmp - console-checkout/packaging/cockpit/agent-control.js
fi
dpkg-deb -f "$deb" Package Version Architecture
sha256sum "$deb"
GUEST
