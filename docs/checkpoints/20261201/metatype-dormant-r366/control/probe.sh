#!/bin/bash
# R366 guest: the R359 probe bundle as a fixture sibling; on request it takes the service of one H2 instance, which
# is the only way anything in this scene uses the H2 provider.
set -euo pipefail
cd /srv/yofc-r366
KURA=/opt/eclipse/kura
case "$1" in
fixture)
    test -f "$PWD/h2-probe.jar"
    install -d -m 0755 -o root -g root "$KURA"/siblings/r366-diag/6s
    install -m 0644 -o root -g root "$PWD/h2-probe.jar" "$KURA"/siblings/r366-diag/6s/h2-probe.jar
    install -d -m 0755 -o kurad -g kurad "$KURA"/data/r359-probe
    echo "probe bundle installed as a fixture sibling; Kura restarts to load it"
    ;;
request)
    label=${2:-act}; target=$3
    systemctl is-active --quiet kura
    printf '%s activate\n' "$target" | install -m 0644 -o kurad -g kurad /dev/stdin "$KURA"/data/r359-probe/"$label".staged
    mv "$KURA"/data/r359-probe/"$label".staged "$KURA"/data/r359-probe/"$label".request
    for attempt in $(seq 1 120); do test -e "$KURA"/data/r359-probe/"$label".passed && break; sleep 1; done
    test -e "$KURA"/data/r359-probe/"$label".passed
    echo "probe report:"; cat "$KURA"/data/r359-probe/"$label".passed
    ;;
esac
