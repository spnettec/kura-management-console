#!/bin/bash
# Purge kura-artemis directly from the installed state while Core keeps running; the broker must disappear.
set -euo pipefail
cd /srv/yofc-r296
dpkg --purge kura-artemis
test -z "$(dpkg --audit)"
! dpkg-query -W kura-artemis 2>/dev/null
test ! -e /opt/eclipse/kura/siblings/artemis
echo purged
ls /var/log/kura_artemis_remove_* 2>/dev/null | tail -1 | xargs -r tail -3
